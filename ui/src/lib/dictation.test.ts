import { describe, expect, it, vi } from "vitest";
import { applyDictation } from "./dictation";

const field = { value: "Resuma", selectionStart: 6 };

describe("ditado", () => {
  it("insere no cursor uma vez, separado do que já havia", () => {
    const insert = vi.fn(() => true);
    expect(applyDictation({ origin: "principal", text: "o relatório" }, "principal", "", field, insert)).toBe("");
    expect(insert.mock.calls).toEqual([[" o relatório"]]);
  });

  it("ignora o que foi pedido por outra janela", () => {
    const insert = vi.fn(() => true);
    expect(applyDictation({ origin: "mini", text: "outra" }, "principal", "", field, insert)).toBeNull();
    expect(insert).not.toHaveBeenCalled();
  });

  it("diz a diferença entre silêncio e falha, sem mexer no rascunho", () => {
    const insert = vi.fn(() => true);
    expect(applyDictation({ origin: "principal", text: "", reason: "silence" }, "principal", "Microfone USB", field, insert))
      .toBe("Não ouvi nada. Confira o microfone “Microfone USB”.");
    expect(applyDictation({ origin: "principal", reason: "error" }, "principal", "", field, insert))
      .toContain("Não consegui transcrever");
    expect(insert).not.toHaveBeenCalled();
  });

  it("não perde o que ouviu quando não há caixa para receber", () => {
    expect(applyDictation({ origin: "mini", text: "abra o navegador" }, "mini", "", null, () => true))
      .toBe("Ouvi: “abra o navegador”");
  });
});
