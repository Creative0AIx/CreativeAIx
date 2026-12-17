// Desempenho e contexto da conversa, ao lado do chat: quem pensou (Claude/Codex da assinatura ou modelo de API),
// por onde o pedido passou, tempo, chamadas, tokens e custo, passos, agentes, arquivos e o histórico recente.
import { useEffect, useState } from "react";
import { Icon, StatusDot, type IconName } from "../../components/ui";
import { agentLabel } from "../../lib/agents";
import { core } from "../../lib/host";
import { useCoreEvent } from "../../lib/useCore";
import { fmtCost, fmtDuration, fmtTokens, type TaskState } from "../../lib/taskStore";
import { shortModel } from "./ModelPicker";

interface Stats { total: number; success_rate: number; total_cost_usd: number; avg_duration_ms: number }
interface Profile { model: string; runs: number; verified: number; cost_per_verified: number | null; median_ms: number | null; small_sample: boolean }
interface Compute { difficulty: string; shift: number; escalations: number; reason: string }
interface HistoryItem { task?: string; compute?: Compute }

function Metric({ icon, label, value }: { icon: IconName; label: string; value: string }) {
  return (
    <div className="rounded-r2 border border-hairline bg-surface px-3 py-2">
      <p className="flex items-center gap-1.5 text-[11px] uppercase tracking-[0.08em] text-fg-subtle"><Icon name={icon} size={12} /> {label}</p>
      <p className="mt-0.5 text-md font-medium tabular-nums text-fg">{value}</p>
    </div>
  );
}

