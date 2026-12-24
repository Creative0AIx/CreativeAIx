// Álgebra mínima para os mascotes 3D: matrizes 4x4 em coluna (o formato do WebGL e do glTF).

export type Vec3 = readonly [number, number, number];
export type Mat4 = Float32Array;

export const identity = (): Mat4 => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);

export function multiply(a: Mat4, b: Mat4): Mat4 {
  const out = new Float32Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      out[c * 4 + r] = a[r]! * b[c * 4]! + a[4 + r]! * b[c * 4 + 1]! + a[8 + r]! * b[c * 4 + 2]! + a[12 + r]! * b[c * 4 + 3]!;
    }
  }
  return out;
}

export interface Transform {
  at?: Vec3;
  /** Radianos, aplicados na ordem Z, depois X, depois Y. */
  rot?: Vec3;
  scale?: Vec3 | number;
}

export function compose({ at = [0, 0, 0], rot = [0, 0, 0], scale = 1 }: Transform = {}): Mat4 {
  const [sx, sy, sz] = typeof scale === "number" ? [scale, scale, scale] : scale;
  const [x, y, z] = rot;
  const cx = Math.cos(x), ax = Math.sin(x), cy = Math.cos(y), ay = Math.sin(y), cz = Math.cos(z), az = Math.sin(z);
  // R = Ry * Rx * Rz
  return new Float32Array([
    (cy * cz + ay * ax * az) * sx, cx * az * sx, (-ay * cz + cy * ax * az) * sx, 0,
    (-cy * az + ay * ax * cz) * sy, cx * cz * sy, (ay * az + cy * ax * cz) * sy, 0,
    ay * cx * sz, -ax * sz, cy * cx * sz, 0,
    at[0], at[1], at[2], 1,
  ]);
}

export const around = (pivot: Vec3, rot: Vec3): Mat4 =>
  multiply(compose({ at: pivot, rot }), compose({ at: [-pivot[0], -pivot[1], -pivot[2]] }));

export function perspective(fovy: number, aspect: number, near: number, far: number): Mat4 {
  const f = 1 / Math.tan(fovy / 2);
  return new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) / (near - far), -1,
    0, 0, (2 * far * near) / (near - far), 0]);
}

export function ortho(half: number, near: number, far: number): Mat4 {
  return new Float32Array([1 / half, 0, 0, 0, 0, 1 / half, 0, 0, 0, 0, -2 / (far - near), 0,
    0, 0, -(far + near) / (far - near), 1]);
}

/** Matriz de vista de quem olha de `eye` para a origem. */
export function lookAtOrigin(eye: Vec3): Mat4 {
  const f = normalize(mul(eye, -1));
  const s = normalize(cross(f, [0, 1, 0]));
  const u = cross(s, f);
  const dot = (a: Vec3) => a[0] * eye[0] + a[1] * eye[1] + a[2] * eye[2];
  return new Float32Array([s[0], u[0], -f[0], 0, s[1], u[1], -f[1], 0, s[2], u[2], -f[2], 0, -dot(s), -dot(u), dot(f), 1]);
}

export function normalize(v: Vec3): [number, number, number] {
  const n = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / n, v[1] / n, v[2] / n];
}

export const cross = (a: Vec3, b: Vec3): [number, number, number] =>
  [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

export const sub = (a: Vec3, b: Vec3): [number, number, number] => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const add = (a: Vec3, b: Vec3): [number, number, number] => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const mul = (a: Vec3, k: number): [number, number, number] => [a[0] * k, a[1] * k, a[2] * k];

export const transformPoint = (m: Mat4, p: Vec3): [number, number, number] => [
  m[0]! * p[0] + m[4]! * p[1] + m[8]! * p[2] + m[12]!,
  m[1]! * p[0] + m[5]! * p[1] + m[9]! * p[2] + m[13]!,
  m[2]! * p[0] + m[6]! * p[1] + m[10]! * p[2] + m[14]!,
];
