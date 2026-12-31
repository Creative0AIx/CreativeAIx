import { useLayoutEffect, useRef, useState } from "react";
import { drawMascotOnce, mascotSupported } from "../../lib/m3d/studio";
import { serializeMascot, type MascotSpec } from "../../lib/mascot";
import { ModularMascot } from "./ModularMascot";

// Montar um mascote leva dezenas de milissegundos. Numa grade eles saem um por vez, com a tela respondendo entre um e
// outro, e o desenho pronto fica guardado: voltar a uma aba não monta nada de novo.
const KEPT = 160;
const ready = new Map<string, HTMLCanvasElement>();
const queue = new Set<() => void>();
let timer = 0;

function next(): void {
  timer = 0;
  const [job] = queue;
  if (!job) return;
  queue.delete(job);
  job();
  if (queue.size) timer = window.setTimeout(next, 6);
}

function enqueue(job: () => void): () => void {
  queue.add(job);
  if (!timer) timer = window.setTimeout(next, 6);
  return () => void queue.delete(job);
}

/** Mascote parado, para as grades de escolha. */
export function MascotThumb({ spec, tint, px }: { spec: MascotSpec; tint: string | null; px: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [supported] = useState(() => typeof document === "undefined" || mascotSupported());
  const [shown, setShown] = useState(false);
  const size = Math.round(px * (typeof window === "undefined" ? 1 : Math.min(2, window.devicePixelRatio || 1)));
  const key = `${serializeMascot(spec)}|${tint ?? ""}|${size}`;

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
        if (!drawMascotOnce(art, spec, tint)) return;
        ready.set(key, art);
        if (ready.size > KEPT) ready.delete(ready.keys().next().value!);
      }
      show(art);
    });
  }, [key, supported]);

  if (!supported) return <ModularMascot spec={spec} hex={tint ?? "#2455d6"} uid={`t${key.replace(/\W/g, "")}`} detailed={false} />;
  return <canvas ref={ref} width={size} height={size} aria-hidden="true" className="cx-mascot-thumb" data-shown={shown || undefined} />;
}
