import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Button, GlassPanel, Icon, Spinner, StatusDot, type IconName, type Status } from "../../components/ui";
import { AgentAvatar, AgentCustomizerDialog, AgentStatus } from "../../components/agents";
import { useChatAgent } from "../../components/agents/ChatAgentBadge";
import { ProfileAvatar } from "../../components/agents/ProfileAvatar";
import { getAgentDisplayName } from "../../lib/agents";
import type { AgentProfile } from "../../lib/agentProfiles";
import { useAllAgentCustomizations } from "../../lib/agentCustomization";
import { deriveAgentExecution, doneLabel, statusFromTurnStatus, type AgentStatusState } from "../../lib/agentExecution";
import { cn } from "../../lib/cn";
import { dispatchTask, useTask } from "../../lib/stores";
import { core, openExternal } from "../../lib/host";

// Markdown (react-markdown + remark-gfm, ~170 KB) carrega sob demanda: a abertura do app nao paga por ele
const Prose = lazy(() => import("../../components/Prose").then((m) => ({ default: m.Prose })));
import { phaseIndex, usageLine, type Step, type TaskState, type Turn } from "../../lib/taskStore";
import { ICONS } from "../../lib/icons.gen";
import { Composer, type ComposerOptions } from "./Composer";
import { TaskInsights } from "./TaskInsights";
import { CopyButton } from "../../components/CopyButton";
import { MessageDraftActions, type DraftMode } from "../../components/MessageDraftActions";
import { SelectionActions } from "../../components/SelectionActions";

// Panorama do harness ao vivo (Lab): carrega so quando aberto, fora do pacote principal da conversa
const LivePanorama = lazy(() => import("../lab/HarnessPanorama").then((m) => ({ default: m.LivePanorama })));
const PANORAMA_KEY = "creative-aix.live-panorama";

/** A conversa com um painel ao lado: Desempenho (tempo, custo, contexto) ou o Panorama do harness ao vivo.
 *  Abre e fecha pelos botoes; a escolha fica salva. */
type Aside = "" | "desempenho" | "panorama";

function WithPanorama({ children }: { children: React.ReactNode }) {
  const s = useTask();
  const [aside, setAside] = useState<Aside>(() => {
    try {
      const v = localStorage.getItem(PANORAMA_KEY);
      return v === "1" || v === "panorama" ? "panorama" : v === "desempenho" ? "desempenho" : "";
    } catch { return ""; }
  });
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {                                   // relogio so enquanto o painel de desempenho mede um pedido
    if (aside !== "desempenho" || !s.busy) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [aside, s.busy]);
  const toggle = (which: Exclude<Aside, "">) => setAside((v) => {
    const next = v === which ? "" : which;
    try { localStorage.setItem(PANORAMA_KEY, next || "0"); } catch { /* sem armazenamento: so nesta sessao */ }
    return next;
  });
  return (
    <div className="task-split">
      <div className="task-split-main">
        <div className="task-aside-tabs">
          <button type="button" className="task-panorama-toggle" aria-pressed={aside === "desempenho"} onClick={() => toggle("desempenho")}
            title={aside === "desempenho" ? "Fechar o desempenho" : "Ver tempo, custo, modelo e contexto do pedido"}>
            <Icon name="chart" size={14} /> <span>Desempenho</span>
          </button>
          <button type="button" className="task-panorama-toggle" aria-pressed={aside === "panorama"} onClick={() => toggle("panorama")}
            title={aside === "panorama" ? "Fechar o panorama do harness" : "Ver o harness trabalhando ao vivo"}>
            <Icon name="layers" size={14} /> <span>Panorama</span>
          </button>
        </div>
        {children}
      </div>
      {aside && (
        <aside className="task-split-aside" aria-label={aside === "panorama" ? "Panorama do harness ao vivo" : "Desempenho e contexto"}>
          <Suspense fallback={<div className="h-full w-full animate-pulse rounded-[14px] bg-chip" />}>
            {aside === "panorama" ? <LivePanorama /> : <TaskInsights s={s} now={now} />}
          </Suspense>
        </aside>
      )}
    </div>
  );
}

// TaskView: sem tarefa, saudacao + caixa + sugestoes. Com tarefa: a conversa, o pedido atual, o plano,
// os passos em tempo real e o resultado (o que foi criado e o custo real).

