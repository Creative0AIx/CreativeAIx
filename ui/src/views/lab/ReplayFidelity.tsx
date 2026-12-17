import { useState } from "react";
import { Button, GlassPanel } from "../../components/ui";
import { core } from "../../lib/host";

type Fidelity = { runs: number; reproduced: number; rate: number | null; tolerance: number; within_tolerance: boolean;
  mismatches: Record<string, number> };

/** Cognitive Replay no Lab (Onda 5): o replay sem mudança reproduz as rotas gravadas no histórico? */
export function ReplayFidelity() {
  const [f, setF] = useState<Fidelity | null>(null);
  const [busy, setBusy] = useState(false);
  const run = () => {
    setBusy(true);
    core().call("replayFidelity").then((x) => setF(x as Fidelity)).catch(() => setF(null)).finally(() => setBusy(false));
  };
  return (
    <GlassPanel className="mb-3 px-3 py-2 text-sm">
      <div className="flex items-center justify-between gap-2">
        <p className="font-medium text-fg">Replay sem efeito</p>
        <Button variant="ghost" icon="history" disabled={busy} onClick={run}>Medir no histórico</Button>
      </div>
      <p className="text-xs text-fg-muted">
        Refaz as decisões do app (rotina aprendida, atalho, nível de raciocínio) de cada execução gravada, sem executar nada.
        Cada execução também pode ser refeita no Histórico, trocando uma variável.
      </p>
      {f && (
        <p className={f.within_tolerance ? "mt-1 text-xs text-ok-ink" : "mt-1 text-xs text-bad-ink"}>
          {f.runs === 0 ? "Nenhuma execução com rota registrada."
            : `Reproduziu ${f.reproduced} de ${f.runs} rotas (${Math.round((f.rate ?? 0) * 100)}%; tolerância ${Math.round(f.tolerance * 100)}%).`}
          {Object.entries(f.mismatches).map(([k, v]) => ` ${v}× ${k}`).join(";")}
        </p>
      )}
    </GlassPanel>
  );
}
