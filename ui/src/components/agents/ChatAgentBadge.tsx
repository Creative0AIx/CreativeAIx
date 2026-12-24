import { useCallback, useEffect, useState } from "react";
import { agentProfiles, toolsLabel, type AgentProfile } from "../../lib/agentProfiles";
import { useCoreEvent } from "../../lib/useCore";
import { ProfileAvatar } from "./ProfileAvatar";

/** O agente criado pela pessoa que é dono da conversa aberta (null na conversa comum). */
export function useChatAgent(): { agent: AgentProfile | null; missing: boolean } {
  const [state, setState] = useState<{ agent: AgentProfile | null; missing: boolean }>({ agent: null, missing: false });
  const refresh = useCallback(() => {
    void agentProfiles({ action: "current" })
      .then((r) => setState({ agent: (r.agent as AgentProfile) ?? null, missing: r.missing === true }))
      .catch(() => setState({ agent: null, missing: false }));
  }, []);
  useEffect(refresh, [refresh]);
  useCoreEvent("sessionReset", refresh);
  return state;
}

/** No topo da conversa: qual agente está respondendo (nada na conversa comum). */
export function ChatAgentBadge() {
  const { agent, missing } = useChatAgent();
  if (missing) {
    return <span role="status" className="photo-ink-muted ml-1 text-[13px] text-fg-muted">Agente desta conversa não existe mais (sem ferramentas)</span>;
  }
  if (!agent) return null;
  return (
    <span className="photo-ink-muted ml-1 flex min-w-0 items-center gap-2 text-[13px] text-fg-muted" title={`Ferramentas: ${toolsLabel(agent.tools)}`}>
      <ProfileAvatar icon={agent.icon} color={agent.color} size={24} />
      <span className="truncate">Conversando com <strong className="font-medium text-fg">{agent.name}</strong></span>
    </span>
  );
}
