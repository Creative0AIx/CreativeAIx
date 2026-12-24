import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { getAgentPresentation } from "../../lib/agents";
import { AgentList } from "./LabHub";
import { LinkedAgents } from "./LinkedAgents";
import { SPECIALISTS } from "./types";

describe("agentes no Lab", () => {
  it("a entrada mostra o Maestro e a opção de criar, sem especialistas", () => {
    const home = renderToStaticMarkup(<AgentList onOpenMaestro={() => {}} />);
    expect(home).toContain(getAgentPresentation("MAESTRO").role);
    expect(home).toContain("Novo agente");
    for (const id of SPECIALISTS) expect(home).not.toContain(getAgentPresentation(id).role);
  });

  it("a visão geral lista só os agentes vinculados", () => {
    const all = renderToStaticMarkup(<LinkedAgents ids={SPECIALISTS} onOpen={() => {}} />);
    expect(SPECIALISTS).toHaveLength(6);
    for (const id of SPECIALISTS) expect(all).toContain(getAgentPresentation(id).role);
    expect(all).not.toContain(getAgentPresentation("MAESTRO").role);

    const one = renderToStaticMarkup(<LinkedAgents ids={["FILE"]} onOpen={() => {}} />);
    expect(one).toContain(getAgentPresentation("FILE").role);
    expect(one).not.toContain(getAgentPresentation("WEB").role);
    expect(renderToStaticMarkup(<LinkedAgents ids={[]} onOpen={() => {}} />)).toContain("só conversa");
  });
});
