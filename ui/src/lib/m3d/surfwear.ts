// Guarda-roupa de rua e de praia: surfe dos anos 70 e calçada. Tudo é desenhado para a cabeça redonda (raio 1);
// quem chama entrega a função que senta, apoia ou veste a peça na silhueta escolhida.
import { circle, ellipsoid, lathe, merge, plate, roundedBox, roundedRect, sphere, surface, tube, type Mesh } from "./geometry";
import { CURSOR, hex, solid, type Material, type Put } from "./kit";
import { compose, cross, multiply, normalize, transformPoint, type Mat4, type Transform, type Vec3 } from "./math";
import { ROUND_Y, type Shape } from "./shape";

const LIME = "#c7f52b", IVORY = "#f4eedd", CHARCOAL = "#23272e", RUST = "#e0612c", MUSTARD = "#eeb03c";
const chrome: Material = { color: hex("#d3d8e0"), metal: 1, rough: 0.2 };

/** Uma malha já no lugar, para juntar muitas peças pequenas numa só. */
function placed(mesh: Mesh, at: Transform | Mat4): Mesh {
  const m = at instanceof Float32Array ? at : compose(at);
  const positions = new Float32Array(mesh.positions.length), normals = new Float32Array(mesh.normals.length);
  const zero = transformPoint(m, [0, 0, 0]);
  for (let i = 0; i < positions.length; i += 3) {
    positions.set(transformPoint(m, [mesh.positions[i]!, mesh.positions[i + 1]!, mesh.positions[i + 2]!]), i);
    const n = transformPoint(m, [mesh.normals[i]!, mesh.normals[i + 1]!, mesh.normals[i + 2]!]);
    normals.set(normalize([n[0] - zero[0], n[1] - zero[1], n[2] - zero[2]]), i);
  }
  return { ...mesh, positions, normals };
}

/** Ponto do colar na cabeça redonda: mais baixo na frente, apoiado na pele. */
function neck(angle: number, gap: number, y = -0.58, drop = 0.14): Vec3 {
  const h = y - drop * Math.cos(angle);
  const r = Math.sqrt(Math.max(0, 1 - (h / ROUND_Y) ** 2)) + gap;
  return [r * Math.sin(angle), h, r * Math.cos(angle)];
}

/** Matriz de quem olha para fora do corpo no ponto dado, com o eixo x seguindo a volta. */
function facing(at: Vec3, spin = 0, scale: Transform["scale"] = 1): Mat4 {
  const out = normalize([at[0], at[1] * 0.4, at[2]]);
  const right = normalize(cross([0, 1, 0], out));
  const up = cross(out, right);
  return multiply(new Float32Array([...right, 0, ...up, 0, ...out, 0, ...at, 1]), compose({ rot: [0, 0, spin], scale }));
}

/** Flor de hibisco aberta para +z: cinco pétalas largas, miolo escuro e o pistilo comprido. */
function hibiscus(put: Put, at: Mat4, color: Vec3, size: number): void {
  const base = multiply(at, compose({ scale: size }));
  const petal = surface(18, 14, (u, v) => {
    const w = (u - 0.5) * 2, r = 0.1 + 0.9 * v;
    const wide = 0.52 * Math.sin(Math.PI * Math.min(1, 0.1 + 0.8 * v)) ** 0.7;
    return [w * wide, r + 0.05 * Math.cos(w * 9) * v * v, 0.34 * v - 0.42 * v * v + 0.1 * w * w * v + 0.02 * Math.sin(w * 14) * v];
  });
  const ring = (mesh: Mesh, scale: Transform["scale"], z = 0) => merge(...Array.from({ length: 5 }, (_, i) =>
    placed(mesh, { at: [0, 0, z + 0.012 * (i % 2)], rot: [0, 0, (i / 5) * Math.PI * 2], scale })));
  put("petala", ring(petal, 1), { color, rough: 0.5 }, base);
  put("miolo-flor", ring(petal, [0.4, 0.42, 0.7], 0.03), { color: color.map((c) => c * 0.42) as unknown as Vec3, rough: 0.6 }, base);
  put("pistilo", tube([[0, 0, 0.05], [0.05, 0.12, 0.36], [0.14, 0.3, 0.6]], 0.036), solid(MUSTARD, 0.5), base);
  put("polen", merge(...Array.from({ length: 7 }, (_, i) => placed(sphere(0.045, 10, 8),
    { at: [0.1 + 0.05 * Math.cos(i * 2.4), 0.22 + 0.018 * i, 0.46 + 0.026 * i + 0.04 * Math.sin(i * 2.4)] }))), solid("#ffd75e", 0.5), base);
}

