// Silhuetas do corpo. Cada uma é um contorno 2D (raio em função do ângulo, 0 = topo, sentido horário) inflado como um
// brinquedo de vinil. A mesma fórmula dá a malha, a frente do rosto, a volta do pescoço e onde o chapéu assenta:
// óculos, colar e chapéu acompanham qualquer corpo sem ajuste peça a peça.
import { ellipsoid, surface, type Mesh } from "./geometry";
import { normalize, transformPoint, type Mat4, type Vec3 } from "./math";

interface Outline {
  radius: (t: number) => number;
  /** Meia espessura e quanto a frente é cheia (2 = bola, 4 = almofada). */
  depth: number;
  puff: number;
  /** Altura do centro. */
  lift?: number;
  /** Tamanho do chapéu em relação ao da cabeça redonda. */
  hat: number;
  /** A ponta do alto dobra para o lado, como a crista de uma onda. */
  curl?: boolean;
}

/** Quadrado de cantos macios de meia largura `a` e meia altura `b`; `n` maior = mais quadrado. */
const squircle = (a: number, b: number, n: number) => (t: number) =>
  (Math.abs(Math.sin(t) / a) ** n + Math.abs(Math.cos(t) / b) ** n) ** (-1 / n);
const bump = (t: number, width: number) => {
  const d = Math.atan2(Math.sin(t), Math.cos(t)) / width;
  return Math.exp(-d * d);
};
/** Pétalas: círculos em volta do centro, com o vale entre eles arredondado. */
const petals = (count: number, reach: number, size: number) => (t: number) => {
  const step = Math.PI / count;
  const d = step * (2 / Math.PI) * Math.asin(0.985 * Math.sin((t * count) / 2));
  return reach * Math.cos(d) + Math.sqrt(size * size - (reach * Math.sin(d)) ** 2);
};

const OUTLINES: Readonly<Record<string, Outline>> = {
  seixo: { radius: (t) => squircle(1.08, 0.9, 2.35)(t) * (1 - 0.035 * Math.cos(t) + 0.02 * Math.sin(t)), depth: 0.9, puff: 2.3, hat: 0.74 },
  gota: { radius: (t) => 0.925 + 0.095 * Math.cos(3 * t) + 0.1 * bump(t, 0.34), depth: 0.88, puff: 2.3, hat: 0.6 },
  onda: { radius: (t) => squircle(1, 0.92, 2.2)(t) + 0.62 * bump(t, 0.36), depth: 0.9, puff: 2.25, hat: 0.72, curl: true },
  parafina: { radius: (t) => squircle(0.95, 0.92, 4.6)(t + 0.05) * (1 - 0.022 * Math.cos(4 * t)), depth: 0.8, puff: 2.9, hat: 0.86 },
  hibisco: { radius: petals(5, 0.55, 0.5), depth: 0.8, puff: 2.5, hat: 0.52 },
  sol: { radius: (t) => 0.95 + 0.062 * Math.cos(11 * t), depth: 0.84, puff: 2.5, hat: 0.68 },
  longboard: { radius: squircle(0.86, 1.1, 2.7), depth: 0.82, puff: 2.5, lift: 0.1, hat: 0.78 },
};

export interface Shape {
  /** A cabeça redonda dos mascotes que já existiam. */
  round: boolean;
  mesh: Mesh;
  /** Profundidade da frente em (x, y), num corpo `r` vezes maior (1 = a própria pele). */
  front: (x: number, y: number, r?: number) => number;
  /** Ponto na volta do corpo: ângulo (0 = frente), altura e distância da pele. */
  around: (angle: number, y: number, gap?: number) => Vec3;
  /** Onde assenta um chapéu feito para a cabeça redonda, cuja boca tem raio `r` na altura `y`. */
  hat: (r: number, y: number) => { at: Vec3; scale: number };
  /** Escala do que envolve o corpo inteiro (capacete). */
  hug: Vec3;
  top: number;
  /** Veste no corpo uma peça desenhada para a cabeça redonda: mantém o ângulo e a distância da pele de cada ponto
   *  (roupa um pouco mais alta, porque o corpo novo é mais cheio embaixo). */
  drape: (mesh: Mesh, matrix: Mat4) => Mesh;
}

export const ROUND_Y = 0.97;
/** Distância da pele a partir da qual a peça já não está encostada. */
const LOOSE = 0.14;
const cache = new Map<string, Shape>();

/** `capped`: com chapéu, a crista da onda fica escondida em vez de atravessar o tecido. */
export function shapeOf(id: string, capped = false): Shape {
  const source = OUTLINES[id];
  const key = source ? `${id}${capped && source.curl ? "+" : ""}` : "";
  const found = cache.get(key);
  if (found) return found;
  const made = source ? inflate(capped && source.curl ? { ...source, radius: squircle(1, 0.92, 2.2), curl: false } : source) : round();
  cache.set(key, made);
  return made;
}

const roundAt = (y: number) => Math.sqrt(Math.max(0, 1 - (y / ROUND_Y) ** 2));

function round(): Shape {
  return {
    round: true,
    mesh: ellipsoid(1, ROUND_Y, 1, { cols: 96, rows: 72 }),
    front: (x, y, r = 1) => Math.sqrt(Math.max(0.02, r * r - x * x - (y / ROUND_Y) ** 2)),
    around: (angle, y, gap = 0) => {
      const r = roundAt(y) + gap;
      return [r * Math.sin(angle), y, r * Math.cos(angle)];
    },
    hat: () => ({ at: [0, 0, 0], scale: 1 }),
    hug: [1, 1, 1],
    top: ROUND_Y,
    drape: () => { throw new Error("a cabeça redonda usa a peça como ela é"); },
  };
}

