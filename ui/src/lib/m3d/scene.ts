// Monta o mascote 3D a partir das peças escolhidas. Unidades: o corpo é uma esfera de raio 1 na origem.
// O rosto (olhos, pálpebras, sobrancelhas e boca) é desenhado pelo shader na própria pele; aqui ficam
// o corpo, os óculos, o que vai na cabeça, a roupa, o acessório e a assinatura.
import type { MascotSpec } from "../mascot";
import { circle, ellipsoid, lathe, merge, plate, roundedBox, roundedRect, sphere, surface, tube, type Mesh } from "./geometry";
import { add, compose, cross, mul, multiply, normalize, type Mat4, type Transform, type Vec3 } from "./math";

export type Group = "head" | "prop" | "floor";

export interface Material {
  color: Vec3;                     // sRGB 0..1
  metal?: number;
  rough?: number;
  opacity?: number;                // < 1 desenha depois, com mistura
  kind?: "skin" | "lens" | "felt" | "shadow" | "map" | "hair" | "screen" | "acrylic";
  map?: TextureName;
  glow?: number;
}

export type TextureName = "code" | "surf" | "screen";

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
  brows: number;                   // 0 sem, 1 retas, 2 arqueadas, 3 franzidas, 4 levantadas
  mouth: number;                   // 0 sem, 1 sorriso, 2 de canto, 3 séria, 4 rindo, 5 surpresa
}

export interface Scene {
  parts: Part[];
  face: Face;
  /** Caixa que a câmera precisa enquadrar (sem a sombra). */
  min: Vec3;
  max: Vec3;
  /** Abertura natural das pálpebras (0 fechado, 1 bem aberto) e inclinação delas. */
  restOpen: number;
  restGaze: [number, number];
  lidTilt: number;
}

export const hex = (value: string): Vec3 => [1, 3, 5].map((i) => parseInt(value.slice(i, i + 2), 16) / 255) as unknown as Vec3;

const SILVER = "#a2a8b3";
/** Valor escolhido ou o padrão da peça: um nome desconhecido nunca quebra o desenho. */
const pick = <V,>(table: { readonly [key: string]: V }, key: string, fallback: V): V => table[key] ?? fallback;
const IRIS: Record<string, string> = { azul: "#1f72d8", verde: "#3f8a2e", castanho: "#7a4a1e", cinza: "#515a68" };
const BROWS: Record<string, number> = { nenhuma: 0, retas: 1, arqueadas: 2, franzidas: 3, levantadas: 4 };
const MOUTHS: Record<string, number> = { sorriso: 1, canto: 2, neutra: 3, aberta: 4, surpresa: 5 };
const FRAME: Record<string, string> = { preto: "#101115", ouro: "#d8ab4e", vermelho: "#c4292b", azul: "#1f3f8c", branco: "#eae4d6" };
const CLOTH: Record<string, string> = { marrom: "#5b3a28", preto: "#232226", azul: "#1f45a0", verde: "#23a04a",
  vermelho: "#b23230", roxo: "#66399f" };
const LENS: Record<string, Material> = {
  clara: { color: hex("#dfeaf5"), opacity: 0.05, kind: "lens" },
  fume: { color: hex("#26313f"), opacity: 0.22, kind: "lens" },
  azul: { color: hex("#3a86f0"), opacity: 0.13, kind: "lens" },
  vermelha: { color: hex("#ff4310"), opacity: 0.93, kind: "lens", metal: 1 },    // espelhada: não se vê o olho
  espelhada: { color: hex("#9fb4cc"), opacity: 0.6, kind: "lens", metal: 1 },
};

