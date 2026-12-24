// Linhas da memoria em lista (Lab > Memória). So junta o que ja existe e foi autorizado: notas do Cerebro,
// quais agentes as usam, ligacoes do grafo e os eventos gravados das ultimas execucoes. Campo sem fonte fica vazio.

export interface NoteFacts {
  rel: string; folder: string; layer: string;
  estado?: string; verificado?: string; atualizado?: string; revisado_em?: string;
}
export interface MemoryRun { id: string; when: string; route: string; events: Array<{ stage: string; agent: string; refs: string[] }> }
export interface MemoryRow {
  rel: string; title: string; owners: string[]; users: string[];
  origin: string; scope: string; validity: string; relations: number;
  lastUse: { when: string; agent: string; route: string } | null;
}

const ORIGIN: Record<string, string> = { base: "De fábrica", editada: "Editada por você", pessoal: "Sua" };
const titleOf = (rel: string) => rel.split("/").pop()!.replace(/\.md$/i, "");

function validity(n: NoteFacts): string {
  const parts = [n.estado, n.verificado ? (n.verificado === "sim" ? "verificada" : "não verificada") : "",
    n.atualizado || n.revisado_em ? `revisada em ${n.revisado_em || n.atualizado}` : ""];
  return parts.filter(Boolean).join(", ");
}

export function memoryRows(
  agents: Record<string, { own: string[]; uses: string[] }>,
  notes: NoteFacts[],
  edges: Array<{ from: string; to: string }>,
  runs: MemoryRun[],
): MemoryRow[] {
  const facts = new Map(notes.map((n) => [n.rel, n]));
  const rows = new Map<string, { owners: string[]; users: string[] }>();
  const entry = (rel: string) => rows.get(rel) ?? rows.set(rel, { owners: [], users: [] }).get(rel)!;
  for (const [agent, set] of Object.entries(agents)) {
    for (const rel of set.own) entry(rel).owners.push(agent);
    for (const rel of set.uses) entry(rel).users.push(agent);
  }
  const links = new Map<string, Set<string>>();
  for (const { from, to } of edges) {
    (links.get(from) ?? links.set(from, new Set()).get(from)!).add(to);
    (links.get(to) ?? links.set(to, new Set()).get(to)!).add(from);
  }
  // as execucoes chegam da mais nova para a mais antiga: vale o primeiro uso encontrado
  const used = new Map<string, MemoryRow["lastUse"]>();
  for (const run of runs) {
    for (const event of run.events) {
      if (event.stage !== "memory") continue;
      for (const ref of event.refs) if (!used.has(ref)) used.set(ref, { when: run.when, agent: event.agent, route: run.route });
    }
  }
  return [...rows].map(([rel, who]) => {
    const n = facts.get(rel);
    return {
      rel, title: titleOf(rel), owners: who.owners, users: who.users,
      origin: n ? ORIGIN[n.layer] ?? n.layer : "", scope: n?.folder ?? "", validity: n ? validity(n) : "",
      relations: links.get(rel)?.size ?? 0,
      lastUse: used.get(rel) ?? used.get(titleOf(rel)) ?? null,
    };
  }).sort((a, b) => a.rel.localeCompare(b.rel, "pt-BR"));
}

const plain = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

export function filterRows(rows: MemoryRow[], query: string, agent: string): MemoryRow[] {
  const q = plain(query.trim());
  return rows.filter((row) => (!agent || row.owners.includes(agent) || row.users.includes(agent))
    && (!q || plain(`${row.title} ${row.scope} ${row.validity} ${row.origin}`).includes(q)));
}