export function TaskInsights({ s, now }: { s: TaskState; now: number }) {
  const [brain, setBrain] = useState("");
  const [stats, setStats] = useState<Stats | null>(null);
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [compute, setCompute] = useState<Compute | null>(null);

  const refresh = () => {
    void Promise.all([core().call("getSettings"), core().call("providerStatus"), core().call("loadHistory")])
      .then(([settings, status, history]) => {
        const b = (settings as { chat_brain?: string }).chat_brain ?? "app";
        const strong = (status as { models?: { strong?: { chosen: string; default: string } } }).models?.strong;
        setBrain(b === "claude" ? "Claude · assinatura" : b === "codex" ? "Codex · assinatura" : shortModel(strong?.chosen || strong?.default || "") + " · API");
        const h = history as { stats?: Stats; profiles?: Profile[]; items?: HistoryItem[] };
        setStats(h.stats ?? null);
        setProfiles(h.profiles ?? []);
        setCompute(h.items?.[0]?.compute ?? null);
      })
      .catch(() => undefined);
  };
  useEffect(refresh, []);
  useCoreEvent("executionFinished", refresh);

  const m = s.finalMetrics;
  const calls = m ? m.api_calls : s.usageNow.calls - s.usageBase.calls;
  const tokens = m ? m.tokens_est : s.usageNow.tokens_est - s.usageBase.tokens_est;
  const cost = m ? m.cost_usd : s.usageNow.cost_usd - s.usageBase.cost_usd;
  const elapsed = s.finishedMs ?? (s.busy && s.startedAt ? now - s.startedAt : 0);
  const steps = s.steps.filter((x) => x.kind === "step");
  const ok = steps.filter((x) => x.state === "ok").length;
  const failed = steps.filter((x) => x.state === "fail").length;
  const agents = [...new Set([...s.plan.map((p) => p.agent), ...steps.map((x) => x.agent)].filter(Boolean))];
  const files = s.artifacts?.files ?? [];

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto rounded-[14px] border border-edge bg-glass p-4 backdrop-blur-xl" aria-label="Desempenho e contexto">
      <section>
        <h3 className="text-xs font-medium uppercase tracking-[0.1em] text-fg-muted">Quem pensa</h3>
        <p className="mt-1 flex items-center gap-2 text-md text-fg"><Icon name="sparkle" size={14} className="text-accent-ink" /> {brain || "…"}</p>
        {s.planRoute && <p className="mt-1 text-sm text-fg-muted">Rota: {s.planRoute}</p>}
        {compute && !s.busy && (
          <p className="mt-1 text-sm text-fg-muted" title={compute.reason}>
            Raciocínio: {compute.difficulty === "dificil" ? "pedido difícil" : compute.difficulty === "simples" ? "pedido simples" : "pedido normal"}
            {compute.shift + compute.escalations !== 0 ? ` · ${compute.shift + compute.escalations > 0 ? "+" : ""}${compute.shift + compute.escalations} nível` : ""}
          </p>
        )}
      </section>

      <section>
        <h3 className="text-xs font-medium uppercase tracking-[0.1em] text-fg-muted">Este pedido</h3>
        {s.status === "idle" && !s.task ? (
          <p className="mt-1 text-sm text-fg-subtle">Envie um pedido para ver tempo, chamadas e custo.</p>
        ) : (
          <div className="mt-2 grid grid-cols-2 gap-2">
            <Metric icon="clock" label="Tempo" value={elapsed ? fmtDuration(elapsed) : "—"} />
            <Metric icon="bolt" label="Chamadas de API" value={String(Math.max(calls, 0))} />
            <Metric icon="layers" label="Tokens" value={calls > 0 ? fmtTokens(tokens) : "0"} />
            <Metric icon="chart" label="Custo" value={calls > 0 ? (m?.cost_known === false ? "desconhecido" : fmtCost(cost)) : "sem custo"} />
          </div>
        )}
      </section>

      {(steps.length > 0 || agents.length > 0) && (
        <section>
          <h3 className="text-xs font-medium uppercase tracking-[0.1em] text-fg-muted">Execução</h3>
          <p className="mt-1 text-sm text-fg">{steps.length} passos · {ok} ok{failed ? ` · ${failed} com falha` : ""}</p>
          {agents.length > 0 && <p className="mt-1 text-sm text-fg-muted">Agentes: {agents.map(agentLabel).join(", ")}</p>}
          <ul className="mt-2 space-y-1">
            {steps.slice(-8).map((x) => (
              <li key={`${x.n}-${x.desc}`} className="flex items-start gap-2 text-sm text-fg-muted">
                <StatusDot status={x.state === "ok" ? "ok" : x.state === "fail" ? "failed" : x.state === "warn" ? "warn" : "limited"} size={12} />
                <span className="min-w-0 flex-1 truncate" title={x.desc}>{x.desc}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section>
        <h3 className="text-xs font-medium uppercase tracking-[0.1em] text-fg-muted">Contexto</h3>
        <p className="mt-1 text-sm text-fg">{s.turns.length} {s.turns.length === 1 ? "turno anterior" : "turnos anteriores"} nesta conversa</p>
        {files.length > 0 && (
          <ul className="mt-1 space-y-0.5">
            {files.slice(0, 6).map((f) => (
              <li key={f} className="flex items-center gap-1.5 truncate text-sm text-fg-muted" title={f}><Icon name="file" size={12} /> {f.split(/[\\/]/).pop()}</li>
            ))}
          </ul>
        )}
      </section>

      {profiles.length > 0 && (
        <section>
          <h3 className="text-xs font-medium uppercase tracking-[0.1em] text-fg-muted">Modelos no seu histórico</h3>
          <ul className="mt-2 space-y-1.5">
            {profiles.slice(0, 5).map((p) => (
              <li key={p.model} className="text-sm text-fg-muted">
                <span className="text-fg">{p.model === "sem modelo do app" ? "Sem modelo do app" : shortModel(p.model)}</span>
                {` · ${p.verified}/${p.runs} verificados`}
                {p.cost_per_verified !== null ? ` · ${fmtCost(p.cost_per_verified)} por verificado` : ""}
                {p.median_ms !== null ? ` · ${fmtDuration(p.median_ms)} (mediana)` : ""}
                {p.small_sample ? " · amostra pequena" : ""}
              </li>
            ))}
          </ul>
        </section>
      )}

      {stats && stats.total > 0 && (
        <section>
          <h3 className="text-xs font-medium uppercase tracking-[0.1em] text-fg-muted">Histórico</h3>
          <div className="mt-2 grid grid-cols-2 gap-2">
            <Metric icon="check" label="Sucesso" value={`${Math.round(stats.success_rate)}%`} />
            <Metric icon="clock" label="Tempo médio" value={fmtDuration(stats.avg_duration_ms)} />
            <Metric icon="history" label="Pedidos" value={String(stats.total)} />
            <Metric icon="chart" label="Custo total" value={fmtCost(stats.total_cost_usd)} />
          </div>
        </section>
      )}
    </div>
  );
}
