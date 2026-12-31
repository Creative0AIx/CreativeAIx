// Malhas geradas por código: é a "fonte editável" dos mascotes (e o que vai para o GLB).
import { add, cross, mul, normalize, sub, type Vec3 } from "./math";

export interface Mesh {
  positions: Float32Array;
  normals: Float32Array;
  uvs: Float32Array;
  indices: Uint32Array;
}

/** Grade (u,v) -> ponto; normais calculadas pelos vizinhos, com a costura fechada quando as pontas coincidem. */
export function surface(cols: number, rows: number, at: (u: number, v: number) => Vec3, flip = false): Mesh {
  const row = cols + 1, count = row * (rows + 1);
  const positions = new Float32Array(count * 3), normals = new Float32Array(count * 3), uvs = new Float32Array(count * 2);
  const indices = new Uint32Array(cols * rows * 6);
  const eps = 1e-3;
  let p3 = 0, p2 = 0, k = 0;
  for (let r = 0; r <= rows; r++) {
    for (let c = 0; c <= cols; c++) {
      const u = c / cols, v = r / rows;
      positions.set(at(u, v), p3);
      uvs[p2++] = u;
      uvs[p2++] = v;
      // derivadas numéricas; nos polos (derivada nula) anda um pouco para dentro
      const vv = Math.min(1 - eps * 4, Math.max(eps * 4, v));
      const du = sub(at(u + eps, vv), at(u - eps, vv));
      const dv = sub(at(u, vv + eps), at(u, vv - eps));
      const n = normalize(cross(du, dv));
      normals.set(flip ? mul(n, -1) : n, p3);
      p3 += 3;
    }
  }
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const a = r * row + c, b = a + 1, d = a + row, e = d + 1;
      indices.set(flip ? [a, d, b, b, d, e] : [a, b, d, b, e, d], k);
      k += 6;
    }
  }
  return { positions, normals, uvs, indices };
}

/** A grade anda linha por linha: o que só depende de `v` é calculado uma vez por linha (e pelas vizinhas da normal). */
function perRow<T>(make: (v: number) => T): (v: number) => T {
  const rows = new Map<number, T>();
  return (v) => {
    let found = rows.get(v);
    if (found === undefined) {
      if (rows.size >= 8) rows.clear();
      rows.set(v, found = make(v));
    }
    return found;
  };
}

export function merge(...meshes: Mesh[]): Mesh {
  let vertices = 0;
  const size = (k: "positions" | "normals" | "uvs" | "indices") => meshes.reduce((n, m) => n + m[k].length, 0);
  const out: Mesh = { positions: new Float32Array(size("positions")), normals: new Float32Array(size("normals")),
    uvs: new Float32Array(size("uvs")), indices: new Uint32Array(size("indices")) };
  let p = 0, t = 0, i = 0;
  for (const m of meshes) {
    out.positions.set(m.positions, p);
    out.normals.set(m.normals, p);
    out.uvs.set(m.uvs, t);
    for (const index of m.indices) out.indices[i++] = index + vertices;
    p += m.positions.length;
    t += m.uvs.length;
    vertices += m.positions.length / 3;
  }
  return out;
}

/** Elipsoide (ou calota, com phi/theta parciais). theta 0 = topo. */
export function ellipsoid(rx: number, ry: number, rz: number, opts: { theta?: [number, number]; phi?: [number, number];
  cols?: number; rows?: number } = {}): Mesh {
  const [t0, t1] = opts.theta ?? [0, Math.PI];
  const [p0, p1] = opts.phi ?? [0, Math.PI * 2];
  return surface(opts.cols ?? 48, opts.rows ?? 32, (u, v) => {
    const phi = p0 + (p1 - p0) * u, theta = t0 + (t1 - t0) * v;
    return [rx * Math.sin(theta) * Math.sin(phi), ry * Math.cos(theta), rz * Math.sin(theta) * Math.cos(phi)];
  });
}

export const sphere = (r: number, cols = 48, rows = 32): Mesh => ellipsoid(r, r, r, { cols, rows });

