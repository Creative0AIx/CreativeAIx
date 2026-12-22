import { useRef, useState } from "react";
import { AppDialog, Button } from "../../components/ui";
import { AgentCard, AgentCustomizerDialog } from "../../components/agents";
import { AgentMemoryEditor } from "./AgentMemoryEditor";
import { AGENTS } from "./types";

// Memoria dos agentes a partir da conversa: corrigir na hora o que um agente "lembra errado", sem sair do chat.
// Mesmo editor da area Memoria do Lab (camada pessoal do Cerebro); vale a partir do proximo pedido.

export default function AgentMemoryDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const [agent, setAgent] = useState<string>("MAESTRO");
  const [dirty, setDirty] = useState(false);
  const [customizing, setCustomizing] = useState(false);
  const groupRef = useRef<HTMLDivElement>(null);

  const close = (o: boolean) => {
    if (!o && dirty && !window.confirm("Descartar a alteração não salva na memória do agente?")) return;
    if (!o) setDirty(false);
    onOpenChange(o);
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (dirty || (e.key !== "ArrowRight" && e.key !== "ArrowLeft" && e.key !== "ArrowDown" && e.key !== "ArrowUp")) return;
    e.preventDefault();
    const idx = AGENTS.indexOf(agent as (typeof AGENTS)[number]);
    const step = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : AGENTS.length - 1;
    const next = AGENTS[(idx + step) % AGENTS.length]!;
    setAgent(next);
    requestAnimationFrame(() => groupRef.current?.querySelector<HTMLButtonElement>(`[data-agent-card="${next}"]`)?.focus());
  };

  return (
    <AppDialog open={open} onOpenChange={close} title="Memória dos agentes"
      description="O que cada agente lembra entre as conversas. Vale a partir do próximo pedido."
      actions={<>
        <Button variant="ghost" icon="palette" onClick={() => setCustomizing(true)}>Personalizar visual</Button>
        <Button onClick={() => close(false)}>Fechar</Button>
      </>}>
      <div className="grid max-h-[68vh] gap-4 overflow-y-auto pr-1">
        <div
          ref={groupRef}
          role="radiogroup"
          aria-label="Escolher agente"
          onKeyDown={onKeyDown}
          className="grid gap-2 sm:grid-cols-2"
        >
          {AGENTS.map((id) => {
            const selected = id === agent;
            return (
              <AgentCard
                key={id}
                agent={id}
                role="radio"
                selected={selected}
                tabIndex={selected ? 0 : -1}
                disabled={dirty && !selected}
                avatarSize={64}
                onClick={() => !dirty && setAgent(id)}
              />
            );
          })}
        </div>
        <AgentMemoryEditor key={agent} agent={agent} onDirty={setDirty} />
      </div>
      <AgentCustomizerDialog open={customizing} onOpenChange={setCustomizing} initialAgent={agent} />
    </AppDialog>
  );
}
