// Mascotes além dos seis agentes do app: os renders prontos e o mascote montável.
// Cada escolha vira um pedaço do texto "mod:..." guardado no perfil do agente ou na personalização;
// o desenho é 3D de verdade, gerado por código em lib/m3d (o SVG fica só para máquinas sem WebGL2).

export const MASCOT_RENDERS = [
  { id: "PROGRAMADOR", label: "Programador", file: "Codigo" },
  { id: "SURFISTA", label: "Surfista", file: "Surfista" },
  { id: "DETETIVE", label: "Detetive", file: "Detetive" },
  { id: "LEITOR", label: "Leitor", file: "Leitor" },
] as const;

export function mascotRender(id: string) {
  const found = MASCOT_RENDERS.find((m) => m.id === id);
  if (!found) return null;
  const stem = `./agents/CreativeAIx_Mascote_${found.file}`;
  return { ...found, asset: `${stem}.png`, thumb: `${stem}@sm.png` };
}

type Option = readonly [id: string, label: string];

export const MASCOT_PARTS = [
  { key: "body", label: "Corpo", options: [["prata", "Prata"], ["cor", "Cor do agente"], ["ouro", "Ouro"], ["fosco", "Fosco"],
    ["holografico", "Holográfico"], ["galaxia", "Galáxia"]] },
  { key: "eyes", label: "Olhos", options: [["azul", "Azuis"], ["verde", "Verdes"], ["castanho", "Castanhos"], ["cinza", "Cinza"]] },
  { key: "glasses", label: "Óculos", options: [["nenhum", "Sem óculos"], ["quadrado", "Quadrado"], ["fino", "Fino"], ["redondo", "Redondo"],
    ["esportivo", "Esportivo"], ["pixel", "Pixel"], ["monoculo", "Monóculo"], ["estrela", "Estrela"], ["coracao", "Coração"]] },
  { key: "frame", label: "Cor dos óculos", options: [["preto", "Preta"], ["ouro", "Dourada"], ["vermelho", "Vermelha"],
    ["azul", "Azul"], ["branco", "Branca"]] },
  { key: "hat", label: "Na cabeça", options: [["nenhum", "Nada"], ["fedora", "Fedora"], ["bone", "Boné"], ["viseira", "Viseira"],
    ["gorro", "Gorro"], ["fones", "Fones"], ["topete", "Topete"], ["cowboy", "Cowboy"], ["mago", "Mago"], ["coroa", "Coroa"],
    ["astronauta", "Astronauta"], ["antena", "Antena"], ["boina", "Boina"], ["formatura", "Formatura"], ["flores", "Flores"]] },
  { key: "hatColor", label: "Cor do chapéu ou cabelo", options: [["marrom", "Marrom"], ["preto", "Preto"], ["azul", "Azul"],
    ["verde", "Verde"], ["vermelho", "Vermelho"], ["roxo", "Roxo"]] },
  { key: "brows", label: "Sobrancelha", options: [["nenhuma", "Sem"], ["retas", "Retas"], ["arqueadas", "Arqueadas"],
    ["franzidas", "Franzidas"], ["levantadas", "Levantadas"]] },
  { key: "mouth", label: "Boca", options: [["sorriso", "Sorriso"], ["canto", "De canto"], ["neutra", "Séria"],
    ["aberta", "Rindo"], ["surpresa", "Surpresa"]] },
  { key: "outfit", label: "Roupa", options: [["nenhum", "Sem"], ["gravata", "Gravata"], ["borboleta", "Borboleta"],
    ["cachecol", "Cachecol"], ["moletom", "Moletom"], ["terno", "Terno"], ["capa", "Capa"], ["medalha", "Medalha"]] },
  { key: "accessory", label: "Acessório", options: [["nenhum", "Nenhum"], ["lapis", "Lápis"], ["livro", "Livro"],
    ["prancha", "Prancha"], ["skate", "Skate"], ["cafe", "Café"], ["lupa", "Lupa"], ["notebook", "Notebook"],
    ["foguete", "Foguete"], ["balao", "Balão"], ["grafico", "Gráfico"], ["tablet", "Tablet"], ["paleta", "Paleta"],
    ["lampada", "Ideia"], ["violao", "Violão"]] },
  { key: "lens", label: "Lentes", options: [["clara", "Transparentes"], ["fume", "Escuras"], ["azul", "Azuladas"],
    ["vermelha", "Vermelhas espelhadas"], ["espelhada", "Espelhadas"]] },
  // peças novas entram no fim: o texto salvo é lido por posição
  { key: "face", label: "Traço do rosto", options: [["nenhum", "Nenhum"], ["bochechas", "Bochechas"], ["sardas", "Sardas"],
    ["cilios", "Cílios"], ["bigode", "Bigode"]] },
  { key: "pet", label: "Companhia", options: [["nenhum", "Nenhuma"], ["drone", "Drone"], ["gatinho", "Gatinho"],
    ["passarinho", "Passarinho"], ["orbita", "Órbita"]] },
] as const satisfies ReadonlyArray<{ key: string; label: string; options: readonly Option[] }>;

