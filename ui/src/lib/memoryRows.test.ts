import { describe, expect, it } from "vitest";
import { filterRows, memoryRows } from "./memoryRows";

const agents = {
  MAESTRO: { own: ["00 Maestro/Como delegar.md"], uses: ["20 Politicas/Arquivos.md"] },
  FILE: { own: ["10 Agentes/File/Organizar por tipo.md"], uses: ["20 Politicas/Arquivos.md"] },
};
const notes = [
  { rel: "00 Maestro/Como delegar.md", folder: "00 Maestro", layer: "base", estado: "curado", revisado_em: "2026-11-02" },
  { rel: "20 Politicas/Arquivos.md", folder: "20 Politicas", layer: "editada" },
  { rel: "10 Agentes/File/Organizar por tipo.md", folder: "10 Agentes/File", layer: "pessoal", verificado: "sim" },
];
const edges = [{ from: "00 Maestro/Como delegar.md", to: "20 Politicas/Arquivos.md" },
  { from: "10 Agentes/File/Organizar por tipo.md", to: "20 Politicas/Arquivos.md" }];
const runs = [
  { id: "2", when: "2026-12-20T10:00:00", route: "maestro", events: [{ stage: "memory", agent: "FILE", refs: ["Arquivos"] }] },
  { id: "1", when: "2026-12-01T10:00:00", route: "atalho", events: [{ stage: "memory", agent: "MAESTRO", refs: ["Arquivos"] }] },
];

describe("memória em lista", () => {
  const rows = memoryRows(agents, notes, edges, runs);
  const by = (title: string) => rows.find((r) => r.title === title)!;

  it("junta origem, escopo, validade, relações e o uso mais recente", () => {
    expect(rows).toHaveLength(3);
    expect(by("Arquivos")).toMatchObject({ origin: "Editada por você", scope: "20 Politicas", relations: 2, owners: [], users: ["MAESTRO", "FILE"],
      lastUse: { when: "2026-12-20T10:00:00", agent: "FILE", route: "maestro" } });
    expect(by("Como delegar").validity).toBe("curado, revisada em 2026-11-02");
    expect(by("Organizar por tipo").validity).toBe("verificada");
  });

  it("sem fonte, o campo fica vazio em vez de inventado", () => {
    expect(by("Como delegar").lastUse).toBeNull();
    expect(by("Arquivos").validity).toBe("");
    const orphan = memoryRows({ WEB: { own: ["fora.md"], uses: [] } }, [], [], [])[0]!;
    expect(orphan).toMatchObject({ origin: "", scope: "", validity: "", relations: 0, lastUse: null });
  });

  it("busca sem acento e filtra pelo agente", () => {
    expect(filterRows(rows, "POLITICAS", "").map((r) => r.title)).toEqual(["Arquivos"]);
    expect(filterRows(rows, "", "FILE").map((r) => r.title)).toEqual(["Organizar por tipo", "Arquivos"]);
    expect(filterRows(rows, "fábrica", "MAESTRO").map((r) => r.title)).toEqual(["Como delegar"]);
  });
});
