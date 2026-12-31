// Óculos e sobrancelhas. As armações são chapas de acetato com volume: um contorno de fora, um de dentro e a curva do rosto.
// Medidas tiradas das artes de referência, com a cabeça de raio 1; nas outras silhuetas a armação encolhe junto com o rosto.
import type { MascotSpec } from "../mascot";
import { circle, loop, plate, rim, roundedBox, roundedRect, sphere, star, surface, tube } from "./geometry";
import { hex, solid, type Material, type Put } from "./kit";
import type { Vec3 } from "./math";
import type { Shape } from "./shape";

type Outline = [number, number][];

export const FRAME: Record<string, string> = { preto: "#0d0e11", ouro: "#d8ab4e", vermelho: "#c4292b", azul: "#1f3f8c", branco: "#eae4d6",
  tartaruga: "#6e3b17", lima: "#b4e019" };
const LENS: Record<string, Material> = {
  clara: { color: hex("#cfe4f7"), opacity: 0.07, kind: "lens" },
  fume: { color: hex("#26313f"), opacity: 0.22, kind: "lens" },
  azul: { color: hex("#3a86f0"), opacity: 0.13, kind: "lens" },
  vermelha: { color: hex("#ff4a10"), opacity: 0.76, kind: "lens", metal: 1 },
  espelhada: { color: hex("#9fb4cc"), opacity: 0.6, kind: "lens", metal: 1 },
};

/** Altura do centro das lentes e dos olhos. */
const EYE_Y = 0.155;
export const lensY = (spec: MascotSpec) => (spec.glasses === "redondo" ? 0.115 : EYE_Y);
/** Distância de cada lente ao centro do rosto. */
export const lensX = (shape: Shape) => (shape.round ? 0.445 : 0.372);

/** Armação larga dos anos 50, com a ponta de fora erguida: contorno de dentro e de fora, ponto a ponto. */
const WAYFARER: readonly [Outline, Outline] = [
  [[-0.33, 0.02], [-0.3, 0.1], [-0.11, 0.165], [0.12, 0.19], [0.3, 0.178], [0.362, 0.11], [0.345, -0.015], [0.275, -0.13], [0.11, -0.196],
    [-0.09, -0.204], [-0.245, -0.165], [-0.315, -0.08]],
  [[-0.376, 0.03], [-0.36, 0.145], [-0.13, 0.222], [0.12, 0.247], [0.36, 0.258], [0.485, 0.2], [0.42, 0.02], [0.325, -0.16], [0.13, -0.233],
    [-0.1, -0.241], [-0.285, -0.2], [-0.36, -0.088]],
];
/** Óculos esportivos que abraçam o rosto. */
const SPORT: readonly [Outline, Outline] = [
  [[-0.36, -0.03], [-0.27, 0.05], [-0.06, 0.09], [0.18, 0.115], [0.36, 0.11], [0.395, 0.03], [0.31, -0.115], [0.14, -0.205], [-0.06, -0.23],
    [-0.24, -0.195], [-0.335, -0.11]],
  [[-0.415, 0.0], [-0.3, 0.115], [-0.06, 0.16], [0.2, 0.185], [0.42, 0.205], [0.54, 0.15], [0.365, -0.15], [0.165, -0.255], [-0.07, -0.28],
    [-0.285, -0.24], [-0.395, -0.13]],
];

