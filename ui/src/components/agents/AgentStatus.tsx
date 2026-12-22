import { memo } from "react";
import { cn } from "../../lib/cn";
import type { AgentStatusState } from "../../lib/agentExecution";

const DEFAULT_LABELS: Record<AgentStatusState, string> = {
  available: "Disponível",
  planning: "Planejando",
  running: "Executando",
  awaiting_approval: "Aguardando aprovação",
  completed: "Concluído",
  error: "Erro",
  unavailable: "Indisponível",
};

export interface AgentStatusProps {
  state: AgentStatusState;
  label?: string;
  /** Ativa pulso suave apenas quando sustentado por evento ativo; ignorado em estados estáticos/aprovação */
  animate?: boolean;
  /** Região de status educada para mudanças relevantes (não usar em cada delta de token) */
  live?: boolean;
  className?: string;
}

export const AgentStatus = memo(function AgentStatus({
  state,
  label,
  animate,
  live = false,
  className,
}: AgentStatusProps) {
  const canPulse = (state === "planning" || state === "running") && animate !== false;
  const text = (label || "").trim() || DEFAULT_LABELS[state];

  return (
    <span
      className={cn("cx-agent-status", className)}
      data-state={state}
      data-animate={canPulse ? "true" : "false"}
      role={live ? "status" : undefined}
      aria-live={live ? "polite" : undefined}
    >
      <span className="cx-agent-status__dot" aria-hidden="true" />
      <span>{text}</span>
    </span>
  );
});
