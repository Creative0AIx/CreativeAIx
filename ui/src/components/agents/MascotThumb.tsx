import { useLayoutEffect, useRef, useState } from "react";
import type { Focus } from "../../lib/m3d/renderer";
import { drawMascotThumb, mascotSupported } from "../../lib/m3d/studio";
import { serializeMascot, type MascotSpec } from "../../lib/mascot";
import { ModularMascot } from "./ModularMascot";

// Modelar uma peça nova leva alguns milissegundos. As miniaturas são feitas em fatias menores que um quadro, com a tela
// respondendo entre uma e outra, e o desenho pronto fica guardado: voltar a uma aba não desenha nada de novo.
const KEPT = 200;
const SLICE = 7;
const ready = new Map<string, HTMLCanvasElement>();
const queue = new Set<() => void>();
let timer = 0;

function work(): void {
  timer = 0;
  const until = performance.now() + SLICE;
  for (const job of queue) {
    queue.delete(job);
    job();
    if (performance.now() >= until) break;
  }
  if (queue.size) timer = window.setTimeout(work, 9);
}

function enqueue(job: () => void): () => void {
  queue.add(job);
  // depois da pintura: o mascote grande responde ao clique antes das miniaturas
  if (!timer) timer = window.setTimeout(work, 24);
  return () => void queue.delete(job);
}

/** Mascote parado, para as grades de escolha. `still` é a imagem pronta, quando existe, para máquinas sem 3D. */
export function MascotThumb({ spec, tint, px, focus, still }: { spec: MascotSpec; tint: string | null; px: number; focus?: Focus; still?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [supported] = useState(() => typeof document === "undefined" || mascotSupported());
  const [shown, setShown] = useState(false);
  const size = Math.round(px * (typeof window === "undefined" ? 1 : Math.min(2, window.devicePixelRatio || 1)));
  const key = `${serializeMascot(spec)}|${tint ?? ""}|${size}|${focus ?? ""}`;

  useLayoutEffect(() => {
    const canvas = ref.current;
    if (!canvas || !supported) return;
    const show = (art: HTMLCanvasElement) => {
      const pen = canvas.getContext("2d");
      pen?.clearRect(0, 0, size, size);
      pen?.drawImage(art, 0, 0);
      setShown(true);
    };
    const kept = ready.get(key);
    if (kept) return show(kept);
    return enqueue(() => {
      const art = ready.get(key) ?? Object.assign(document.createElement("canvas"), { width: size, height: size });
      if (!ready.has(key)) {
        if (!drawMascotThumb(art, spec, tint, focus)) return;
        ready.set(key, art);
        if (ready.size > KEPT) ready.delete(ready.keys().next().value!);
      }
      show(art);
    });
  }, [key, supported]);

  if (!supported && still) return <img src={still} alt="" draggable={false} className="cx-mascot-thumb" data-shown />;
  if (!supported) return <ModularMascot spec={spec} hex={tint ?? "#2455d6"} uid={`t${key.replace(/\W/g, "")}`} detailed={false} />;
  return <canvas ref={ref} width={size} height={size} aria-hidden="true" className="cx-mascot-thumb" data-shown={shown || undefined} />;
}