export function glasses(spec: MascotSpec, put: Put, shape: Shape): void {
  if (spec.glasses === "nenhum") return;
  const gold = spec.frame === "ouro";
  const frame: Material = { color: hex(FRAME[spec.frame] ?? FRAME.preto!), rough: gold ? 0.2 : 0.16, metal: gold ? 1 : 0.1 };
  const steel = solid("#d7dbe2", 0.22, 1);
  const lens = LENS[spec.lens] ?? LENS.clara!;
  const gx = lensX(shape), gy = lensY(spec), size = shape.round ? 1 : 0.8;
  // na cabeça redonda a armação segue a esfera; nos outros corpos é quase plana, com a curva suave de óculos de verdade
  const wrap = shape.round ? (x: number, y: number) => Math.sqrt(Math.max(0.05, 1.18 - x * x - 0.75 * y * y))
    : (x: number, y: number) => shape.front(0, y * 0.5, 1.075) - 0.24 * x * x;
  const on = (x: number, y: number): Vec3 => [x, y, wrap(x, y)];
  const place = (outline: Outline, side: number): Outline => {
    const points = outline.map(([x, y]) => [side * (gx + x * size), gy + y * size] as [number, number]);
    return side < 0 ? points.reverse() : points;
  };
  /** Lente e aro de chapa entre os dois contornos, dos dois lados. */
  const pair = ([inner, outer]: readonly [Outline, Outline], depth: number, glass = lens) => {
    for (const side of [-1, 1]) {
      const hole = place(inner, side);
      put("lente", plate(loop(hole, 72), 0, (x, y) => wrap(x, y) - 0.012), glass);
      put("aro", rim(hole, place(outer, side), depth, wrap), frame);
    }
  };
  /** Aro fino de arame, da espessura dada. */
  const wire = (outline: Outline, half: number, glass = lens) => pair([outline.map(([x, y]) => grow(x, y, -half)),
    outline.map(([x, y]) => grow(x, y, half))], half * 2.2, glass);
  /** Haste: uma tira que sai da ponta da armação e contorna a cabeça até atrás. */
  const arms = (reach: number, y: number, half: number, thick = 0.02) => {
    for (const side of [-1, 1]) {
      const [x0, y0, z0] = on(side * (gx + reach * size), gy + y * size);
      const a0 = Math.atan2(x0, z0), [bx, , bz] = shape.around(a0, y0);
      const gap = Math.max(0.03, Math.hypot(x0, z0) - Math.hypot(bx, bz) - 0.02);
      put("haste", surface(14, 40, (u, v) => {
        const c = u * Math.PI * 2, angle = a0 + (side * 2.75 - a0) * v;
        const h = half * size * (1 - 0.25 * v), flat = Math.cos(c);
        return shape.around(angle, y0 - 0.12 * v * v + h * Math.sign(flat) * Math.abs(flat) ** 0.5,
          gap + (0.035 - gap) * Math.min(1, v * 4) + thick * Math.sin(c));
      }), frame);
    }
  };
  const rivets = (x: number, y: number, r = 0.023) => {
    for (const side of [-1, 1]) {
      const p = on(side * (gx + x * size), gy + y * size);
      put("dobradica", sphere(r * size, 18, 12), steel, { at: [p[0], p[1], p[2] + 0.03], scale: [1, 1, 0.7] });
    }
  };
  const bridge = (from: number, y: number, thick: number, rise = 0.03) => {
    const x = gx - from * size, h = gy + y * size;
    put("ponte", tube([on(-x, h), on(-x * 0.4, h + rise), on(x * 0.4, h + rise), on(x, h)], thick * size, { flat: 0.7, seg: 40 }), frame);
  };

  if (spec.glasses === "quadrado") {
    pair(WAYFARER, 0.06);
    bridge(0.35, 0.12, 0.042, 0.014);
    arms(0.44, 0.17, 0.058);
    rivets(0.415, 0.16);
  } else if (spec.glasses === "esportivo") {
    pair(SPORT, 0.07);
    bridge(0.33, 0.045, 0.062, 0);
    arms(0.48, 0.12, 0.07);
    rivets(0.45, 0.125);
  } else if (spec.glasses === "redondo") {
    wire(circle(0.305, 40), 0.018);
    bridge(0.33, 0.02, 0.022, 0.045);
    arms(0.33, 0.04, 0.03, 0.014);
    for (const side of [-1, 1]) {
      const p = on(side * (gx + 0.375 * size), gy + 0.04 * size);
      put("ponteira", roundedBox(0.1 * size, 0.07 * size, 0.045, 0.014, 6), frame, { at: p, rot: [0, side * 0.95, 0] });
    }
    rivets(0.37, 0.04, 0.019);
  } else if (spec.glasses === "fino") {
    wire(roundedRect(0.68, 0.42, 0.15, 4), 0.013);
    bridge(0.335, 0.06, 0.014, 0.02);
    arms(0.35, 0.06, 0.02, 0.012);
    for (const side of [-1, 1]) {
      const p = on(side * (gx - 0.36 * size), gy - 0.03);
      put("plaqueta", sphere(0.022, 12, 10), steel, { at: p, scale: [0.8, 1.3, 0.6] });
    }
  } else if (spec.glasses === "retro") {               // acetato grosso, mais largo em cima
    pair([[[-0.24, 0.02], [-0.23, 0.13], [0.0, 0.15], [0.24, 0.165], [0.285, 0.1], [0.24, -0.06], [0.13, -0.15], [-0.09, -0.155], [-0.21, -0.08]],
      [[-0.32, 0.03], [-0.3, 0.205], [0.0, 0.225], [0.3, 0.255], [0.38, 0.13], [0.315, -0.09], [0.17, -0.222], [-0.12, -0.226],
        [-0.285, -0.11]]], 0.07);
    bridge(0.28, 0.1, 0.045);
    arms(0.33, 0.15, 0.06);
    rivets(0.315, 0.165);
  } else if (spec.glasses === "oval") {                // oval estreito dos anos 90
    wire(circle(1, 40).map(([x, y]) => [x * 0.31, y * 0.17]), 0.026);
    bridge(0.31, 0.02, 0.022);
    arms(0.32, 0.02, 0.03);
  } else if (spec.glasses === "estrela" || spec.glasses === "coracao") {
    for (const side of [-1, 1]) {
      const points = place(spec.glasses === "estrela" ? star(0.34, 0.18) : heart(0.29), side);
      put("lente", plate(points, 0, (x, y) => wrap(x, y) - 0.006), lens);
      put("aro", tube(points.map(([x, y]) => on(x, y)), 0.034 * size, { closed: true, seg: 128, sides: 12 }), frame);
    }
    bridge(0.27, 0.05, 0.026);
    arms(0.3, 0.09, 0.034);
  } else if (spec.glasses === "pixel") {
    pair([roundedRect(0.52, 0.36, 0.05, 3), roundedRect(0.66, 0.5, 0.1, 3)], 0.075, { color: hex("#0b1a0e"), kind: "screen" });
    bridge(0.32, 0.05, 0.045);
    arms(0.32, 0.1, 0.055);
  } else {                                             // monóculo: só do lado direito, com a corrente
    const round = place(circle(0.3, 40), 1);
    put("lente", plate(round, 0, (x, y) => wrap(x, y) - 0.006), lens);
    put("aro", tube(round.map(([x, y]) => on(x, y)), 0.032 * size, { closed: true, seg: 128, sides: 12 }), frame);
    put("corrente", tube([on(gx + 0.24 * size, gy - 0.2 * size), [0.86, -0.34, 0.66], [0.76, -0.64, 0.62], [0.48, -0.8, 0.6]], 0.01), frame);
  }
}

