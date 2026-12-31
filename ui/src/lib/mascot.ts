// Mascotes além dos seis agentes do app: os renders prontos e o mascote montável.
// Cada escolha vira um pedaço do texto "mod:..." guardado no perfil do agente ou na personalização;
// o desenho é 3D de verdade, gerado por código em lib/m3d (o SVG fica só para máquinas sem WebGL2).

import type { AgentColorId } from "./agentCustomization";

type Option = readonly [id: string, label: string];

export const MASCOT_PARTS = [
  { key: "body", label: "Acabamento", options: [["prata", "Normal"], ["vinil", "Vinil"]] },
  { key: "eyes", label: "Cor dos olhos", options: [["azul", "Azuis"], ["verde", "Verdes"], ["castanho", "Castanhos"], ["cinza", "Cinza"]] },
  { key: "glasses", label: "Óculos", options: [["nenhum", "Sem óculos"], ["quadrado", "Quadrado"], ["fino", "Fino"], ["redondo", "Redondo"],
    ["esportivo", "Esportivo"], ["pixel", "Pixel"], ["monoculo", "Monóculo"], ["estrela", "Estrela"], ["coracao", "Coração"],
    ["retro", "Retrô"], ["oval", "Oval"]] },
  { key: "frame", label: "Cor da armação", options: [["preto", "Preta"], ["ouro", "Dourada"], ["vermelho", "Vermelha"],
    ["azul", "Azul"], ["branco", "Branca"], ["tartaruga", "Tartaruga"], ["lima", "Lima"]] },
  { key: "hat", label: "Na cabeça", options: [["nenhum", "Nada"], ["fedora", "Fedora"], ["bone", "Boné"], ["viseira", "Viseira"],
    ["gorro", "Gorro"], ["fones", "Fones"], ["topete", "Topete"], ["cowboy", "Cowboy"], ["mago", "Mago"], ["coroa", "Coroa"],
    ["astronauta", "Astronauta"], ["antena", "Antena"], ["boina", "Boina"], ["formatura", "Formatura"], ["flores", "Flores"],
    ["bucket", "Bucket"], ["virado", "Boné virado"], ["touca", "Touca curta"], ["bandana", "Bandana"], ["hibisco", "Hibisco"],
    ["palmeira", "Coqueiro"]] },
  { key: "hatColor", label: "Cor do chapéu ou cabelo", options: [["marrom", "Marrom"], ["preto", "Preto"], ["azul", "Azul"],
    ["verde", "Verde"], ["vermelho", "Vermelho"], ["roxo", "Roxo"], ["creme", "Creme"], ["laranja", "Laranja"], ["rosa", "Rosa"],
    ["ceu", "Céu"], ["lima", "Lima"]] },
  { key: "brows", label: "Sobrancelha", options: [["nenhuma", "Sem"], ["retas", "Retas"], ["arqueadas", "Arqueadas"],
    ["franzidas", "Franzidas"], ["levantadas", "Levantadas"]] },
  { key: "mouth", label: "Boca", options: [["sorriso", "Sorriso"], ["canto", "De canto"], ["neutra", "Séria"],
    ["aberta", "Rindo"], ["surpresa", "Surpresa"], ["nenhuma", "Sem boca"]] },
  { key: "outfit", label: "Roupa", options: [["nenhum", "Sem"], ["gravata", "Gravata"], ["borboleta", "Borboleta"],
    ["cachecol", "Cachecol"], ["moletom", "Moletom"], ["terno", "Terno"], ["capa", "Capa"], ["medalha", "Medalha"],
    ["corrente", "Corrente"], ["conchas", "Conchas"], ["havaiano", "Havaiano"], ["pochete", "Pochete"]] },
  { key: "accessory", label: "Acessório", options: [["nenhum", "Nenhum"], ["lapis", "Lápis"], ["livro", "Livro"],
    ["prancha", "Prancha"], ["skate", "Skate"], ["cafe", "Café"], ["lupa", "Lupa"], ["notebook", "Notebook"],
    ["foguete", "Foguete"], ["balao", "Balão"], ["grafico", "Gráfico"], ["tablet", "Tablet"], ["paleta", "Paleta"],
    ["lampada", "Ideia"], ["violao", "Violão"], ["radio", "Boombox"], ["fita", "Fita K7"], ["spray", "Spray"], ["coco", "Coco"],
    ["mesa", "Mesa digital"], ["blocos", "Blocos"]] },
  { key: "lens", label: "Lentes", options: [["clara", "Transparentes"], ["fume", "Escuras"], ["azul", "Azuladas"],
    ["vermelha", "Vermelhas espelhadas"], ["espelhada", "Espelhadas"]] },
  // peças novas entram no fim: o texto salvo é lido por posição
  { key: "face", label: "Detalhe", options: [["nenhum", "Nenhum"], ["bochechas", "Bochechas"], ["sardas", "Sardas"],
    ["cilios", "Cílios"], ["bigode", "Bigode"], ["zinco", "Zinco"], ["curativo", "Curativo"]] },
  { key: "pet", label: "Companhia", options: [["nenhum", "Nenhuma"], ["drone", "Drone"], ["gatinho", "Gatinho"],
    ["passarinho", "Passarinho"], ["orbita", "Órbita"]] },
  // "classico" é a cabeça redonda dos originais
  { key: "shape", label: "Formato", options: [["classico", "Original"], ["seixo", "Seixo"], ["longboard", "Longboard"]] },
  // o mesmo olho em toda opção: muda só a pálpebra. "natural" acompanha a sobrancelha e a boca, como nos originais
  { key: "look", label: "Olhar", options: [["natural", "Natural"], ["atento", "Atento"], ["relaxado", "Relaxado"], ["feliz", "Feliz"],
    ["serio", "Sério"]] },
] as const satisfies ReadonlyArray<{ key: string; label: string; options: readonly Option[] }>;

