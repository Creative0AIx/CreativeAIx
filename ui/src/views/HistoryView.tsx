import { useCallback, useEffect, useMemo, useState } from "react";
import { Button, Chip, EmptyState, Field, Icon, Skeleton, Spinner, StatusDot, type IconName } from "../components/ui";
import { cn } from "../lib/cn";
import { core } from "../lib/host";
import { fmtCost, fmtDuration } from "../lib/taskStore";
import { useCoreEvent } from "../lib/useCore";
import { Page } from "./Page";

// HistoryView: execucoes com resultado, duracao e custo; ao abrir, os passos e a evidencia (registro de tarefas).

interface Entry {
  id: string;
  task: string;
  success: boolean;
  status?: string;
  read_resume_token?: string;
  document_resume_token?: string;
  goal_verified?: boolean;
  evidence_level?: number;
  outcome?: string;
  result_state?: string;
  duration_ms?: number;
  created_at?: number | string;
  started_at?: string;
  error?: string;
  agents?: string[];
  subtasks?: Array<{ agent?: string }>;
  metrics?: { api_calls?: number; tokens_est?: number; cost_usd?: number; cost_known?: boolean };
}

interface Stats {
  total?: number;
  success_rate?: number;
  total_cost_usd?: number;
  unknown_cost_runs?: number;
  avg_duration_ms?: number;
}

interface Detail {
  ok: boolean;
  found?: boolean;
  state?: string;
  steps?: Array<{ step: number; action: string; description: string; ok: boolean | null; verified: boolean;
    requirements?: Array<{ label: string; state: "proved" | "refuted" | "unknown"; detail: string }> }>;
  error?: string;
}

interface Interrupted {
  id: string;
  goal: string;
  resumable: boolean;
  paused?: boolean;
  summary: string;
  command: string;
}

type Filter = "todos" | "ok" | "falha" | "duvida";

// Estado calculado pelo núcleo (core/action_result.status_of): rótulo, tom e ícone
type Tone = "ok" | "warn" | "bad";
const STATES: Record<string, [string, Tone, IconName]> = {
  objetivo: ["objetivo conferido", "ok", "verified"], conferido: ["conferido", "ok", "check-circle"],
  executado: ["executado", "ok", "check-circle"], respondido: ["respondido", "ok", "check-circle"],
  parcial: ["incompleto", "warn", "alert-triangle"], incerto: ["não confirmado", "warn", "help"],
  limite: ["parou no limite", "warn", "alert-triangle"], esclarecimento: ["esperou resposta", "warn", "help"],
  recusado: ["bloqueado", "warn", "alert-triangle"], cancelado: ["cancelado", "warn", "x"],
  pausado: ["pausada", "warn", "clock"], simulado: ["simulado", "warn", "check-circle"],
  andamento: ["em andamento", "warn", "clock"], falhou: ["falhou", "bad", "alert-triangle"],
};
const TONE: Record<Tone, string> = { ok: "text-ok-ink", warn: "text-warn-ink", bad: "text-bad-ink" };

function stateOf(e: Entry): [string, Tone, IconName] {
  return STATES[e.result_state ?? ""] ?? (e.success ? STATES.executado! : STATES.falhou!);
}

const FILTERS: Record<Filter, (e: Entry) => boolean> = {
  todos: () => true,
  ok: (e) => stateOf(e)[1] === "ok",
  falha: (e) => stateOf(e)[1] === "bad",
  duvida: (e) => ["incerto", "parcial", "limite"].includes(e.result_state ?? ""),
};

