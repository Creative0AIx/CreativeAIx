// Monta o mascote 3D a partir das peças escolhidas. Unidades: a cabeça redonda tem raio 1 na origem, e as peças são
// desenhadas para ela; shape.ts leva cada uma para a silhueta escolhida.
// O rosto (olhos, pálpebras e boca) é desenhado pelo shader na própria pele. Óculos e sobrancelhas em relevo estão em
// eyewear.ts, chapéus de feltro, gorro, boina e cabelo em headwear.ts, e as peças de praia e de rua em surfwear.ts.
import type { MascotSpec } from "../mascot";
import { circle, ellipsoid, lathe, plate, rim, roundedBox, roundedRect, sphere, star, surface, tube, type Mesh } from "./geometry";
import { add, compose, cross, mul, multiply, normalize, type Mat4, type Transform, type Vec3 } from "./math";
import { CURSOR, hex, solid, type Group, type Material, type Put, type TextureName } from "./kit";
import { brows, FRAME, glasses, lensX, lensY } from "./eyewear";
import { beanie, beret, fedora, hair } from "./headwear";
import { shapeOf } from "./shape";
import { beachHat, beachWear, streetProp } from "./surfwear";

export { FRAME, hex };
export type { Group, Material, TextureName };

export interface Part {
  mesh: Mesh;
  mat: Material;
  matrix: Mat4;
  group: Group;
  name: string;
}

/** O que o shader precisa para desenhar o rosto. */
export interface Face {
  iris: Vec3;                      // sRGB
  mouth: number;                   // 0 sem, 1 sorriso, 2 de canto, 3 séria, 4 rindo, 5 surpresa
  trait: number;                   // 0 sem, 1 bochechas, 2 sardas, 3 cílios, 4 zinco, 5 curativo
  eyeX: number;                    // distância de cada olho ao centro
  eyeY: number;
  eyeSize: number;
}

export interface Scene {
  parts: Part[];
  face: Face;
  /** Caixa que a câmera precisa enquadrar (sem a sombra). */
  min: Vec3;
  max: Vec3;
  /** Abertura natural das pálpebras (0 fechado, 1 bem aberto) e inclinação delas. */
  restOpen: number;
  /** 0..1: quanto a pálpebra de baixo já sobe em repouso. */
  restSmile: number;
  restGaze: [number, number];
  lidTilt: number;
  /** Quanto a câmera olha de cima, em radianos. */
  tilt: number;
}

const SILVER = "#a5a6ab";
/** Valor escolhido ou o padrão da peça: um nome desconhecido nunca quebra o desenho. */
const pick = <V,>(table: { readonly [key: string]: V }, key: string, fallback: V): V => table[key] ?? fallback;
const IRIS: Record<string, string> = { azul: "#1684e6", verde: "#3f8a2e", castanho: "#7a4a1e", cinza: "#515a68" };
const MOUTHS: Record<string, number> = { nenhuma: 0, sorriso: 1, canto: 2, neutra: 3, aberta: 4, surpresa: 5 };
const TRAITS: Record<string, number> = { bochechas: 1, sardas: 2, cilios: 3, zinco: 4, curativo: 5 };
/** Olhares: o mesmo olho com a pálpebra em outra posição. "natural" não está aqui: sai da sobrancelha e da boca. */
const LOOKS: Record<string, { open: number; tilt?: number; smile?: number }> = {
  atento: { open: 0.95 }, relaxado: { open: 0.34 }, feliz: { open: 0.74, smile: 0.85 }, serio: { open: 0.5, tilt: 0.62 },
};
/** Acabamentos com cor própria: a cor do agente não passa por cima. */
const FINISHES: Record<string, Material> = {
  ouro: { color: hex("#e0ae48"), metal: 1, rough: 0.3 },
  holografico: { color: hex("#cfd6e4"), metal: 0.85, rough: 0.3, finish: "holo" },
  galaxia: { color: hex("#2a1a5e"), metal: 0.35, rough: 0.34, finish: "galaxy" },
};
/** Acabamentos de brinquedo de vinil: duas cores tiradas da cor do agente. */
const TOYS: Record<string, NonNullable<Material["finish"]>> = { vinil: "vinyl", listras: "stripes", xadrez: "checker", tiedye: "tiedye" };
const BRAND = "#2455d6";
export const CLOTH: Record<string, string> = { marrom: "#5b3a28", preto: "#232226", azul: "#1f45a0", verde: "#23a04a",
  vermelho: "#b23230", roxo: "#66399f", creme: "#e9dfc4", laranja: "#e2692c", rosa: "#e8508c", ceu: "#4aa6dc", lima: "#b4e019" };
/** Raio e altura da boca de cada chapéu; os que faltam sentam como o boné. */
const SEAT: Record<string, readonly [number, number]> = { fedora: [0.8, 0.5], cowboy: [0.78, 0.62], mago: [0.8, 0.62], coroa: [0.56, 0.86],
  boina: [0.72, 0.72], flores: [0.74, 0.62], viseira: [0.84, 0.58], topete: [0.8, 0.62], bucket: [0.86, 0.5] };

const BODY_Y = 0.97;
/** Ponto da superfície da cabeça redonda à frente, em (x, y), a uma distância `r` do centro. */
const skin = (x: number, y: number, r = 1): Vec3 => [x, y, Math.sqrt(Math.max(0.02, r * r - x * x - (y / BODY_Y) ** 2))];

type Bounds = { min: Vec3; max: Vec3 };
type Piece = Bounds & { parts: readonly Part[] };

/** Peças já modeladas. Trocar os óculos refaz só os óculos: corpo, chapéu e objeto continuam os mesmos, aqui e na placa de vídeo. */
const pieces = new Map<string, Piece>();
const KEPT = 96;
let forget: (parts: readonly Part[]) => void = () => {};
/** Avisa quando uma peça sai do cache, para quem guarda a cópia dela na placa de vídeo. */
export const onPieceForgotten = (listener: typeof forget): void => void (forget = listener);

function piece(key: string, build: (put: Put) => void): Piece {
  const found = pieces.get(key);
  if (found) {
    pieces.delete(key);
    pieces.set(key, found);                            // a usada agora vai para o fim da fila
    return found;
  }
  const parts: Part[] = [];
  build((name, mesh, mat, at = {}, group = "head") =>
    parts.push({ name, mesh, mat, group, matrix: at instanceof Float32Array ? at : compose(at) }));
  const made = { parts, ...measure(parts) };
  pieces.set(key, made);
  if (pieces.size > KEPT) {
    const [oldest, old] = pieces.entries().next().value!;
    pieces.delete(oldest);
    forget(old.parts);
  }
  return made;
}

