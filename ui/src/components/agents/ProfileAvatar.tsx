import type { AgentColorId } from "../../lib/agentCustomization";
import { iconArt } from "../../lib/agentProfiles";
import { COMPANION_AGENT_IDS } from "../../lib/agents";
import { AgentAvatar } from "./AgentAvatar";

/** Mascote escolhido para um agente criado pela pessoa. */
export function ProfileAvatar({ icon, color, size, celebrate }: { icon: string; color: AgentColorId; size: number; celebrate?: boolean }) {
  const art = iconArt(icon);
  // Agente do app usa o próprio desenho; render novo ou montado vai como sobrescrita sobre a base do Maestro
  const own = (COMPANION_AGENT_IDS as readonly string[]).includes(art);
  return (
    <AgentAvatar agent={own ? art : "MAESTRO"} artOverride={own ? "" : art} size={size} colorOverride={color}
      celebrate={celebrate} interactive={size >= 96} frameless decorative />
  );
}