export type MascotPartKey = (typeof MASCOT_PARTS)[number]["key"];
export type MascotSpec = Record<MascotPartKey, string>;

export const DEFAULT_MASCOT: Readonly<MascotSpec> = {
  body: "prata", eyes: "azul", glasses: "quadrado", frame: "preto", hat: "nenhum",
  hatColor: "marrom", brows: "retas", mouth: "sorriso", outfit: "nenhum", accessory: "nenhum", lens: "clara",
  face: "nenhum", pet: "nenhum", shape: "classico", look: "natural",
};

const make = (patch: Partial<MascotSpec>): MascotSpec => ({ ...DEFAULT_MASCOT, ...patch });

/** Os personagens do app, montados a partir das imagens de referência com as mesmas peças do editor. */
export const CHARACTERS = {
  MAESTRO: make({ hat: "fedora", hatColor: "preto", brows: "franzidas", mouth: "canto", accessory: "blocos" }),
  CODE: make({ hat: "gorro", hatColor: "preto", brows: "franzidas", mouth: "canto", accessory: "tablet" }),
  WEB: make({ eyes: "castanho", glasses: "esportivo", hat: "topete", brows: "franzidas", accessory: "prancha", lens: "vermelha" }),
  DESIGNER: make({ glasses: "redondo", hat: "boina", hatColor: "azul", brows: "arqueadas", mouth: "aberta", accessory: "mesa" }),
  FILE: make({ eyes: "verde", glasses: "fino", hat: "viseira", hatColor: "verde", mouth: "neutra", accessory: "livro" }),
  DATA: make({ glasses: "redondo", frame: "ouro", brows: "arqueadas", accessory: "grafico", lens: "azul" }),
  DESKTOP: make({ eyes: "castanho", glasses: "nenhum", hat: "fones", hatColor: "preto", accessory: "notebook" }),
  DETETIVE: make({ eyes: "cinza", hat: "fedora", brows: "franzidas", mouth: "canto", accessory: "lupa" }),
  EXTCODE: make({ eyes: "verde", glasses: "pixel", frame: "branco", hat: "gorro", hatColor: "preto", mouth: "canto", accessory: "notebook" }),
} satisfies Readonly<Record<string, MascotSpec>>;

/** Nomes que saíram da escolha, guardados em perfis já salvos. */
const SAME_AS: Readonly<Record<string, string>> = { PROGRAMADOR: "CODE", SURFISTA: "WEB", LEITOR: "FILE", CLASSICO: "MAESTRO" };
export const characterId = (art: string): string => SAME_AS[art] ?? art;

/** Peças do desenho 3D pedido; null quando o agente não tem personagem. */
export function characterFor(art: string, agentId: string): MascotSpec | null {
  if (isModular(art)) return parseMascot(art);
  const id = characterId(art || agentId);
  return Object.prototype.hasOwnProperty.call(CHARACTERS, id) ? CHARACTERS[id as keyof typeof CHARACTERS] : null;
}

/** Imagem parada de cada personagem, para máquinas sem WebGL2: as artes que serviram de referência ao 3D. */
const RENDERS: Readonly<Record<string, string>> = { MAESTRO: "Maestro", CODE: "Codigo", WEB: "Surfista", DESIGNER: "Designer",
  FILE: "Leitor", DETETIVE: "Detetive" };
