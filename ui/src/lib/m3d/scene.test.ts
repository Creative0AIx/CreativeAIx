import { describe, expect, it } from "vitest";
import {
  CHARACTERS, characterFor, DEFAULT_MASCOT, MASCOT_PARTS, parseMascot, PLAIN_MASCOT, serializeMascot, type MascotSpec,
} from "../mascot";
import { transformPoint } from "./math";
import { faceState, poseMatrices, project, REST_POSE } from "./renderer";
import { buildScene, hex } from "./scene";
import { shapeOf, silhouette } from "./shape";

const names = (spec: MascotSpec) => new Set(buildScene(spec, null).parts.map((p) => p.name));

/** Malha finita, índices dentro dos limites e nada cortado fora do quadro. */
function expectSound(spec: MascotSpec, label: string): void {
  const scene = buildScene(spec, null);
  for (const { mesh, name } of scene.parts) {
    const vertices = mesh.positions.length / 3;
    expect(mesh.positions.every(Number.isFinite), `${label} ${name}`).toBe(true);
    expect(mesh.normals.every(Number.isFinite), `${label} ${name}`).toBe(true);
    expect(mesh.indices.every((i) => i < vertices), `${label} ${name}`).toBe(true);
  }
  for (const x of [scene.min[0], scene.max[0]]) {
    for (const y of [scene.min[1], scene.max[1]]) {
      const [px, py] = project(scene, [x, y, 0]);
      expect(Math.max(Math.abs(px), Math.abs(py)), label).toBeLessThan(1.08);
    }
  }
}

const PLAIN = parseMascot(PLAIN_MASCOT);
const SHAPES = MASCOT_PARTS.find((p) => p.key === "shape")!.options.map(([id]) => id).filter((id) => id !== "classico");

describe("mascotes 3D gerados por código", () => {
  it("cada opção do editor gera malha finita, com índices dentro dos limites e enquadrada", () => {
    for (const part of MASCOT_PARTS) {
      for (const [id] of part.options) expectSound({ ...DEFAULT_MASCOT, [part.key]: id }, `${part.key}=${id}`);
    }
  }, 30_000);      // gera todas as opções: 6 s na máquina do CI, acima do limite padrão de 5 s

  it("toda peça que veste o corpo serve em alguma silhueta nova", () => {
    let turn = 0;
    for (const key of ["hat", "glasses", "outfit", "face"] as const) {
      for (const [id] of MASCOT_PARTS.find((p) => p.key === key)!.options) {
        const shape = SHAPES[turn++ % SHAPES.length]!;
        expectSound({ ...PLAIN, shape, [key]: id }, `${shape} ${key}=${id}`);
      }
    }
  }, 30_000);

  it("chapéu e óculos ficam do lado de fora do corpo em toda silhueta", () => {
    for (const shape of SHAPES) {
      const body = shapeOf(shape);
      const scene = buildScene({ ...PLAIN, shape, hat: "virado", glasses: "retro" }, null);
      const top = (name: string) => Math.max(...scene.parts.filter((p) => p.name === name).flatMap((p) => {
        const { positions } = p.mesh, ys: number[] = [];
        for (let i = 0; i < positions.length; i += 3) ys.push(transformPoint(p.matrix, [positions[i]!, positions[i + 1]!, positions[i + 2]!])[1]);
        return ys;
      }));
      expect(top("copa"), shape).toBeGreaterThan(body.top);
      expect(body.front(0, 0), shape).toBeGreaterThan(0.6);
      expect(silhouette(shape), shape).toMatch(/^M[\d. L]+Z$/);
    }
  });

  it("os personagens das referências têm os objetos de cada um", () => {
    expect([...names(CHARACTERS.MAESTRO)]).toEqual(expect.arrayContaining(["aba", "copa", "faixa", "aro", "sobrancelha", "assinatura", "bloco"]));
    expect([...names(CHARACTERS.CODE)]).toEqual(expect.arrayContaining(["gorro", "dobra", "pompom", "tablet", "tela", "lente"]));
    expect([...names(CHARACTERS.WEB)]).toEqual(expect.arrayContaining(["mecha", "prancha", "agua", "mosquetao"]));
    expect([...names(CHARACTERS.FILE)]).toEqual(expect.arrayContaining(["viseira", "capa", "marcador", "friso"]));
    expect([...names(CHARACTERS.DESIGNER)]).toEqual(expect.arrayContaining(["boina", "debrum", "mesa", "caneta"]));
    expect(characterFor("", "CODE")).toEqual(CHARACTERS.CODE);
    expect(characterFor("PROGRAMADOR", "MAESTRO")).toEqual(CHARACTERS.CODE);
    expect(characterFor("CLASSICO", "CODE")).toEqual(CHARACTERS.MAESTRO);
    expect(characterFor("", "toString")).toBeNull();
    expect(characterFor(serializeMascot(DEFAULT_MASCOT), "CODE")).toEqual(DEFAULT_MASCOT);
  });

  it("a cor escolhida vai para o corpo; sem cor, o metal fica prateado", () => {
    const body = (tint: string | null) => buildScene(CHARACTERS.CODE, tint).parts.find((p) => p.name === "corpo")!.mat.color;
    expect(body("#15c45d")).toEqual(hex("#15c45d"));
    expect(body(null)).not.toEqual(body("#15c45d"));
  });

  it("trocar uma peça reaproveita todas as outras, com o mesmo resultado", () => {
    const before = buildScene(CHARACTERS.WEB, null), after = buildScene({ ...CHARACTERS.WEB, hat: "bone" }, "#15c45d");
    const mesh = (scene: typeof before, name: string) => scene.parts.find((p) => p.name === name)!.mesh;
    for (const name of ["corpo", "aro", "prancha", "sobrancelha"]) expect(mesh(after, name), name).toBe(mesh(before, name));
    expect(after.parts.some((p) => p.name === "mecha")).toBe(false);
  });

  it("todo olhar usa o mesmo olho: só a pálpebra muda", () => {
    const looks = MASCOT_PARTS.find((p) => p.key === "look")!.options.map(([look]) => buildScene({ ...DEFAULT_MASCOT, look }, null));
    for (const scene of looks) expect(scene.face).toEqual(looks[0]!.face);
    expect(new Set(looks.map((s) => `${s.restOpen} ${s.lidTilt} ${s.restSmile}`)).size).toBe(looks.length);
  });

  it("piscar fecha as pálpebras e o olhar move a íris, sem mover o corpo", () => {
    const scene = buildScene(CHARACTERS.CODE, null);
    expect(faceState(scene, { ...REST_POSE, open: 0 }).open).toBe(0);
    expect(faceState(scene, REST_POSE).open).toBeGreaterThan(0.3);
    expect(faceState(scene, { ...REST_POSE, gazeX: 1 }).gazeX).toBe(1);
    expect(faceState(scene, { ...REST_POSE, gazeX: 9 }).gazeX).toBe(1);
    expect(poseMatrices({ ...REST_POSE, gazeX: 1 }).head).toEqual(poseMatrices(REST_POSE).head);
    // a cabeça vira de verdade quando a pose pede
    const turned = poseMatrices({ ...REST_POSE, yaw: 0.1 });
    expect(transformPoint(turned.head, [0, 0, 1])[0]).toBeGreaterThan(0);
  });
});