const SUGGESTIONS: Array<{ icon: IconName; text: string }> = [
  { icon: "sparkle", text: "Abra o YouTube e toque uma música para focar" },
  { icon: "globe", text: "Pesquise no Google sobre inteligência artificial" },
  { icon: "code", text: "Crie um site sobre uma cafeteria artesanal" },
  { icon: "folder", text: "Organize os arquivos da pasta Downloads por tipo" },
  { icon: "monitor", text: "Abra o Bloco de Notas e anote uma pauta rápida" },
];

export function startTask(raw: string, opts: ComposerOptions, heard?: string) {
  const text = raw.trim();
  dispatchTask({ type: "start", text, heard, dryRun: opts.dryRun, now: Date.now() });
  if (opts.tool) void core().call("executeWithTool", text, opts.tool, opts.folder || "", opts.dryRun, opts.report);
  else void core().call("executeTask", text, opts.dryRun, opts.report);
}

interface DevMode {
  enabled: boolean;
  greeting: string;
  hint: string;
  shortcuts: unknown[];
  cards: unknown[];
}

type Shortcut = { label?: string; request?: string; icon?: string };
type Card = { title?: string; text?: string; icon?: string; request?: string };

const iconOr = (name: unknown, fallback: IconName): IconName => (typeof name === "string" && name in ICONS ? (name as IconName) : fallback);

/** Mascote da tela inicial: grande nas janelas altas, menor nas baixas (a caixa de pedido continua à vista). */
const heroSize = () => Math.round(Math.max(140, Math.min(184, (typeof window === "undefined" ? 900 : window.innerHeight) * 0.21)));
function useHeroSize(): number {
  const [size, setSize] = useState(heroSize);
  useEffect(() => {
    const fit = () => setSize(heroSize());
    window.addEventListener("resize", fit);
    return () => window.removeEventListener("resize", fit);
  }, []);
  return size;
}