/** Sobrancelhas em relevo, só nos olhos realistas: linha do meio de dentro para fora, em (x, y). */
const BROWS: Readonly<Record<string, Outline>> = {
  retas: [[0.15, 0.4], [0.28, 0.435], [0.43, 0.46], [0.58, 0.455], [0.7, 0.42]],
  arqueadas: [[0.17, 0.4], [0.28, 0.465], [0.42, 0.505], [0.57, 0.485], [0.7, 0.4]],
  franzidas: [[0.13, 0.36], [0.24, 0.418], [0.4, 0.485], [0.55, 0.515], [0.7, 0.475]],
  levantadas: [[0.17, 0.47], [0.28, 0.54], [0.42, 0.58], [0.57, 0.555], [0.7, 0.47]],
};

export function brows(spec: MascotSpec, put: Put, shape: Shape): void {
  const line = BROWS[spec.brows];
  if (!line) return;
  const tall = ["redondo", "estrela", "coracao"].includes(spec.glasses) ? 0.06 : 0;
  const k = shape.round ? 1 : 0.84;
  for (const side of [-1, 1]) {
    put("sobrancelha", tube(line.map(([x, y]) => [side * x * k, (y + tall) * k, shape.front(x * k, (y + tall) * k, 1.012)] as Vec3),
      // grossa e cheia perto do nariz, afinando até a ponta de fora
      (t) => 0.004 + 0.036 * k * Math.min(1, (t * 9 + 0.05) ** 0.5) * (1 - 0.86 * t ** 1.9), { seg: 48, sides: 14, flat: 0.62 }),
      solid("#141416", 0.7));
  }
}

/** Empurra um ponto do contorno para fora (ou para dentro) na direção do centro. */
function grow(x: number, y: number, by: number): [number, number] {
  const r = Math.hypot(x, y) || 1;
  return [x * (1 + by / r), y * (1 + by / r)];
}

/** Contorno de coração com meia largura `half`. */
function heart(half: number): Outline {
  return Array.from({ length: 48 }, (_, i) => {
    const t = (i / 48) * Math.PI * 2;
    const y = (13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t) + 2) / 16;
    return [Math.sin(t) ** 3 * half, y * half * 1.02];
  });
}
