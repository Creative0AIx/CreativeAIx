// Estado da tela de tarefa: o mesmo que a TaskView mantem, como reducer puro (testavel).
// Os eventos do nucleo (Signals do Bridge) e as acoes da tela entram aqui; a tela so desenha.

export type TaskStatus = "idle" | "running" | "done" | "failed" | "cancelled" | "clarify" | "limited" | "uncertain" | "partial";
import { cognitiveEvent, type CognitiveEvent } from "./cognitive";
import { deriveTurnAgent } from "./agentExecution";
import { resolveAuthorAgentId } from "./agents";

export interface Turn {
  said: string;
  resolved: string;
  status: TaskStatus;
  summary: string;
  agent?: string;
  artifacts?: Artifacts;
}

export interface Step {
  kind: "step" | "note";
  n: number;
  agent: string;
  desc: string;
  state: "running" | "ok" | "fail" | "warn";
  result: string;
  /** Quantas vezes o mesmo aviso chegou (aparece uma vez só). */
  times?: number;
}

/** Uma ação da mesma mensagem (a conversa agiu, conferiu e agiu de novo): custo e tempo de cada uma. */
interface Leg {
  api_calls: number;
  tokens_est: number;
  cost_usd: number;
  cost_known: boolean;
  ms: number;
}

export interface Usage {
  calls: number;
  tokens_est: number;
  cost_usd: number;
  unknown_cost_calls?: number;
}

export interface Artifacts {
  folder: string;
  files: string[];
  url: string;
  documents?: Array<{ artifact_id: string; name: string; mime: string; size: number }>;
}

export interface Review {
  token: string;
  effect: boolean;
  summary: string;
  steps: string[];
}

export interface TaskState {
  status: TaskStatus;
  busy: boolean;
  task: string;
  phaseMsg: string;
  errorMsg: string;
  question: string;
  resolvedText: string;
  heardText: string;
  assistantText: string;
  reportSummary: string;
  progress: number;
  startedAt: number;
  finishedMs: number | null;
  dryRun: boolean;
  /** Uso só desta execução: o núcleo manda o total dela, identificado pelo run_id. */
  usage: Usage;
  finalMetrics: { api_calls: number; tokens_est: number; cost_usd: number; cost_known?: boolean } | null;
  artifacts: Artifacts;
  plan: Array<{ agent: string; text: string }>;
  /** Por onde o pedido passou (atalho, aprendido, conversa, maestro, "conversa→maestro"): panorama do harness */
  planRoute: string;
  steps: Step[];
  /** Passos das ações anteriores da mesma mensagem: a seguinte numera depois deles. */
  stepBase: number;
  replies: string[];
  /** Falas trocadas enquanto a tarefa rodava (andamento, "para", uma pergunta à parte). */
  asides: { said: string; text: string; pending?: boolean }[];
  turns: Turn[];
  review: Review | null;
  /** Execucao do nucleo dona desta tela (chega no 1o phaseChanged). Eventos de outra execucao sao ignorados. */
  runId: number | null;
  /** Maior execução já vinculada nesta janela; impede que uma fase antiga capture o próximo pedido. */
  lastRunId: number;
  /** Resposta da conversa enquanto o modelo escreve (answerDelta); a final chega em answerReady. */
  streamText: string;
  streamSeq: number;
  cognitive: CognitiveEvent[];
  /** Estado calculado pelo núcleo (core/action_result.status_of), para o rótulo do cartão. */
  resultState: string;
  /** Ações desta mensagem por id do registro: os totais do cartão somam todas, não só a última. */
  legs: Record<string, Leg>;
}

const ZERO: Usage = { calls: 0, tokens_est: 0, cost_usd: 0 };

export const initialTaskState: TaskState = {
  status: "idle",
  busy: false,
  task: "",
  phaseMsg: "",
  errorMsg: "",
  question: "",
  resolvedText: "",
  heardText: "",
  assistantText: "",
  reportSummary: "",
  progress: 0,
  startedAt: 0,
  finishedMs: null,
  dryRun: false,
  usage: ZERO,
  finalMetrics: null,
  artifacts: { folder: "", files: [], url: "" },
  plan: [],
  planRoute: "",
  steps: [],
  stepBase: 0,
  replies: [],
  asides: [],
  turns: [],
  review: null,
  runId: null,
  lastRunId: 0,
  streamText: "",
  streamSeq: -1,
  cognitive: [],
  resultState: "",
  legs: {},
};