export function TaskView({ dev }: { dev?: DevMode } = {}) {
  const hero = useHeroSize();
  const s = useTask();
  const [prefill, setPrefill] = useState<{ text: string; at: number } | null>(null);
  const [draftNotice, setDraftNotice] = useState("");
  const [customizerOpen, setCustomizerOpen] = useState(false);
  useAllAgentCustomizations();
  const { agent: owner } = useChatAgent();
  const bottom = useRef<HTMLDivElement>(null);
  const idle = s.status === "idle";
  const hasConversation = s.turns.length > 0;
  const prepareDraft = (text: string, mode: DraftMode) => {
    if (s.busy) return;
    setPrefill({ text, at: Date.now() });
    setDraftNotice(mode === "edit"
      ? "Edite o texto abaixo e envie para criar um novo pedido. O histórico e os efeitos anteriores serão preservados."
      : "Pedido carregado como rascunho. Confira antes de enviar: operações anteriores não serão desfeitas nem repetidas automaticamente.");
  };
  const submitDraft = (text: string, options: ComposerOptions) => {
    setPrefill(null);
    setDraftNotice("");
    return startTask(text, options);
  };

  // Acompanha a resposta enquanto ela e escrita (streamText cresce a cada trecho)
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end", behavior: s.streamText ? "auto" : "smooth" });
  }, [s.turns.length, s.steps.length, s.plan.length, s.status, s.assistantText, s.reportSummary, s.streamText, s.review, s.asides.at(-1)?.text]);

  if (idle && !hasConversation) {
    const devOn = !!dev?.enabled;
    const shortcuts = devOn ? ((dev?.shortcuts ?? []) as Shortcut[]).filter((x) => x.request) : [];
    const cards = devOn ? ((dev?.cards ?? []) as Card[]).filter((x) => x.request) : [];
    return (
      <WithPanorama>
      <div className="chat-font h-full overflow-y-auto px-6">
        {/* Centralizado, um pouco abaixo do meio: o olho cai na caixa de pedido, nao no topo da janela */}
        <div className="chat-landing mx-auto flex min-h-full w-full flex-col justify-center">
          <div className="chat-intro photo-ink mx-auto text-center" data-wallpaper-safe>
            {owner ? (
              <div className="mb-3.5 flex flex-col items-center gap-2">
                <ProfileAvatar icon={owner.icon} color={owner.color} size={hero} />
                <AgentStatus state="available" label={`${owner.name} · seu agente`} />
              </div>
            ) : (
            <div className="mb-3.5 flex flex-col items-center gap-2">
              <AgentAvatar agent="MAESTRO" size={hero} interactive frameless label={`Agente ${getAgentDisplayName("MAESTRO")}, coordenador`} />
              <div className="flex flex-wrap items-center justify-center gap-2">
                <AgentStatus state="available" label={`${getAgentDisplayName("MAESTRO")} · coordenação automática`} />
                <button
                  type="button"
                  onClick={() => setCustomizerOpen(true)}
                  className="ink-chip inline-flex items-center gap-1.5 rounded-full border border-hairline bg-glass px-2.5 py-0.5 text-xs text-fg-muted transition-colors hover:border-edge hover:bg-glass-hi hover:text-fg"
                  title="Alterar cor, corpo, mascote e animação do Maestro"
                >
                  <Icon name="palette" size={12} />
                  <span>Personalizar</span>
                </button>
              </div>
            </div>
            )}
            <div className="intro-headline">
              <h1 className="text-fg">{owner ? owner.name : (devOn && dev?.greeting) || "Você é o criador, eu apenas executo."}</h1>
              <p className="mx-auto mt-2 max-w-lg text-[15px] text-fg-muted">
                {owner ? owner.goal : (devOn && dev?.hint) || "Pergunte qualquer coisa, peça para eu ler uma pasta ou descreva uma tarefa."}
              </p>
            </div>
          </div>
          <div>
            <Composer home running={false} onSubmit={submitDraft} autoFocus prefill={prefill} placeholder="Pergunte algo ou descreva uma tarefa…" />
          </div>
          <div className="chat-examples mt-5 flex flex-wrap justify-center gap-2">
            {/* Sugestões pedem ferramentas que um agente criado pode não ter */}
            {!owner && [
              ...shortcuts.map((x) => ({ icon: iconOr(x.icon, "sparkle"), text: x.label || x.request!, request: x.request! })),
              ...SUGGESTIONS.map((x) => ({ icon: x.icon, text: x.text, request: x.text })),
            ].map((x) => (
              <button
                key={x.text}
                type="button"
                onClick={() => setPrefill({ text: x.request, at: Date.now() })}
                className="press motion-fast inline-flex min-h-9 items-center gap-2 rounded-full pl-2 pr-3.5 text-[13px] text-fg transition-[background-color,transform] hover:-translate-y-px hover:bg-glass-hi"
              >
                <Icon name={x.icon} size={14} className="ml-1.5 text-fg-muted" />
                <span>{x.text}</span>
              </button>
            ))}
          </div>
          {cards.length > 0 && (
          <div className="mt-8 grid grid-cols-2 gap-3 lg:grid-cols-4">
            {[
              ...cards.map((c) => ({ icon: iconOr(c.icon, "sparkle"), title: c.title || "", text: c.text || "", run: () => startTask(c.request!, { dryRun: false, report: false }) })),
            ].map((f, i) => (
              <button
                key={`${f.title}-${i}`}
                type="button"
                onClick={f.run}
                style={{ animationDelay: `calc(200ms + var(--stagger) * ${i})` }}
                className="animate-enter press motion-normal group rounded-r3 border border-edge bg-glass-hi p-4 text-left transition-[background-color,border-color,transform,box-shadow] hover:-translate-y-0.5 hover:border-hairline-hi hover:shadow-[0_12px_30px_var(--shadow-soft)]"
              >
                <Icon name={f.icon} size={18} className="text-accent-ink" />
                <span className="mt-3 block text-[15px] font-medium text-fg">{f.title}</span>
                <span className="mt-1 block text-[13px] leading-snug text-fg-muted">{f.text}</span>
              </button>
            ))}
          </div>
          )}
        </div>
        <AgentCustomizerDialog open={customizerOpen} onOpenChange={setCustomizerOpen} initialAgent="MAESTRO" />
      </div>
      </WithPanorama>
    );
  }

  return (
    <WithPanorama>
    <SelectionActions />
    <div className="chat-font flex h-full flex-col">
      <div className="flex-1 overflow-y-auto px-6">
        <div className="mx-auto flex max-w-[760px] flex-col gap-7 pb-10 pt-14">
          {s.turns.map((t, i) => (
            <TurnView key={i} turn={t} owner={owner} showHeader={i === 0} busy={s.busy} onDraft={prepareDraft} />
          ))}
          {!idle && <Current s={s} owner={owner} onDraft={prepareDraft} />}
          <div ref={bottom} />
        </div>
      </div>
      <div className="relative px-6 pb-5 pt-2">
        <div className="mx-auto max-w-[760px]">
          {draftNotice && <p role="status" className="mb-2 text-xs text-fg-muted">{draftNotice}</p>}
          <Composer
            running={s.busy}
            placeholder={s.status === "clarify" ? "Responda à pergunta..." : "Peça mais alguma coisa..."}
            onSubmit={submitDraft}
            autoFocus
            prefill={prefill}
          />
        </div>
      </div>
    </div>
    </WithPanorama>
  );
}