function when(v: Entry["created_at"]): string {
  if (v == null) return "";
  const d = typeof v === "number" ? new Date(v * 1000) : new Date(v);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString("pt-BR", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function HistoryView({ onResume, busy }: { onResume: (command: string) => void; busy: boolean }) {
  const [items, setItems] = useState<Entry[] | null>(null);
  const [stats, setStats] = useState<Stats>({});
  const [filter, setFilter] = useState<Filter>("todos");
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const [interrupted, setInterrupted] = useState<Interrupted[]>([]);

  const load = useCallback(() => {
    core()
      .call("interruptedTasks")
      .then((r) => setInterrupted(((r as { items?: Interrupted[] }).items ?? []).filter((t) => typeof t.id === "string")))
      .catch(() => setInterrupted([]));
    core()
      .call("loadHistory")
      .then((r) => {
        const v = r as { items?: Entry[]; stats?: Stats };
        setItems(v.items ?? []);
        setStats(v.stats ?? {});
      })
      .catch(() => setItems([]));
  }, []);
  useEffect(load, [load]);
  useCoreEvent("historyChanged", load);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (items ?? []).filter((e) => FILTERS[filter](e) && (!q || e.task.toLowerCase().includes(q)));
  }, [items, filter, query]);

  return (
    <Page title="Histórico" subtitle="Tudo o que o agente executou, com o resultado, o tempo e o custo de cada pedido.">
      {items && items.length > 0 && (
        <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat icon="layers" label="Execuções" value={String(stats.total ?? items.length)} />
          <Stat icon="check-circle" label="Execuções concluídas" value={`${String(stats.success_rate ?? 0).replace(".", ",")}%`} />
          <Stat icon="clock" label="Tempo médio" value={fmtDuration(stats.avg_duration_ms ?? 0)} />
          <Stat icon="chart" label={stats.unknown_cost_runs ? "Subtotal com custo registrado" : "Custo total"}
            value={stats.unknown_cost_runs === stats.total && stats.total ? "Desconhecido" : fmtCost(stats.total_cost_usd ?? 0)} />
        </div>
      )}
      {interrupted.length > 0 && (
        <section aria-label="Tarefas interrompidas" className="mb-6 space-y-2">
          {interrupted.map((t) => (
            <div key={t.id} className="flex items-start gap-3 rounded-r3 border border-edge bg-glass px-4 py-3 backdrop-blur-xl">
              <span aria-hidden className="mt-0.5 text-warn-ink"><Icon name="alert-triangle" size={16} /></span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-md font-medium text-fg">{t.goal || t.id}</span>
                <span className="mt-0.5 block text-xs text-fg-muted">{t.paused ? "Pausada." : "Tarefa interrompida."} {t.summary}</span>
              </span>
              {t.resumable && /^\/retomar-tarefa \d{8}_\d{6}_[0-9a-f]{4}$/.test(t.command) && (
                <button type="button" disabled={busy}
                  className="shrink-0 rounded-r2 border border-edge px-3 py-1.5 text-sm text-fg disabled:opacity-50"
                  onClick={() => onResume(t.command)}>
                  Retomar sem repetir efeitos
                </button>
              )}
            </div>
          ))}
        </section>
      )}
      <div className="mb-4 flex flex-wrap items-center gap-2">
        {(["todos", "ok", "falha", "duvida"] as const).map((f) => (
          <Chip key={f} icon={({ todos: "list", ok: "check-circle", falha: "alert-circle", duvida: "help" } as const)[f]} selected={filter === f} onClick={() => setFilter(f)}>
            {{ todos: "Todos", ok: "Deram certo", falha: "Com falha", duvida: "Sem confirmação" }[f]}
          </Chip>
        ))}
        <Field value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Buscar pedido" aria-label="Buscar pedido" className="ml-auto h-8 w-56 text-sm" />
      </div>
      {items === null ? (
        <div className="space-y-2">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-14 w-full rounded-r3" />
          ))}
        </div>
      ) : shown.length === 0 ? (
        <EmptyState icon="history" title={items.length ? "Nada com esse filtro" : "Nenhuma execução ainda"}>
          {items.length ? "Tente outro filtro ou busca." : "O que o agente fizer aparece aqui, com os passos e a evidência de cada um."}
        </EmptyState>
      ) : (
        <ul className="space-y-3">
          {shown.map((e) => (
            <li key={e.id} className="roll-item">
              <div className={cn("receipt overflow-hidden rounded-r3 border border-edge bg-glass backdrop-blur-xl", open === e.id && "border-hairline-hi")}>
                <button
                  type="button"
                  aria-expanded={open === e.id}
                  onClick={() => setOpen(open === e.id ? null : e.id)}
                  className="motion-fast flex w-full items-stretch text-left transition-colors hover:bg-row-hover"
                >
                  <span aria-hidden className={cn("receipt-stub grid w-14 shrink-0 place-items-center", TONE[stateOf(e)[1]])}>
                    <Icon name={stateOf(e)[2]} size={20} />
                  </span>
                  <span className="min-w-0 flex-1 px-4 py-3">
                    <span className="block truncate text-md font-medium text-fg">{e.task}</span>
                    <span className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-fg-muted">
                      <span className="flex items-center gap-1">
                        <Icon name="calendar" size={11} /> {when(e.started_at ?? e.created_at)}
                      </span>
                      <span className={cn("font-mono uppercase tracking-[0.08em]", TONE[stateOf(e)[1]])}>{stateOf(e)[0]}</span>
                    </span>
                  </span>
                  <span className="flex shrink-0 flex-col items-end justify-center gap-0.5 px-4 text-xs tabular-nums text-fg-muted">
                    <span className="flex items-center gap-1">
                      <Icon name="clock" size={11} /> {fmtDuration(e.duration_ms ?? 0)}
                    </span>
                    <span>{e.metrics?.cost_usd === undefined || e.metrics.cost_known === false
                      || (e.metrics.cost_usd === 0 && e.metrics.cost_known !== true && e.metrics.api_calls !== 0)
                      ? "Custo desconhecido" : fmtCost(e.metrics.cost_usd)}</span>
                  </span>
                  <span aria-hidden className="grid w-9 shrink-0 place-items-center text-fg-muted">
                    <Icon name={open === e.id ? "chevron-up" : "chevron-down"} size={14} />
                  </span>
                </button>
                {open === e.id && <DetailView entry={e} />}
                {open === e.id && !e.success && /^read-[a-f0-9]{32}$/.test(e.read_resume_token || "")
                  && !items.some((row) => row.success && row.read_resume_token === e.read_resume_token) && (
                  <button type="button" disabled={busy}
                    className="m-3 rounded-r2 border border-edge px-3 py-1.5 text-sm text-fg disabled:opacity-50"
                    onClick={() => onResume(`/retomar-leitura ${e.read_resume_token} ${e.task.replace(/^\/retomar-leitura read-[a-f0-9]{32} /, "")}`)}>
                    Retomar leitura nesta conversa
                  </button>
                )}
                {open === e.id && !e.success && /^doc-[a-f0-9]{32}$/.test(e.document_resume_token || "")
                  && /^([^"]*)"[^"]+\.txt"/i.test(e.task)
                  && !items.some((row) => row.success && row.document_resume_token === e.document_resume_token) && (
                  <button type="button" disabled={busy}
                    className="m-3 rounded-r2 border border-edge px-3 py-1.5 text-sm text-fg disabled:opacity-50"
                    onClick={() => {
                      const source = e.task.match(/"([^"]+\.txt)"/i)?.[1];
                      if (source) onResume(`/planilha-documento "${source}" --retomar ${e.document_resume_token}`);
                    }}>
                    Conferir ou retomar planilha nesta conversa
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </Page>
  );
}

function Stat({ icon, label, value }: { icon: IconName; label: string; value: string }) {
  return (
    <div className="rounded-r3 border border-edge bg-glass px-4 py-3 backdrop-blur-xl">
      <p className="flex items-center gap-1.5 text-xs text-fg-muted">
        <Icon name={icon} size={12} /> {label}
      </p>
      <p className="mt-1 text-lg font-medium tabular-nums text-fg">{value}</p>
    </div>
  );
}

function DetailView({ entry }: { entry: Entry }) {
  const [d, setD] = useState<Detail | null>(null);
  useEffect(() => {
    core()
      .call("historyDetail", entry.id)
      .then((r) => setD(r as Detail))
      .catch(() => setD({ ok: false, error: "Registro indisponível." }));
  }, [entry.id]);

  return (
    <div className="chat-selectable animate-enter border-t border-hairline bg-surface/40 px-4 py-3 pl-[72px]">
      {entry.error && <p className={cn("mb-2 text-sm", TONE[stateOf(entry)[1]])}>{entry.error === "clarification_required" ? "Pediu um esclarecimento antes de agir." : entry.error}</p>}
      {!d ? (
        <Spinner />
      ) : !d.ok || !d.found ? (
        <p className="text-sm text-fg-subtle">{d.error || "Sem passos registrados para esta execução."}</p>
      ) : (
        <ol className="space-y-1.5">
          {(d.steps ?? []).map((s) => (
            <li key={s.step} className="flex items-start gap-2 text-sm">
              <StatusDot status={s.ok === null ? "warn" : s.ok ? "ok" : "failed"} size={13} />
              <span className={cn("text-fg", s.ok === false && "text-bad-ink")}>
                {s.description || s.action}
                {s.requirements?.map((item) => (
                  <span key={item.label} className={cn("mt-1 block text-xs",
                    item.state === "proved" ? "text-ok-ink" : item.state === "refuted" ? "text-bad-ink" : "text-fg-muted")}>
                    {item.label} · {{ proved: "Comprovado", refuted: "Refutado", unknown: "Não verificável" }[item.state]} — {item.detail}
                  </span>
                ))}
                {s.verified && <span className="ml-1.5 text-xs text-ok-ink">conferido</span>}
              </span>
            </li>
          ))}
        </ol>
      )}
      <ReplayPanel id={entry.id} />
    </div>
  );
}

type Replay = {
  ok: boolean; error?: string;
  replay?: { route: string; recorded_route: string | null; reproduces?: boolean | null;
    compute: { difficulty: string; shift: number; reason: string };
    steps: Array<{ agent: string; action: string; allowed: boolean; refusal: string }> };
  interventions?: Array<{ change: string; label: string; changes: string[]; route: string; effort_shift: number }>;
  origin?: { component: string | null; region: string | null; where: string; explanation: string; confidence: string;
    first_failure: { stage: string; agent: string; action: string } | null } | null;
};

const STAGE_LABEL: Record<string, string> = {
  understanding: "entendimento", decision: "decisão e políticas", planning: "planejamento", execution: "execução",
  verification: "verificação", model: "chamada de modelo", memory: "memória", context: "contexto", stimulus: "pedido",
};

const ROUTE_LABEL: Record<string, string> = {
  atalho: "atalho sem IA", aprendido: "rotina aprendida", continuar: "continuar no que está aberto",
  modelo: "o modelo decide (Maestro ou conversa)",
};

/** Cognitive Replay: refaz as decisões do app para esta execução, sem executar nada (Onda 5). */
function ReplayPanel({ id }: { id: string }) {
  const [r, setR] = useState<Replay | null>(null);
  const [busy, setBusy] = useState(false);
  const run = () => {
    setBusy(true);
    core().call("replayExecution", id)
      .then((x) => setR(x as Replay))
      .catch(() => setR({ ok: false, error: "Replay indisponível." }))
      .finally(() => setBusy(false));
  };
  if (!r) {
    return (
      <div className="mt-3">
        <Button variant="ghost" icon="history" disabled={busy} onClick={run}>Refazer as decisões sem executar</Button>
      </div>
    );
  }
  if (!r.ok || !r.replay) return <p className="mt-3 text-sm text-fg-subtle">{r.error}</p>;
  const rp = r.replay;
  const o = r.origin;
  return (
    <div className="mt-3 rounded-lg border border-hairline px-3 py-2 text-sm">
      {o && (
        <div className="mb-2 border-b border-hairline pb-2">
          <p className="font-medium text-bad-ink">Onde a falha começou</p>
          {o.explanation ? <p className="text-fg">{o.explanation}</p> : <p className="text-fg-muted">Causa não identificada pelas regras.</p>}
          {o.first_failure && (
            <p className="text-xs text-fg-muted">
              Primeira etapa com falha: {STAGE_LABEL[o.first_failure.stage] ?? o.first_failure.stage}
              {o.first_failure.action ? ` · ${o.first_failure.action}` : ""}
            </p>
          )}
          {o.where && <p className="text-xs text-fg-muted">Onde olhar: <code>{o.where}</code></p>}
          <p className="text-[11px] text-fg-subtle">Evidência: {o.confidence}</p>
        </div>
      )}
      <p className="text-fg">
        Replay: {ROUTE_LABEL[rp.route] ?? rp.route}
        {rp.reproduces === true && <span className="ml-1.5 text-xs text-ok-ink">igual ao registrado</span>}
        {rp.reproduces === false && <span className="ml-1.5 text-xs text-bad-ink">diferente do registrado ({ROUTE_LABEL[rp.recorded_route ?? ""] ?? rp.recorded_route})</span>}
        {rp.reproduces == null && <span className="ml-1.5 text-xs text-fg-muted">sem rota registrada para comparar</span>}
      </p>
      <p className="mt-0.5 text-xs text-fg-muted">Raciocínio: pedido {rp.compute.difficulty} · {rp.compute.reason}</p>
      {rp.steps.length > 0 && (
        <ul className="mt-1 space-y-0.5 text-xs">
          {rp.steps.map((s, i) => (
            <li key={i} className={s.allowed ? "text-fg-muted" : "text-bad-ink"}>
              {s.action} · {s.allowed ? "permitido (simulado)" : s.refusal}
            </li>
          ))}
        </ul>
      )}
      <p className="mt-2 text-xs font-medium text-fg">Se mudasse uma coisa</p>
      <ul className="mt-0.5 space-y-0.5 text-xs text-fg-muted">
        {(r.interventions ?? []).map((i) => (
          <li key={i.change}>
            {i.label}: {i.changes.length === 0 ? "mesma decisão"
              : i.changes.includes("route") ? `passaria a ser: ${ROUTE_LABEL[i.route] ?? i.route}` : "outro nível de raciocínio"}
          </li>
        ))}
      </ul>
      <p className="mt-2 text-[11px] text-fg-subtle">Nada foi executado. Decisões que dependem do modelo não são refeitas aqui.</p>
    </div>
  );
}