/** Perfil [raio, altura] girado em torno do eixo Y (chapéus, caneca, foguete, lápis). */
export function lathe(profile: ReadonlyArray<readonly [number, number]>, cols = 48,
  opts: { phi?: [number, number]; squashZ?: number; sharp?: boolean; warp?: (p: Vec3) => Vec3 } = {}): Mesh {
  const [p0, p1] = opts.phi ?? [0, Math.PI * 2];
  const warp = opts.warp ?? ((p: Vec3) => p);
  const segment = (a: readonly [number, number], b: readonly [number, number]) =>
    surface(cols, 1, (u, v) => {
      const phi = p0 + (p1 - p0) * u;
      const r = a[0] + (b[0] - a[0]) * v, y = a[1] + (b[1] - a[1]) * v;
      return warp([r * Math.sin(phi), y, r * Math.cos(phi) * (opts.squashZ ?? 1)]);
    }, b[1] < a[1] || (b[1] === a[1] && b[0] > a[0]));
  if (opts.sharp) return merge(...profile.slice(1).map((b, i) => segment(profile[i]!, b)));
  const last = profile.length - 1;
  const ring = perRow((v): readonly [number, number] => {
    const f = Math.min(last - 1e-9, Math.max(0, v * last));
    const i = Math.floor(f), t = f - i;
    // Catmull-Rom: a silhueta passa por todos os pontos sem quinas
    const [a, b, c, d] = [Math.max(0, i - 1), i, i + 1, Math.min(last, i + 2)].map((j) => profile[j]!) as
      [readonly [number, number], readonly [number, number], readonly [number, number], readonly [number, number]];
    const spline = (k: 0 | 1) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t
      + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3);
    return [spline(0), spline(1)];
  });
  return surface(cols, last * 4, (u, v) => {
    const phi = p0 + (p1 - p0) * u, [r, y] = ring(v);
    return warp([r * Math.sin(phi), y, r * Math.cos(phi) * (opts.squashZ ?? 1)]);
  }, profile[last]![1] < profile[0]![1]);
}

/** Curva suave pelos pontos (Catmull-Rom), aberta ou fechada. */
export function curve(points: ReadonlyArray<Vec3>, closed = false): (t: number) => Vec3 {
  const n = points.length;
  const get = (i: number) => points[closed ? ((i % n) + n) % n : Math.min(n - 1, Math.max(0, i))]!;
  const spans = closed ? n : n - 1;
  return (t) => {
    const f = closed ? (((t % 1) + 1) % 1) * spans : Math.min(spans - 1e-9, Math.max(0, t * spans));
    const i = Math.floor(f), s = f - i;
    const a = get(i - 1), b = get(i), c = get(i + 1), d = get(i + 2);
    const k = (j: 0 | 1 | 2) => 0.5 * (2 * b[j] + (c[j] - a[j]) * s + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * s * s
      + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * s ** 3);
    return [k(0), k(1), k(2)];
  };
}

/** Tubo de raio variável ao longo de uma curva: armações, sobrancelha, boca, cabelo, alças. */
export function tube(points: ReadonlyArray<Vec3>, radius: number | ((t: number) => number), opts: { closed?: boolean;
  seg?: number; sides?: number; flat?: number } = {}): Mesh {
  const at = curve(points, opts.closed);
  const size = typeof radius === "number" ? () => radius : radius;
  const flat = opts.flat ?? 1;
  const ring = perRow((v) => {
    const t = opts.closed ? v : Math.min(1, Math.max(0, v));
    const tangent = normalize(sub(at(t + 1e-3), at(t - 1e-3)));
    const side = normalize(cross(tangent, Math.abs(tangent[2]) > 0.95 ? [0, 1, 0] : [0, 0, 1]));
    return { p: at(t), side, up: cross(side, tangent), r: size(t) };
  });
  return surface(opts.sides ?? 12, opts.seg ?? Math.max(24, points.length * 8), (u, v) => {
    const { p, side, up, r } = ring(v), a = u * Math.PI * 2;
    return add(p, add(mul(side, Math.cos(a) * r), mul(up, Math.sin(a) * r * flat)));
  });
}

/** Caixa de cantos arredondados. */
export function roundedBox(w: number, h: number, d: number, r: number, seg = 24): Mesh {
  const half: Vec3 = [w / 2 - r, h / 2 - r, d / 2 - r];
  const mesh = ellipsoid(1, 1, 1, { cols: seg * 2, rows: seg });
  for (let i = 0; i < mesh.positions.length; i += 3) {
    for (let k = 0; k < 3; k++) {
      const n = mesh.positions[i + k]!;
      mesh.normals[i + k] = n;
      mesh.positions[i + k] = n * r + Math.sign(Math.abs(n) < 1e-6 ? 0 : n) * half[k]!;
    }
  }
  return mesh;
}

