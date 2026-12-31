import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { initialTaskState, type TaskState } from "../../lib/taskStore";
import { CompanionBubble, companionState } from "./Companion";
import { CompanionPanel } from "./CompanionPanel";

const running: TaskState = {
  ...initialTaskState,
  status: "running",
  busy: true,
  task: "Organize a pasta de fotos",
  phaseMsg: "Executando",
  steps: [
    { kind: "step", n: 1, agent: "FILE", desc: "Listar as fotos", state: "ok", result: "12 arquivos" },
    { kind: "step", n: 2, agent: "FILE", desc: "Separar por mês", state: "running", result: "" },
  ],
  asides: [{ said: "quanto falta?", text: "Falta separar por mês." }],
};

describe("mascote companheiro", () => {
  it("recolhido mostra só o mascote e o digitando, sem escrever nada", () => {
    const html = renderToStaticMarkup(<CompanionBubble state={companionState(running)} />);
    expect(html).toContain("cx-companion__typing");
    expect(html).toContain("Abrir o andamento");
    expect(html.replace(/<[^>]*>/g, "").trim()).toBe("");
  });

  it("avisa quando espera a pessoa, quando termina e quando falha", () => {
    const review = { token: "t", effect: true, summary: "", steps: ["Apagar"] };
    expect(companionState({ busy: true, status: "running", review })).toMatchObject({ typing: false, notice: "ask" });
    expect(companionState({ busy: false, status: "done", review: null }).notice).toBe("done");
    expect(companionState({ busy: false, status: "failed", review: null }).notice).toBe("fail");
    expect(companionState({ busy: false, status: "idle", review: null }).notice).toBeNull();
  });

  it("o painel mostra o andamento, a conversa à parte, o Parar e a volta ao app", () => {
    const html = renderToStaticMarkup(<CompanionPanel s={running} />);
    for (const piece of ["Organize a pasta de fotos", "Listar as fotos", "12 arquivos", "Separar por mês", "quanto falta?",
      "Abrir o app", "Parar", "Recolher", 'aria-label="Pedido"']) {
      expect(html).toContain(piece);
    }
    expect(html).not.toContain('aria-label="Fechar"');          // com tarefa rodando, só recolhe
  });

  it("a confirmação aparece no próprio painel", () => {
    const html = renderToStaticMarkup(
      <CompanionPanel s={{ ...running, review: { token: "t", effect: true, summary: "Vou apagar", steps: ["Apagar 3 cópias"] } }} />,
    );
    expect(html).toContain("Confirme antes de continuar");
    expect(html).toContain("Apagar 3 cópias");
    expect(html).toContain("Confirmar");
  });
});