function inflate({ radius, depth, puff, lift = 0, hat, curl }: Outline): Shape {
  const planar = (x: number, y: number) => (Math.hypot(x, y - lift) / radius(Math.atan2(x, y - lift))) ** puff;
  const front = (x: number, y: number, r = 1) => depth * Math.max(0.0005, 1 - planar(x, y)) ** (1 / puff) + r - 1;
  const bisect = (low: number, high: number, inside: (v: number) => boolean) => {
    for (let i = 0; i < 26; i++) {
      const mid = (low + high) / 2;
      if (inside(mid)) low = mid;
      else high = mid;
    }
    return low;
  };
  const around = (angle: number, y: number, gap = 0): Vec3 => {
    const sx = Math.sin(angle), cz = Math.cos(angle);
    const r = bisect(0, 1.6, (v) => planar(v * sx, y) + Math.abs((v * cz) / depth) ** puff < 1) + gap;
    return [r * sx, y, r * cz];
  };
  const waist = (angle: number) => {
    const [x, , z] = around(angle, 0);
    return Math.hypot(x, z);
  };
  const top = lift + squash(radius(0), curl), bottom = lift - radius(Math.PI);
  return {
    round: false,
    mesh: surface(144, 96, (u, v) => {
      const phi = u * Math.PI * 2, theta = v * Math.PI;
      const x = Math.sin(theta) * Math.sin(phi), y = Math.cos(theta), z = Math.sin(theta) * Math.cos(phi);
      const flat = Math.hypot(x, y);
      const r = ((flat / radius(Math.atan2(x, y))) ** puff + (Math.abs(z) / depth) ** puff) ** (-1 / puff);
      return curl ? crest([x * r, y * r + lift, z * r]) : [x * r, y * r + lift, z * r];
    }),
    front,
    around,
    // desce até a boca do chapéu encostar no corpo, de lado ou de frente
    hat: (r, y) => {
      const rest = bisect(lift, 1.7, (h) => planar(hat * r, h) < 1 || front(0, h) > hat * r * 1.04);
      return { at: [0, rest - hat * y - 0.02, 0], scale: hat };
    },
    hug: [around(Math.PI / 2, 0)[0], top / ROUND_Y, depth],
    top,
    drape: (mesh, matrix) => {
      const positions = new Float32Array(mesh.positions.length), normals = new Float32Array(mesh.normals.length);
      for (let i = 0; i < positions.length; i += 3) {
        const [x, y, z] = transformPoint(matrix, [mesh.positions[i]!, mesh.positions[i + 1]!, mesh.positions[i + 2]!]);
        const [a, b, c] = [mesh.normals[i]!, mesh.normals[i + 1]!, mesh.normals[i + 2]!];
        const angle = Math.atan2(x, z), far = Math.hypot(x, z), gap = far - roundAt(y);
        const h = y * (y > 0 ? top : -bottom * 0.86) / ROUND_Y;
        const [px, , pz] = around(angle, h, Math.min(gap, LOOSE));
        // o que pende solto (gravata, pingente) cai reto em vez de seguir a barriga
        const r = gap <= LOOSE ? Math.hypot(px, pz) : Math.max(Math.hypot(px, pz), far * waist(angle));
        positions.set([r * Math.sin(angle), h, r * Math.cos(angle)], i);
        normals.set(normalize([matrix[0]! * a + matrix[4]! * b + matrix[8]! * c, matrix[1]! * a + matrix[5]! * b + matrix[9]! * c,
          matrix[2]! * a + matrix[6]! * b + matrix[10]! * c]), i);
      }
      return { ...mesh, positions, normals };
    },
  };
}

/** Altura do corpo sem a crista: é nela que as peças se apoiam. */
const squash = (height: number, curl = false) => (curl ? 0.92 : height);

/** Enrola o que passa do alto do corpo num arco, como uma viga que dobra. */
function crest([x, y, z]: Vec3): Vec3 {
  const over = y - 0.78;
  if (over <= -0.1) return [x, y, z];
  const d = (over + 0.1) ** 2 / (over + 0.32);
  const k = 2.7, a = d * k, shrink = 1 - 0.25 * Math.min(1, d);
  const base = y - d;
  return [Math.sin(a / 2) ** 2 * (2 / k) + x * Math.cos(a) * shrink, base + Math.sin(a) / k - x * Math.sin(a) * shrink, z * shrink];
}

/** Contorno para o desenho em SVG das máquinas sem WebGL2, já no viewBox de 200. */
export function silhouette(id: string): string {
  const source = OUTLINES[id];
  if (!source) return "";
  const points = Array.from({ length: 96 }, (_, i) => {
    const t = (i / 96) * Math.PI * 2, r = source.radius(t);
    const p: Vec3 = [r * Math.sin(t), r * Math.cos(t) + (source.lift ?? 0), 0];
    const [x, y] = source.curl ? crest(p) : p;
    return `${(100 + x * 70).toFixed(1)} ${(112 - y * 70).toFixed(1)}`;
  });
  return `M${points.join("L")}Z`;
}