export function beachHat(kind: string, color: Vec3, { sit, tip, wear, put, shape }: { sit: Put; tip: Put; wear: Put; put: Put; shape: Shape }): void {
  const cloth: Material = { color, rough: 0.82, kind: "felt" };
  const light = color.map((c) => Math.min(1, c * 0.55 + 0.45)) as unknown as Vec3;
  const label: Material = { color: hex(LIME), rough: 0.7 };
  if (kind === "bucket") {
    put = sit;
    put("bucket", lathe([[0.86, 0.5], [0.83, 0.72], [0.78, 0.98], [0.7, 1.07], [0.4, 1.1], [0.001, 1.1]], 72), cloth);
    const brim = (t: number): readonly [number, number] => [0.86 + 0.36 * t, 0.53 - 0.27 * t - 0.03 * t * t];
    put("aba", lathe([brim(0), brim(0.5), brim(1), [1.23, 0.21], [1.19, 0.2], [1.0, 0.36], [0.84, 0.46]], 72), cloth);
    put("costura", merge(...[0.3, 0.52, 0.74, 0.94].map((t) => tube(circle(brim(t)[0] + 0.006, 48).map(([x, z]) =>
      [x, brim(t)[1] + 0.014, z] as Vec3), 0.0085, { closed: true, seg: 128, sides: 6 }))), { color: light, rough: 0.8 });
    put("etiqueta", roundedBox(0.24, 0.15, 0.03, 0.012, 6), label, { at: [0.3, 0.7, 0.8], rot: [-0.12, 0.35, 0] });
    put("ilhos", merge(...[-0.9, -0.62].map((a) => placed(tube(circle(0.03, 16).map(([x, y]) => [x, y, 0] as Vec3), 0.012,
      { closed: true, seg: 32, sides: 6 }), facing([0.84 * Math.sin(a), 0.74, 0.84 * Math.cos(a)])))), chrome);
  } else if (kind === "virado") {                      // aba para trás, meio de lado, como quem desce a ladeira
    const turn = 2.25;
    const cap: Material = { color, rough: 0.6 };
    put = sit;
    put("copa", ellipsoid(0.92, 0.66, 0.92, { theta: [0, 1.42] }), cap, { at: [0, 0.42, 0] });
    put("gomo", merge(...[0, 1, 2].map((i) => tube([-1.36, -0.7, 0, 0.7, 1.36].map((t) => [0.925 * Math.sin(t) * Math.sin(i * 1.047),
      0.42 + 0.664 * Math.cos(t), 0.925 * Math.sin(t) * Math.cos(i * 1.047)] as Vec3), 0.009, { seg: 48, sides: 6 }))), { color: light, rough: 0.8 });
    put("botao", ellipsoid(0.075, 0.045, 0.075), cap, { at: [0, 1.09, 0] });
    put("aba", lathe([[0.86, 0.53], [1.1, 0.5], [1.34, 0.43], [1.46, 0.36], [1.44, 0.335], [1.1, 0.455], [0.86, 0.48]], 40,
      { phi: [turn - 0.78, turn + 0.78] }), { color: light, rough: 0.6 });
    // a abertura com a tira de ajuste fica virada para a frente
    const hole = turn - Math.PI + 0.32;
    put("abertura", plate([...Array.from({ length: 13 }, (_, i) => [0.23 * Math.cos((i / 12) * Math.PI), 0.2 * Math.sin((i / 12) * Math.PI)] as
      [number, number])], 0.02), { color: hex("#15171c"), rough: 0.9 }, facing([0.885 * Math.sin(hole), 0.585, 0.885 * Math.cos(hole)]));
    put("tira", tube(Array.from({ length: 9 }, (_, i) => {
      const a = hole + (i - 4) * 0.085;
      return [0.935 * Math.sin(a), 0.56, 0.935 * Math.cos(a)] as Vec3;
    }), 0.034, { seg: 32, flat: 0.5 }), { color: light, rough: 0.6 });
    put("faixa", tube(circle(0.905, 48).map(([x, z]) => [x, 0.52, z] as Vec3), 0.026, { closed: true, seg: 128, sides: 8 }), cap);
  } else if (kind === "bandana") {
    put = wear;
    const band = (y0: number, y1: number, gap: number): Mesh => surface(96, 6, (u, v) => {
      const a = u * Math.PI * 2, y = y0 + (y1 - y0) * v + 0.05 * Math.cos(a - 0.5);
      const r = Math.sqrt(Math.max(0, 1 - (y / ROUND_Y) ** 2)) + gap;
      return [r * Math.sin(a), y, r * Math.cos(a)];
    }, true);
    put("bandana", merge(band(0.42, 0.66, 0.04), tube(Array.from({ length: 32 }, (_, i) => {
      const a = (i / 32) * Math.PI * 2, y = 0.42 + 0.05 * Math.cos(a - 0.5);
      const r = Math.sqrt(1 - (y / ROUND_Y) ** 2) + 0.03;
      return [r * Math.sin(a), y, r * Math.cos(a)] as Vec3;
    }), 0.018, { closed: true, seg: 128, sides: 6 })), cloth);
    put("estampa", merge(...Array.from({ length: 30 }, (_, i) => {
      const a = (i / 30) * Math.PI * 2, y = 0.54 + 0.05 * Math.cos(a - 0.5) + (i % 2 ? 0.045 : -0.045);
      const r = Math.sqrt(1 - (y / ROUND_Y) ** 2) + 0.045;
      return placed(sphere(0.024, 10, 8), facing([r * Math.sin(a), y, r * Math.cos(a)], 0, [1, 1, 0.3]));
    })), solid(IVORY, 0.7));
    const knot = 1.05, side: Vec3 = [0.9 * Math.sin(knot), 0.56, 0.9 * Math.cos(knot)];
    put("no", ellipsoid(0.1, 0.12, 0.1), cloth, { at: side });
    put("ponta", merge(...[-0.5, 0.35].map((spin) => tube([side, [side[0] + 0.16, side[1] - 0.05 + spin * 0.1, side[2] + 0.06],
      [side[0] + 0.3, side[1] - 0.22 + spin * 0.22, side[2] + 0.1]], (t) => 0.03 + 0.06 * t, { seg: 24, flat: 0.3 }))), cloth);
  } else if (kind === "hibisco") {                     // atrás da orelha
    const y = shape.top * 0.62;
    hibiscus(put, facing(shape.around(-0.62, y, 0.03), 0.3), color, 0.36);
    for (const spin of [2.3, 3.4]) {
      put("folha", ellipsoid(0.1, 0.26, 0.025), solid("#3e9a4e", 0.5), multiply(facing(shape.around(-0.62, y, 0.01)),
        compose({ rot: [0, 0, spin] , at: [0, 0, 0] })));
    }
  } else if (kind === "palmeira") {
    put = tip;
    const bend = (t: number): Vec3 => [0.2 * t * t, 0.9 + 0.62 * t, 0];
    put("tronco", tube([0, 0.33, 0.66, 1].map(bend), (t) => 0.1 - 0.035 * t, { seg: 40 }), solid("#a9713f", 0.7));
    put("anel-tronco", merge(...Array.from({ length: 6 }, (_, i) => placed(tube(circle(0.094 - 0.005 * i, 20).map(([x, z]) => [x, 0, z] as Vec3),
      0.012, { closed: true, seg: 40, sides: 6 }), { at: bend(0.18 + i * 0.13), rot: [0, 0, -0.1 - 0.05 * i] }))), solid("#7c4f29", 0.8));
    const crown = bend(1);
    const leaf: Material = { color, rough: 0.42 };
    put("folha", merge(...Array.from({ length: 8 }, (_, i) => {
      const a = (i / 8) * Math.PI * 2 + 0.3, long = 0.62 + 0.1 * (i % 2);
      return placed(surface(10, 18, (u, v) => {
        const w = (u - 0.5) * 2, wide = 0.15 * Math.sin(Math.PI * Math.min(1, v * 0.86 + 0.12)) ** 0.6;
        const notch = 1 - 0.22 * Math.abs(Math.sin(v * 22));          // folha rasgada
        return [w * wide * notch, 0.3 * Math.sin(v * 2.7) - 0.4 * v * v - 0.07 * w * w, long * v];
      }), { at: [crown[0], crown[1] - 0.03, crown[2]], rot: [0, a, 0] });
    })), leaf);
    for (const [x, z] of [[-0.09, 0.1], [0.1, 0.11], [0.0, -0.1]] as const) {
      put("coquinho", sphere(0.085, 18, 14), solid("#6b4123", 0.5), { at: [crown[0] + x, crown[1] - 0.09, z] });
    }
  }
}