/** Respostas da conversa sao longas (analises); o que sai da tela vai inteiro para a conversa. */
export const TURN_SUMMARY_MAX = 12000;

const runOf = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);

/** O evento e desta execucao? Com run_id, compara pelo id; sem ele (nucleo antigo), pelo texto do pedido. */
function sameRun(s: TaskState, runId: unknown, said: unknown): boolean {
  const id = runOf(runId);
  if (id !== null) return s.runId === id;
  return said === s.task;
}

export type TaskAction =
  | { type: "start"; text: string; heard?: string; dryRun: boolean; now: number }
  | { type: "newConversation" }
  | { type: "showConversation"; turns: Array<Record<string, unknown>> }
  | { type: "reviewDecided" }
  | { type: "event"; name: string; payload: unknown; now: number };

type P = Record<string, unknown>;
const str = (v: unknown) => (typeof v === "string" ? v : v == null ? "" : String(v));
const norm = (s: string) => s.trim().toLowerCase().replace(/[.!?,]/g, "");
const terminalPhase = (status: TaskStatus): string | undefined => ({
  done: "Concluído", failed: "Não deu certo", cancelled: "Interrompido",
  clarify: "Preciso de uma informação", limited: "Limite encontrado",
  uncertain: "Não confirmado", partial: "Incompleto",
} as Partial<Record<TaskStatus, string>>)[status];

// Estado calculado pelo núcleo (core/action_result.status_of): só "falhou" é erro comprovado.
const FROM_STATE: Record<string, TaskStatus> = {
  objetivo: "done", conferido: "done", executado: "done", respondido: "done", simulado: "done",
  parcial: "partial", incerto: "uncertain", limite: "partial", pausado: "partial",
  esclarecimento: "clarify", recusado: "limited", cancelado: "cancelled", falhou: "failed",
};

/** Fecha a execução com o estado do núcleo. Pergunta, limite e cancelamento já mostrados continuam. */
function settle(s: TaskState, resultState: unknown, success: unknown, error: unknown = ""): TaskState {
  if (!["running", "done", "failed", "uncertain", "partial"].includes(s.status)) return s;
  let status = FROM_STATE[str(resultState)]
    ?? (s.status === "running" && typeof success === "boolean" ? (success ? "done" : "failed") : s.status);
  if (resultState === "simulado" && success === false) status = "failed";
  if (status === "running") return s;
  const reason = s.errorMsg || str(error);
  return {
    ...s,
    status,
    resultState: FROM_STATE[str(resultState)] ? str(resultState) : s.resultState,
    errorMsg: status === "done" || status === "cancelled" ? s.errorMsg
      : reason || (status === "failed" ? "Um ou mais passos não funcionaram." : ""),
    question: (status === "clarify" || status === "limited") && !s.question ? reason : s.question,
    // Fim da execução: nenhum passo continua girando
    steps: s.steps.map((x) => x.state === "running" ? { ...x, state: "warn", result: x.result || "Sem resultado registrado." } : x),
  };
}

export function parseAgent(desc: string): { agent: string; text: string } {
  const m = /^\[(\w+)\]\s*/.exec(desc || "");
  return m ? { agent: m[1]!, text: desc.slice(m[0].length) } : { agent: "", text: desc || "" };
}

/** O pedido que terminou vai para a conversa, em forma compacta. */
function archive(s: TaskState): Turn[] {
  if (s.status === "idle" || !s.task) return s.turns;
  const lastReply = s.replies.at(-1) ?? "";
  const summary = (s.assistantText || s.reportSummary || s.streamText || s.errorMsg || s.question || lastReply).slice(0, TURN_SUMMARY_MAX);
  const agent = deriveTurnAgent(s);
  return [...s.turns, { said: s.task, resolved: s.resolvedText, status: s.status, summary,
    ...(agent !== "MAESTRO" ? { agent } : {}),
    ...(s.artifacts.documents?.length ? { artifacts: s.artifacts } : {}) },
    ...s.asides.map((a) => ({ said: a.said, resolved: "", status: "done" as const, summary: a.text.slice(0, TURN_SUMMARY_MAX) }))];
}

function cleared(s: TaskState, turns: Turn[]): TaskState {
  return {
    ...initialTaskState,
    lastRunId: s.lastRunId,
    turns,
  };
}

