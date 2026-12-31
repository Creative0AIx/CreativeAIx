// Porta única para o 3D: um renderizador para o app inteiro e as últimas cenas montadas em cache.
import { serializeMascot, type MascotSpec } from "../mascot";
import { MascotRenderer, REST_POSE, type Pose } from "./renderer";
import { buildScene, type Scene } from "./scene";

const LIMIT = 24;
const scenes = new Map<string, Scene>();
const restored = new Set<() => void>();
let renderer: MascotRenderer | null | undefined;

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

function sceneFor(spec: MascotSpec, tint: string | null): Scene {
  const key = `${serializeMascot(spec)}|${tint ?? ""}`;
  const found = scenes.get(key);
  if (found) {
    scenes.delete(key);
    scenes.set(key, found);                        // a usada agora vai para o fim da fila
    return found;
  }
  const made = buildScene(spec, tint);
  scenes.set(key, made);
  if (scenes.size > LIMIT) {
    const [oldest, scene] = scenes.entries().next().value!;
    scenes.delete(oldest);
    renderer?.release(scene);
  }
  return made;
}

/** Miniatura: monta, desenha uma vez e devolve a memória, sem tirar do cache as cenas que estão vivas na tela. */
export function drawMascotOnce(target: HTMLCanvasElement, spec: MascotSpec, tint: string | null): boolean {
  const engine = shared();
  if (!engine) return false;
  const live = scenes.get(`${serializeMascot(spec)}|${tint ?? ""}`);
  const scene = live ?? buildScene(spec, tint);
  const drawn = engine.draw(scene, REST_POSE, target);
  if (!live) engine.release(scene);
  return drawn;
}

export function drawMascot(target: HTMLCanvasElement, spec: MascotSpec, tint: string | null, pose: Pose = REST_POSE): boolean {
  return shared()?.draw(sceneFor(spec, tint), pose, target) ?? false;
}
