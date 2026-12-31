// Chapéu de feltro, gorro de tricô, boina e cabelo dos originais, modelados pelas artes de referência.
// Medidas com a cabeça de raio 1 na origem; quem chama já leva o conjunto para outra silhueta.
import { curve, ellipsoid, lathe, merge, plate, roundedBox, surface, tube, type Mesh } from "./geometry";
import { CURSOR, hex, solid, type Material, type Put } from "./kit";
import { compose, multiply, type Transform, type Vec3 } from "./math";

const smooth = (a: number, b: number, x: number): number => {
  const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const COBALT = "#083a8e";

/** Pespontos: traços curtos sobre uma linha fechada. */
const stitches = (at: (t: number) => Vec3, count: number, thick = 0.0065): Mesh =>
  merge(...Array.from({ length: count }, (_, i) => tube([at(i / count), at((i + 0.3) / count), at((i + 0.58) / count)], thick, { seg: 3, sides: 5 })));

/** O cursor verde de borda metálica, preso num ponto da peça. */
function pin(put: Put, at: Transform, spot: Transform, size: number): void {
  const base = multiply(compose(at), compose(spot));
  put("pino-borda", plate(CURSOR.map(([x, y]) => [x * size, y * size] as [number, number]), 0.028), solid("#c9cdd2", 0.25, 0.85), base);
  put("pino", plate(CURSOR.map(([x, y]) => [(x - 0.05) * size * 0.84 + 0.05 * size, (y + 0.075) * size * 0.84 - 0.075 * size] as [number, number]), 0.028),
    { color: hex("#84d21c"), rough: 0.3, glow: 0.12 }, multiply(base, compose({ at: [0, 0, 0.016] })));
}

/** Fedora: copa com vinco e pinças, aba que cai na frente e levanta dos lados, e fita na cor da marca no feltro escuro. */
export function fedora(put: Put, felt: Material, dark: boolean): void {
  const at: Transform = { at: [0.09, 0.58, -0.03], rot: [-0.05, 0, -0.14] };
  const crease = ([x, y, z]: Vec3): Vec3 => {
    const pinch = Math.exp(-(((Math.abs(Math.atan2(x, z)) - 0.62) / 0.34) ** 2)) * smooth(0.42, 0.84, y);
    const k = 1 - 0.2 * pinch;
    return [x * k, y - 0.17 * Math.exp(-(((x - 0.06) / 0.23) ** 2)) * smooth(0.68, 0.88, y) - 0.05 * pinch, z * k];
  };
  const fall = ([x, y, z]: Vec3): Vec3 => {
    const out = smooth(0.8, 1.19, Math.hypot(x, z));
    return [x, y + out * (0.05 * (x / 1.19) ** 2 - 0.11 * Math.max(0, z) - 0.2 * Math.max(0, -z)), z];
  };
  put("aba", lathe([[0.78, 0.2], [0.86, 0.165], [0.98, 0.14], [1.09, 0.13], [1.165, 0.137], [1.2, 0.108], [1.165, 0.075],
    [1.0, 0.075], [0.82, 0.085], [0.58, 0.1]], 112, { squashZ: 0.96, warp: fall }), felt, at);
  put("costura", stitches((t) => {
    const a = t * Math.PI * 2;
    return fall([1.15 * Math.sin(a), 0.13, 1.15 * 0.96 * Math.cos(a)]);
  }, 110, 0.0045), solid(dark ? "#8d8d93" : "#c39a78", 0.8), at);
  put("copa", lathe([[0.81, 0.14], [0.795, 0.28], [0.76, 0.45], [0.7, 0.62], [0.61, 0.78], [0.48, 0.885], [0.28, 0.925], [0.001, 0.92]], 112,
    { squashZ: 0.94, warp: crease }), felt, at);
  put("faixa", lathe([[0.826, 0.15], [0.82, 0.25], [0.8, 0.345]], 96, { squashZ: 0.945 }),
    { color: hex(dark ? COBALT : "#1a1719"), rough: 0.7, kind: "felt" }, at);
  pin(put, at, { at: [0.5, 0.36, 0.67], rot: [-0.08, 0.28, 0.1] }, 1.2);
}

/** Leva o desenho do tricô para a malha: quantas nervuras na volta e quantos pontos na altura. */
function knitted(mesh: Mesh, ribs: number, rows: number): Mesh {
  const uvs = mesh.uvs.map((v, i) => v * (i % 2 ? rows : ribs));
  return { ...mesh, uvs };
}

/** Gorro de tricô com a barra dobrada; `short` é a touca curta de pescador, sem pompom. */
export function beanie(put: Put, wool: Material, short: boolean): void {
  const knit: Material = { ...wool, kind: "knit" };
  const at: Transform = { at: [0, 0.02, -0.02], rot: [-0.13, 0, 0] };
  const crown: [number, number][] = short ? [[0.9, 0.7], [0.87, 0.86], [0.76, 1.01], [0.55, 1.11], [0.28, 1.15], [0.001, 1.16]]
    : [[0.9, 0.7], [0.885, 0.86], [0.8, 1.02], [0.62, 1.17], [0.37, 1.265], [0.16, 1.29], [0.001, 1.295]];
  put("gorro", knitted(lathe(crown, 128), 118, 26), knit, at);
  // a barra é um rolo macio: sobe por fora, vira no alto e entra na touca
  put("dobra", knitted(lathe([[0.84, 0.47], [0.93, 0.43], [0.99, 0.47], [1.015, 0.57], [1.005, 0.7], [0.965, 0.8], [0.9, 0.83], [0.84, 0.79]], 128),
    118, 14), knit, at);
  if (short) {
    put("etiqueta", roundedBox(0.2, 0.13, 0.03, 0.012, 6), { color: hex("#c7f52b"), rough: 0.7 }, { at: [0.31, 0.77, 0.94], rot: [-0.1, 0.31, 0] });
    return;
  }
  // pompom: uma bola de fios, com a superfície arrepiada
  put("pompom", surface(96, 64, (u, v) => {
    const a = u * Math.PI * 2, b = v * Math.PI;
    const fuzz = Math.sin(a * 23 + Math.sin(b * 17) * 2) * Math.sin(b * 29 + Math.sin(a * 9) * 1.7);
    const r = 0.225 * (1 + 0.032 * fuzz * Math.sin(b));
    return [r * Math.sin(b) * Math.sin(a), r * Math.cos(b), r * Math.sin(b) * Math.cos(a)];
  }), { ...wool, rough: 1 }, { at: [0, 1.42, -0.19] });
}

/** Boina de feltro: sai da tira de couro pespontada, sobe à esquerda e cai cheia sobre o lado direito. */
export function beret(put: Put, felt: Material, band: string): void {
  const at: Transform = { at: [0.11, 0.54, -0.09], rot: [-0.17, 0, -0.2] };
  // o perfil muda em volta da cabeça: rente à esquerda, cheio e caído à direita
  const profiles = new Map<number, (t: number) => Vec3>();
  const profile = (u: number): ((t: number) => Vec3) => {
    const known = profiles.get(u);
    if (known) return known;
    const right = (0.5 + 0.5 * Math.sin(u * Math.PI * 2)) ** 1.5;
    const b = 0.05 + 0.36 * right, low = 0.19 - 0.24 * right;
    const made = curve([[0.8, 0.13, 0], [0.8 + 0.62 * b, low, 0], [0.8 + b, low + 0.13, 0], [0.78 + 0.95 * b, low + 0.29, 0],
      [0.64 + 0.8 * b, 0.6 - 0.12 * right, 0], [0.36 + 0.45 * b, 0.69 - 0.05 * right, 0], [0.001, 0.7, 0]], false);
    profiles.set(u, made);
    return made;
  };
  put("boina", surface(120, 72, (u, v) => {
    const a = u * Math.PI * 2, t = 1 - v, [r, y] = profile(u)(t);
    const fold = (0.014 * Math.sin(a * 6 + 1.1) + 0.01 * Math.sin(a * 11)) * Math.sin(Math.PI * t);
    return [r * Math.sin(a) + 0.28 * t ** 3, y + fold, r * Math.cos(a) * 0.98];
  }), felt, at);
  put("talo", tube([[0.28, 0.66, 0], [0.31, 0.78, 0], [0.37, 0.87, 0.01], [0.42, 0.9, 0.01]], (t) => 0.04 + 0.014 * t, { seg: 32 }), felt, at);
  put("debrum", lathe([[0.77, 0.0], [0.825, 0.012], [0.83, 0.075], [0.81, 0.14], [0.76, 0.17]], 112), { color: hex(band), rough: 0.5 }, at);
  put("costura", stitches((t) => [0.833 * Math.sin(t * Math.PI * 2), 0.098, 0.833 * Math.cos(t * Math.PI * 2)], 104, 0.0036),
    solid("#4d5c96", 0.7), at);
}

type Lock = readonly [points: Vec3[], thick: number, tone: number];
/** Cabelo jogado para trás: mechas largas que nascem na têmpora esquerda e terminam em pontas viradas para cima. */
const LOCKS: readonly Lock[] = [
  [[[-0.8, 0.6, -0.34], [-0.42, 1.18, -0.24], [0.2, 1.3, -0.22], [0.7, 1.12, -0.22], [1.02, 1.04, -0.22], [1.3, 1.14, -0.24]], 0.22, 0.8],
  [[[-0.82, 0.68, -0.12], [-0.44, 1.26, 0.06], [0.08, 1.38, 0.1], [0.5, 1.3, 0.1], [0.8, 1.36, 0.04], [0.94, 1.54, 0.0]], 0.23, 0.95],
  [[[0.24, 1.02, 0.02], [0.82, 0.86, 0.0], [1.05, 0.52, -0.1], [1.07, 0.18, -0.18], [1.17, 0.02, -0.2]], 0.19, 0.78],
  [[[-0.88, 0.62, 0.08], [-0.54, 1.12, 0.32], [0.0, 1.28, 0.42], [0.48, 1.16, 0.42], [0.84, 1.12, 0.32], [1.1, 1.24, 0.24], [1.18, 1.38, 0.2]], 0.23, 1.08],
  [[[0.12, 1.06, 0.34], [0.66, 0.96, 0.36], [0.96, 0.72, 0.24], [1.1, 0.46, 0.1], [1.24, 0.42, 0.06]], 0.18, 0.92],
  [[[-0.92, 0.5, 0.22], [-0.66, 0.92, 0.5], [-0.12, 1.08, 0.64], [0.4, 0.94, 0.62], [0.82, 0.86, 0.48], [1.14, 0.94, 0.36], [1.27, 1.08, 0.32]], 0.21, 0.98],
  [[[-0.93, 0.36, 0.3], [-0.74, 0.72, 0.56], [-0.24, 0.88, 0.75], [0.26, 0.77, 0.74], [0.66, 0.64, 0.64], [0.98, 0.62, 0.48], [1.13, 0.7, 0.42]], 0.17, 1.12],
  [[[-0.5, 1.0, 0.44], [-0.8, 0.8, 0.44], [-0.97, 0.52, 0.28], [-1.04, 0.24, 0.12]], 0.14, 0.86],
];

export function hair(put: Put, color: string): void {
  const base = hex(color);
  const shade = (k: number): Material => ({ color: base.map((c) => Math.min(1, c * k)) as unknown as Vec3, rough: 0.34, metal: 0.1, kind: "hair" });
  put("couro", ellipsoid(1.03, 1.0, 1.03, { theta: [0, 0.86], cols: 64 }), shade(0.6), { rot: [-0.34, 0, -0.06] });
  put("volume", ellipsoid(0.8, 0.42, 0.68, { cols: 64, rows: 36 }), shade(0.7), { at: [0.02, 0.86, -0.02], rot: [-0.06, 0, -0.06] });
  const lock = (points: Vec3[], thick: number, tone: number) => put("mecha", tube(points,
    (t) => 0.004 + thick * Math.sin(Math.PI * Math.min(1, t * 0.86 + 0.14)) ** 0.8 * (1 - 0.42 * t), { seg: 44, sides: thick > 0.1 ? 22 : 12, flat: 0.5 }), shade(tone));
  LOCKS.forEach(([points, thick, tone], i) => {
    lock(points, thick, tone);
    // cada mecha leva dois fios soltos por cima: é o que desenha o cabelo
    for (const k of [-1, 1]) {
      lock(points.map(([x, y, z], j) => [x + 0.05 * k * (j / points.length), y + 0.045 + 0.05 * k, z + 0.075 - 0.03 * k] as Vec3),
        thick * 0.36, tone * (k > 0 ? 1.45 : 1.15) + 0.04 * (i % 3));
    }
  });
}
