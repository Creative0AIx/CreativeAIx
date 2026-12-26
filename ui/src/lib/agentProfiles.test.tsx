import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ProfileAvatar } from "../components/agents/ProfileAvatar";
import { COMPANION_AGENT_IDS } from "./agents";
import { AGENT_FORM_PRESETS } from "./agentCustomization";
import { AGENT_ICONS, iconParts, toolsLabel } from "./agentProfiles";
import { DEFAULT_MASCOT, isModular, MASCOT_PRESETS, parseMascot, serializeMascot } from "./mascot";

describe("agentes criados pela pessoa", () => {
  it("oferece todos os ícones: cada agente 3D e cada forma", () => {
    const expected = [
      ...COMPANION_AGENT_IDS.map((id) => `art:${id}`),
      "art:DETETIVE", "art:CLASSICO",
      ...AGENT_FORM_PRESETS.filter((f) => f.id !== "companion").map((f) => `form:${f.id}`),
    ];
    expect(AGENT_ICONS.map((i) => i.id).sort()).toEqual(expected.sort());
  });

  it("desenha cada ícone com a cor escolhida", () => {
    for (const icon of AGENT_ICONS) {
      const html = renderToStaticMarkup(<ProfileAvatar icon={icon.id} color="teal" size={96} />);
      const parts = iconParts(icon.id);
      if ("art" in parts) {
        expect(html).toContain('data-form="companion"');
        expect(html).toContain('data-color="teal"');
        expect(html).toContain(parts.art === "CLASSICO" ? "<img" : "<canvas");
      } else {
        expect(html).toContain(`data-form="${parts.form}"`);
        expect(html).toContain("<svg");
      }
    }
  });

  it("guarda o mascote montado no texto do ícone e tolera peça desconhecida", () => {
    for (const preset of MASCOT_PRESETS) {
      const art = serializeMascot(preset.spec);
      expect(isModular(art)).toBe(true);
      expect(parseMascot(art)).toEqual(preset.spec);
      expect(iconParts(art)).toEqual({ art });
      expect(renderToStaticMarkup(<ProfileAvatar icon={art} color="teal" size={96} />)).toContain('data-character="montado"');
    }
    expect(parseMascot("mod:bronze.azul.inexistente")).toEqual(DEFAULT_MASCOT);
    expect(isModular("mod:<script>")).toBe(false);
  });

  it("perfis antigos continuam valendo: renders por nome e mascote de dez peças", () => {
    const html = renderToStaticMarkup(<ProfileAvatar icon="art:SURFISTA" color="cobalt" size={96} />);
    expect(html).toContain('data-character="WEB"');
    const old = "mod:prata.azul.redondo.preto.nenhum.marrom.retas.sorriso.nenhum.nenhum";
    expect(isModular(old)).toBe(true);
    expect(parseMascot(old)).toMatchObject({ glasses: "redondo", lens: "clara" });
  });

  it("descreve as ferramentas e trata ícone desconhecido", () => {
    expect(toolsLabel([])).toBe("Só conversa");
    expect(toolsLabel(["DESKTOP", "FILE"])).toBe("Arquivos · Desktop");
    expect(iconParts("form:companion")).toEqual({ form: "orb" });
  });
});