/** `badge`: o selo da marca na bochecha, que as miniaturas de rosto dispensam. */
export function buildScene(spec: MascotSpec, tint: string | null, badge = true): Scene {
  const shape = shapeOf(spec.shape);
  /** Funções que põem a peça no corpo: a que senta no alto, a que se apoia na ponta e a que veste. Na cabeça redonda, tudo fica onde está. */
  const fit = (put: Put) => {
    const under = (base: Transform): Put => (name, mesh, mat, at = {}, group) =>
      put(name, mesh, mat, multiply(compose(base), at instanceof Float32Array ? at : compose(at)), group);
    const wear: Put = (name, mesh, mat, at = {}, group) =>
      put(name, shape.drape(mesh, at instanceof Float32Array ? at : compose(at)), mat, {}, group);
    return shape.round ? { put, sit: put, tip: put, wear: put, hug: put } : {
      put, wear, sit: under({ ...shape.hat(...pick(SEAT, spec.hat, [0.84, 0.52] as const)), rot: [-0.05, 0, -0.1] }),
      tip: under({ at: [0, shape.top - 0.95 * 0.8, 0], scale: 0.8 }), hug: under({ scale: shape.hug }),
    };
  };

  const own = FINISHES[spec.body];
  const toy = TOYS[spec.body];
  const main = hex(tint ?? BRAND);
  const body: Material = own ? { ...own, kind: "skin" }
    : toy ? { color: main, second: partner(main), metal: 0, rough: 0.24, kind: "skin", finish: toy }
    : spec.body === "fosco" ? { color: hex(tint ?? "#d3d6dd"), metal: 0, rough: 0.78, kind: "skin" }
      : tint ? { color: hex(tint), metal: 0.72, rough: 0.45, kind: "skin" }
        : { color: hex(SILVER), metal: 0.76, rough: 0.45, kind: "skin" };
  // o vinil deixa passar um pouco da própria cor para o chão
  const floor: Material = { color: toy ? body.second!.map((c) => c * 0.55) as unknown as Vec3 : [0, 0, 0], opacity: toy ? 0.5 : 0.36, kind: "shadow" };

  const { shape: s, hat: h, accessory: a } = spec;
  const skinned = piece(`corpo ${s}`, (put) => put("corpo", shape.mesh, body));
  const ground = piece("sombra", (put) => put("sombra", plate(circle(1.05, 40), 0), floor,
    { at: [0.02, -1.1, 0.05], rot: [-Math.PI / 2, 0, 0], scale: [1.08, 0.72, 1] }, "floor"));
  const worn = [
    piece(`oculos ${s} ${spec.glasses} ${spec.frame} ${spec.lens}`, (put) => glasses(spec, put, shape)),
    piece(`sobrancelha ${s} ${spec.brows} ${spec.glasses}`, (put) => brows(spec, put, shape)),
    piece(`cabeca ${s} ${h} ${spec.hatColor}`, (put) => {
      const on = fit(put);
      hat(spec, h === "antena" ? on.tip : h === "fones" ? on.wear : h === "astronauta" ? on.hug : on.sit);
      beachHat(h, hex(pick(CLOTH, spec.hatColor, "#5b3a28")), { ...on, shape });
    }),
    piece(`roupa ${s} ${spec.outfit}`, (put) => {
      const { wear } = fit(put);
      outfit(spec.outfit, wear);
      beachWear(spec.outfit, wear);
    }),
    piece(`objeto ${a}`, (put) => { accessory(a, put); streetProp(a, put); }),
    piece(`companhia ${spec.pet}`, (put) => pet(spec.pet, put)),
    ...(spec.face === "bigode" ? [piece(`bigode ${s}`, (put) => mustache(fit(put).wear))] : []),
    ...(badge ? [piece(`selo ${s} ${badgePlace(spec, shape.round)}`, (put) => signature(spec, fit(put).wear, shape.round))] : []),
  ];

  const all = [skinned, ...worn];
  const edge = (side: "min" | "max") => [0, 1, 2].map((k) => Math[side](...all.map((p) => p[side][k]!))) as unknown as Vec3;
  const natural = spec.mouth === "surpresa" || spec.brows === "levantadas" ? 0.92
    : spec.mouth === "canto" || spec.brows === "franzidas" ? (shape.round ? 0.57 : 0.50) : shape.round && spec.brows === "arqueadas" ? 0.52 : 0.62;
  const look = LOOKS[spec.look] ?? { open: natural, tilt: spec.brows === "franzidas" ? 0.42 : 0 };
  return {
    parts: [{ ...skinned.parts[0]!, mat: body }, ...worn.flatMap((p) => p.parts), { ...ground.parts[0]!, mat: floor }],
    min: edge("min"), max: edge("max"),
    face: {
      iris: hex(pick(IRIS, spec.eyes, "#1f72d8")),
      mouth: pick(MOUTHS, spec.mouth, 1),
      trait: pick(TRAITS, spec.face, 0),
      eyeX: spec.glasses !== "nenhum" ? lensX(shape) - (shape.round ? 0.045 : 0) : shape.round ? 0.42 : 0.362,
      eyeY: lensY(spec),
      eyeSize: shape.round ? 1.07 : 0.98,
    },
    // pálpebra a meio: é o olhar confiante das referências
    restOpen: look.open,
    restSmile: look.smile ?? 0,
    restGaze: a === "livro" ? [0, -0.25] : [0, 0],
    lidTilt: look.tilt ?? 0,
    tilt: shape.round ? 0.015 : 0.09,
  };
}

/** A segunda cor do vinil: a vizinha mais viva no círculo cromático (vermelho puxa laranja, azul puxa roxo). */
export function partner(color: Vec3): Vec3 {
  const high = Math.max(...color), low = Math.min(...color), span = high - low;
  if (span < 0.13) return high > 0.6 ? hex("#e8c98f") : hex("#4a78ff");       // neutro: areia no claro, cobalto no escuro
  const [r, g, b] = color;
  const hue = 60 * (high === r ? ((g - b) / span + 6) % 6 : high === g ? (b - r) / span + 2 : (r - g) / span + 4);
  const turn = hue < 32 ? 26 : hue < 75 ? -24 : hue < 200 ? -44 : hue < 290 ? 44 : 34;
  const value = Math.max(high, 0.95), chroma = Math.max(span / high, 0.72) * value;
  const channel = (n: number) => {
    const k = (n + (hue + turn + 360) / 60) % 6;
    return value - chroma * Math.max(0, Math.min(k, 4 - k, 1));
  };
  return [channel(5), channel(3), channel(1)];
}

/** Só o que muda o selo de lugar: trocar outra peça não o refaz. */
const lowBadge = (spec: MascotSpec) => ["bochechas", "sardas", "zinco", "curativo"].includes(spec.face);
const badgePlace = (spec: MascotSpec, round: boolean): string =>
  (round ? [spec.accessory === "lapis", lowBadge(spec), spec.accessory === "prancha"]
    : [spec.outfit === "corrente", spec.hat === "nenhum", spec.accessory === "nenhum"]).join();

/** Assinatura do Creative AIx: as quatro janelas da marca e o cursor verde, em relevo na bochecha. */
function signature(spec: MascotSpec, put: Put, round: boolean): void {
  if (!round) {                                        // nas silhuetas, só o cursor: um broche pequeno onde houver pele livre
    if (spec.outfit === "corrente") return;            // já é o pingente
    const spot = spec.hat === "nenhum" ? skin(-0.56, 0.52) : spec.accessory === "nenhum" ? skin(0.66, -0.36) : skin(-0.68, -0.34);
    const out = normalize(spot), side = normalize(cross([0, 1, 0], out)), up = cross(out, side);
    put("cursor", plate(CURSOR, 0.045), { color: hex("#9be01f"), rough: 0.22, metal: 0.1, glow: 0.2 },
      multiply(new Float32Array([...side, 0, ...up, 0, ...out, 0, ...add(spot, mul(out, 0.03)), 1]), compose({ at: [-0.05, 0.08, 0], scale: 1 })));
    return;
  }
  // na bochecha direita: o lápis passa por ali (vai para a outra) e sardas, curativo e afins também moram nela (desce)
  const low = lowBadge(spec);
  const spot = skin((spec.accessory === "lapis" ? -1 : 1) * (low ? 0.48 : 0.565), low ? -0.53 : -0.26, 1);
  const out = normalize(spot), normal = normalize([out[0] * 0.6, out[1] * 0.6, out[2] + 0.35]);    // meio virada para quem olha
  const right = normalize(cross([0, 1, 0], normal));
  const up = cross(normal, right);
  const tangent = multiply(new Float32Array([...right, 0, ...up, 0, ...normal, 0, ...add(spot, mul(out, 0.036)), 1]),
    compose({ rot: [0, 0, 0.08], scale: 1.02 }));
  const pane = plate(roundedRect(0.097, 0.097, 0.005, 2), 0.016);
  for (const [x, y] of [[-0.058, 0.058], [0.058, 0.058], [-0.058, -0.058], [0.058, -0.058]] as const) {
    put("assinatura", pane, { ...solid("#eceef1", 0.4), glow: 0.3 }, multiply(tangent, compose({ at: [x, y, 0] })));
  }
  put("cursor", plate(CURSOR, 0.034), { color: hex("#6fc81a"), rough: 0.3, metal: 0.1, glow: 0.12 },
    multiply(tangent, compose({ at: [0.03, -0.005, 0.035], scale: 0.9 })));
  if (spec.accessory === "prancha") {                  // o mosquetão da cordinha da prancha
    put("mosquetao", tube(roundedRect(0.27, 0.11, 0.054, 6).map(([x, y]) => [x, y, 0] as Vec3), 0.019, { closed: true, seg: 96 }),
      solid("#b9bcc2", 0.28, 0.9), multiply(tangent, compose({ at: [0.03, -0.2, 0.0], rot: [0, 0, 0.14] })));
  }
}