export type MascotPartKey = (typeof MASCOT_PARTS)[number]["key"];
export type MascotSpec = Record<MascotPartKey, string>;

export const DEFAULT_MASCOT: Readonly<MascotSpec> = {
  body: "prata", eyes: "azul", glasses: "quadrado", frame: "preto", hat: "nenhum",
  hatColor: "marrom", brows: "retas", mouth: "sorriso", outfit: "nenhum", accessory: "nenhum", lens: "clara",
  face: "nenhum", pet: "nenhum",
};

const make = (patch: Partial<MascotSpec>): MascotSpec => ({ ...DEFAULT_MASCOT, ...patch });

/** Os personagens do app, montados a partir das imagens de referência com as mesmas peças do editor. */
export const CHARACTERS = {
  MAESTRO: make({ eyes: "cinza", hat: "fedora", brows: "nenhuma", mouth: "canto", lens: "clara" }),
  CODE: make({ brows: "franzidas", mouth: "canto", accessory: "lapis", lens: "azul" }),
  WEB: make({ glasses: "esportivo", hat: "topete", hatColor: "preto", brows: "franzidas", mouth: "canto",
    accessory: "prancha", lens: "vermelha" }),
  FILE: make({ eyes: "verde", glasses: "fino", hat: "viseira", hatColor: "verde", brows: "nenhuma", mouth: "neutra", accessory: "livro" }),
  DATA: make({ glasses: "redondo", frame: "ouro", brows: "nenhuma", accessory: "grafico", lens: "azul" }),
  DESKTOP: make({ eyes: "castanho", glasses: "nenhum", hat: "fones", hatColor: "preto", brows: "nenhuma", accessory: "notebook" }),
  DETETIVE: make({ eyes: "cinza", hat: "fedora", mouth: "canto", accessory: "lupa" }),
  EXTCODE: make({ eyes: "verde", glasses: "pixel", frame: "branco", hat: "gorro", hatColor: "preto", mouth: "canto", accessory: "notebook" }),
} satisfies Readonly<Record<string, MascotSpec>>;

/** Nomes antigos dos renders, guardados em perfis já salvos. */
const SAME_AS: Readonly<Record<string, string>> = { PROGRAMADOR: "CODE", SURFISTA: "WEB", LEITOR: "FILE" };
export const characterId = (art: string): string => SAME_AS[art] ?? art;

/** Peças do desenho 3D pedido; null quando não é 3D (arte clássica ou agente sem personagem). */
export function characterFor(art: string, agentId: string): MascotSpec | null {
  if (isModular(art)) return parseMascot(art);
  const id = characterId(art || agentId);
  return Object.prototype.hasOwnProperty.call(CHARACTERS, id) ? CHARACTERS[id as keyof typeof CHARACTERS] : null;
}

