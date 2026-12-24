import { describe, expect, it } from "vitest";
import { DISCORD_URL, shortcutRows } from "./HelpDialog";

describe("ajuda", () => {
  it("mostra os atalhos globais que estão registrados, com o nome das teclas", () => {
    const rows = shortcutRows({ voice: "ctrl+alt+v", stop: "ctrl+alt+x", quick: "alt+space" });
    expect(rows.map(([keys]) => keys)).toEqual(expect.arrayContaining(["Ctrl Alt V", "Ctrl Alt X", "Alt Espaço"]));
  });
  it("não promete um atalho que não foi registrado", () => {
    expect(shortcutRows({}).some(([, what]) => what.includes("qualquer app"))).toBe(false);
  });
  it("leva ao convite oficial por https", () => {
    expect(DISCORD_URL).toBe("https://discord.gg/WG8uDXbav");
  });
});