function hat(spec: MascotSpec, put: Put): void {
  const color = pick(CLOTH, spec.hatColor, "#5b3a28");
  // no feltro o preto é grafite: preto puro engole as dobras
  const felt: Material = { color: hex(spec.hatColor === "preto" ? "#262629" : spec.hatColor === "azul" ? "#0a4197" : spec.hatColor === "marrom" ? "#4a2f20" : color), rough: 0.92, kind: "felt" };
  const cloth: Material = { color: hex(color), rough: 0.55 };
  const gold: Material = { color: hex("#dbb14f"), metal: 1, rough: 0.22 };
  const ringAt = (y: number, r: number, thick: number, mat: Material, name = "aro") =>
    put(name, tube(circle(r, 48).map(([x, z]) => [x, y, z] as Vec3), thick, { closed: true, seg: 128 }), mat);

  if (spec.hat === "fedora") {
    fedora(put, felt, spec.hatColor === "preto");
  } else if (spec.hat === "viseira") {
    const top = 0.555, up = { rot: [-0.17, 0, 0] } as const;       // gira em volta da cabeça, sem soltar dela
    put("tiara", tube(Array.from({ length: 33 }, (_, i) => {
      const a = -1.5 + (3 * i) / 32;
      return [0.87 * Math.sin(a), top + 0.035, 0.87 * Math.cos(a)] as Vec3;
    }), 0.042, { seg: 128, flat: 0.6 }), gold, up);
    for (const side of [-1, 1]) {
      put("botao", ellipsoid(0.075, 0.115, 0.115), gold, multiply(compose(up), compose({ at: [side * 0.875, top, 0.06] })));
      put("botao-aro", tube(circle(0.085, 32).map(([y, z]) => [0, y, z] as Vec3), 0.018, { closed: true, seg: 64 }),
        { ...gold, rough: 0.35 }, multiply(compose(up), compose({ at: [side * 0.935, top, 0.06] })));
      put("botao-miolo", sphere(0.055, 24, 16), gold, multiply(compose(up), compose({ at: [side * 0.95, top, 0.06] })));
    }
    put("viseira", lathe([[0.855, 0.57], [0.985, 0.49], [1.09, 0.385], [1.15, 0.27]], 96, { phi: [-1.24, 1.24] }),
      { color: hex(spec.hatColor === "verde" ? "#127a36" : color), rough: 0.04, opacity: 0.9, kind: "acrylic" }, up);
    put("viseira-borda", tube(Array.from({ length: 25 }, (_, i) => {
      const a = -1.24 + (2.48 * i) / 24;
      return [1.152 * Math.sin(a), 0.268, 1.152 * Math.cos(a)] as Vec3;
    }), 0.026, { seg: 128 }), { color: hex(color), rough: 0.12, metal: 0.45, glow: 0.3 }, up);
  } else if (spec.hat === "bone") {
    put("copa", ellipsoid(0.945, 0.66, 0.945, { theta: [0, 1.4] }), cloth, { at: [0, 0.42, -0.02] });
    put("aba", lathe([[0.86, 0.555], [1.08, 0.515], [1.3, 0.455], [1.4, 0.41]], 48, { phi: [-0.82, 0.82] }), cloth);
    ringAt(0.535, 0.925, 0.03, cloth, "faixa");          // fecha a emenda entre a copa e a aba
    put("botao", sphere(0.07, 20, 14), cloth, { at: [0, 1.085, -0.02] });
  } else if (spec.hat === "gorro" || spec.hat === "touca") {
    beanie(put, felt, spec.hat === "touca");
  } else if (spec.hat === "fones") {
    const shell: Material = { color: hex(color), rough: 0.24, metal: 0.2 };
    const cream = solid("#e9e2d2", 0.45);
    put("arco", tube([[-1.05, 0.14, -0.02], [-0.83, 0.79, -0.02], [0, 1.15, -0.02], [0.83, 0.79, -0.02], [1.05, 0.14, -0.02]],
      0.072, { seg: 96, flat: 0.55 }), shell);
    put("estofado", tube([[-0.52, 0.94, -0.02], [0, 1.085, -0.02], [0.52, 0.94, -0.02]], 0.052, { seg: 48, flat: 0.7 }), cream);
    for (const side of [-1, 1]) {
      put("haste-metal", tube([[side * 1.05, 0.22, -0.02], [side * 1.07, 0.02, 0]], 0.035), solid("#c9ced8", 0.25, 1));
      put("concha", ellipsoid(0.17, 0.33, 0.31), shell, { at: [side * 1.045, -0.02, 0] });
      put("almofada", ellipsoid(0.1, 0.29, 0.27), solid("#15161a", 0.82), { at: [side * 0.945, -0.02, 0] });
      put("tampa", ellipsoid(0.06, 0.235, 0.22), cream, { at: [side * 1.18, -0.02, 0] });
      put("luz", ellipsoid(0.02, 0.085, 0.08), { color: hex("#8ad321"), rough: 0.3, glow: 0.45 }, { at: [side * 1.235, -0.02, 0] });
    }
  } else if (spec.hat === "topete") {
    hair(put, spec.hatColor === "preto" ? "#2b282c" : spec.hatColor === "marrom" ? "#402b19" : color);
  } else if (spec.hat === "cowboy") {
    const at: Transform = { at: [0, 0.6, 0], rot: [-0.1, 0, 0] };
    put("aba", lathe([[0.76, 0.05], [1.05, 0.0], [1.3, 0.04], [1.44, 0.17], [1.41, 0.19], [1.26, 0.075], [1.0, 0.045], [0.78, 0.09]],
      72, { squashZ: 0.82 }), felt, at);
    put("copa", lathe([[0.79, 0.05], [0.74, 0.34], [0.66, 0.6], [0.52, 0.7], [0.28, 0.6], [0.001, 0.62]], 64, { squashZ: 0.86 }), felt, at);
    put("faixa", lathe([[0.8, 0.09], [0.775, 0.2]], 64, { squashZ: 0.87 }), solid("#2a1a12", 0.5), at);
  } else if (spec.hat === "mago") {
    const at: Transform = { at: [0, 0.58, -0.02], rot: [-0.12, 0, -0.08] };
    put("aba", lathe([[0.78, 0.06], [1.0, 0.01], [1.24, -0.02], [1.27, 0.02], [1.02, 0.055], [0.8, 0.11]], 72), felt, at);
    put("cone", lathe([[0.82, 0.06], [0.62, 0.36], [0.4, 0.78], [0.22, 1.1], [0.13, 1.3], [0.001, 1.4]], 64), felt, at);
    for (const [a, y, r] of [[-0.55, 0.34, 0.135], [0.42, 0.6, 0.1], [-0.12, 0.88, 0.078], [0.95, 0.27, 0.09],
      [0.12, 0.25, 0.062], [0.3, 1.04, 0.048]] as const) {
      const radius = (y < 0.78 ? 0.62 - (y - 0.36) * 0.524 : 0.4 - (y - 0.78) * 0.56) + 0.03;
      put("estrela", plate(star(r, r * 0.46), 0.022), { ...gold, glow: 0.3 },
        multiply(compose(at), compose({ at: [radius * Math.sin(a), y, radius * Math.cos(a)], rot: [-0.5, a, 0] })));
    }
  } else if (spec.hat === "astronauta") {
    const white = solid("#eef1f6", 0.22, 0.25);
    put("visor", ellipsoid(1.2, 1.2, 1.2, { theta: [0, 2.25], cols: 72, rows: 48 }),
      { color: hex("#bfdcff"), rough: 0.02, opacity: 0.07, kind: "glass" }, { at: [0, 0.02, 0] });
    put("colar", tube(circle(0.93, 56).map(([x, z]) => [x, -0.74, z] as Vec3), 0.115, { closed: true, seg: 128 }), white);
    put("friso-colar", tube(circle(1.04, 56).map(([x, z]) => [x, -0.74, z] as Vec3), 0.02, { closed: true, seg: 128, sides: 8 }),
      { color: hex("#2f7ee0"), rough: 0.2, metal: 0.4 });
    for (const side of [-1, 1]) {
      put("escotilha", ellipsoid(0.09, 0.19, 0.19), white, { at: [side * 1.19, 0.02, 0] });
      put("luz", sphere(0.05, 16, 12), { color: hex(side < 0 ? "#e2453c" : "#8ad321"), rough: 0.2, glow: 0.7 }, { at: [side * 1.28, 0.02, 0] });
    }
  } else if (spec.hat === "antena") {
    put("base", ellipsoid(0.2, 0.09, 0.2), solid("#c9ced8", 0.25, 1), { at: [0, 0.965, 0] });
    put("antena", tube([[0, 0.98, 0], [0.02, 1.16, 0], [0.1, 1.34, 0]], 0.028), solid("#c9ced8", 0.25, 1));
    put("sinal", sphere(0.11, 24, 18), { color: hex(color), rough: 0.1, metal: 0.3, glow: 0.85 }, { at: [0.11, 1.4, 0] });
    for (const r of [0.19, 0.27]) {
      put("onda", tube([-0.9, -0.3, 0.3, 0.9].map((a) => [0.11 + r * Math.sin(a), 1.4 + r * Math.cos(a), 0] as Vec3), 0.013),
        { color: hex(color), rough: 0.3, glow: 0.6 });
    }
  } else if (spec.hat === "boina") {
    beret(put, felt, spec.hatColor === "azul" ? "#17224e" : "#26262b");
  } else if (spec.hat === "formatura") {
    const at: Transform = { at: [0, 1.1, -0.04], rot: [0.05, 0.62, -0.05] };
    put("casquete", ellipsoid(0.93, 0.56, 0.93, { theta: [0, 1.33] }), cloth, { at: [0, 0.52, -0.04] });
    put("tampo", roundedBox(1.55, 0.07, 1.55, 0.02, 10), cloth, at);
    put("botao", ellipsoid(0.08, 0.045, 0.08), gold, multiply(compose(at), compose({ at: [0, 0.06, 0] })));
    put("cordao", tube([[0, 0.07, 0], [0.45, 0.075, 0.3], [0.76, 0.06, 0.55], [0.8, -0.16, 0.58], [0.81, -0.4, 0.59]], 0.018), gold, at);
    put("borla", lathe([[0.028, 0], [0.062, -0.07], [0.078, -0.2], [0.001, -0.2]], 20), gold,
      multiply(compose(at), compose({ at: [0.81, -0.4, 0.59] })));
  } else if (spec.hat === "flores") {
    const petal = sphere(0.062, 14, 10), middle = sphere(0.038, 12, 10), leaf = sphere(0.07, 12, 10);
    const tones = ["#f27aa8", "#f6f1ea", "#f0b429", "#8f7ae8", "#f4726a"];
    put("ramo", tube(circle(0.77, 48).map(([x, z]) => [x, 0.64, z] as Vec3), 0.028, { closed: true, seg: 128 }), solid("#3f7d34", 0.6));
    for (let i = 0; i < 11; i++) {
      const a = (i / 11) * Math.PI * 2 + 0.15;
      const spot = compose({ at: [0.8 * Math.sin(a), 0.65 + 0.03 * (i % 3), 0.8 * Math.cos(a)], rot: [-0.55, a, 0],
        scale: i % 2 ? 0.86 : 1.05 });
      const tone = solid(tones[i % tones.length]!, 0.55);
      for (let k = 0; k < 5; k++) {
        const b = (k / 5) * Math.PI * 2 + i;
        put("petala", petal, tone, multiply(spot, compose({ at: [0.068 * Math.cos(b), 0.068 * Math.sin(b), 0], scale: [1, 1, 0.42] })));
      }
      put("miolo-flor", middle, solid("#f7c531", 0.5), multiply(spot, compose({ at: [0, 0, 0.03] })));
      put("folha", leaf, solid("#4d9a3c", 0.55), multiply(spot, compose({ at: [0.13, -0.04, -0.03], rot: [0, 0, -0.5], scale: [1.2, 0.55, 0.3] })));
    }
  } else if (spec.hat === "coroa") {
    const at: Transform = { at: [0, 0.84, 0], rot: [-0.1, 0, -0.06] };
    put("coroa", lathe([[0.56, 0], [0.6, 0.2], [0.575, 0.2], [0.54, 0]], 64, { sharp: true }), gold, at);
    for (let i = 0; i < 7; i++) {
      const a = (i / 7) * Math.PI * 2;
      put("ponta", lathe([[0.11, 0], [0.05, 0.17], [0.001, 0.27]], 16), gold,
        multiply(compose(at), compose({ at: [0.585 * Math.sin(a), 0.18, 0.585 * Math.cos(a)] })));
      put("gema", sphere(0.052, 14, 10), { color: hex(i % 2 ? "#d2364a" : "#2f7ee0"), rough: 0.08, metal: 0.3 },
        multiply(compose(at), compose({ at: [0.61 * Math.sin(a + 0.45), 0.1, 0.61 * Math.cos(a + 0.45)] })));
    }
  }
}