/** Imagem parada de cada personagem, para máquinas sem WebGL2. */
export function fallbackRender(art: string, agentId: string) {
  const id = characterId(art || agentId);
  const render = { MAESTRO: "DETETIVE", CODE: "PROGRAMADOR", WEB: "SURFISTA", FILE: "LEITOR", DETETIVE: "DETETIVE" }[id];
  return render ? mascotRender(render) : null;
}

/** Pontos de partida do editor: os personagens do app e outros tipos. */
export const MASCOT_PRESETS: ReadonlyArray<{ id: string; label: string; spec: MascotSpec }> = [
  { id: "maestro", label: "Maestro", spec: CHARACTERS.MAESTRO },
  { id: "programador", label: "Programador", spec: CHARACTERS.CODE },
  { id: "surfista", label: "Surfista", spec: CHARACTERS.WEB },
  { id: "leitor", label: "Leitor", spec: CHARACTERS.FILE },
  { id: "detetive", label: "Detetive", spec: CHARACTERS.DETETIVE },
  { id: "skatista", label: "Skatista", spec: make({ eyes: "castanho", glasses: "nenhum", hat: "bone", hatColor: "vermelho", mouth: "aberta", outfit: "moletom", accessory: "skate" }) },
  { id: "executivo", label: "Executivo", spec: make({ frame: "ouro", brows: "arqueadas", outfit: "terno", accessory: "cafe" }) },
  { id: "mago", label: "Mago", spec: make({ body: "cor", glasses: "redondo", frame: "ouro", hat: "mago", hatColor: "roxo", brows: "levantadas", accessory: "foguete" }) },
  { id: "festivo", label: "Festivo", spec: make({ glasses: "pixel", hat: "coroa", mouth: "aberta", outfit: "borboleta", accessory: "balao", lens: "fume" }) },
  { id: "astronauta", label: "Astronauta", spec: make({ glasses: "nenhum", hat: "astronauta", mouth: "aberta", face: "bochechas", pet: "drone" }) },
  { id: "holo", label: "Holo", spec: make({ body: "holografico", glasses: "esportivo", frame: "branco", hat: "antena", hatColor: "azul", lens: "espelhada", pet: "orbita" }) },
  { id: "estelar", label: "Estelar", spec: make({ body: "galaxia", glasses: "estrela", frame: "ouro", hat: "mago", hatColor: "azul", brows: "nenhuma" }) },
  { id: "artista", label: "Artista", spec: make({ eyes: "castanho", glasses: "redondo", frame: "ouro", hat: "boina", hatColor: "vermelho", face: "bigode", accessory: "paleta", outfit: "cachecol" }) },
  { id: "jardim", label: "Jardim", spec: make({ eyes: "verde", glasses: "nenhum", hat: "flores", brows: "nenhuma", face: "cilios", pet: "gatinho" }) },
  { id: "formando", label: "Formando", spec: make({ glasses: "fino", hat: "formatura", hatColor: "preto", outfit: "medalha", face: "sardas", pet: "passarinho" }) },
];

const PREFIX = "mod:";
/** Mesmo formato que o núcleo aceita (app/core/agent_profiles.py). */
export const MODULAR_PATTERN = /^mod:[a-z]{2,12}(\.[a-z]{2,12}){9,12}$/;   // 10 ou 11 peças (antigos) ou 13

export function isModular(art: string): boolean {
  return MODULAR_PATTERN.test(art);
}

export function serializeMascot(spec: MascotSpec): string {
  return PREFIX + MASCOT_PARTS.map((p) => spec[p.key]).join(".");
}

/** Peça desconhecida volta ao padrão: um perfil antigo nunca quebra o desenho. */
export function parseMascot(art: string): MascotSpec {
  const values = art.startsWith(PREFIX) ? art.slice(PREFIX.length).split(".") : [];
  const spec = { ...DEFAULT_MASCOT };
  MASCOT_PARTS.forEach((part, i) => {
    const value = values[i];
    if (value && part.options.some(([id]) => id === value)) spec[part.key] = value;
  });
  return spec;
}