function UserBubble({ text, sub }: { text: string; sub?: string }) {
  return (
    <div className="ml-auto flex max-w-[80%] flex-col items-end">
      <p data-chat-said className="surface-strong select-text whitespace-pre-wrap rounded-[18px] rounded-br-md px-4 py-2.5 text-[14.5px] leading-relaxed text-fg">{text}</p>
      {sub && <p className="photo-ink-muted mt-1.5 max-w-full truncate px-1 text-right text-[12px] text-fg-muted" title={sub}>{sub}</p>}
    </div>
  );
}

/** Resposta do assistente. Quem aparece é o Maestro ou o agente criado dono da conversa: os especialistas
    trabalham por trás e não assinam mensagens. */
function Assistant({
  children,
  owner,
  showHeader = true,
  statusState,
  statusLabel,
  statusAnimate = false,
  liveStatus = false,
}: {
  children: React.ReactNode;
  owner?: AgentProfile | null;
  showHeader?: boolean;
  statusState?: AgentStatusState;
  statusLabel?: string;
  statusAnimate?: boolean;
  liveStatus?: boolean;
}) {
  const displayName = owner ? owner.name : getAgentDisplayName("MAESTRO");
  return (
    <div className="flex items-start gap-3" data-chat-author={owner ? owner.id : "MAESTRO"}>
      {showHeader && owner ? (
        <ProfileAvatar icon={owner.icon} color={owner.color} size={40} />
      ) : showHeader ? (
        <AgentAvatar agent="MAESTRO" size={40} decorative interactive className="mt-0.5" />
      ) : (
        <span className="w-10 shrink-0" aria-hidden="true" />
      )}
      <div className="min-w-0 flex-1">
        {(showHeader || statusState === "error" || statusState === "awaiting_approval") && (
          <div className="mb-1.5 flex flex-wrap items-center gap-x-2.5 gap-y-1 px-1">
            {showHeader && <span className="text-[13px] font-semibold text-fg">{displayName}</span>}
            {statusState && (showHeader || statusState !== "completed") && (
              <AgentStatus state={statusState} label={statusLabel} animate={statusAnimate} live={liveStatus} />
            )}
          </div>
        )}
        <div className="surface min-w-0 select-text rounded-[16px] px-4 py-3 text-[14.5px] leading-relaxed text-fg">{children}</div>
      </div>
    </div>
  );
}

/** Resposta do assistente em Markdown (listas, codigo, tabelas); links abrem fora pelo host. */
function Answer({ markdown }: { markdown: string }) {
  return (
    <div data-chat-answer className="min-w-0">
    <Suspense fallback={<p className="select-text whitespace-pre-wrap">{markdown}</p>}>
      <Prose markdown={markdown} className="prose-chat" onLink={(href) => void openExternal(href)} />
    </Suspense>
    <div className="mt-2 flex justify-end"><CopyButton text={markdown} label="Copiar resposta" /></div>
    </div>
  );
}

function TurnView({
  turn,
  owner,
  showHeader,
  busy,
  onDraft,
}: {
  turn: Turn;
  owner: AgentProfile | null;
  showHeader: boolean;
  busy: boolean;
  onDraft: (text: string, mode: DraftMode) => void;
}) {
  const st = statusFromTurnStatus(turn.status);
  return (
    <div className="flex flex-col gap-3">
      <UserBubble text={turn.said} sub={turn.resolved ? `Entendi: ${turn.resolved}` : undefined} />
      <MessageDraftActions text={turn.said} disabled={busy} onDraft={onDraft} />
      {turn.summary && (
        <Assistant owner={owner} showHeader={showHeader} statusState={st.state} statusLabel={st.label}>
          <Answer markdown={turn.summary} />
        </Assistant>
      )}
      {turn.artifacts?.documents?.map((document) => <DocumentCard key={document.artifact_id} document={document} />)}
    </div>
  );
}

