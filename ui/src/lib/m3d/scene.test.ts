import { describe, expect, it } from "vitest";
import { CHARACTERS, characterFor, DEFAULT_MASCOT, MASCOT_PARTS, serializeMascot, type MascotSpec } from "../mascot";
import { transformPoint } from "./math";
import { faceState, poseMatrices, project, REST_POSE } from "./renderer";
import { buildScene, hex } from "./scene";

const names = (spec: MascotSpec) => new Set(buildScene(spec, null).parts.map((p) => p.name));

describe("mascotes 3D gerados por código", () => {
  it("cada opção do editor gera malha finita, com índices dentro dos limites e enquadrada", () => {
    for (const part of MASCOT_PARTS) {
      for (const [id] of part.options) {
        const scene = buildScene({ ...DEFAULT_MASCOT, [part.key]: id }, null);
        for (const item of scene.parts) {
          const vertices = item.mesh.positions.length / 3;
          expect(item.mesh.positions.every(Number.isFinite), `${part.key}=${id} ${item.name}`).toBe(true);
          expect(item.mesh.normals.every(Number.isFinite), `${part.key}=${id} ${item.name}`).toBe(true);
          expect(item.mesh.indices.every((i) => i < vertices)).toBe(true);
        }
        // nada cortado fora do quadro
        for (const x of [scene.min[0], scene.max[0]]) {
          for (const y of [scene.min[1], scene.max[1]]) {
            const [px, py] = project(scene, [x, y, 0]);
            expect(Math.max(Math.abs(px), Math.abs(py)), `${part.key}=${id}`).toBeLessThan(1.08);
          }
        }
      }
    }
  }, 30_000);      // gera todas as opções: 6 s na máquina do CI, acima do limite padrão de 5 s

  it("os personagens das referências têm os objetos de cada um", () => {
    expect([...names(CHARACTERS.MAESTRO)]).toEqual(expect.arrayContaining(["aba", "copa", "lente", "aro", "cursor", "assinatura"]));
    expect([...names(CHARACTERS.CODE)]).toEqual(expect.arrayContaining(["lapis", "borracha", "papel", "lente"]));
    expect([...names(CHARACTERS.WEB)]).toEqual(expect.arrayContaining(["mecha", "prancha", "agua", "barra"]));
    expect([...names(CHARACTERS.FILE)]).toEqual(expect.arrayContaining(["viseira", "capa", "marcador", "friso"]));
    expect(characterFor("", "CODE")).toEqual(CHARACTERS.CODE);
    expect(characterFor("PROGRAMADOR", "MAESTRO")).toEqual(CHARACTERS.CODE);
    expect(characterFor("CLASSICO", "CODE")).toBeNull();
    expect(characterFor("", "toString")).toBeNull();
    expect(characterFor(serializeMascot(DEFAULT_MASCOT), "CODE")).toEqual(DEFAULT_MASCOT);
  });

  it("a cor escolhida vai para o corpo; sem cor, o metal fica prateado", () => {
    const body = (tint: string | null) => buildScene(CHARACTERS.CODE, tint).parts.find((p) => p.name === "corpo")!.mat.color;
    expect(body("#15c45d")).toEqual(hex("#15c45d"));
    expect(body(null)).not.toEqual(body("#15c45d"));
  });

  it("piscar fecha as pálpebras e o olhar move a íris, sem mover o corpo", () => {
    const scene = buildScene(CHARACTERS.CODE, null);
    expect(faceState(scene, { ...REST_POSE, open: 0 }).open).toBe(0);
    expect(faceState(scene, REST_POSE).open).toBeGreaterThan(0.3);
    expect(faceState(scene, { ...REST_POSE, gazeX: 1 }).gazeX).toBe(1);
    expect(faceState(scene, { ...REST_POSE, gazeX: 9 }).gazeX).toBe(1);
    expect(poseMatrices(scene, { ...REST_POSE, gazeX: 1 }).head).toEqual(poseMatrices(scene, REST_POSE).head);
    // a cabeça vira de verdade quando a pose pede
    const turned = poseMatrices(scene, { ...REST_POSE, yaw: 0.1 });
    expect(transformPoint(turned.head, [0, 0, 1])[0]).toBeGreaterThan(0);
  });
});