export function taskReducer(s: TaskState, a: TaskAction): TaskState {
  switch (a.type) {
    case "start": {
      const heard = a.heard && norm(a.heard) !== norm(a.text) ? a.heard : "";
      return {
        ...cleared(s, archive(s)),
        status: "running",
        busy: true,
        task: a.text,
        heardText: heard,
        phaseMsg: "Entendendo o pedido",
        startedAt: a.now,
        dryRun: a.dryRun,
      };
    }
    case "newConversation":
      return s.busy ? s : cleared(s, []);
    case "showConversation": {
      if (s.busy) return s;
      const turns: Turn[] = a.turns.map((t) => {
        const agents = Array.isArray(t.agents) ? t.agents.map(str).filter(Boolean) : [];
        const resolvedAgent = resolveAuthorAgentId(str(t.agent) || (agents.length === 1 ? agents[0]! : ""));
        // Consulta local ao Diário: os campos comuns são neutros (vão ao modelo); a tela usa o que foi visto
        const shown = t.shown && typeof t.shown === "object" ? (t.shown as P) : {};
        return {
          said: str(shown.said || t.said),
          resolved: shown.said ? "" : str(t.resolved),
          status: t.kind === "chat" ? "done" : FROM_STATE[str(t.state)] ?? (t.success === false ? "failed" : "done"),
          summary: str(shown.reply || t.reply || t.summary).slice(0, TURN_SUMMARY_MAX),
          ...(resolvedAgent !== "MAESTRO" ? { agent: resolvedAgent } : {}),
          ...(t.artifacts && typeof t.artifacts === "object" ? {
            artifacts: mergeArtifacts(initialTaskState.artifacts, t.artifacts as P),
          } : {}),
        };
      });
      return cleared(s, turns);
    }
    case "reviewDecided":
      return { ...s, review: null };
    case "event":
      return onEvent(s, a.name, (a.payload ?? {}) as P, a.now);
  }
}

