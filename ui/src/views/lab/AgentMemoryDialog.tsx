import { useState } from "react";
import { AppDialog, Button } from "../../components/ui";
import { AgentCustomizerDialog } from "../../components/agents";
import { AgentMemoryEditor } from "./AgentMemoryEditor";

// Memoria do Maestro a partir da conversa: corrigir na hora o que ele "lembra errado", sem sair do chat.
// Mesmo editor da area Memoria do Lab (camada pessoal do Cerebro); vale a partir do proximo pedido. A memoria dos
// especialistas se ajusta pela Visao geral do Maestro, no Lab.

export default function AgentMemoryDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const [dirty, setDirty] = useState(false);
  const [customizing, setCustomizing] = useState(false);

  const close = (o: boolean) => {
    if (!o && dirty && !window.confirm("Descartar a alteração não salva na memória do agente?")) return;
    if (!o) setDirty(false);
    onOpenChange(o);
  };

  return (
    <AppDialog open={open} onOpenChange={close} title="Memória do Maestro"
      description="O que ele lembra entre as conversas. Vale a partir do próximo pedido."
      actions={<>
        <Button variant="ghost" icon="palette" onClick={() => setCustomizing(true)}>Personalizar visual</Button>
        <Button onClick={() => close(false)}>Fechar</Button>
      </>}>
      <div className="grid max-h-[68vh] gap-4 overflow-y-auto pr-1">
        <AgentMemoryEditor agent="MAESTRO" onDirty={setDirty} />
      </div>
      <AgentCustomizerDialog open={customizing} onOpenChange={setCustomizing} initialAgent="MAESTRO" />
    </AppDialog>
  );
}
