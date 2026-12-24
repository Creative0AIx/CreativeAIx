import { useId } from "react";
import { getAgentColorPreset, type AgentColorId } from "../../lib/agentCustomization";
import { iconParts } from "../../lib/agentProfiles";
import { COMPANION_AGENT_IDS } from "../../lib/agents";
import { AgentAvatar, GrokBotShapeSvg } from "./AgentAvatar";

/** Ícone escolhido para um agente criado pela pessoa: escultura 3D de um agente do app ou forma simples. */
export function ProfileAvatar({ icon, color, size }: { icon: string; color: AgentColorId; size: number }) {
  const uid = useId().replace(/:/g, "");
  const parts = iconParts(icon);
  if ("art" in parts) {
    // Agente do app usa o próprio desenho; render novo ou montado vai como sobrescrita sobre a base do Maestro
    const own = (COMPANION_AGENT_IDS as readonly string[]).includes(parts.art);
    return (
      <AgentAvatar agent={own ? parts.art : "MAESTRO"} artOverride={own ? "" : parts.art} size={size}
        colorOverride={color} formOverride="companion" interactive={size >= 96} frameless decorative />
    );
  }
  return (
    <span aria-hidden className="inline-flex shrink-0 items-center justify-center" style={{ width: size, height: size }} data-form={parts.form}>
      <GrokBotShapeSvg form={parts.form} hex={getAgentColorPreset(color).hex} uid={`profile-${uid}`} />
    </span>
  );
}