function Current({ s, owner, onDraft }: { s: TaskState; owner: AgentProfile | null; onDraft: (text: string, mode: DraftMode) => void }) {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (!s.busy) return;
    const t = setInterval(() => setElapsed(Date.now() - s.startedAt), 250);
    return () => clearInterval(t);
  }, [s.busy, s.startedAt]);
  const ms = s.busy ? elapsed : (s.finishedMs ?? elapsed);
  const exec = deriveAgentExecution(s);
  const showHeader = s.busy || s.turns.length === 0;

  return (
    <div data-chat-current data-chat-run={s.runId ?? ""} className="flex flex-col gap-3">
      <UserBubble
        text={s.task}
        sub={[s.heardText && `Ouvi: “${s.heardText}”`, s.resolvedText && `Entendi: ${s.resolvedText}`].filter(Boolean).join(" · ") || undefined}
      />
      <MessageDraftActions text={s.task} disabled={s.busy} onDraft={onDraft} />
      <Assistant
        owner={owner}
        showHeader={showHeader}
        statusState={exec.state}
        statusLabel={exec.label}
        statusAnimate={exec.animate}
        liveStatus
      >
        <div className="flex flex-col gap-3">
          <PhaseStepper index={phaseIndex(s)} busy={s.busy} msg={s.phaseMsg} dryRun={s.dryRun}
            done={doneLabel(s.resultState)} />
          {s.review && <ReviewCard review={s.review} />}
          {s.plan.length > 0 && s.steps.length === 0 && <PlanCard plan={s.plan} />}
          {s.steps.length > 0 && <StepList steps={s.steps} said={s.status === "running" ? "" : s.errorMsg} />}
          {s.replies.map((r, i) => (
            <p key={i} data-chat-said className="whitespace-pre-wrap text-fg">
              {r}
            </p>
          ))}
          <Outcome s={s} />
          <p className="border-t border-hairline pt-2 text-[12px] tabular-nums text-fg-muted">{usageLine(s, ms)}</p>
        </div>
      </Assistant>
      {s.asides.map((a, i) => (
        <div key={i} className="flex flex-col gap-2">
          <UserBubble text={a.said} />
          <p data-chat-said className={`select-text whitespace-pre-wrap ${a.pending ? "text-fg-muted" : "text-fg"}`}>{a.text}</p>
        </div>
      ))}
    </div>
  );
}

const PHASES = ["Entender", "Planejar", "Executar", "Concluir"];

function PhaseStepper({ index, busy, msg, dryRun, done }: { index: number; busy: boolean; msg: string; dryRun: boolean; done: string }) {
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5" aria-label="Etapas">
      <ol className="flex items-center gap-1.5">
        {PHASES.map((p, i) => (
          <li key={p} className="flex items-center gap-1.5">
            <span
              className={cn(
                "motion-normal h-1.5 rounded-full transition-all",
                i < index ? "w-6 bg-accent" : i === index && busy ? "w-10 animate-pulse bg-accent" : "w-6 bg-chip",
              )}
              title={p}
            />
          </li>
        ))}
      </ol>
      <span className="text-sm text-fg-muted" aria-live="polite">
        {busy ? msg : index >= 4 ? done : msg}
        {dryRun && " · simulação"}
      </span>
      {busy && <Spinner size={12} />}
    </div>
  );
}

function PlanCard({ plan }: { plan: TaskState["plan"] }) {
  return (
    <div className="animate-enter rounded-r3 border border-hairline bg-chip p-3.5">
      <p className="mb-2 flex items-center gap-2 text-[12px] font-medium text-fg-muted">
        <AgentAvatar agent="MAESTRO" size="xs" decorative />
        <span>Plano do Maestro</span>
      </p>
      <ol className="space-y-1.5">
        {plan.map((p, i) => (
          <li key={i} className="flex gap-2.5 text-md">
            <span className="w-5 shrink-0 text-right tabular-nums text-fg-subtle">{i + 1}.</span>
            <span className="text-fg">
              {p.text}
            </span>
          </li>
        ))}
      </ol>
    </div>
  );
}

const STEP_ICON: Record<Step["state"], Status | null> = { running: null, ok: "ok", fail: "failed", warn: "warn" };

