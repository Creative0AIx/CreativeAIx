import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { SETS } from "../components/agents/MascotBuilder";
import { MascotPicker } from "../components/agents/MascotPicker";
import { ModularMascot } from "../components/agents/ModularMascot";
import { ProfileAvatar } from "../components/agents/ProfileAvatar";
import { ART_AGENTS } from "./agentCustomization";
import { artIcon, iconArt, toolsLabel } from "./agentProfiles";
import {
  CHARACTERS, DEFAULT_MASCOT, isModular, MASCOT_PARTS, parseMascot, PLAIN_MASCOT, randomMascot, serializeMascot,
} from "./mascot";

describe("agentes criados pela pessoa", () => {
  it("desenha cada mascote do app com a cor escolhida", () => {
    for (const art of ART_AGENTS) {
      const html = renderToStaticMarkup(<ProfileAvatar icon={artIcon(art)} color="teal" size={96} />);
      expect(iconArt(artIcon(art))).toBe(art);
      expect(html).toContain('data-color="teal"');
      expect(html).toContain("<canvas");
    }
  });

  it("guarda o mascote montado no texto do ícone e tolera peça desconhecida", () => {
    for (const spec of [...Object.values(CHARACTERS), parseMascot(PLAIN_MASCOT)]) {
      const art = serializeMascot(spec);
      expect(isModular(art)).toBe(true);
      expect(parseMascot(art)).toEqual(spec);
      expect(iconArt(artIcon(art))).toBe(art);
      expect(renderToStaticMarkup(<ProfileAvatar icon={art} color="teal" size={96} />)).toContain('data-character="montado"');
    }
    expect(parseMascot("mod:bronze.azul.inexistente")).toEqual(DEFAULT_MASCOT);
    expect(isModular("mod:<script>")).toBe(false);
  });

  it("perfis antigos continuam valendo: renders por nome e mascotes de dez a catorze peças", () => {
    const html = renderToStaticMarkup(<ProfileAvatar icon="art:SURFISTA" color="cobalt" size={96} />);
    expect(html).toContain('data-character="WEB"');
    const old = "mod:prata.azul.redondo.preto.nenhum.marrom.retas.sorriso.nenhum.nenhum";
    expect(isModular(old)).toBe(true);
    expect(parseMascot(old)).toMatchObject({ glasses: "redondo", lens: "clara", shape: "classico" });
    expect(parseMascot(`${old}.fume.sardas.gatinho`)).toMatchObject({ face: "sardas", pet: "gatinho", shape: "classico" });
    // o que saiu da escolha vira o mais parecido que ficou
    const toy = (eyes: string, shape: string) => parseMascot(`mod:vinil.${eyes}.nenhum.preto.nenhum.marrom.nenhuma.nenhuma.nenhum.nenhum.clara.nenhum.nenhum.${shape}`);
    expect(toy("risonho", "hibisco")).toMatchObject({ body: "vinil", eyes: "azul", look: "feliz", shape: "seixo" });
    expect(toy("bravo", "longboard")).toMatchObject({ look: "serio", shape: "longboard" });
    expect(toy("pilula", "sol")).toMatchObject({ look: "natural", shape: "seixo" });
  });

  it("a esfera e as formas antigas viram o mascote mais simples", () => {
    for (const icon of ["form:orb", "form:capsule", "qualquer"]) expect(iconArt(icon)).toBe(PLAIN_MASCOT);
    expect(serializeMascot(parseMascot(PLAIN_MASCOT))).toBe(PLAIN_MASCOT);
  });

  it("o sorteio só usa peças que existem", () => {
    let seed = 7;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const looks = Array.from({ length: 200 }, () => randomMascot(random));
    for (const { spec } of looks) expect(parseMascot(serializeMascot(spec))).toEqual(spec);
    expect(new Set(looks.map((l) => serializeMascot(l.spec))).size).toBeGreaterThan(190);
  });

  it("a escolha tem só os originais e a montagem, e abre onde o mascote atual está", () => {
    const open = (art: string) => renderToStaticMarkup(<MascotPicker art={art} color="auto" label="Mascote" onChange={() => {}} onColor={() => {}} />);
    const original = open("WEB");
    expect(original.match(/class="cx-mascot-tile"/g)).toHaveLength(ART_AGENTS.length);
    expect(original).toMatch(/aria-checked="true"[^>]*class="cx-mascot-tile"/);
    expect(original).not.toMatch(/Turma|Temas/);
    const own = open(PLAIN_MASCOT);
    expect(own).toContain('aria-label="Formato"');
    for (const spec of [own, open("mod:ouro.azul.redondo.preto.nenhum.marrom.retas.sorriso.nenhum.nenhum")]) {
      // as mesmas opções para qualquer mascote: a grade não muda de tamanho com a escolha
      const [, shapes, finishes] = spec.match(/aria-label="Formato"(.*?)aria-label="Cor do agente".*?aria-label="Acabamento"(.*)$/s)!;
      expect(shapes!.match(/cx-mascot-tile__label/g)).toHaveLength(3);
      expect(finishes!.match(/cx-mascot-tile__label/g)).toHaveLength(9);
      expect(finishes).not.toContain(">Cor do agente<");
    }
  });

  it("toda opção de uma lista agrupada está em exatamente um grupo", () => {
    for (const [key, sets] of Object.entries(SETS)) {
      const options: string[] = MASCOT_PARTS.find((p) => p.key === key)!.options.map(([id]) => id);
      // "cor" é o metal na cor da marca de perfis antigos: aparece como Metal, não como opção
      expect(sets.flatMap(([, ids]) => ids).sort(), key).toEqual(options.filter((id) => id !== "cor").sort());
      for (const [label, ids] of sets) expect(ids.length, `${key}: ${label}`).toBeLessThanOrEqual(7);
    }
  });

  it("sem WebGL2, o desenho reserva cobre toda peça e nunca usa cor inválida", () => {
    for (const part of MASCOT_PARTS) {
      for (const [id] of part.options) {
        const html = renderToStaticMarkup(<ModularMascot spec={{ ...parseMascot(PLAIN_MASCOT), [part.key]: id }} hex="#2455d6" uid="t" />);
        expect(html, `${part.key}=${id}`).not.toMatch(/NaN|undefined/);
      }
    }
  });

  it("descreve as ferramentas", () => {
    expect(toolsLabel([])).toBe("Só conversa");
    expect(toolsLabel(["DESKTOP", "FILE"])).toBe("Arquivos · Desktop");
  });
});