function outfit(kind: string, put: Put): void {
  const ringAt = (y: number, r: number, thick: number, mat: Material, tilt = 0.08) =>
    put("gola", tube(circle(r, 48).map(([x, z]) => [x, y, z] as Vec3), thick, { closed: true, seg: 128 }), mat, { rot: [tilt, 0, 0] });
  if (kind === "gravata") {
    const red = solid("#b3262f", 0.45);
    ringAt(-0.66, 0.765, 0.035, solid("#f2f3f6", 0.5), 0.12);
    put("no", roundedBox(0.19, 0.14, 0.13, 0.045, 10), red, { at: [0, -0.68, 0.81] });
    put("gravata", plate([[-0.062, 0], [0.062, 0], [0.13, -0.34], [0, -0.46], [-0.13, -0.34]], 0.035), red,
      { at: [0, -0.74, 0.83], rot: [0.12, 0, 0] });
  } else if (kind === "borboleta") {
    const wine = solid("#7d1f3a", 0.4);
    for (const side of [-1, 1]) {
      put("asa", plate([[0, 0.04], [side * 0.24, 0.13], [side * 0.27, 0], [side * 0.24, -0.13], [0, -0.04]], 0.07), wine,
        { at: [side * 0.02, -0.68, 0.82] });
    }
    put("no", roundedBox(0.11, 0.12, 0.12, 0.045, 10), wine, { at: [0, -0.68, 0.84] });
  } else if (kind === "cachecol") {
    const wool: Material = { color: hex("#c2452f"), rough: 0.95, kind: "felt" };
    ringAt(-0.62, 0.8, 0.115, wool, 0.14);
    ringAt(-0.72, 0.72, 0.09, { ...wool, color: hex("#e8d9b5") }, 0.14);
    put("ponta", roundedBox(0.24, 0.5, 0.1, 0.045, 10), wool, { at: [0.36, -0.93, 0.74], rot: [0.1, 0.2, 0.16] });
  } else if (kind === "moletom") {
    const hoodie: Material = { color: hex("#3a4556"), rough: 0.95, kind: "felt" };
    put("capuz", tube([[-0.82, -0.52, 0.2], [-1.04, 0.15, -0.35], [0, 0.55, -0.98], [1.04, 0.15, -0.35], [0.82, -0.52, 0.2]],
      0.15, { seg: 80 }), hoodie);
    ringAt(-0.67, 0.755, 0.1, hoodie, 0.16);
    for (const side of [-1, 1]) {
      put("cordao", tube([skin(side * 0.11, -0.72, 1.09), [side * 0.14, -0.86, 0.76], [side * 0.135, -0.93, 0.72]], 0.016),
        solid("#e9ebef", 0.6));
    }
  } else if (kind === "capa") {
    const red: Material = { color: hex("#c02633"), rough: 0.6 };
    put("capa-heroi", surface(48, 20, (u, v) => {
      const x = (u - 0.5) * 2 * (0.78 + 0.62 * v);
      return [x, -0.2 - 1.0 * v, -0.62 - 0.18 * v + 0.14 * Math.sin(u * 17) * v];
    }), red);
    for (const side of [-1, 1]) {
      put("alca-capa", tube([skin(side * 0.34, -0.79, 1.02), skin(side * 0.62, -0.6, 1.02), [side * 0.86, -0.36, 0.25],
        [side * 0.84, -0.24, -0.45]], 0.04), red);
      put("broche", ellipsoid(0.085, 0.085, 0.045), { color: hex("#dbb14f"), metal: 1, rough: 0.22 }, { at: skin(side * 0.34, -0.79, 1.05) });
    }
  } else if (kind === "medalha") {
    for (const side of [-1, 1]) {
      put("fita", plate([[side * 0.36, -0.56], [side * 0.2, -0.54], [side * -0.04, -0.84], [side * 0.09, -0.88]], 0.018,
        (x, y) => skin(x, y, 1.04)[2]), solid(side < 0 ? "#2f6fd0" : "#d5342f", 0.5));
    }
    const at = skin(0, -0.9, 1.08);
    const gold: Material = { color: hex("#dbb14f"), metal: 1, rough: 0.24 };
    put("medalha", ellipsoid(0.15, 0.15, 0.035), gold, { at, rot: [0.5, 0, 0] });
    put("estrela", plate(star(0.09, 0.042), 0.02), solid("#fff3c4", 0.2, 0.8), { at: [at[0], at[1] - 0.012, at[2] + 0.045], rot: [0.5, 0, 0] });
  } else if (kind === "terno") {
    const suit = solid("#232a3a", 0.7);
    for (const side of [-1, 1]) {
      put("lapela", plate([[side * 0.62, -0.52], [side * 0.1, -0.64], [side * 0.03, -1.02], [side * 0.34, -0.9]], 0.02,
        (x, y) => skin(x, y, 1.035)[2]), suit);
      put("colarinho", plate([[side * 0.04, -0.58], [side * 0.22, -0.62], [side * 0.08, -0.74]], 0.015,
        (x, y) => skin(x, y, 1.05)[2]), solid("#f4f5f8", 0.5));
    }
    put("gravata", plate([[-0.035, -0.66], [0.035, -0.66], [0.06, -0.92], [0, -1.0], [-0.06, -0.92]], 0.025,
      (x, y) => skin(x, y, 1.05)[2]), solid("#2f6fd0", 0.35));
  }
}