/** `said` é o motivo já mostrado no quadro do resultado: o passo que falhou não o repete. */
function StepList({ steps, said = "" }: { steps: Step[]; said?: string }) {
  return (
    <ol className="chat-selectable flex flex-col gap-1">
      {steps.map((st, i) => {
        return (
          <li key={i} className="animate-enter flex items-start gap-3 rounded-r2 px-2 py-1.5">
            <span className="mt-0.5 grid w-[15px] place-items-center">
              {st.state === "running" ? <Spinner size={13} /> : <StatusDot status={STEP_ICON[st.state] ?? "ok"} size={15} />}
            </span>
            <div className="min-w-0 flex-1">
              <p className="flex flex-wrap items-center gap-1.5 text-md text-fg">
                <span>{st.desc}</span>
              </p>
              {st.result && st.state !== "running" && !(st.state === "fail" && said.includes(st.result.slice(0, 80))) && (
                <p className={cn("mt-0.5 line-clamp-3 break-words text-sm", st.state === "fail" ? "text-bad-ink" : "text-fg-subtle")}>{st.result}</p>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}

function ReviewCard({ review }: { review: NonNullable<TaskState["review"]> }) {
  const decide = (ok: boolean) => {
    dispatchTask({ type: "reviewDecided" });
    void core().call("approvePlan", ok, review.token);
  };
  return (
    <GlassPanel className="animate-enter border-warn/40 p-4">
      <p className="mb-1 flex items-center gap-2 text-md font-semibold text-fg">
        <Icon name="alert-triangle" size={15} className="text-warn-ink" />
        {review.effect ? "Confirme antes de continuar" : "Revise o plano"}
      </p>
      {review.summary && <p className="mb-2 text-md text-fg-muted">{review.summary}</p>}
      <ul className="mb-4 list-disc space-y-1 pl-5 text-md text-fg">
        {review.steps.map((x, i) => (
          <li key={i}>{x}</li>
        ))}
      </ul>
      <div className="flex justify-end gap-2">
        <Button variant="ghost" onClick={() => decide(false)}>
          Cancelar
        </Button>
        <Button variant="primary" icon="check" onClick={() => decide(true)}>
          Aprovar e executar
        </Button>
      </div>
    </GlassPanel>
  );
}

function Outcome({ s }: { s: TaskState }) {
  if (s.status === "clarify" || s.status === "limited") {
    return (
      <div className="flex max-w-[85%] items-start gap-2.5">
        <StatusDot status={s.status} />
        <p data-chat-feedback className="text-md text-fg">{s.question}</p>
      </div>
    );
  }
  if (s.status === "failed" && !s.artifacts.documents?.length) {
    return (
      <div className="rounded-r3 border border-bad/30 bg-bad/10 p-3.5">
        <p className="flex items-center gap-2 text-md font-medium text-bad-ink">
          <Icon name="alert-circle" size={15} /> Não deu certo
        </p>
        <p data-chat-feedback className="mt-1 text-md text-fg">{s.errorMsg}</p>
      </div>
    );
  }
  const unsure = s.status === "uncertain" || s.status === "partial";
  if (s.status === "cancelled") return <p data-chat-feedback className="text-md text-fg-muted">Execução interrompida.</p>;
  const answer = s.assistantText || s.reportSummary || s.streamText;
  const files = s.artifacts.files;
  if (s.status !== "done" && !unsure && !answer && !s.artifacts.documents?.length) return null;
  return (
    <div className="flex flex-col gap-2.5">
      {unsure && (
        <div className="rounded-r3 border border-warn/40 bg-warn/10 p-3.5">
          <p className="flex items-center gap-2 text-md font-medium text-warn-ink">
            <Icon name="alert-triangle" size={15} /> {s.status === "partial" ? "Incompleto" : "Não confirmado"}
          </p>
          {s.errorMsg && <p data-chat-feedback className="mt-1 text-md text-fg">{s.errorMsg}</p>}
          <p className="mt-1 text-sm text-fg-muted">
            {s.status === "partial" ? "Parte do pedido foi feita. Confira os passos antes de pedir de novo."
              : "Pode ter funcionado. Confira o resultado antes de pedir de novo."}
          </p>
        </div>
      )}
      {s.status === "failed" && <p role="status" className="text-md text-fg-muted">Entrega parcial. {s.errorMsg}</p>}
      {answer && <Answer markdown={answer} />}
      {(files.length > 0 || s.artifacts.url) && (
        <div className="flex flex-wrap gap-2">
          {files.filter((f) => !s.artifacts.documents?.some((document) => f.split(/[\\/]/).pop() === document.name)).slice(0, 6).map((f) => (
            <span key={f} className="inline-flex items-center gap-1.5 rounded-full bg-chip px-3 py-1 text-[13px] text-fg" title={s.artifacts.folder ? `${s.artifacts.folder}\\${f}` : f}>
              <Icon name="file" size={13} /> {f.split(/[\\/]/).pop() || f}
            </span>
          ))}
          {s.artifacts.documents?.map((document) => (
            <DocumentCard key={document.artifact_id} document={document} />
          ))}
          {s.artifacts.url && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-chip px-3 py-1 text-[13px] text-fg">
              <Icon name="link" size={13} /> {s.artifacts.url}
            </span>
          )}
        </div>
      )}
    </div>
  );
}

interface Preview {
  ok: boolean;
  kind?: "image" | "text";
  data?: string;
  pages?: number;
  text?: string;
  clipped?: boolean;
  error?: string;
}

function DocumentCard({ document }: { document: { artifact_id: string; name: string; mime: string; size: number } }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [available, setAvailable] = useState<boolean | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const togglePreview = async () => {
    if (preview) {
      setPreview(null);
      return;
    }
    setBusy(true);
    try {
      const raw = await core().call("artifactPreview", document.artifact_id);
      const p = (typeof raw === "string" ? JSON.parse(raw) : raw) as Preview;
      setPreview(p?.ok ? p : { ok: false, error: p?.error || "Pré-visualização indisponível." });
    } catch {
      setPreview({ ok: false, error: "Pré-visualização indisponível." });
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => {
    let active = true;
    setAvailable(null);
    setPreview(null);
    void core().call("checkArtifact", document.artifact_id).then(
      (valid) => { if (active) setAvailable(valid); },
      () => { if (active) setAvailable(false); });
    return () => { active = false; };
  }, [document.artifact_id]);
  const act = async (method: "openArtifact" | "saveArtifact") => {
    setBusy(true);
    setError("");
    try {
      if (!await core().call(method, document.artifact_id)) setError("A operação não foi concluída.");
    } catch {
      void core().call("checkArtifact", document.artifact_id).then(setAvailable, () => setAvailable(false));
      setError("Não foi possível concluir a operação. Confira o destino ou a disponibilidade do arquivo.");
    } finally {
      setBusy(false);
    }
  };
  return <div className="rounded-r2 border border-edge p-3 text-sm">
    <p className="font-medium">{document.name}</p>
    <p className="text-fg-muted">
      {document.name.split(".").pop()?.toUpperCase()} · {Math.ceil(document.size / 1024)} KB
      {" · "}{available === null ? "conferindo…" : available ? "arquivo conferido" : "indisponível"}
    </p>
    <div className="mt-2 flex gap-3">
      <button type="button" aria-label={"Abrir " + document.name} disabled={busy || available !== true} onClick={() => void act("openArtifact")}>Abrir</button>
      <button type="button" aria-label={"Salvar cópia de " + document.name} disabled={busy || available !== true} onClick={() => void act("saveArtifact")}>Salvar cópia</button>
      <button type="button" aria-expanded={preview !== null} aria-label={"Pré-visualizar " + document.name}
        disabled={busy || available !== true} onClick={() => void togglePreview()}>
        {preview ? "Fechar prévia" : "Pré-visualizar"}
      </button>
    </div>
    {preview && !preview.ok && <p role="status" className="mt-2 text-fg-muted">{preview.error}</p>}
    {preview?.ok && preview.kind === "image" && /^[A-Za-z0-9+/=]+$/.test(preview.data ?? "") && (
      <img className="mt-2 max-h-[480px] w-full rounded-r2 border border-edge bg-white object-contain object-top"
        alt={`Primeira página de ${document.name}${preview.pages ? ` (de ${preview.pages})` : ""}`}
        src={`data:image/png;base64,${preview.data}`} />
    )}
    {preview?.ok && preview.kind === "text" && (
      <pre className="mt-2 max-h-[320px] overflow-auto whitespace-pre-wrap rounded-r2 border border-edge p-2 text-xs text-fg-muted">
        {preview.text}{preview.clipped ? "\n…" : ""}
      </pre>
    )}
    {error && <p role="status">{error}</p>}
    {available === false && <p role="status">Documento indisponível nesta conversa.</p>}
  </div>;
}