function onEvent(s: TaskState, name: string, p: P, now: number): TaskState {
  // A conversa espontânea é global. Os demais eventos com id pertencem a uma execução.
  const id = runOf(p.run_id);
  if (id !== null && name !== "phaseChanged" && name !== "voiceChat"
      && name !== "sessionReset" && id !== s.runId) return s;
  switch (name) {
    case "cognitiveActivity": {
      if (s.runId === null || p.run_id !== s.runId) return s;
      const event = cognitiveEvent(p);
      if (!event || s.cognitive.length >= 256 || event.seq <= (s.cognitive.at(-1)?.seq ?? -1)) return s;
      return { ...s, cognitive: [...s.cognitive, event] };
    }
    case "phaseChanged": {
      // O Maestro agiu e voltou a conversar no mesmo pedido: a ação anterior pode ter marcado a tela como
      // encerrada ou com erro, mas o pedido continua em andamento até o executionFinished.
      if (p.phase === "follow_up") {
        if (!s.busy || id === null || id !== s.runId || s.status === "cancelled") return s;
        return { ...s, status: "running", errorMsg: "", question: "", review: null, reportSummary: "",
          streamText: "", finishedMs: null, phaseMsg: str(p.msg) || s.phaseMsg,
          stepBase: s.steps.reduce((max, x) => Math.max(max, x.n), 0) };
      }
      // Parar pode chegar antes da primeira fase. Vincular o id permite receber
      // o encerramento do backend, sem reabrir a tarefa cancelada.
      if (s.busy && s.status === "cancelled" && s.runId === null && id !== null && id > s.lastRunId) {
        return { ...s, runId: id, lastRunId: id };
      }
      // Só a primeira fase nova vincula o pedido. Uma fase atrasada não reabre execução encerrada.
      if (s.status !== "running" || (id !== null && (s.runId !== null
          ? id !== s.runId : id <= s.lastRunId))) return s;
      const runId = s.runId ?? id;
      return { ...s, busy: true, runId, lastRunId: runId ?? s.lastRunId, phaseMsg: str(p.msg) || s.phaseMsg };
    }
    case "answerSnapshot": {
      if (p.ok !== true || s.runId === null || p.run_id !== s.runId || (!s.busy && s.status !== "running")) return s;
      const live = p.v === 1 ? onEvent(s, "answerDelta", p, now) : s;
      const finished = p.finished as P | undefined;
      if (!finished || finished.run_id !== s.runId) return live;
      const entry = p.entry as P | undefined;
      const status = entry?.status ?? finished.status;
      const answered = typeof p.answer === "string" ? onEvent(live, "answerReady", { run_id: s.runId, msg: p.answer }, now) : live;
      const terminal = answered.status === "running" ? {
        ...answered,
        status: status === "cancelled" ? "cancelled" as const : finished.success ? "done" as const : "failed" as const,
      } : answered;
      const restored = entry?.run_id === s.runId ? onEvent(terminal, "historyChanged", { entry }, now) : terminal;
      return onEvent(restored, "executionFinished", finished, now);
    }
    case "answerDelta": {
      if (s.runId === null || runOf(p.run_id) !== s.runId || s.status !== "running") return s;
      if (p.v === undefined) return s.streamSeq < 0 ? { ...s, streamText: str(p.text) } : s;
      if (p.v !== 1 || typeof p.seq !== "number" || !Number.isSafeInteger(p.seq)
          || p.seq <= s.streamSeq || typeof p.text !== "string") return s;
      if (p.op === "replace" || p.op === "final") return { ...s, streamText: p.text, streamSeq: p.seq };
      if (p.op === "append" && p.seq === s.streamSeq + 1 && p.offset === s.streamText.length) {
        return { ...s, streamText: s.streamText + p.text, streamSeq: p.seq };
      }
      return s;
    }
    case "planReady": {
      const steps = (((p.plan as P | undefined)?.steps as P[] | undefined) ?? []).map((st) => {
        const a = parseAgent(str(st.description));
        return { agent: a.agent || str(st.action), text: a.text };
      });
      return { ...s, plan: steps, planRoute: str((p.plan as P | undefined)?.route), phaseMsg: "Executando" };
    }
    case "planPatched": {
      // GraphPatch (C1): o plano mudou no meio da execução; a pessoa vê o motivo, não só o novo passo.
      if (s.runId === null || runOf(p.run_id) !== s.runId || s.status !== "running") return s;
      const reason = str(p.reason).trim().slice(0, 160);
      return { ...s, phaseMsg: reason ? `Plano ajustado: ${reason}` : "Plano ajustado" };
    }
    case "stepStart": {
      const a = parseAgent(str(p.desc));
      const n = s.stepBase + Number(p.step);
      const step: Step = { kind: "step", n, agent: a.agent, desc: a.text, state: "running", result: "" };
      return {
        ...s,
        steps: [...s.steps, step],
        progress: Number(p.progress) || s.progress,
        phaseMsg: `Passo ${Number(p.step)}${p.total ? ` de ${p.total}` : ""}`,
      };
    }
    case "stepDone": {
      const n = s.stepBase + Number(p.step);
      // O símbolo (⛔ ❌ ✅) repete o ícone do passo
      const result = str(p.result).replace(/^[\s\p{Extended_Pictographic}\uFE0F]+/u, "").trim().slice(0, 600);
      const state = p.ok ? "ok" : "fail";
      const i = s.steps.findIndex((x) => x.kind === "step" && x.n === n);
      let steps: Step[];
      if (i >= 0) {
        steps = s.steps.map((x, j) => (j === i ? { ...x, state, result } : x));
      } else {
        const a = parseAgent(str(p.desc));
        steps = [...s.steps, { kind: "step", n, agent: a.agent, desc: a.text, state, result }];
      }
      return { ...s, steps, progress: Number(p.progress) || s.progress };
    }
    case "logEntry": {
      // So o que o usuario precisa saber: avisos e erros que nao viraram passo.
      const level = str(p.level).toUpperCase();
      const msg = str(p.msg);
      if (!s.busy || (level !== "ERROR" && level !== "WARN") || msg.startsWith("Step falhou")) return s;
      // O registro "rótulo: erro" de um passo que já aparece com falha não vira um segundo item (cada erro da
      // conversa aparecia duas vezes: o passo com X e o mesmo texto como aviso)
      if (s.steps.some((x) => x.kind === "step" && x.state === "fail" && msg.startsWith(x.desc) &&
        (!x.result || msg.includes(x.result.slice(0, 60))))) return s;
      // O mesmo aviso de uma nova tentativa não vira outra linha: conta as repetições (o log guarda todas)
      const again = s.steps.findIndex((x) => x.kind === "note" && x.desc === msg && x.agent === str(p.agent));
      if (again >= 0) {
        const times = (s.steps[again]!.times ?? 1) + 1;
        return { ...s, steps: s.steps.map((x, i) => i === again ? { ...x, times, result: `Aconteceu ${times} vezes.` } : x) };
      }
      const note: Step = { kind: "note", n: -1, agent: str(p.agent), desc: msg, state: level === "ERROR" ? "fail" : "warn", result: "" };
      return { ...s, steps: [...s.steps, note] };
    }
    case "apiUsage":
      return { ...s, usage: { ...ZERO, ...(p as Partial<Usage>) } };
    case "contextExtracted":
      return { ...s, artifacts: mergeArtifacts(s.artifacts, p) };
    case "taskDone":
      return { ...s, progress: 100, phaseMsg: terminalPhase(s.status) ?? "Finalizando" };
    case "executionFinished": {
      const next = s.status === "running" && p.status === "cancelled"
        ? { ...s, status: "cancelled" as const } : settle(s, p.result_state, p.success);
      const wall = s.startedAt ? now - s.startedAt : null;
      // Com várias ações na mesma mensagem, o tempo do cartão é o da mensagem inteira
      const finishedMs = Object.keys(s.legs).length > 1 && wall !== null
        ? Math.max(wall, s.finishedMs ?? 0) : s.finishedMs ?? wall;
      return { ...next, busy: false, review: null, phaseMsg: terminalPhase(next.status) ?? "Encerrado", finishedMs };
    }
    case "reportReady":
      return { ...s, reportSummary: str((p.report as P | undefined)?.summary) };
    case "planReview": {
      const plan = (p.plan as P | undefined) ?? {};
      const token = str(p.token);
      if (token && (!s.busy || s.status !== "running")) return s;
      const effect = !!p.effect;
      const closingEffect = !!s.review?.effect && !token;
      let steps = ((plan.steps as unknown[]) ?? []).map(str);
      // Código falado só em pedido por voz: num pedido digitado ele parecia instrução e a pessoa digitava
      // "confirmo 1 0 0 1" na conversa em vez de clicar em Confirmar (chat real de 15/12/2026, C8)
      if (effect && p.voice && p.spoken_code) steps = [...steps, `Por voz, diga: confirmo ${str(p.spoken_code)}`];
      const phaseMsg = terminalPhase(s.status) ?? (token ? "Aguardando sua aprovação" : closingEffect && s.busy ? "Executando" : s.phaseMsg);
      return { ...s, review: token ? { token, effect, summary: str(plan.summary), steps } : null, phaseMsg };
    }
    case "cancelled":
      return { ...s, review: null, phaseMsg: terminalPhase(s.status === "running" ? "cancelled" : s.status) ?? s.phaseMsg,
        status: s.status === "running" ? "cancelled" : s.status };
    case "errorRaised": {
      const kind = str(p.kind);
      if (kind === "clarification") return { ...s, review: null, phaseMsg: terminalPhase("clarify")!, question: str(p.msg) || "Pode dar mais detalhes?", status: "clarify" };
      if (kind === "limitation") return { ...s, review: null, phaseMsg: terminalPhase("limited")!, question: str(p.msg) || "Não posso fazer isso como pedido.", status: "limited" };
      return { ...s, review: null, phaseMsg: terminalPhase("failed")!, errorMsg: str(p.msg) || "Erro desconhecido", status: "failed" };
    }
    case "resolved":
      return p.said === s.task && p.task !== p.said ? { ...s, resolvedText: str(p.task) } : s;
    case "voiceReply": {
      const t = str(p.text);
      return t && s.status !== "idle" ? { ...s, replies: [...s.replies, t] } : s;
    }
    case "sideReply": {
      // o aviso "ja respondo" chega primeiro; a resposta entra no lugar dele
      if (s.status === "idle") return s;
      const aside = { said: str(p.said), text: str(p.text), ...(p.pending ? { pending: true } : {}) };
      const waiting = s.asides.findIndex((a) => a.pending && a.said === aside.said);
      return { ...s, asides: waiting < 0 ? [...s.asides, aside] : s.asides.map((a, i) => (i === waiting ? aside : a)) };
    }
    case "assistantMessage":
      // A resposta sai em segundo plano depois do fim: pedir o mesmo texto de novo nao pode receber a anterior
      return sameRun(s, p.run_id, p.said) ? { ...s, assistantText: str(p.text) } : s;
    case "voiceChat": {
      // Papo por voz ("valeu", "oi"): mensagem propria, sem grudar no pedido anterior
      const heard = str(p.heard);
      const reply = str(p.reply);
      if (s.busy) return { ...s, replies: [...s.replies, reply] };
      return { ...cleared(s, archive(s)), turns: [...archive(s), { said: heard, resolved: "", status: "done", summary: reply }] };
    }
    case "answerReady": {
      const id = runOf(p.run_id);
      if (id !== null && s.runId !== null && id !== s.runId) return s;
      return { ...s, reportSummary: str(p.msg), streamText: "" };
    }
    case "historyChanged": {
      const entry = (p.entry as P | undefined) ?? {};
      if (!sameRun(s, entry.run_id, entry.task)) return s;
      const next = settle(s, entry.result_state, !!entry.success, entry.error);
      const legs = addLeg(s.legs, entry);
      const many = Object.values(legs);
      return {
        ...next,
        legs,
        review: terminalPhase(next.status) ? null : s.review,
        phaseMsg: terminalPhase(next.status) ?? s.phaseMsg,
        finalMetrics: many.length > 1 ? total(many) : (entry.metrics as TaskState["finalMetrics"]) ?? null,
        finishedMs: many.length > 1 ? many.reduce((sum, leg) => sum + leg.ms, 0)
          : Number(entry.duration_ms) || s.finishedMs,
        artifacts: mergeArtifacts(s.artifacts, (entry.artifacts as P | undefined) ?? {}),
      };
    }
    case "sessionReset":
      return s;
    default:
      return s;
  }
}

