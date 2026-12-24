import { AgentAvatar, AgentCharacterCard, useCharacterMood } from "../../components/agents";
import { getAgentDisplayName, getAgentPresentation } from "../../lib/agents";
import { useAllAgentCustomizations, type AgentColorId } from "../../lib/agentCustomization";

function Linked({ id, color, onOpen }: { id: string; color: AgentColorId; onOpen: () => void }) {
  const mood = useCharacterMood(id);
  return (
    <AgentCharacterCard compact name={getAgentDisplayName(id)} role={getAgentPresentation(id).role} color={color} mood={mood}
      onOpen={onOpen} character={<AgentAvatar agent={id} size={184} decorative interactive frameless celebrate={mood.celebrating} />} />
  );
}

/** Especialistas que trabalham por tras de um agente: aparecem so aqui, na Visao geral de quem os usa. */
export function LinkedAgents({ ids, onOpen }: { ids: readonly string[]; onOpen: (id: string) => void }) {
  const custom = useAllAgentCustomizations();
  if (!ids.length) return <p className="text-sm text-fg-muted">Nenhum agente vinculado: ele só conversa.</p>;
  return (
    <ul className="cx-char-grid" aria-label="Agentes vinculados">
      {ids.map((id) => (
        <li key={id} className="min-w-0">
          <Linked id={id} color={custom[id]?.color ?? "auto"} onOpen={() => onOpen(id)} />
        </li>
      ))}
    </ul>
  );
}
