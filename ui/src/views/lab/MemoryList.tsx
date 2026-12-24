import { useEffect, useMemo, useState } from "react";
import { Skeleton } from "../../components/ui";
import { getAgentDisplayName } from "../../lib/agents";
import { core } from "../../lib/host";
import { filterRows, memoryRows, type MemoryRow, type MemoryRun, type NoteFacts } from "../../lib/memoryRows";
import type { Knowledge } from "./knowledge";
import { call } from "./types";

// A memoria dos agentes em tabela: o mesmo conteudo do mapa 3D, legivel por teclado e leitor de tela.

const day = (iso: string) => {
  const at = new Date(iso);
  return Number.isNaN(at.getTime()) ? iso : at.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });
};
const names = (ids: string[]) => ids.map(getAgentDisplayName).join(", ");

export function MemoryList({ knowledge, onOpen }: { knowledge: Knowledge | null; onOpen: (agent: string, rel: string) => void }) {
  // Cada consulta chega no seu tempo: a tabela aparece com as notas e as colunas de ligacoes e uso se completam depois.
  const [notes, setNotes] = useState<NoteFacts[] | null>(null);
  const [edges, setEdges] = useState<Array<{ from: string; to: string }> | null>(null);
  const [runs, setRuns] = useState<MemoryRun[] | null>(null);
  const [partial, setPartial] = useState(false);
  const [query, setQuery] = useState("");
  const [agent, setAgent] = useState("");
  useEffect(() => {
    let active = true;
    const load = <T,>(method: "brainOverview" | "brainGraph" | "harnessPanorama", field: string, set: (value: T[]) => void) =>
      void call(core().call(method)).then((reply) => {
        if (!active) return;
        set(reply.ok ? (reply[field] as T[]) ?? [] : []);
        if (!reply.ok) setPartial(true);
      });
    setPartial(false);
    load<NoteFacts>("brainOverview", "notes", setNotes);
    load<{ from: string; to: string }>("brainGraph", "edges", setEdges);
    load<MemoryRun>("harnessPanorama", "runs", setRuns);
    return () => { active = false; };
  }, [knowledge]);

  const rows = useMemo(() => (knowledge && notes ? memoryRows(knowledge.agents, notes, edges ?? [], runs ?? []) : []),
    [knowledge, notes, edges, runs]);
  const shown = filterRows(rows, query, agent);
  if (!knowledge || !notes) return <Skeleton className="h-[420px] w-full rounded-r3" />;

  const owner = (row: MemoryRow) => agent || row.owners[0] || row.users[0] || "MAESTRO";
  return (
    <section className="memory-list" aria-label="Memória dos agentes em lista">
      <div className="memory-list-filters">
        <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Buscar nota, pasta ou estado" aria-label="Buscar na memória" />
        <select value={agent} onChange={(e) => setAgent(e.target.value)} aria-label="Filtrar por agente">
          <option value="">Todos os agentes</option>
          {Object.keys(knowledge.agents).map((id) => <option key={id} value={id}>{getAgentDisplayName(id)}</option>)}
        </select>
        <span aria-live="polite">{shown.length} de {rows.length} notas</span>
      </div>
      {partial && <p role="status" className="memory-list-note">Parte dos dados não carregou; alguns campos podem aparecer vazios.</p>}
      <div className="memory-list-scroll">
        <table>
          <thead>
            <tr><th scope="col">Nota</th><th scope="col">Agentes</th><th scope="col">Origem</th><th scope="col">Escopo</th>
              <th scope="col">Validade</th><th scope="col">Ligações</th><th scope="col">Último uso</th></tr>
          </thead>
          <tbody>
            {shown.map((row) => (
              <tr key={row.rel}>
                <th scope="row"><button type="button" onClick={() => onOpen(owner(row), row.rel)}>{row.title}</button></th>
                <td>{row.owners.length ? names(row.owners) : "—"}{row.users.length > 0 && <small>usada por {names(row.users)}</small>}</td>
                <td>{row.origin || "—"}</td>
                <td>{row.scope || "—"}</td>
                <td>{row.validity || "não declarada"}</td>
                <td>{edges ? row.relations : "…"}</td>
                <td>{!runs ? "…" : row.lastUse ? <>{day(row.lastUse.when)}<small>{getAgentDisplayName(row.lastUse.agent || "MAESTRO")}, no contexto do pedido</small></> : "sem registro"}</td>
              </tr>
            ))}
            {!shown.length && <tr><td colSpan={7}>Nenhuma nota com esse filtro.</td></tr>}
          </tbody>
        </table>
      </div>
      <p className="memory-list-note">
        "Último uso" olha as 12 execuções mais recentes com registro. O registro guarda qual agente recebeu a nota, não o motivo
        da escolha. "Validade" só aparece quando a nota declara estado, verificação ou revisão no cabeçalho.
      </p>
    </section>
  );
}