export function beachWear(kind: string, wear: Put): void {
  if (kind === "corrente") {
    const link = tube(roundedRect(0.135, 0.085, 0.04, 3).map(([x, y]) => [x, y, 0] as Vec3), 0.02, { closed: true, seg: 40, sides: 8 });
    const count = 44;
    wear("corrente", merge(...Array.from({ length: count }, (_, i) => {
      const a = (i / count) * Math.PI * 2;
      return placed(link, multiply(facing(neck(a, 0.045)), compose({ rot: [i % 2 ? 1.2 : 0.15, 0, 0] })));
    })), chrome);
    // o pingente é o cursor da casa
    const at = neck(0, 0.07);
    wear("pingente", plate(CURSOR, 0.05), { color: hex("#8fd91c"), rough: 0.2, metal: 0.35, glow: 0.16 },
      multiply(facing([at[0], at[1] - 0.06, at[2]]), compose({ scale: 1.15 })));
  } else if (kind === "conchas") {
    const count = 38;
    const shells = (pick: (i: number) => boolean) => merge(...Array.from({ length: count }, (_, i) => i).filter(pick).map((i) =>
      placed(ellipsoid(0.05, 0.064, 0.046, { cols: 14, rows: 10 }), facing(neck((i / count) * Math.PI * 2, 0.045), 0.3 * (i % 3 - 1)))));
    wear("concha", shells((i) => i % 5 !== 2), solid(IVORY, 0.35));
    wear("concha", shells((i) => i % 5 === 2), solid("#c98f5c", 0.4));
    const at = neck(0, 0.075);
    wear("dente", plate([[-0.075, 0.03], [0.075, 0.03], [0.045, -0.07], [0.0, -0.19], [-0.045, -0.07]], 0.045), solid("#fbf7ec", 0.2),
      facing([at[0], at[1] - 0.05, at[2]]));
  } else if (kind === "havaiano") {
    const tones = ["#f0568f", "#fff3dc", "#f3a52f"];
    const flower = merge(...Array.from({ length: 5 }, (_, k) => {
      const b = (k / 5) * Math.PI * 2;
      return placed(sphere(0.066, 12, 8), { at: [0.066 * Math.cos(b), 0.066 * Math.sin(b), 0], scale: [1, 1, 0.5] });
    }));
    const count = 24;
    tones.forEach((tone, k) => wear("flor", merge(...Array.from({ length: count / 3 }, (_, i) => {
      const a = ((i * 3 + k) / count) * Math.PI * 2;
      return placed(flower, facing(neck(a, 0.07), a * 3));
    })), solid(tone, 0.55)));
    wear("miolo-flor", merge(...Array.from({ length: count }, (_, i) => placed(sphere(0.034, 10, 8),
      { at: neck((i / count) * Math.PI * 2, 0.105) }))), solid(MUSTARD, 0.5));
  } else if (kind === "pochete") {
    const web = solid(CHARCOAL, 0.8);
    wear("cinto", tube(Array.from({ length: 48 }, (_, i) => neck((i / 48) * Math.PI * 2, 0.02, -0.62, 0.06)), 0.05,
      { closed: true, seg: 144, flat: 0.45 }), web);
    const base = facing(neck(0.42, 0.1, -0.62, 0.06), -0.06);
    const on = (local: Transform) => multiply(base, compose(local));
    wear("pochete", roundedBox(0.5, 0.27, 0.2, 0.09, 16), solid(RUST, 0.6), base);
    wear("ziper", tube([[-0.19, 0.06, 0.1], [0, 0.07, 0.112], [0.19, 0.06, 0.1]], 0.013), chrome, base);
    wear("puxador", roundedBox(0.03, 0.09, 0.02, 0.009, 6), solid(LIME, 0.4), on({ at: [0.17, 0.015, 0.115], rot: [0, 0, 0.15] }));
    wear("etiqueta", roundedBox(0.13, 0.07, 0.015, 0.006, 6), solid(IVORY, 0.7), on({ at: [-0.1, -0.045, 0.102] }));
  }
}

