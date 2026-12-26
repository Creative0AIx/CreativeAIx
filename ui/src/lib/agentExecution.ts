// Derivação determinística da presença e do estado real dos agentes a partir de TaskState.
// Separa seleção, disponibilidade e execução; encerra animações em aprovação e em todos os estados terminais.

import { AGENT_REGISTRY, getAgentPresentation, normalizeAgentId, resolveAuthorAgentId } from "./agents";
import type { Step, TaskState, TaskStatus } from "./taskStore";

export type AgentStatusState =
  | "available"
  | "planning"
  | "running"
  | "awaiting_approval"
  | "completed"
  | "error"
  | "unavailable";

export interface DerivedAgentExecution {
  /** ID estável do agente atualmente responsável (ex.: MAESTRO, WEB, DATA) */
  agentId: string;
  /** Estado semântico mapeado para .cx-agent-status[data-state] */
  state: AgentStatusState;
  /** Rótulo curto, honesto e legível (nunca depende apenas de cor) */
  label: string;
  /** Pulso ativo apenas em planejamento/execução reais; sempre falso em aprovação e estados terminais */
  animate: boolean;
  /** Preenchido apenas quando houve encaminhamento real do Maestro para um especialista */
  delegatedFrom: string | null;
}

function isKnownSpecialist(agentId: string): boolean {
  const key = normalizeAgentId(agentId);
  return Boolean(key && key !== "MAESTRO" && key !== "CHAT" && key !== "SYSTEM" && key in AGENT_REGISTRY);
}

function realStepAgents(steps: readonly Step[]): string[] {
  const out: string[] = [];
  for (const st of steps) {
    if (st.kind !== "step") continue;
    const id = normalizeAgentId(st.agent);
    if (id && id in AGENT_REGISTRY) out.push(id);
  }
  return out;
}

/** Determina o autor principal de um turno concluído para evitar repetição desnecessária de avatares consecutivos. */
export function deriveTurnAgent(s: Pick<TaskState, "steps" | "plan">): string {
  const stepIds = [...new Set(realStepAgents(s.steps).filter(isKnownSpecialist))];
  if (stepIds.length === 1) return stepIds[0]!;
  if (stepIds.length > 1) return "MAESTRO";
  const planIds = [...new Set(s.plan.map((p) => normalizeAgentId(p.agent)).filter(isKnownSpecialist))];
  if (planIds.length === 1) return planIds[0]!;
  return "MAESTRO";
}

export function statusFromTurnStatus(status: TaskStatus): { state: AgentStatusState; label: string } {
  switch (status) {
    case "failed":
      return { state: "error", label: "Com erro" };
    case "cancelled":
      return { state: "unavailable", label: "Interrompido" };
    case "clarify":
      return { state: "awaiting_approval", label: "Aguardando resposta" };
    case "limited":
      return { state: "unavailable", label: "Limite encontrado" };
    case "uncertain":
      return { state: "unavailable", label: "Não confirmado" };
    case "partial":
      return { state: "unavailable", label: "Incompleto" };
    case "done":
    default:
      return { state: "completed", label: "Concluído" };
  }
}

/** Rótulo de quem terminou bem: arquivo conferido não é o mesmo que objetivo comprovado ou programa executado. */
export function doneLabel(resultState: string): string {
  if (resultState === "conferido") return "Feito e conferido";
  if (resultState === "executado") return "Executado, sem conferência";
  return "Concluído";
}

export function deriveAgentExecution(s: TaskState): DerivedAgentExecution {
  // 1. Estados ociosos ou terminais nunca mantêm animação ativa
  if (s.status === "idle") {
    return {
      agentId: "MAESTRO",
      state: "available",
      label: "Disponível",
      animate: false,
      delegatedFrom: null,
    };
  }

  const realSteps = s.steps.filter((x) => x.kind === "step");
  const runningStep = realSteps.find((x) => x.state === "running");
  const lastStep = realSteps.at(-1);
  const activeRaw = runningStep?.agent || lastStep?.agent || (s.plan.length === 1 ? s.plan[0]!.agent : "MAESTRO");
  const agentId = resolveAuthorAgentId(activeRaw);
  const orchestrated = s.plan.length > 0 || s.planRoute.toLowerCase().includes("maestro");
  const delegatedFrom = orchestrated && isKnownSpecialist(agentId) ? "MAESTRO" : null;

  // 2. Aguardando aprovação humana interrompe imediatamente animações de atividade
  if (s.review) {
    return {
      agentId,
      state: "awaiting_approval",
      label: s.review.effect ? "Aguardando confirmação" : "Aguardando aprovação",
      animate: false,
      delegatedFrom,
    };
  }

  // 3. Estados terminais (concluído, erro, cancelado, esclarecimento, limite)
  if (!s.busy || s.status !== "running") {
    const terminal = statusFromTurnStatus(s.status);
    return {
      agentId: s.status === "done" ? deriveTurnAgent(s) : agentId,
      state: terminal.state,
      label: s.status === "done" ? doneLabel(s.resultState) : terminal.label,
      animate: false,
      delegatedFrom: null,
    };
  }

  // 4. Em execução real: distingue planejamento inicial de ação sustentada por evento
  if (runningStep) {
    const presentation = getAgentPresentation(agentId);
    return {
      agentId,
      state: "running",
      label: isKnownSpecialist(agentId) ? presentation.activityVerb : "Executando",
      animate: true,
      delegatedFrom,
    };
  }

  if (s.streamText) {
    return {
      agentId,
      state: "running",
      label: "Respondendo",
      animate: true,
      delegatedFrom,
    };
  }

  if (realSteps.length === 0 && s.plan.length === 0) {
    return {
      agentId: "MAESTRO",
      state: "planning",
      label: "Planejando",
      animate: true,
      delegatedFrom: null,
    };
  }

  return {
    agentId,
    state: "running",
    label: isKnownSpecialist(agentId) ? getAgentPresentation(agentId).activityVerb : "Executando",
    animate: true,
    delegatedFrom,
  };
}
