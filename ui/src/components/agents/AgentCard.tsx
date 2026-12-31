import { memo } from "react";
import { cn } from "../../lib/cn";
import { getAgentBio, getAgentPresentation } from "../../lib/agents";
import { useAgentCustomization } from "../../lib/agentCustomization";
import type { AgentStatusState } from "../../lib/agentExecution";
import { Icon } from "../ui";
import { AgentAvatar, type AvatarSize } from "./AgentAvatar";
import { AgentStatus } from "./AgentStatus";

export interface AgentCardProps {
  agent: string;
  selected?: boolean;
  /** Semântica acessível do controle existente: botão de alternância ("pressed") ou aba/opção ("selected") */
  selectionMode?: "pressed" | "selected" | "none";
  role?: "tab" | "option" | "radio";
  tabIndex?: number;
  disabled?: boolean;
  unavailable?: boolean;
  unavailableLabel?: string;
  statusState?: AgentStatusState;
  statusLabel?: string;
  statusAnimate?: boolean;
  subtitle?: string;
  avatarSize?: AvatarSize;
  onClick?: () => void;
  className?: string;
}

export const AgentCard = memo(function AgentCard({
  agent,
  selected = false,
  selectionMode = "pressed",
  role,
  tabIndex,
  disabled = false,
  unavailable = false,
  unavailableLabel = "Indisponível",
  statusState,
  statusLabel,
  statusAnimate,
  subtitle,
  avatarSize = 64,
  onClick,
  className,
}: AgentCardProps) {
  const info = getAgentPresentation(agent);
  const custom = useAgentCustomization(info.id);
  const displayName = custom.customName.trim() || info.name;
  const isDisabled = disabled || unavailable;
  const effectiveState: AgentStatusState | undefined = unavailable ? "unavailable" : statusState;
  const effectiveLabel = unavailable ? unavailableLabel : statusLabel;

  return (
    <button
      type="button"
      role={role}
      tabIndex={tabIndex}
      disabled={isDisabled}
      onClick={onClick}
      data-agent-card={info.id}
      aria-pressed={selectionMode === "pressed" && !role ? selected : undefined}
      aria-selected={selectionMode === "selected" || role === "tab" || role === "option" ? selected : undefined}
      aria-checked={role === "radio" ? selected : undefined}
      className={cn("cx-agent-card", className)}
    >
      <AgentAvatar agent={info.id} size={avatarSize} decorative />
      <span className="cx-agent-card__body">
        <span className="cx-agent-card__header">
          <span className="cx-agent-card__title">{displayName}</span>
          {selected && (
            <span className="cx-agent-card__check">
              <Icon name="check" size={11} /> Ativo
            </span>
          )}
        </span>
        <span className="cx-agent-card__role" title={subtitle ?? getAgentBio(info.id)}>
          {subtitle ?? getAgentBio(info.id)}
        </span>
        {effectiveState && (
          <AgentStatus state={effectiveState} label={effectiveLabel} animate={statusAnimate} className="mt-0.5" />
        )}
      </span>
    </button>
  );
});