/** Moldura de aparelho com cantos redondos: `w` por `h` por fora, com a borda arredondada. */
const slab = (w: number, h: number, depth: number, corner: number): Mesh => {
  const edge = 0.075;
  return rim(roundedRect(w - 2 * edge, h - 2 * edge, Math.max(0.01, corner - edge * 0.6), 6), roundedRect(w, h, corner, 6), depth, () => 0);
};

function accessory(kind: string, put: Put): void {
  const at = (base: Transform, local: Transform) => multiply(compose(base), compose(local));
  const gold: Material = { color: hex("#dbb14f"), metal: 1, rough: 0.22 };
  if (kind === "lapis") {
    const base: Transform = { at: [0.8, -0.5, 0.86], rot: [0, 0.2, -0.55], scale: 0.86 };
    put("lapis", lathe([[0.135, -0.44], [0.135, 0.36]], 6), solid("#f5ae10", 0.22), base, "prop");
    for (const a of [Math.PI / 6, -Math.PI / 6]) {
      put("risco", roundedBox(0.04, 0.79, 0.01, 0.003, 4), solid("#17338f", 0.25),
        at(base, { at: [0.12 * Math.sin(a), -0.04, 0.12 * Math.cos(a)], rot: [0, a, 0] }), "prop");
    }
    put("virola", lathe([[0.14, 0.36], [0.148, 0.385], [0.136, 0.405], [0.148, 0.43], [0.136, 0.45], [0.14, 0.5]], 40),
      solid("#cfd4dc", 0.22, 1), base, "prop");
    put("borracha", lathe([[0.135, 0.5], [0.133, 0.6], [0.098, 0.655], [0.001, 0.67]], 40), solid("#e2564f", 0.6), base, "prop");
    put("madeira", lathe([[0.001, -0.74], [0.035, -0.668], [0.135, -0.44]], 6, { sharp: true }), solid("#e0b175", 0.65), base, "prop");
    put("grafite", lathe([[0.001, -0.748], [0.038, -0.662]], 6), solid("#24262b", 0.3, 0.6), base, "prop");
    // o papel com código, enfiado numa fenda no alto da cabeça
    put("fenda", tube([skin(0.2, 0.44, 1.0), skin(0.46, 0.5, 1.012), skin(0.74, 0.6, 1.0)],
      (t) => 0.012 + 0.022 * Math.sin(Math.PI * t), { seg: 40 }), solid("#2a2d35", 0.6));
    const sheet: Transform = { at: [0.44, 0.73, 0.68], rot: [-0.42, 0.3, 0.4], scale: 1.1 };
    const paper: Material = { color: hex("#f6efde"), rough: 0.8, kind: "map", map: "code" };
    put("papel", plate([[-0.25, -0.29], [0.25, -0.29], [0.25, 0.18], [0.13, 0.29], [-0.25, 0.29]], 0.014), paper, sheet, "prop");
    put("dobra", plate([[0.13, 0.29], [0.25, 0.18], [0.12, 0.165]], 0.01), solid("#e3d8bd", 0.8),
      at(sheet, { at: [0, 0, 0.018] }), "prop");
  } else if (kind === "livro") {
    const navy = solid("#173a86", 0.5);
    const paper = solid("#f1e7c8", 0.85);
    for (const side of [-1, 1]) {
      const base: Transform = { at: [side * 0.4, -0.81, 1.0], rot: [-0.14, -side * 0.36, side * 0.13] };
      put("miolo", roundedBox(0.76, 0.6, 0.15, 0.06, 12), paper, at(base, { at: [0, 0.11, -0.11] }), "prop");
      for (const k of [0, 1, 2]) {
        put("pagina", surface(24, 2, (u, v) => [side * (0.005 + u * 0.39), 0.36 + 0.13 * Math.sin(Math.PI * Math.min(1, u * 0.82 + 0.12))
          - 0.035 * k - 0.03 * v, -0.04 - 0.045 * k - 0.06 * v], side > 0), { ...paper, color: hex(k % 2 ? "#e3d5a8" : "#faf3da") },
        base, "prop");
      }
      put("capa", roundedBox(0.82, 0.6, 0.06, 0.025, 10), navy, base, "prop");
      put("friso", tube(roundedRect(0.68, 0.47, 0.045, 3).map(([x, y]) => [x, y, 0.033] as Vec3), 0.008, { closed: true, seg: 96 }),
        gold, base, "prop");
    }
    put("lombada", tube([[0, -1.12, 1.11], [0, -0.8, 1.15], [0, -0.49, 1.095]], 0.055), navy, {}, "prop");
    for (const y of [-1.0, -0.62]) put("anel", sphere(0.062, 24, 16), gold, { at: [0, y, 1.13], scale: [1, 0.36, 1] }, "prop");
    put("marcador", plate([[-0.062, 0.02], [0.062, 0.02], [0.062, -0.3], [0, -0.235], [-0.062, -0.3]], 0.022),
      solid("#72c818", 0.35), { at: [0.6, -0.45, 1.045], rot: [-0.2, -0.34, 0.07] }, "prop");
  } else if (kind === "prancha") {
    const board: [number, number][] = [];
    for (let i = 0; i <= 48; i++) {
      const y = -1.15 + (2.45 * i) / 48;
      const t = (y - 0.075) / 1.225;
      board.push([0.41 * Math.pow(Math.max(0, 1 - t * t), 0.66), y]);
    }
    const outline = [...board, ...board.slice(1, -1).reverse().map(([x, y]) => [-x, y] as [number, number])];
    const lean: Transform = { at: [-1.04, 0.06, 0.56], rot: [0, 0.16, 0.15] };
    put("prancha", plate(outline, 0.085), { color: hex("#e9dabd"), rough: 0.2, kind: "map", map: "surf" }, lean, "prop");
    put("longarina", tube([[0, -1.12, 0.05], [0, 0, 0.052], [0, 1.27, 0.045]], 0.008), solid("#c98d3c", 0.3), lean, "prop");
    splash(put);
  } else if (kind === "skate") {
    put("shape", roundedBox(1.66, 0.075, 0.5, 0.035, 10), solid("#c6362f", 0.35), { at: [0, -1.02, 0.18] }, "prop");
    put("lixa", roundedBox(1.5, 0.02, 0.4, 0.008, 6), solid("#1b1c20", 0.95), { at: [0, -0.976, 0.18] }, "prop");
    for (const x of [-0.55, 0.55]) {
      for (const z of [-0.02, 0.38]) {
        put("roda", lathe([[0.001, -0.05], [0.07, -0.05], [0.095, 0], [0.07, 0.05], [0.001, 0.05]], 24), solid("#f2eee4", 0.35),
          { at: [x, -1.13, z], rot: [Math.PI / 2, 0, 0] }, "prop");
      }
    }
  } else if (kind === "cafe") {
    const base: Transform = { at: [0.9, -0.62, 0.68] };
    const china = solid("#f3f4f7", 0.18);
    put("caneca", lathe([[0.001, -0.22], [0.17, -0.22], [0.215, -0.17], [0.228, 0.21], [0.2, 0.215], [0.188, -0.15]], 40, { sharp: true }),
      china, base, "prop");
    put("cafe", lathe([[0.001, 0.145], [0.196, 0.145]], 32), solid("#3a2013", 0.2), base, "prop");
    put("alca", tube([[0.21, 0.12, 0], [0.36, 0.08, 0], [0.36, -0.08, 0], [0.2, -0.14, 0]], 0.032), china, base, "prop");
    for (const dx of [-0.07, 0.07]) {
      put("vapor", tube([[dx, 0.28, 0], [dx + 0.05, 0.39, 0], [dx - 0.03, 0.5, 0], [dx + 0.02, 0.6, 0]], (t) => 0.02 * (1 - t) + 0.006),
        { color: hex("#ffffff"), rough: 1, opacity: 0.42 }, base, "prop");
    }
  } else if (kind === "lupa") {
    const base: Transform = { at: [0.78, -0.44, 0.98], rot: [0, 0.3, 0] };
    put("lente", plate(circle(0.27, 40), 0), { color: hex("#cfe6ff"), opacity: 0.16, kind: "lens" }, base, "prop");
    put("aro", tube(circle(0.285, 48).map(([x, y]) => [x, y, 0] as Vec3), 0.038, { closed: true, seg: 96 }), gold, base, "prop");
    put("cabo", tube([[0.19, -0.21, 0], [0.34, -0.38, -0.02], [0.46, -0.52, -0.04]], 0.062), solid("#4a2c1c", 0.4), base, "prop");
  } else if (kind === "notebook") {
    const base: Transform = { at: [0.68, -0.83, 0.92], rot: [0, -0.34, 0] };
    const alu: Material = { color: hex("#c9ced6"), metal: 0.9, rough: 0.34 };
    const lid: Transform = { at: [0, 0.05, -0.03], rot: [-0.14, 0, 0] };
    put("base", roundedBox(0.8, 0.055, 0.48, 0.022, 8), alu, at(base, { at: [0, -0.2, 0.2] }), "prop");
    put("teclado", roundedBox(0.66, 0.008, 0.24, 0.003, 4), solid("#2a2e37", 0.55), at(base, { at: [0, -0.169, 0.16] }), "prop");
    put("tampa", roundedBox(0.8, 0.52, 0.038, 0.016, 8), alu, at(base, lid), "prop");
    put("tela", plate(roundedRect(0.73, 0.45, 0.018, 2), 0), { color: [1, 1, 1], rough: 0.3, kind: "map", map: "screen", glow: 0.55 },
      at(base, { at: [0, 0.05, -0.007], rot: [-0.14, 0, 0] }), "prop");
  } else if (kind === "foguete") {
    const base: Transform = { at: [1.06, -0.12, 0.45], rot: [0, 0, -0.5] };
    put("foguete", lathe([[0.001, -0.22], [0.11, -0.2], [0.155, 0.02], [0.14, 0.24], [0.09, 0.36]], 32), solid("#eef0f4", 0.2), base, "prop");
    put("nariz", lathe([[0.09, 0.36], [0.05, 0.45], [0.001, 0.52]], 32), solid("#d0362f", 0.25), base, "prop");
    put("janela", sphere(0.062, 20, 14), { color: hex("#2f7ee0"), rough: 0.05, metal: 0.4 }, at(base, { at: [0, 0.09, 0.14], scale: [1, 1, 0.45] }), "prop");
    for (let i = 0; i < 3; i++) {
      put("aleta", plate([[0.11, 0.02], [0.27, -0.2], [0.26, -0.3], [0.1, -0.19]], 0.03), solid("#d0362f", 0.25),
        at(base, { rot: [0, (i / 3) * Math.PI * 2 + 0.3, 0] }), "prop");
    }
    put("fogo", lathe([[0.001, -0.52], [0.06, -0.36], [0.085, -0.25], [0.04, -0.2]], 24), { color: hex("#ffb02a"), rough: 1, glow: 1 }, base, "prop");
  } else if (kind === "balao") {
    put("balao", ellipsoid(0.31, 0.38, 0.31), { color: hex("#e23a4e"), rough: 0.08, metal: 0.25 }, { at: [1.14, 0.86, 0.1] }, "prop");
    put("no", lathe([[0.001, 0.04], [0.05, -0.03]], 16), solid("#b42a3c", 0.3), { at: [1.14, 0.48, 0.1] }, "prop");
    put("fio", tube([[1.14, 0.45, 0.1], [1.02, 0.14, 0.45], [1.08, -0.2, 0.62], [0.88, -0.46, 0.78]], 0.008), solid("#8a8f98", 0.6), {}, "prop");
  } else if (kind === "tablet") {
    const base: Transform = { at: [0.66, -0.7, 1.02], rot: [-0.55, -0.34, 0.03], scale: 0.94 };
    put("tablet", slab(0.84, 0.6, 0.08, 0.08), solid("#85878f", 0.36, 0.5), base, "prop");
    put("moldura", plate(roundedRect(0.76, 0.52, 0.045, 5), 0.01), solid("#161922", 0.8), at(base, { at: [0, 0, 0.026] }), "prop");
    put("tela", plate(roundedRect(0.68, 0.46, 0.02, 3), 0), { color: [1, 1, 1], rough: 0.85, kind: "map", map: "screen", glow: 0.5 },
      at(base, { at: [0, 0, 0.034] }), "prop");
  } else if (kind === "mesa") {                        // mesa digitalizadora com a caneta verde
    const base: Transform = { at: [0.64, -0.7, 1.04], rot: [-0.42, -0.2, 0.1], scale: 0.84 };
    const cream = solid("#cdbfa6", 0.5);
    put("mesa", slab(0.94, 0.64, 0.11, 0.1), cream, base, "prop");
    put("mesa", plate(roundedRect(0.86, 0.56, 0.05, 5), 0), cream, at(base, { at: [0, 0, 0.049] }), "prop");
    put("area", plate(roundedRect(0.67, 0.5, 0.03, 4), 0), { color: [1, 1, 1], rough: 0.55, kind: "map", map: "draw" },
      at(base, { at: [0.075, 0, 0.054] }), "prop");
    for (const y of [0.13, 0, -0.13]) {
      put("botao", ellipsoid(0.038, 0.038, 0.02), solid("#2b2d33", 0.35), at(base, { at: [-0.36, y, 0.05] }), "prop");
    }
    const pen: Transform = { at: [0.36, -0.02, 0.15], rot: [0.12, 0, -0.32] };
    const lime = solid("#7cc41c", 0.28);
    put("caneta", lathe([[0.05, -0.2], [0.053, 0.0], [0.053, 0.36], [0.047, 0.41], [0.026, 0.44], [0.001, 0.448]], 32), lime, at(base, pen), "prop");
    put("anel", lathe([[0.055, 0.24], [0.057, 0.26], [0.055, 0.28]], 32), solid("#3a3d44", 0.3, 0.5), at(base, pen), "prop");
    put("ponta", lathe([[0.001, -0.42], [0.012, -0.39], [0.036, -0.28], [0.051, -0.2]], 32), solid("#2c2e34", 0.4), at(base, pen), "prop");
  } else if (kind === "blocos") {                      // três blocos em órbita, o que o Maestro distribui
    const trail: Vec3[] = [[0.6, -0.84, 0.72], [0.9, -0.78, 0.62], [1.1, -0.58, 0.52], [1.21, -0.32, 0.46], [1.22, -0.1, 0.4]];
    put("rastro", tube(trail, (t) => 0.001 + 0.016 * Math.sin(Math.PI * t), { seg: 48, sides: 8 }),
      { color: hex("#a5e04a"), rough: 0.6, opacity: 0.75, glow: 0.7 }, {}, "prop");
    for (const [x, y, z, size, spin, color] of [[0.9, -0.58, 0.7, 0.255, 0.4, "#78b41a"], [1.06, -0.32, 0.6, 0.205, 0.36, "#d8ceba"],
      [1.16, -0.08, 0.5, 0.165, 0.14, "#78b41a"]] as const) {
      put("bloco", roundedBox(size, size, size * 0.52, size * 0.2, 16), solid(color, 0.34), { at: [x, y, z], rot: [0.16, -0.34, -spin] }, "prop");
    }
  } else if (kind === "paleta") {
    const base: Transform = { at: [0.86, -0.64, 0.92], rot: [-0.18, -0.36, 0.24] };
    const outline = Array.from({ length: 40 }, (_, i) => {
      const a = (i / 40) * Math.PI * 2;
      const dent = 1 - 0.3 * Math.exp(-(((a - 5.4) / 0.35) ** 2));
      return [0.4 * Math.cos(a) * dent, 0.3 * Math.sin(a) * dent] as [number, number];
    });
    put("paleta", plate(outline, 0.045), solid("#c99257", 0.35), base, "prop");
    (["#e2453c", "#f2b01e", "#38a85a", "#2f7ee0", "#8c4fd0", "#f4f5f8"] as const).forEach((color, i) => {
      const a = 0.5 + i * 0.66;
      put("tinta", ellipsoid(0.066, 0.058, 0.026), solid(color, 0.15), at(base, { at: [0.28 * Math.cos(a), 0.19 * Math.sin(a), 0.035] }), "prop");
    });
    put("pincel", tube([[-0.16, -0.26, 0.09], [0.14, 0.04, 0.09], [0.36, 0.28, 0.08]], 0.022), solid("#3a2a20", 0.35), base, "prop");
    put("virola", tube([[0.36, 0.28, 0.08], [0.42, 0.35, 0.08]], 0.03), solid("#cfd4dc", 0.2, 1), base, "prop");
    put("cerdas", tube([[0.42, 0.35, 0.08], [0.47, 0.42, 0.08], [0.5, 0.47, 0.08]], (t) => 0.036 * (1 - t) + 0.004),
      solid("#2f7ee0", 0.6), base, "prop");
  } else if (kind === "lampada") {
    const base: Transform = { at: [1.1, 0.72, 0.4], rot: [0, 0, -0.24] };
    put("bulbo", ellipsoid(0.21, 0.23, 0.21), { color: hex("#ffd85a"), rough: 0.05, glow: 0.95 }, at(base, { at: [0, 0.08, 0] }), "prop");
    put("rosca", lathe([[0.1, -0.12], [0.11, -0.16], [0.095, -0.19], [0.11, -0.22], [0.09, -0.25], [0.001, -0.29]], 24),
      solid("#c4cad4", 0.22, 1), base, "prop");
    for (let i = -2; i <= 2; i++) {
      const a = i * 0.62;
      put("raio", tube([[0.3 * Math.sin(a), 0.08 + 0.32 * Math.cos(a), 0], [0.42 * Math.sin(a), 0.08 + 0.44 * Math.cos(a), 0]], 0.019),
        { color: hex("#ffcf3a"), rough: 0.6, glow: 0.8 }, base, "prop");
    }
  } else if (kind === "violao") {
    const base: Transform = { at: [0.94, -0.66, 0.84], rot: [0, -0.24, -0.62], scale: 0.94 };
    const shape = Array.from({ length: 56 }, (_, i) => {
      const t = (i / 56) * Math.PI * 2;
      const y = -Math.cos(t);                                        // -1 embaixo, 1 no braço
      const wide = 0.3 - 0.05 * y - 0.1 * Math.exp(-(((y - 0.14) / 0.3) ** 2));
      return [Math.sin(t) * wide * (1 + 0.12 * Math.abs(Math.sin(t))), y * 0.4] as [number, number];
    });
    put("violao", plate(shape, 0.13), solid("#c9803c", 0.2), base, "prop");
    put("boca-violao", plate(circle(0.085, 32), 0), solid("#1d120b", 0.8), at(base, { at: [0, 0.04, 0.069] }), "prop");
    put("cavalete", roundedBox(0.17, 0.035, 0.022, 0.01, 4), solid("#3a2316", 0.5), at(base, { at: [0, -0.2, 0.078] }), "prop");
    put("braco", roundedBox(0.095, 0.56, 0.055, 0.02, 6), solid("#5a3920", 0.45), at(base, { at: [0, 0.66, 0.02] }), "prop");
    put("mao", roundedBox(0.15, 0.17, 0.055, 0.025, 6), solid("#3a2316", 0.4), at(base, { at: [0, 1.02, 0.02] }), "prop");
    for (const x of [-0.026, 0, 0.026]) {
      put("corda", tube([[x, -0.2, 0.095], [x, 0.4, 0.085], [x, 0.98, 0.058]], 0.0045, { sides: 5 }), solid("#e8e4d8", 0.3, 0.8), base, "prop");
    }
  } else if (kind === "grafico") {
    const base: Transform = { at: [0.78, -0.72, 0.9], rot: [0, -0.3, 0] };
    put("base", roundedBox(0.66, 0.06, 0.22, 0.025, 8), solid("#2a2f3a", 0.3), at(base, { at: [0, -0.26, 0] }), "prop");
    [["#38b06a", 0.22], ["#2f7ee0", 0.38], ["#f0a81c", 0.56]].forEach(([color, h], i) => {
      put("barra", roundedBox(0.15, h as number, 0.15, 0.028, 8), solid(color as string, 0.22),
        at(base, { at: [-0.2 + i * 0.2, -0.23 + (h as number) / 2, 0] }), "prop");
    });
    put("linha", tube([[-0.24, 0.02, 0.1], [-0.02, 0.22, 0.1], [0.22, 0.44, 0.1]], 0.016), solid("#eef1f6", 0.3), base, "prop");
  }
}

