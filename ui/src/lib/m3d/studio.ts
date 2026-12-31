// Porta única para o 3D: um renderizador para o app inteiro e as últimas cenas montadas.
import { serializeMascot, type MascotSpec } from "../mascot";
import { MascotRenderer, REST_POSE, type Focus, type Pose } from "./renderer";
import { buildScene, onPieceForgotten, type Scene } from "./scene";

const LIMIT = 40;
const scenes = new Map<string, Scene>();
const restored = new Set<() => void>();
let renderer: MascotRenderer | null | undefined;
onPieceForgotten((parts) => renderer?.release(parts));

function shared(): MascotRenderer | null {
  if (renderer === undefined) {
    try {
      renderer = MascotRenderer.create();
      if (renderer) renderer.onRestore = () => restored.forEach((redraw) => redraw());
    } catch (error) {
      console.warn("Mascotes 3D indisponíveis; usando a imagem.", error);
      renderer = null;
    }
  }
  return renderer;
}

/** false só quando a máquina não oferece WebGL2: aí o app mostra a imagem parada. */
export const mascotSupported = (): boolean => shared() !== null;

export function onMascotRestore(redraw: () => void): () => void {
  restored.add(redraw);
  return () => void restored.delete(redraw);
}

/** A cena é só a lista das peças, que ficam no cache de scene.ts: guardar várias custa pouco. */
function sceneFor(spec: MascotSpec, tint: string | null, badge = true): Scene {
  const key = `${serializeMascot(spec)}|${tint ?? ""}|${badge}`;
  const found = scenes.get(key);
  scenes.delete(key);
  const scene = found ?? buildScene(spec, tint, badge);
  scenes.set(key, scene);                              // a usada agora vai para o fim da fila
  if (scenes.size > LIMIT) scenes.delete(scenes.keys().next().value!);
  return scene;
}

/** Miniatura: o mascote em repouso, inteiro ou só a parte em `focus`. */
export function drawMascotThumb(target: HTMLCanvasElement, spec: MascotSpec, tint: string | null, focus?: Focus): boolean {
  return shared()?.draw(sceneFor(spec, tint, focus !== "rosto"), REST_POSE, target, focus) ?? false;
}

export function drawMascot(target: HTMLCanvasElement, spec: MascotSpec, tint: string | null, pose: Pose = REST_POSE): boolean {
  return shared()?.draw(sceneFor(spec, tint), pose, target) ?? false;
}
