import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { AgentStatus } from "../../components/agents/AgentStatus";
import { Button, Icon, IconButton, Spinner, StatusDot } from "../../components/ui";
import { deriveAgentExecution } from "../../lib/agentExecution";
import { cn } from "../../lib/cn";
import type { AgentProfile } from "../../lib/agentProfiles";
import { core, inApp, openExternal } from "../../lib/host";
import { startTask } from "../../lib/startTask";
import { useVoice } from "../../lib/stores";
import { phaseIndex, usageLine, type TaskState } from "../../lib/taskStore";
import { useCoreStatus } from "../../lib/useCore";
import { useDictation } from "../../lib/useDictation";
import { closeMini, restoreMain, setMiniExpanded, submitFromMini } from "../../lib/windowing";
import { Face, faceName } from "./Face";

const Prose = lazy(() => import("../../components/Prose").then((m) => ({ default: m.Prose })));

/** O painel do mascote: tudo o que está sendo feito, a conversa e o caminho de volta para o app. */
export function CompanionPanel({ s, owner = null }: { s: TaskState; owner?: AgentProfile | null }) {
  const exec = deriveAgentExecution(s);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [s.task, s.steps.length, s.steps.at(-1)?.state, s.replies.length, s.asides.length, s.asides.at(-1)?.text, s.review?.token,
    s.status, s.streamText]);

  return (
    <div className="flex h-full flex-col p-2" onKeyDown={(e) => e.key === "Escape" && setMiniExpanded(false)}>
      <section aria-label="Mascote companheiro"
        className="animate-enter flex min-h-0 flex-1 flex-col overflow-hidden rounded-r4 border border-edge bg-surface shadow-[0_14px_36px_var(--shadow)]">
        <header className="flex items-center gap-2 border-b border-hairline py-1.5 pl-1.5 pr-2">
          <Face owner={owner} size={46} />
          <div className="min-w-0 flex-1">
            <p className="truncate text-[13px] font-semibold text-fg">{faceName(owner)}</p>
            <AgentStatus state={exec.state} label={exec.label} animate={exec.animate} live />
          </div>
          <Button size="compact" icon="external" onClick={restoreMain}>Abrir o app</Button>
          <IconButton icon="chevron-down" label="Recolher" flat className="size-7" onClick={() => setMiniExpanded(false)} />
          {!s.busy && <IconButton icon="x" label="Fechar" flat className="size-7" onClick={closeMini} />}
        </header>

        <div className="chat-selectable flex min-h-0 flex-1 flex-col gap-2.5 overflow-y-auto px-3 py-3 text-[13px]">
          {s.task ? <Work s={s} /> : (
            <p className="text-fg-muted">{s.turns.at(-1)?.summary || "Peça algo daqui, sem abrir a janela completa."}</p>
          )}
          <div ref={end} />
        </div>

        <Ask s={s} />
      </section>
    </div>
  );
}

const PHASES = 4;

function Said({ children }: { children: string }) {
  return <p className="ml-auto max-w-[88%] whitespace-pre-wrap rounded-r3 rounded-br-r1 bg-surface-hi px-3 py-1.5 text-fg">{children}</p>;
}