function mustache(put: Put): void {
  const hair: Material = { color: hex("#3b2418"), rough: 0.5, metal: 0.1 };
  for (const side of [-1, 1]) {
    put("bigode", tube([[0.012, -0.29], [0.11, -0.325], [0.22, -0.315], [0.31, -0.25], [0.3, -0.19]].map(([x, y]) =>
      skin(side * x!, y!, 1.028)), (t) => 0.062 * (1 - t) ** 0.8 + 0.009, { seg: 48, flat: 0.75 }), hair);
  }
}

/** Quem acompanha o mascote. */
function pet(kind: string, put: Put): void {
  const dark = solid("#16181d", 0.2);
  if (kind === "drone") {
    const at = (local: Transform) => multiply(compose({ at: [-1.2, 0.86, 0.45], rot: [0, 0.3, 0.1] }), compose(local));
    const white = solid("#f1f3f8", 0.2, 0.15);
    put("drone", ellipsoid(0.2, 0.16, 0.18), white, at({}), "prop");
    put("tela-drone", ellipsoid(0.135, 0.085, 0.05), dark, at({ at: [0.02, 0, 0.15] }), "prop");
    for (const x of [-0.035, 0.075]) put("olho-drone", sphere(0.022, 12, 10), { color: hex("#5ee8ff"), glow: 1 }, at({ at: [x, 0.005, 0.2] }), "prop");
    put("haste-drone", tube([[-0.3, 0.1, 0], [-0.14, 0.09, 0], [0.14, 0.09, 0], [0.3, 0.1, 0]], 0.018), white, at({}), "prop");
    for (const x of [-0.3, 0.3]) {
      put("motor", ellipsoid(0.035, 0.05, 0.035), dark, at({ at: [x, 0.13, 0] }), "prop");
      put("helice", ellipsoid(0.15, 0.006, 0.15), { color: hex("#9fd8ff"), opacity: 0.45, rough: 0.1 }, at({ at: [x, 0.18, 0] }), "prop");
    }
  } else if (kind === "gatinho") {
    const fur: Material = { color: hex("#e8953f"), rough: 0.95, kind: "felt" };
    const at = (local: Transform) => multiply(compose({ at: [-0.98, -0.84, 0.86], rot: [0, 0.28, 0] }), compose(local));
    put("gato", ellipsoid(0.19, 0.2, 0.17), fur, at({ at: [0, -0.05, -0.02] }), "prop");
    put("gato", sphere(0.17, 32, 24), fur, at({ at: [0, 0.23, 0.02] }), "prop");
    for (const side of [-1, 1]) {
      put("orelha", lathe([[0.075, 0], [0.042, 0.08], [0.001, 0.14]], 16), fur,
        at({ at: [side * 0.095, 0.34, 0], rot: [0, 0, -side * 0.34] }), "prop");
      put("olho-gato", sphere(0.031, 14, 12), dark, at({ at: [side * 0.062, 0.25, 0.175] }), "prop");
      put("brilho-gato", sphere(0.01, 8, 8), { color: [1, 1, 1], glow: 1 }, at({ at: [side * 0.062 - 0.01, 0.262, 0.204] }), "prop");
      put("pata", ellipsoid(0.055, 0.042, 0.072), fur, at({ at: [side * 0.07, -0.22, 0.12] }), "prop");
    }
    put("focinho", sphere(0.018, 10, 8), solid("#d8606e", 0.5), at({ at: [0, 0.2, 0.19] }), "prop");
    put("rabo", tube([[0.12, -0.19, -0.08], [0.33, -0.15, -0.02], [0.35, 0.05, 0.02], [0.27, 0.14, 0.04]], 0.042), fur, at({}), "prop");
  } else if (kind === "passarinho") {
    const blue = solid("#2f9be0", 0.4);
    const at = (local: Transform) => multiply(compose({ at: [-1.18, 0.74, 0.5], rot: [0, 0.55, 0.06] }), compose(local));
    put("passaro", ellipsoid(0.17, 0.16, 0.17), blue, at({}), "prop");
    put("peito", ellipsoid(0.11, 0.1, 0.07), solid("#fbe7a8", 0.6), at({ at: [0.02, -0.04, 0.12] }), "prop");
    put("bico", lathe([[0.045, 0], [0.001, 0.1]], 12, { sharp: true }), solid("#f5a11c", 0.3), at({ at: [0.09, 0.01, 0.15], rot: [1.57, 0.55, 0] }), "prop");
    for (const [x, z] of [[0.02, 0.165], [0.13, 0.11]] as const) put("olho-passaro", sphere(0.026, 12, 10), dark, at({ at: [x, 0.06, z] }), "prop");
    for (const side of [-1, 1]) {
      put("asa-passaro", ellipsoid(0.12, 0.055, 0.09), solid("#1f6fb8", 0.45), at({ at: [side * 0.19, 0.03, -0.02], rot: [0, 0, side * 0.55] }), "prop");
    }
    put("topete-passaro", tube([[0, 0.14, 0], [0.02, 0.22, -0.01], [0.08, 0.25, -0.02]], 0.018), blue, at({}), "prop");
    put("cauda", ellipsoid(0.07, 0.025, 0.14), blue, at({ at: [-0.08, 0.01, -0.2], rot: [-0.5, 0.4, 0] }), "prop");
  } else if (kind === "orbita") {
    const base: Transform = { rot: [0.55, 0, -0.2] };
    put("anel-orbita", tube(circle(1.37, 72).map(([x, z]) => [x, 0, z] as Vec3), 0.016, { closed: true, seg: 220, sides: 8 }),
      { color: hex("#ffd27a"), rough: 0.2, metal: 0.6, glow: 0.5 }, base, "prop");
    for (const [a, r, color] of [[0.95, 0.12, "#e8745a"], [-1.75, 0.082, "#6fc3ff"], [2.4, 0.055, "#b79cff"]] as const) {
      put("lua", sphere(r, 28, 20), solid(color, 0.45, 0.2),
        multiply(compose(base), compose({ at: [1.37 * Math.cos(a), 0, 1.37 * Math.sin(a)] })), "prop");
    }
  }
}

