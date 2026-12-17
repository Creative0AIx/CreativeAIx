import { useCallback, useEffect, useState } from "react";
import { Button, StatusDot } from "../components/ui";
import { core } from "../lib/host";
import { useCoreEvent } from "../lib/useCore";
import { Section } from "./Page";

/** Rotinas aprendidas (core/learned_plans.py): o que o app já sabe repetir sem o modelo, em linguagem simples. */
interface Routine {
  key: string;
  template: string;
  status: "candidate" | "promoted" | "blocked";
  successes: number;
  failures: number;
  description: string;
  can_approve: boolean;
  approved_by?: string;
}

const STATUS: Record<Routine["status"], [string, "ok" | "limited" | "failed"]> = {
  promoted: ["Em uso", "ok"],
  candidate: ["Aprendendo", "limited"],
  blocked: ["Bloqueada por falhas", "failed"],
};

export function LearnedRoutines() {
  const [items, setItems] = useState<Routine[] | null>(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState("");

  const load = useCallback(() => {
    void core().call("learnedPlans")
      .then((raw) => setItems(((typeof raw === "string" ? JSON.parse(raw) : raw) as { entries?: Routine[] }).entries ?? []))
      .catch(() => setItems([]));
  }, []);
  useEffect(load, [load]);
  useCoreEvent("executionFinished", load);

  const act = async (method: "learnedPlanApprove" | "learnedPlanForget", key: string) => {
    setBusy(key);
    try {
      const raw = await core().call(method, key);
      const out = (typeof raw === "string" ? JSON.parse(raw) : raw) as { ok?: boolean; error?: string };
      setNotice(out.ok ? (method === "learnedPlanApprove" ? "Rotina aprovada: o próximo pedido igual já usa ela." : "Rotina esquecida.") : out.error || "Não deu certo.");
      load();
    } finally {
      setBusy("");
    }
  };

  return (
    <Section title="Rotinas aprendidas" icon="history"
      hint="Pedidos que já deram certo viram rotinas: o app repete o plano sem chamar o modelo do Maestro. Ele promove sozinho depois de 3 acertos seguidos; você pode aprovar antes ou esquecer.">
      {notice && <p role="status" className="mb-2 text-sm text-fg-muted">{notice}</p>}
      {items === null ? (
        <p className="text-sm text-fg-subtle">Carregando…</p>
      ) : items.length === 0 ? (
        <p className="text-sm text-fg-subtle">Nenhuma rotina ainda. Elas aparecem depois de pedidos que dão certo.</p>
      ) : (
        <ul className="space-y-3">
          {items.map((r) => (
            <li key={r.key} className="rounded-r2 border border-hairline p-3">
              <p className="flex items-center gap-2 text-md text-fg">
                <StatusDot status={STATUS[r.status]?.[1] ?? "limited"} size={12} />
                <span className="min-w-0 flex-1 truncate" title={r.template}>{r.template}</span>
                <span className="text-sm text-fg-muted">{STATUS[r.status]?.[0] ?? r.status}{r.approved_by === "person" ? " · aprovada por você" : ""}</span>
              </p>
              <p className="mt-1 text-sm text-fg-muted">{r.description}</p>
              <p className="mt-1 text-sm text-fg-subtle">{r.successes} acerto(s) · {r.failures} falha(s)</p>
              <div className="mt-2 flex justify-end gap-2">
                <Button variant="ghost" disabled={busy === r.key} onClick={() => void act("learnedPlanForget", r.key)}>Esquecer</Button>
                {r.can_approve && (
                  <Button variant="primary" icon="check" disabled={busy === r.key} onClick={() => void act("learnedPlanApprove", r.key)}>Aprovar</Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </Section>
  );
}