export function mascotRender(id: string): { asset: string; thumb: string } | null {
  const file = RENDERS[characterId(id)];
  return file ? { asset: `./agents/CreativeAIx_Mascote_${file}.png`, thumb: `./agents/CreativeAIx_Mascote_${file}@sm.png` } : null;
}

/** Sorteia um mascote montado: todo formato e acabamento pode sair, e os enfeites aparecem só às vezes. */
export function randomMascot(random: () => number = Math.random): { spec: MascotSpec; color: AgentColorId } {
  const pick = <T,>(list: readonly T[]): T => list[Math.floor(random() * list.length)]!;
  const maybe = (chance: number, list: readonly string[], without = "nenhum") => (random() < chance ? pick(list) : without);
  const hat = maybe(0.65, ["bucket", "virado", "touca", "bandana", "hibisco", "palmeira", "fones", "bone", "viseira"]);
  return {
    color: pick(["cobalt", "orange", "emerald", "pink", "amber", "violet", "crimson", "teal", "sky", "coral", "indigo", "mint"]),
    spec: make({
      shape: pick(["classico", "seixo", "longboard"]),
      body: pick(["prata", "vinil"]),
      eyes: pick(["azul", "verde", "castanho", "cinza"]),
      look: pick(["natural", "natural", "atento", "relaxado", "feliz", "serio"]),
      brows: pick(["retas", "arqueadas", "franzidas", "levantadas"]),
      mouth: pick(["sorriso", "sorriso", "canto", "canto", "aberta", "neutra"]),
      hat, hatColor: hat === "palmeira" ? "verde" : pick(["creme", "laranja", "rosa", "ceu", "lima", "preto", "azul"]),
      glasses: maybe(0.3, ["retro", "oval", "redondo", "esportivo"]),
      frame: pick(["preto", "tartaruga", "branco", "lima"]), lens: pick(["fume", "vermelha", "azul", "espelhada"]),
      face: maybe(0.25, ["zinco", "curativo", "bochechas", "sardas"]),
      outfit: maybe(0.35, ["corrente", "conchas", "havaiano", "pochete"]),
      accessory: maybe(0.4, ["prancha", "skate", "radio", "fita", "spray", "coco", "violao", "cafe"]),
    }),
  };
}

/** O mais simples, sem nenhum acessório. Quem usava a esfera ou uma das silhuetas antigas fica com ele, na mesma
 *  cor (o mesmo texto está em app/core/agent_profiles.py). */
export const PLAIN_MASCOT = "mod:vinil.azul.nenhum.preto.nenhum.marrom.nenhuma.sorriso.nenhum.nenhum.clara.nenhum.nenhum.seixo.natural";

const PREFIX = "mod:";
/** Mesmo formato que o núcleo aceita (app/core/agent_profiles.py). */
export const MODULAR_PATTERN = /^mod:[a-z]{2,12}(\.[a-z]{2,12}){9,14}$/;   // de 10 peças (antigos) a 15

export function isModular(art: string): boolean {
  return MODULAR_PATTERN.test(art);
}

export function serializeMascot(spec: MascotSpec): string {
  return PREFIX + MASCOT_PARTS.map((p) => spec[p.key]).join(".");
}

/** O que saiu da escolha vira o mais parecido que ficou: os outros acabamentos, silhuetas e olhos de traço simples. */
const RETIRED_BODY: Readonly<Record<string, string>> = { cor: "prata", ouro: "prata", holografico: "prata", galaxia: "prata",
  fosco: "prata", listras: "vinil", xadrez: "vinil", tiedye: "vinil" };
const RETIRED: Readonly<Record<string, Partial<MascotSpec>>> = {
  gota: { shape: "seixo" }, onda: { shape: "seixo" }, parafina: { shape: "seixo" }, hibisco: { shape: "seixo" }, sol: { shape: "seixo" },
  risonho: { look: "feliz" }, maresia: { look: "relaxado" }, bravo: { look: "serio" },
};

/** Peça desconhecida volta ao padrão: um perfil antigo nunca quebra o desenho. */
export function parseMascot(art: string): MascotSpec {
  const values = art.startsWith(PREFIX) ? art.slice(PREFIX.length).split(".") : [];
  const spec = { ...DEFAULT_MASCOT };
  MASCOT_PARTS.forEach((part, i) => {
    const value = values[i];
    if (value && part.options.some(([id]) => id === value)) spec[part.key] = value;
    else if (value && part.key === "body") spec.body = RETIRED_BODY[value] ?? spec.body;
    else if (value && (part.key === "shape" || part.key === "eyes")) Object.assign(spec, RETIRED[value]);
  });
  return spec;
}