/** A água que a prancha levanta: uma coroa em volta da ponta, cristas que se enrolam à esquerda e gotas soltas. */
function splash(put: Put): void {
  const water: Material = { color: hex("#2f9fd6"), rough: 0.05, opacity: 0.6, kind: "water" };
  const crown = (radius: number, height: number, phase: number) => put("agua", surface(96, 12, (u, v) => {
    const a = u * Math.PI * 2;
    // picos desiguais; a água sobe mais do lado de fora
    const peak = 0.4 + 0.34 * Math.abs(Math.sin(a * 3.5 + phase)) + 0.2 * Math.sin(a * 9 + phase * 2) + 0.4 * Math.max(0, -Math.sin(a));
    const r = radius * (0.72 + 0.34 * v + 0.05 * Math.sin(a * 7 + phase) * v);
    return [r * 1.0 * Math.sin(a), height * peak * v ** 1.4, r * 0.55 * Math.cos(a)];
  }), water, { at: [-0.92, -1.07, 0.6] }, "prop");
  crown(0.72, 0.22, 0.4);
  crown(0.5, 0.28, 2.1);
  put("agua", ellipsoid(0.7, 0.05, 0.4, { cols: 48, rows: 12 }), water, { at: [-0.92, -1.07, 0.6] }, "prop");
  const crest = (points: Vec3[], thick: number) =>
    put("agua", tube(points, (t) => 0.004 + thick * Math.sin(Math.PI * Math.min(1, t * 0.85 + 0.12)) * (1 - 0.6 * t),
      { seg: 40, sides: 12, flat: 0.55 }), water, {}, "prop");
  crest([[-1.0, -1.04, 0.86], [-1.36, -0.94, 0.8], [-1.58, -0.74, 0.7], [-1.52, -0.58, 0.66], [-1.4, -0.6, 0.68]], 0.085);
  crest([[-0.9, -1.04, 0.9], [-1.14, -0.95, 0.9], [-1.32, -0.8, 0.84], [-1.28, -0.68, 0.8], [-1.19, -0.7, 0.82]], 0.065);
  crest([[-0.85, -1.04, 0.9], [-0.56, -0.96, 0.88], [-0.4, -0.82, 0.84], [-0.44, -0.74, 0.82], [-0.51, -0.78, 0.84]], 0.055);
  for (const [x, y, z, r] of [[-1.63, -0.56, 0.6, 0.045], [-1.52, -0.42, 0.62, 0.04], [-1.42, -0.5, 0.6, 0.02], [-1.7, -0.7, 0.55, 0.022],
    [-1.06, -0.66, 0.92, 0.034], [-1.22, -0.55, 0.8, 0.018], [-0.46, -0.66, 0.9, 0.044], [-0.36, -0.78, 0.88, 0.022],
    [-1.62, -0.88, 0.58, 0.028], [-0.7, -0.84, 0.94, 0.026], [-0.3, -0.92, 0.84, 0.03]] as const) {
    put("agua", sphere(r, 14, 10), water, { at: [x, y, z] }, "prop");
  }
}

/** Extremos do que aparece, para a câmera enquadrar qualquer combinação de peças. */
function measure(parts: readonly Part[]): Bounds {
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (const part of parts) {
    if (part.group === "floor") continue;
    const m = part.matrix, p = part.mesh.positions;
    for (let i = 0; i < p.length; i += 3) {
      for (let k = 0; k < 3; k++) {
        const v = m[k]! * p[i]! + m[4 + k]! * p[i + 1]! + m[8 + k]! * p[i + 2]! + m[12 + k]!;
        if (v < min[k]!) min[k] = v;
        if (v > max[k]!) max[k] = v;
      }
    }
  }
  return { min: min as unknown as Vec3, max: max as unknown as Vec3 };
}