export function streetProp(kind: string, put: Put): void {
  const at = (base: Transform, local: Transform) => multiply(compose(base), compose(local));
  if (kind === "radio") {                              // o som portátil da calçada
    const base: Transform = { at: [0.84, -0.68, 0.86], rot: [0, -0.3, 0.05] };
    put("radio", roundedBox(0.92, 0.5, 0.24, 0.06, 12), solid(CHARCOAL, 0.4), base, "prop");
    put("faixa-radio", roundedBox(0.86, 0.075, 0.03, 0.012, 6), solid(RUST, 0.4), at(base, { at: [0, 0.165, 0.112] }), "prop");
    for (const x of [-0.27, 0.27]) {
      put("aro-caixa", tube(circle(0.15, 32).map(([a, b]) => [a, b, 0] as Vec3), 0.02, { closed: true, seg: 64 }), chrome,
        at(base, { at: [x, -0.045, 0.125] }), "prop");
      put("cone", ellipsoid(0.14, 0.14, 0.03), solid("#3a4049", 0.7), at(base, { at: [x, -0.045, 0.118] }), "prop");
      put("centro", ellipsoid(0.055, 0.055, 0.035), solid(LIME, 0.35), at(base, { at: [x, -0.045, 0.135] }), "prop");
    }
    put("deck", roundedBox(0.19, 0.13, 0.03, 0.014, 6), solid(IVORY, 0.4), at(base, { at: [0, -0.02, 0.115] }), "prop");
    put("janela", roundedBox(0.12, 0.05, 0.02, 0.008, 6), solid("#15181d", 0.2), at(base, { at: [0, -0.015, 0.128] }), "prop");
    put("tecla", merge(...[-0.06, -0.02, 0.02, 0.06].map((x) => placed(roundedBox(0.03, 0.035, 0.03, 0.008, 4), { at: [x, -0.135, 0.115] }))),
      chrome, base, "prop");
    put("alca", tube([[-0.36, 0.22, 0], [-0.33, 0.4, 0], [0, 0.42, 0], [0.33, 0.4, 0], [0.36, 0.22, 0]], 0.032, { seg: 48 }), chrome, base, "prop");
    put("antena", tube([[0.38, 0.24, -0.06], [0.52, 0.62, -0.06]], 0.011), chrome, base, "prop");
  } else if (kind === "fita") {
    const base: Transform = { at: [0.86, -0.6, 0.92], rot: [-0.1, -0.32, 0.16], scale: 1.08 };
    put("fita", roundedBox(0.7, 0.44, 0.08, 0.035, 10), solid(IVORY, 0.35), base, "prop");
    [RUST, MUSTARD, "#1f8f8a"].forEach((tone, i) => put("listra-fita", roundedBox(0.6, 0.036, 0.012, 0.005, 4), solid(tone, 0.5),
      at(base, { at: [0, 0.155 - i * 0.042, 0.042] }), "prop"));
    put("janela", roundedBox(0.42, 0.125, 0.02, 0.05, 8), solid("#1b1f26", 0.2), at(base, { at: [0, -0.03, 0.038] }), "prop");
    for (const x of [-0.12, 0.12]) {
      put("carretel", tube(circle(0.034, 20).map(([a, b]) => [a, b, 0] as Vec3), 0.014, { closed: true, seg: 40 }), solid("#ffffff", 0.3),
        at(base, { at: [x, -0.03, 0.05] }), "prop");
    }
    put("base-fita", plate([[-0.21, -0.115], [0.21, -0.115], [0.25, -0.205], [-0.25, -0.205]], 0.03), solid("#cfc6ad", 0.5),
      at(base, { at: [0, 0, 0.038] }), "prop");
  } else if (kind === "spray") {
    const base: Transform = { at: [0.92, -0.56, 0.84], rot: [0, -0.2, -0.16], scale: 1.06 };
    put("lata", lathe([[0.001, -0.42], [0.16, -0.42], [0.175, -0.4], [0.175, 0.2], [0.165, 0.23]], 40, { sharp: true }), solid("#2455d6", 0.25), base, "prop");
    put("rotulo", lathe([[0.178, -0.26], [0.178, 0.06]], 40, { sharp: true }), solid(IVORY, 0.5), base, "prop");
    put("risco-lata", lathe([[0.181, -0.16], [0.181, -0.08]], 40, { sharp: true }), solid(RUST, 0.5), base, "prop");
    put("ombro", lathe([[0.17, 0.225], [0.14, 0.29], [0.07, 0.33], [0.001, 0.335]], 40), chrome, base, "prop");
    put("bico", lathe([[0.001, 0.32], [0.062, 0.33], [0.06, 0.42], [0.001, 0.43]], 24, { sharp: true }), solid(LIME, 0.35), base, "prop");
    put("nevoa", merge(...([[-0.2, 0.47, 0.05], [-0.31, 0.53, 0.036], [-0.29, 0.42, 0.03], [-0.42, 0.49, 0.026], [-0.41, 0.6, 0.02],
      [-0.5, 0.41, 0.018]] as const).map(([x, y, r]) => placed(sphere(r, 14, 10), { at: [x, y, 0.02] }))), { color: hex(LIME), rough: 0.6, glow: 0.4 }, base, "prop");
  } else if (kind === "coco") {
    const base: Transform = { at: [0.88, -0.66, 0.84], rot: [0.12, 0, -0.1] };
    put("coco", ellipsoid(0.31, 0.32, 0.31, { theta: [0.62, Math.PI] }), solid("#5fae3c", 0.42), base, "prop");
    put("polpa", lathe([[0.18, 0.262], [0.165, 0.275], [0.14, 0.25], [0.001, 0.235]], 40), solid("#fbf6e6", 0.5), base, "prop");
    put("canudo", tube([[0.04, 0.2, 0], [0.09, 0.52, 0], [0.13, 0.62, 0.0], [0.25, 0.66, 0.02]], 0.024), solid(RUST, 0.35), base, "prop");
    put("cabo-guarda", tube([[-0.06, 0.22, 0.02], [-0.16, 0.58, 0.04]], 0.01), solid("#d9b98a", 0.6), base, "prop");
    // guarda-sol de papel em gomos
    [0, 1].forEach((k) => put("guarda-sol", merge(...Array.from({ length: 5 }, (_, i) => lathe([[0.001, 0.12], [0.13, 0.06], [0.24, -0.03]], 6,
      { phi: [((i * 2 + k) / 10) * Math.PI * 2, ((i * 2 + k + 1) / 10) * Math.PI * 2] }))), solid(k ? IVORY : "#e8508c", 0.6),
    at(base, { at: [-0.165, 0.56, 0.04], rot: [0.25, 0, 0.32] }), "prop"));
  }
}