/** O pedido em andamento, do começo ao resultado. */
function Work({ s }: { s: TaskState }) {
  const at = phaseIndex(s);
  const answer = s.assistantText || s.reportSummary || s.streamText;
  const steps = s.steps.filter((x) => x.kind === "step");
  const problem = s.question || s.errorMsg;
  return (
    <>
      <Said>{s.task}</Said>
      {s.busy && (
        <div className="flex items-center gap-2 text-fg-muted" aria-live="polite">
          <span className="flex gap-1" aria-hidden="true">
            {Array.from({ length: PHASES }, (_, i) => (
              <span key={i} className={cn("h-1.5 w-4 rounded-full", i < at ? "bg-accent" : i === at ? "animate-pulse bg-accent" : "bg-chip")} />
            ))}
          </span>
          <span className="min-w-0 flex-1 truncate">{s.phaseMsg}</span>
        </div>
      )}
      {steps.length === 0 && s.plan.length > 0 && (
        <ol className="list-decimal space-y-0.5 pl-5 text-fg">
          {s.plan.map((p, i) => <li key={i}>{p.text}</li>)}
        </ol>
      )}
      {steps.length > 0 && (
        <ol aria-label="Passos" className="flex flex-col gap-1.5">
          {steps.map((step) => (
            <li key={step.n} className="flex items-start gap-2">
              <span className="mt-0.5 grid w-[14px] place-items-center">
                {step.state === "running" ? <Spinner size={12} />
                  : <StatusDot status={step.state === "fail" ? "failed" : step.state === "warn" ? "warn" : "ok"} size={14} />}
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-fg">{step.desc}</p>
                {step.result && step.state !== "running" && (
                  <p className={cn("line-clamp-2 break-words text-xs", step.state === "fail" ? "text-bad-ink" : "text-fg-subtle")}>{step.result}</p>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
      {s.replies.map((reply, i) => <p key={i} className="whitespace-pre-wrap text-fg">{reply}</p>)}
      {s.asides.map((aside, i) => (
        <div key={i} className="flex flex-col gap-1.5">
          <Said>{aside.said}</Said>
          <p className={cn("whitespace-pre-wrap", aside.pending ? "text-fg-muted" : "text-fg")}>{aside.text}</p>
        </div>
      ))}
      {s.review && <Review review={s.review} />}
      {!s.busy && problem && (
        <p className={cn("rounded-r3 border p-2.5 text-fg", s.status === "failed" ? "border-bad/30 bg-bad/10" : "border-warn/40 bg-warn/10")}>
          {problem}
        </p>
      )}
      {answer && (
        <Suspense fallback={<p className="whitespace-pre-wrap text-fg">{answer}</p>}>
          <Prose markdown={answer} className="prose-chat text-fg" onLink={(href) => void openExternal(href)} />
        </Suspense>
      )}
      {(s.artifacts.files.length > 0 || s.artifacts.url) && (
        <div className="flex flex-wrap gap-1.5">
          {s.artifacts.files.slice(0, 6).map((file) => (
            <span key={file} title={file} className="inline-flex items-center gap-1 rounded-full bg-chip px-2.5 py-0.5 text-xs text-fg">
              <Icon name="file" size={11} /> {file.split(/[\\/]/).pop() || file}
            </span>
          ))}
          {s.artifacts.url && <span className="truncate rounded-full bg-chip px-2.5 py-0.5 text-xs text-fg">{s.artifacts.url}</span>}
        </div>
      )}
      {!s.busy && s.finishedMs !== null && <p className="text-[11px] tabular-nums text-fg-subtle">{usageLine(s, s.finishedMs)}</p>}
    </>
  );
}

/** O que foi digitado sobrevive a recolher o painel. */
let draft = "";

/** Caixa de conversa: com tarefa rodando, a pergunta vai à parte e a tarefa continua. */
function Ask({ s }: { s: TaskState }) {
  const voice = useVoice();
  const status = useCoreStatus();
  const [text, setText] = useState(draft);
  draft = text;
  const [stopLabel, setStopLabel] = useState("Ctrl+Alt+X");
  const recording = voice.state === "recording";
  const note = useDictation("mini");

  useEffect(() => {
    if (status !== "open") return;
    core().call("uiSettings")
      .then((u) => setStopLabel((u as { stop_hotkey_label?: string }).stop_hotkey_label || "Ctrl+Alt+X"))
      .catch(() => {});
  }, [status]);

  const send = () => {
    const said = text.trim();
    if (!said) return;
    if (s.busy) void core().call("executeTask", said, false, false);
    else if (inApp) submitFromMini(said);
    else startTask(said, { dryRun: false, report: false });
    setText("");
  };

  return (
    <footer className="flex flex-col gap-1 border-t border-hairline p-1.5">
      {note && <p role="status" className="px-1.5 text-xs text-warn-ink">{note}</p>}
      <div className="flex items-end gap-1.5 pl-1.5">
        <textarea
          value={text}
          autoFocus
          rows={Math.min(4, text.split("\n").length)}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              send();
            }
          }}
          placeholder={recording ? "Ouvindo…" : voice.dictation ? "Transcrevendo…" : s.busy ? "Pergunte enquanto ele trabalha…" : "Peça algo…"}
          aria-label="Pedido"
          className="min-w-0 flex-1 resize-none self-center bg-transparent py-1 text-[13px] leading-snug text-fg outline-none placeholder:text-fg-subtle [user-select:text]"
        />
        <IconButton icon="mic" label={recording ? (voice.dictation ? "Concluir ditado" : "Enviar áudio") : "Ditar"} flat
          className={cn("size-8", recording && "bg-bad/15 text-bad-ink")} disabled={voice.live}
          onClick={() => void core().call("voiceDictateToggle", "mini")} />
        <button type="button" onClick={send} disabled={!text.trim()} aria-label="Enviar pedido"
          className="press grid size-8 place-items-center rounded-full bg-primary text-fg-inverse disabled:opacity-30">
          <Icon name="arrow-up" size={14} weight={2} />
        </button>
      </div>
      {s.busy && (
        <div className="flex items-center justify-between gap-2 px-1 text-xs text-fg-muted">
          <Button variant="danger" size="compact" icon="stop" onClick={() => void core().call("forceStop")}>Parar</Button>
          <span>ou aperte <kbd className="font-medium text-fg">{stopLabel}</kbd></span>
        </div>
      )}
    </footer>
  );
}

/** Confirmação no próprio companheiro: a tarefa fica parada até a pessoa decidir. */
function Review({ review }: { review: NonNullable<TaskState["review"]> }) {
  const [sent, setSent] = useState(false);
  const decide = (ok: boolean) => {
    setSent(true);
    void core().call("approvePlan", ok, review.token);
  };
  useEffect(() => setSent(false), [review.token]);
  return (
    <div role="alertdialog" aria-label={review.effect ? "Confirme antes de continuar" : "Revise o plano"}
      className="rounded-r3 border border-warn/40 bg-warn/10 p-2.5">
      <p className="mb-1 flex items-center gap-1.5 font-medium text-fg">
        <Icon name="alert-triangle" size={13} className="text-warn-ink" />
        {review.effect ? "Confirme antes de continuar" : "Revise o plano"}
      </p>
      {review.summary && <p className="mb-1.5 text-fg-muted">{review.summary}</p>}
      <ul className="mb-2 list-disc space-y-0.5 pl-4 text-fg">
        {review.steps.map((x, i) => <li key={i}>{x}</li>)}
      </ul>
      <div className="flex justify-end gap-1.5">
        <Button variant="ghost" size="compact" disabled={sent} onClick={() => decide(false)}>Cancelar</Button>
        <Button variant="primary" size="compact" icon="check" disabled={sent} onClick={() => decide(true)}>
          {review.effect ? "Confirmar" : "Aprovar"}
        </Button>
      </div>
    </div>
  );
}