function addLeg(legs: Record<string, Leg>, entry: P): Record<string, Leg> {
  const id = str(entry.id);
  const m = entry.metrics as Partial<Leg> | undefined;
  if (!id || !m) return legs;
  return { ...legs, [id]: { api_calls: m.api_calls ?? 0, tokens_est: m.tokens_est ?? 0, cost_usd: m.cost_usd ?? 0,
    cost_known: m.cost_known !== false, ms: Number(entry.duration_ms) || 0 } };
}

function total(legs: Leg[]): NonNullable<TaskState["finalMetrics"]> {
  return {
    api_calls: legs.reduce((sum, leg) => sum + leg.api_calls, 0),
    tokens_est: legs.reduce((sum, leg) => sum + leg.tokens_est, 0),
    cost_usd: legs.reduce((sum, leg) => sum + leg.cost_usd, 0),
    cost_known: legs.every((leg) => leg.cost_known),
  };
}

function mergeArtifacts(cur: Artifacts, p: P): Artifacts {
  const files = Array.isArray(p.files) && p.files.length ? (p.files as unknown[]).map(str) : cur.files;
  const documents = Array.isArray(p.documents) ? p.documents as Artifacts["documents"] : cur.documents;
  return { folder: str(p.folder) || cur.folder, files, url: str(p.url) || cur.url,
    ...(documents ? { documents } : {}) };
}