const BODY_Y = 0.97;
/** Ponto da superfície do corpo à frente, em (x, y), a uma distância `r` do centro. */
const skin = (x: number, y: number, r = 1): Vec3 => [x, y, Math.sqrt(Math.max(0.02, r * r - x * x - (y / BODY_Y) ** 2))];
const solid = (color: string, rough = 0.45, metal = 0): Material => ({ color: hex(color), rough, metal });
const smooth = (a: number, b: number, x: number): number => {
  const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

export function buildScene(spec: MascotSpec, tint: string | null): Scene {
  const parts: Part[] = [];
  const put: Put = (name, mesh, mat, at = {}, group = "head") =>
    parts.push({ name, mesh, mat, group, matrix: at instanceof Float32Array ? at : compose(at) });

  const body: Material = tint
    ? { color: hex(tint), metal: 0.72, rough: 0.45, kind: "skin" }
    : { color: hex(SILVER), metal: 0.76, rough: 0.45, kind: "skin" };
  put("corpo", ellipsoid(1, BODY_Y, 1, { cols: 96, rows: 72 }), body);

  glasses(spec, put);
  hat(spec, put);
  outfit(spec.outfit, put);
  accessory(spec.accessory, put);
  signature(spec, put, body);

  put("sombra", plate(circle(1.05, 40), 0), { color: [0, 0, 0], opacity: 0.36, kind: "shadow" },
    { at: [0.02, -1.1, 0.05], rot: [-Math.PI / 2, 0, 0], scale: [1.08, 0.72, 1] }, "floor");

  const bounds = measure(parts);
  return {
    parts, ...bounds,
    face: {
      iris: hex(pick(IRIS, spec.eyes, "#1f72d8")),
      brows: pick(BROWS, spec.brows, 0),
      mouth: pick(MOUTHS, spec.mouth, 1),
    },
    // pálpebra a meio: é o olhar confiante das referências
    restOpen: spec.mouth === "surpresa" || spec.brows === "levantadas" ? 0.92
      : spec.mouth === "canto" || spec.brows === "franzidas" ? 0.50 : 0.62,
    restGaze: spec.accessory === "livro" ? [0, -0.25] : [0, 0],
    lidTilt: spec.brows === "franzidas" ? 0.2 : 0,
  };
}

const CURSOR: [number, number][] = [[0, 0.02], [0, -0.15], [0.037, -0.116], [0.066, -0.178], [0.098, -0.162],
  [0.068, -0.102], [0.118, -0.098]];

type Put = (name: string, mesh: Mesh, mat: Material, at?: Transform | Mat4, group?: Group) => void;

/** Assinatura do Creative AIx: duas janelas em relevo e o cursor verde, grudados na superfície. */
function signature(spec: MascotSpec, put: Put, body: Material): void {
  const spot = spec.hat === "viseira" ? skin(0.6, 0.6, 1)
    : spec.accessory === "lapis" ? skin(-0.6, 0.5, 1)
      : spec.hat !== "nenhum" ? skin(0.64, -0.25, 1) : skin(-0.54, 0.6, 1);
  const normal = normalize(spot);
  const right = normalize(cross([0, 1, 0], normal));
  const up = cross(normal, right);
  const tangent = multiply(new Float32Array([...right, 0, ...up, 0, ...normal, 0, ...add(spot, mul(normal, 0.018)), 1]),
    compose({ scale: 1.3 }));
  const paint = solid("#f2f4f8", 0.28, 0.15);
  const frame = (dx: number, dy: number, dz: number) => tube(roundedRect(0.235, 0.17, 0.032, 4)
    .map(([x, y]) => [x + dx, y + dy, dz] as Vec3), 0.0145, { closed: true, seg: 64, sides: 8 });
  put("assinatura", merge(frame(0.038, 0.048, 0), frame(-0.03, -0.022, 0.02)), paint, tangent);
  put("vidro", plate(roundedRect(0.215, 0.15, 0.022, 3).map(([x, y]) => [x - 0.03, y - 0.022] as [number, number]), 0),
    { ...body, kind: undefined, color: hex("#5d6472"), rough: 0.45 }, multiply(tangent, compose({ at: [0, 0, 0.012] })));
  for (let i = 0; i < 3; i++) {
    put("ponto", sphere(0.0095, 8, 6), paint, multiply(tangent, compose({ at: [-0.11 + i * 0.03, 0.034, 0.028] })));
  }
  put("cursor", plate(CURSOR, 0.026), { color: hex("#86d418"), rough: 0.24, metal: 0.25, glow: 0.14 },
    multiply(tangent, compose({ at: [0.028, -0.03, 0.05], scale: 0.86 })));
}

function glasses(spec: MascotSpec, put: Put): void {
  if (spec.glasses === "nenhum") return;
  const gold = spec.frame === "ouro";
  const frame: Material = { color: hex(pick(FRAME, spec.frame, "#101115")), rough: gold ? 0.2 : 0.14, metal: gold ? 1 : 0.1 };
  const steel: Material = solid("#d7dbe2", 0.22, 1);
  const lens = pick<Material>(LENS, spec.lens, { color: hex("#dfeaf5"), opacity: 0.08, kind: "lens" });
  const R = 1.092;
  const BIG = 1.12;
  const wrap = (x: number, y: number) => Math.sqrt(Math.max(0.05, R * R - x * x - 0.75 * y * y));
  const on = ([x, y]: [number, number]): Vec3 => [x, y, wrap(x, y)];
  const Y = 0.082;
  const eye = (side: number, outline: [number, number][], radius: number, glass: Material = lens) => {
    const points = outline.map(([x, y]) => [side * (0.372 + x * BIG), Y + y * BIG] as [number, number]);
    if (side < 0) points.reverse();
    put("lente", plate(points, 0, (x, y) => wrap(x, y) - 0.006), glass);
    put("aro", tube(points.map(on), radius, { closed: true, seg: 128, sides: 12 }), frame);
  };
  const temples = (reach: number, thick = 0.024) => {
    for (const side of [-1, 1]) {
      put("haste", tube([on([side * reach * 1.09, Y + 0.09]), [side * 0.92, Y + 0.095, 0.53], [side * 1.035, Y + 0.075, 0.14],
        [side * 1.015, Y + 0.01, -0.3]], thick), frame);
    }
  };
  const studs = (x: number, y: number) => {
    for (const side of [-1, 1]) {
      const p = on([side * x, Y + y]);
      put("dobradica", roundedBox(0.07, 0.028, 0.02, 0.009, 6), steel, { at: [p[0], p[1], p[2] + 0.034], rot: [0, side * 0.55, 0] });
    }
  };
  const bridge = (from: number, y: number, thick = 0.022) =>
    put("ponte", tube([on([-from, Y + y]), on([0, Y + y + 0.045]), on([from, Y + y])], thick), frame);

  if (spec.glasses === "quadrado") {
    for (const side of [-1, 1]) eye(side, roundedRect(0.55, 0.335, 0.085), 0.037);
    bridge(0.065, 0.075, 0.03);
    temples(0.615, 0.034);
    studs(0.64, 0.115);
  } else if (spec.glasses === "fino") {
    for (const side of [-1, 1]) eye(side, roundedRect(0.53, 0.29, 0.125), 0.015);
    bridge(0.085, 0.05, 0.012);
    temples(0.605, 0.015);
    for (const side of [-1, 1]) {
      put("plaqueta", sphere(0.022, 12, 10), steel, { at: on([side * 0.085, Y - 0.04]), scale: [0.8, 1.3, 0.6] });
    }
  } else if (spec.glasses === "redondo") {
    for (const side of [-1, 1]) eye(side, circle(0.236, 56), 0.022);
    bridge(0.1, 0.045, 0.018);
    temples(0.578, 0.02);
  } else if (spec.glasses === "esportivo") {
    for (const side of [-1, 1]) {
      eye(side, [[-0.3, 0.075], [-0.17, 0.138], [0.02, 0.17], [0.2, 0.18], [0.345, 0.15], [0.37, 0.045], [0.3, -0.075],
        [0.17, -0.14], [0.0, -0.165], [-0.15, -0.145], [-0.265, -0.07]], 0.043);
    }
    put("barra", tube(([[-0.7, 0.25], [-0.37, 0.275], [0, 0.19], [0.37, 0.275], [0.7, 0.25]] as [number, number][]).map(
      ([x, y]) => on([x, y])), 0.047, { seg: 80, flat: 0.75 }), frame);
    temples(0.69, 0.042);
  } else if (spec.glasses === "pixel") {
    const screen: Material = { color: hex("#0b1a0e"), kind: "screen" };
    for (const side of [-1, 1]) eye(side, roundedRect(0.5, 0.36, 0.07), 0.052, screen);
    bridge(0.1, 0.05, 0.035);
    temples(0.6, 0.042);
  } else {
    eye(1, circle(0.245, 56), 0.03);
    put("corrente", tube([on([0.55, Y - 0.1]), [0.78, -0.3, 0.72], [0.7, -0.62, 0.66], [0.45, -0.78, 0.6]], 0.01), frame);
  }
}

function hat(spec: MascotSpec, put: Put): void {
  const color = pick(CLOTH, spec.hatColor, "#5b3a28");
  const felt: Material = { color: hex(color), rough: 0.92, kind: "felt" };
  const cloth: Material = { color: hex(color), rough: 0.55 };
  const gold: Material = { color: hex("#dbb14f"), metal: 1, rough: 0.22 };
  const ringAt = (y: number, r: number, thick: number, mat: Material, name = "aro") =>
    put(name, tube(circle(r, 48).map(([x, z]) => [x, y, z] as Vec3), thick, { closed: true, seg: 128 }), mat);

  if (spec.hat === "fedora") {
    const at: Transform = { at: [0, 0.43, -0.04], rot: [-0.12, 0, -0.07], scale: 1.06 };
    // aba levantada nos lados e um pouco caída na frente
    const curl = (p: Vec3): Vec3 => [p[0], p[1] + 0.12 * (p[0] / 1.26) ** 4 - 0.035 * Math.max(0, p[2] / 1.22) ** 2, p[2]];
    // copa com o vinco no alto e as duas pinças da frente
    const crease = (p: Vec3): Vec3 => {
      const [x, y, z] = p;
      const dent = Math.exp(-(((Math.abs(Math.atan2(x, z)) - 0.62) / 0.3) ** 2)) * smooth(0.34, 0.74, y);
      const k = 1 - 0.17 * dent;
      return [x * k, y - 0.15 * Math.exp(-((x / 0.21) ** 2)) * smooth(0.64, 0.8, y), z * k];
    };
    put("aba", lathe([[0.77, 0.075], [0.95, 0.016], [1.16, -0.02], [1.27, 0.01], [1.278, 0.05], [1.15, 0.04], [0.95, 0.064],
      [0.79, 0.135]], 96, { squashZ: 0.97, warp: curl }), felt, at);
    put("costura", tube(Array.from({ length: 48 }, (_, i) => {
      const a = (i / 48) * Math.PI * 2;
      return curl([1.195 * Math.sin(a), 0.043, 1.195 * 0.97 * Math.cos(a)]);
    }), 0.0075, { closed: true, seg: 192, sides: 6 }), { color: hex("#8d6a52"), rough: 0.8 }, at);
    put("copa", lathe([[0.805, 0.07], [0.795, 0.25], [0.755, 0.46], [0.705, 0.66], [0.625, 0.785], [0.46, 0.825],
      [0.24, 0.805], [0.001, 0.8]], 96, { squashZ: 0.93, warp: crease }), felt, at);
    put("faixa", lathe([[0.824, 0.09], [0.814, 0.2], [0.793, 0.29]], 96, { squashZ: 0.935 }),
      { color: hex("#121115"), rough: 0.5, kind: "felt" }, at);
    const pin = multiply(compose(at), compose({ at: [0.45, 0.27, 0.72], rot: [-0.04, 0.55, 0] }));
    put("pino-borda", plate(CURSOR, 0.012), solid("#eef3f6", 0.25, 0.7), multiply(pin, compose({ at: [-0.012, 0.012, -0.008], scale: 1.45 })));
    put("pino", plate(CURSOR, 0.02), { color: hex("#3fd0b0"), rough: 0.18, metal: 0.55, glow: 0.1 }, multiply(pin, compose({ scale: 1.2 })));
  } else if (spec.hat === "viseira") {
    const top = 0.555;
    put("tiara", tube(Array.from({ length: 33 }, (_, i) => {
      const a = -1.5 + (3 * i) / 32;
      return [0.87 * Math.sin(a), top + 0.035, 0.87 * Math.cos(a)] as Vec3;
    }), 0.042, { seg: 128, flat: 0.6 }), gold);
    for (const side of [-1, 1]) {
      put("botao", ellipsoid(0.075, 0.115, 0.115), gold, { at: [side * 0.875, top, 0.06] });
      put("botao-aro", tube(circle(0.085, 32).map(([y, z]) => [0, y, z] as Vec3), 0.018, { closed: true, seg: 64 }),
        { ...gold, rough: 0.35 }, { at: [side * 0.935, top, 0.06] });
      put("botao-miolo", sphere(0.055, 24, 16), gold, { at: [side * 0.95, top, 0.06] });
    }
    put("viseira", lathe([[0.855, 0.57], [0.985, 0.49], [1.09, 0.385], [1.15, 0.27]], 96, { phi: [-1.24, 1.24] }),
      { color: hex(spec.hatColor === "verde" ? "#127a36" : color), rough: 0.04, opacity: 0.9, kind: "acrylic" });
    put("viseira-borda", tube(Array.from({ length: 25 }, (_, i) => {
      const a = -1.24 + (2.48 * i) / 24;
      return [1.152 * Math.sin(a), 0.268, 1.152 * Math.cos(a)] as Vec3;
    }), 0.026, { seg: 128 }), { color: hex(color), rough: 0.12, metal: 0.45, glow: 0.3 });
  } else if (spec.hat === "bone") {
    put("copa", ellipsoid(0.945, 0.66, 0.945, { theta: [0, 1.4] }), cloth, { at: [0, 0.42, -0.02] });
    put("aba", lathe([[0.86, 0.53], [1.08, 0.5], [1.3, 0.45], [1.4, 0.41]], 48, { phi: [-0.82, 0.82] }), cloth);
    put("botao", sphere(0.07, 20, 14), cloth, { at: [0, 1.085, -0.02] });
  } else if (spec.hat === "gorro") {
    put("gorro", ellipsoid(0.94, 0.76, 0.94, { theta: [0, 1.52] }), felt, { at: [0, 0.45, -0.03] });
    ringAt(0.53, 0.885, 0.1, felt, "dobra");
    put("pompom", sphere(0.17, 28, 20), { ...felt, rough: 1 }, { at: [0, 1.27, -0.03] });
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
    hair(put, spec.hatColor === "preto" ? "#2b282c" : color);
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
    for (const [a, y, r] of [[-0.6, 0.3, 0.052], [0.35, 0.55, 0.036], [-0.1, 0.86, 0.03], [0.75, 0.26, 0.032], [0.1, 0.24, 0.026]] as const) {
      const radius = 0.82 - (y - 0.06) * 0.6;
      put("estrela", sphere(r, 12, 10), { ...gold, glow: 0.25 },
        multiply(compose(at), compose({ at: [radius * Math.sin(a), y, radius * Math.cos(a)], scale: [1, 1, 0.45] })));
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

/** Topete: um volume de cabelo por baixo e mechas largas por cima, com as pontas soltas. */
function hair(put: Put, color: string): void {
  const base = hex(color);
  const shade = (k: number): Material => ({ color: base.map((c) => Math.min(1, c * k)) as unknown as Vec3,
    rough: 0.36, metal: 0.14, kind: "hair" });
  put("couro", ellipsoid(1.02, BODY_Y * 1.02, 1.02, { theta: [0, 0.72], cols: 64 }), shade(0.85), { rot: [-0.45, 0, 0.08] });
  put("volume", ellipsoid(0.74, 0.34, 0.66, { cols: 64, rows: 36 }), shade(0.9), { at: [-0.02, 0.93, -0.08], rot: [-0.1, 0, -0.12] });
  const lock = (points: Vec3[], thick: number, tone: number) => put("mecha", tube(points,
    (t) => 0.003 + thick * Math.pow(Math.max(0, Math.sin(Math.PI * Math.min(1, t * 0.88 + 0.12))), 0.9) * (1 - 0.5 * t),
    { seg: 56, sides: 24, flat: 0.4 }), shade(tone));
  // crista: sai da esquerda, passa por cima do volume e termina em pontas à direita
  const crest: [number, number, number, number][] = [
    // z, altura do pico, x da ponta, y da ponta
    [0.42, 1.18, 0.78, 1.04], [0.24, 1.30, 0.98, 1.20], [0.04, 1.36, 0.80, 1.34], [-0.18, 1.32, 1.14, 1.06],
    [-0.40, 1.24, 0.98, 0.94],
  ];
  crest.forEach(([z, peak, tx, ty], i) => {
    const x0 = -0.72 + 0.08 * (i % 3);
    lock([[x0, 0.62, z * 0.8], [x0 + 0.08, peak - 0.2, z], [-0.12, peak - 0.02, z * 1.04], [tx * 0.6, peak - 0.06, z],
      [tx, ty, z * 0.86], [tx + 0.12, ty + 0.1, z * 0.8]], 0.23, 0.82 + 0.16 * (i % 3));
  });
  // fios finos por cima das mechas grandes: é o que desenha o cabelo
  for (let i = 0; i < 16; i++) {
    const a = (i * 0.618) % 1, b = (i * 0.377) % 1;
    const z = -0.42 + 0.9 * a, peak = 1.24 + 0.2 * b - 0.12 * Math.abs(z);
    lock([[-0.66 + 0.2 * b, 0.82 + 0.1 * a, z * 0.9], [-0.3 + 0.1 * a, peak, z * 1.08], [0.3 + 0.15 * b, peak + 0.02, z * 1.05],
      [0.86 + 0.3 * a, 1.04 + 0.3 * b - 0.1 * a, z * 0.9]], 0.055, 0.9 + 0.5 * b);
  }
  // franja: do alto para a testa, abrindo em pontas
  const fringe: [number, number, number, number][] = [[-0.82, 0.55, 0.44, 0.17], [-0.56, 0.70, 0.66, 0.19], [-0.24, 0.78, 0.72, 0.15]];
  fringe.forEach(([tx, ty, tz, thick], i) => {
    lock([[0.46 - 0.1 * i, 0.96, 0.14 + 0.08 * i], [0.14 - 0.1 * i, 1.1 - 0.03 * i, 0.48 + 0.03 * i],
      [tx + 0.34, ty + 0.26, tz], [tx, ty, tz * 1.02], [tx - 0.08, ty + 0.06, tz - 0.07]], thick, 0.95 + 0.14 * (i % 2));
  });
  // lateral direita, descendo por trás
  for (let i = 0; i < 4; i++) {
    const k = i / 3;
    lock([[0.3, 0.96 - 0.06 * k, 0.24 - 0.78 * k], [0.8, 0.78 - 0.1 * k, 0.3 - 0.82 * k], [1.0, 0.44 - 0.12 * k, 0.22 - 0.82 * k],
      [1.0, 0.14 - 0.08 * k, 0.14 - 0.78 * k], [1.1, 0.02 - 0.08 * k, 0.08 - 0.78 * k]], 0.15, 0.8 + 0.18 * (i % 2));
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
      put("cordao", tube([skin(side * 0.11, -0.72, 1.09), [side * 0.14, -0.9, 0.72], [side * 0.13, -1.05, 0.66]], 0.016),
        solid("#e9ebef", 0.6));
    }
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
    const lean: Transform = { at: [-0.95, 0.02, 0.62], rot: [0, 0.16, 0.15] };
    put("prancha", plate(outline, 0.085), { color: hex("#f8eed6"), rough: 0.16, kind: "map", map: "surf" }, lean, "prop");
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

/** A água que a prancha levanta: cristas que se enrolam e gotas soltas. */
function splash(put: Put): void {
  const water: Material = { color: hex("#3f9fe6"), rough: 0.03, opacity: 0.66, kind: "lens", glow: 0.3 };
  const foam: Material = { color: hex("#e8f6ff"), rough: 0.1, opacity: 0.85, kind: "lens", glow: 0.5 };
  const crest = (points: Vec3[], thick: number, mat: Material) =>
    put("agua", tube(points, (t) => 0.006 + thick * Math.sin(Math.PI * Math.min(1, t * 0.85 + 0.1)) * (1 - 0.6 * t),
      { seg: 48, sides: 12, flat: 0.7 }), mat, {}, "prop");
  crest([[-1.62, -0.98, 0.62], [-1.3, -1.06, 0.82], [-0.9, -1.04, 0.9], [-0.55, -1.08, 0.82], [-0.3, -1.1, 0.7]], 0.13, water);
  crest([[-1.05, -1.04, 0.86], [-1.36, -0.92, 0.8], [-1.5, -0.74, 0.72], [-1.38, -0.66, 0.68], [-1.3, -0.74, 0.7]], 0.085, water);
  crest([[-0.95, -1.04, 0.92], [-1.14, -0.9, 0.9], [-1.18, -0.72, 0.84], [-1.06, -0.7, 0.82]], 0.07, foam);
  crest([[-0.8, -1.05, 0.93], [-0.6, -0.9, 0.9], [-0.5, -0.92, 0.86], [-0.5, -1.0, 0.86]], 0.065, water);
  crest([[-1.55, -1.04, 0.66], [-1.1, -1.09, 0.95], [-0.6, -1.1, 0.95], [-0.25, -1.12, 0.78]], 0.055, foam);
  for (const [x, y, z, r] of [[-1.62, -0.78, 0.6, 0.048], [-1.55, -0.55, 0.62, 0.03], [-1.42, -0.47, 0.6, 0.018],
    [-1.68, -0.62, 0.55, 0.02], [-1.2, -0.55, 0.8, 0.026], [-0.98, -0.58, 0.9, 0.016], [-0.46, -0.8, 0.9, 0.028],
    [-0.36, -0.95, 0.88, 0.02], [-1.72, -0.95, 0.58, 0.032], [-0.66, -0.74, 0.92, 0.014]] as const) {
    put("agua", sphere(r, 16, 12), foam, { at: [x, y, z] }, "prop");
  }
}

/** Extremos do que aparece, para a câmera enquadrar qualquer combinação de peças. */
function measure(parts: Part[]): { min: Vec3; max: Vec3 } {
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