/** Placa com contorno 2D (x,y) convexo ou estrelado em relação ao centro, com espessura e borda macia. */
export function plate(outline: ReadonlyArray<readonly [number, number]>, depth: number,
  bend: (x: number, y: number) => number = () => 0): Mesh {
  const n = outline.length;
  const cx = outline.reduce((s, p) => s + p[0], 0) / n;
  const cy = outline.reduce((s, p) => s + p[1], 0) / n;
  const xs = outline.map((p) => p[0]), ys = outline.map((p) => p[1]);
  const minX = Math.min(...xs), minY = Math.min(...ys), w = Math.max(...xs) - minX || 1, h = Math.max(...ys) - minY || 1;
  const rings = 8;
  const face = (z: number, front: boolean) => {
    const mesh = surface(n, rings, (u, v) => {
      // a derivada numérica pede pontos um pouco antes de 0 e depois de 1: o contorno dá a volta
      const f = (((u % 1) + 1) % 1) * n, i = Math.floor(f) % n, t = f - Math.floor(f);
      const a = outline[i]!, b = outline[(i + 1) % n]!;
      const x = cx + (a[0] + (b[0] - a[0]) * t - cx) * v;
      const y = cy + (a[1] + (b[1] - a[1]) * t - cy) * v;
      return [x, y, z + bend(x, y)];
    }, front);
    // a textura fica presa ao retângulo da placa, não ao leque de triângulos
    for (let i = 0, t = 0; i < mesh.positions.length; i += 3, t += 2) {
      mesh.uvs[t] = (mesh.positions[i]! - minX) / w;
      mesh.uvs[t + 1] = 1 - (mesh.positions[i + 1]! - minY) / h;
      if (front && mesh.normals[i + 2]! < 0) for (let k = 0; k < 3; k++) mesh.normals[i + k]! *= -1;
      if (!front && mesh.normals[i + 2]! > 0) for (let k = 0; k < 3; k++) mesh.normals[i + k]! *= -1;
    }
    return mesh;
  };
  if (depth <= 0) return face(0, true);
  // a borda segue o contorno reto: a curva suave sobre poucos pontos abria "asas" para fora dos cantos
  const edge = outline.flatMap(([ax, ay], i) => {
    const [bx, by] = outline[(i + 1) % n]!;
    return [0, 0.08, 0.3, 0.5, 0.7, 0.92].map((t) => [ax + (bx - ax) * t, ay + (by - ay) * t] as const);
  });
  const rim = tube(edge.map(([x, y]) => [x, y, bend(x, y)] as Vec3), depth / 2, { closed: true, seg: edge.length * 2, sides: 8 });
  return merge(face(depth / 2, true), face(-depth / 2, false), rim);
}

export function roundedRect(w: number, h: number, r: number, steps = 6): [number, number][] {
  const out: [number, number][] = [];
  const corners: [number, number, number][] = [[w / 2 - r, h / 2 - r, 0], [-w / 2 + r, h / 2 - r, 1],
    [-w / 2 + r, -h / 2 + r, 2], [w / 2 - r, -h / 2 + r, 3]];
  for (const [x, y, q] of corners) {
    for (let i = 0; i <= steps; i++) {
      const a = (q + i / steps) * (Math.PI / 2);
      out.push([x + Math.cos(a) * r, y + Math.sin(a) * r]);
    }
    // pontos também no lado reto: sem eles a curva que passa pelo contorno estufa nos cantos
    const [nx, ny, nq] = corners[(q + 1) % 4]!, a = ((nq as number) * Math.PI) / 2;
    const from = out[out.length - 1]!, to = [nx + Math.cos(a) * r, ny + Math.sin(a) * r];
    for (const t of [0.05, 0.2, 0.5, 0.8, 0.95]) out.push([from[0] + (to[0]! - from[0]) * t, from[1] + (to[1]! - from[1]) * t]);
  }
  return out;
}

export const circle = (r: number, steps = 40): [number, number][] =>
  Array.from({ length: steps }, (_, i) => [Math.cos((i / steps) * Math.PI * 2) * r, Math.sin((i / steps) * Math.PI * 2) * r]);

/** Contorno de estrela de cinco pontas. */
export const star = (outer: number, inner: number): [number, number][] => Array.from({ length: 10 }, (_, i) => {
  const a = Math.PI / 2 + (i * Math.PI) / 5, r = i % 2 ? inner : outer;
  return [Math.cos(a) * r, Math.sin(a) * r];
});

/** Curva fechada e macia pelos pontos de um contorno 2D. */
export const loop = (points: ReadonlyArray<readonly [number, number]>, steps: number): [number, number][] => {
  const at = curve(points.map(([x, y]) => [x, y, 0] as Vec3), true);
  return Array.from({ length: steps }, (_, i) => at(i / steps).slice(0, 2) as [number, number]);
};

/** Moldura entre dois contornos com o mesmo número de pontos (o de dentro e o de fora), com bordas macias. */
export function rim(inner: ReadonlyArray<readonly [number, number]>, outer: ReadonlyArray<readonly [number, number]>, depth: number,
  bend: (x: number, y: number) => number): Mesh {
  const [from, to] = [inner, outer].map((line) => curve(line.map(([x, y]) => [x, y, 0] as Vec3), true)) as
    [(t: number) => Vec3, (t: number) => Vec3];
  const ring = perRow((v) => [from(v), to(v)] as const);
  return surface(20, 160, (u, v) => {
    const [a, b] = ring(v), c = u * Math.PI * 2;
    const across = 0.5 + 0.5 * Math.sign(Math.cos(c)) * Math.abs(Math.cos(c)) ** 0.7;
    const x = a[0] + (b[0] - a[0]) * across, y = a[1] + (b[1] - a[1]) * across;
    return [x, y, bend(x, y) + (depth / 2) * Math.sign(Math.sin(c)) * Math.abs(Math.sin(c)) ** 0.8];
  });
}