/** Eventos que a tela de tarefa consome. */
export const TASK_EVENTS = [
  "cognitiveActivity",
  "phaseChanged", "planReady", "planPatched", "stepStart", "stepDone", "logEntry", "apiUsage", "contextExtracted", "taskDone",
  "executionFinished", "reportReady", "planReview", "cancelled", "errorRaised", "resolved", "voiceReply",
  "assistantMessage", "sideReply", "voiceChat", "answerReady", "answerDelta", "historyChanged",
] as const;

// ── Formatacao (mesma da TaskView) ─────────────────────────────
export function fmtDuration(ms: number): string {
  const s = Math.round(ms / 1000);
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}min ${s % 60}s`;
}

export function fmtTokens(n: number): string {
  return n >= 1000 ? `${(n / 1000).toFixed(1).replace(".", ",")}k` : `${n}`;
}

export function fmtCost(v: number): string {
  return `US$ ${(v || 0).toFixed(4).replace(".", ",")}`;
}

export function usageLine(s: TaskState, elapsedMs: number): string {
  const m = s.finalMetrics;
  const calls = m ? m.api_calls : s.usage.calls;
  const tokens = m ? m.tokens_est : s.usage.tokens_est;
  const cost = m ? m.cost_usd : s.usage.cost_usd;
  const parts = [fmtDuration(elapsedMs)];
  if (calls > 0) parts.push(`${calls} ${calls === 1 ? "chamada" : "chamadas"}`, `${fmtTokens(tokens)} tokens`,
    (m ? m.cost_known === false : (s.usage.unknown_cost_calls ?? 0) > 0)
      ? "custo desconhecido" : fmtCost(cost));
  return parts.join("  ·  ");
}

/** Etapa do indicador: 0 entender, 1 planejar (revisao), 2 executar, 3 concluir, 4 concluido. */
export function phaseIndex(s: TaskState): number {
  if (s.status === "done") return 4;
  if (s.review && !s.review.effect) return 1;
  if (s.busy && s.progress >= 100) return 3;
  return s.steps.length > 0 || s.plan.length > 0 ? 2 : 0;
}
