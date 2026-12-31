import { AgentAvatar } from "../../components/agents/AgentAvatar";
import { ProfileAvatar } from "../../components/agents/ProfileAvatar";
import type { AgentProfile } from "../../lib/agentProfiles";
import { getAgentDisplayName } from "../../lib/agents";

/** Quem está na conversa: o agente criado pela pessoa, se ela for dele, senão o Maestro. */
export function Face({ owner, size, celebrate }: { owner: AgentProfile | null; size: number; celebrate?: boolean }) {
  return owner
    ? <ProfileAvatar icon={owner.icon} color={owner.color} size={size} celebrate={celebrate} />
    : <AgentAvatar agent="MAESTRO" size={size} celebrate={celebrate} frameless decorative />;
}

export function faceName(owner: AgentProfile | null): string {
  return owner ? owner.name : getAgentDisplayName("MAESTRO");
}
