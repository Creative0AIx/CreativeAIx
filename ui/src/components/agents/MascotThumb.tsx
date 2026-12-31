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
const queue = new Set<() => void>();   // o que está na tela
const later = new Set<() => void>();   // adiantado: só anda com a fila da tela vazia, e mais espaçado
let timer = 0;

function work(): void {
  timer = 0;
  const jobs = queue.size ? queue : later;
  const until = performance.now() + SLICE;
  for (const job of jobs) {
    jobs.delete(job);
    job();
    if (performance.now() >= until) break;
  }
  if (queue.size || later.size) timer = window.setTimeout(work, queue.size ? 9 : 30);
}

function enqueue(job: () => void, jobs = queue): () => void {
  jobs.add(job);
  // depois da pintura: o mascote grande responde ao clique antes das miniaturas
  if (!timer) timer = window.setTimeout(work, 24);
  return () => void jobs.delete(job);
}

export interface Thumb { spec: MascotSpec; tint: string | null; px: number; focus?: Focus }

function keyOf({ spec, tint, px, focus }: Thumb): { key: string; size: number } {
  const size = Math.round(px * (typeof window === "undefined" ? 1 : Math.min(2, window.devicePixelRatio || 1)));
  return { key: `${serializeMascot(spec)}|${tint ?? ""}|${size}|${focus ?? ""}`, size };
}

/** O desenho pronto, guardado ou feito agora; nada se o aparelho não conseguir desenhar. */
function artOf(thumb: Thumb): HTMLCanvasElement | undefined {
  const { key, size } = keyOf(thumb);
  const kept = ready.get(key);
  if (kept) return kept;
  const art = Object.assign(document.createElement("canvas"), { width: size, height: size });
  if (!drawMascotThumb(art, thumb.spec, thumb.tint, thumb.focus)) return undefined;
  ready.set(key, art);
  if (ready.size > KEPT) ready.delete(ready.keys().next().value!);
  return art;
}

/** Desenha antes da hora o que ainda não apareceu (as outras abas). Devolve como desistir. */
export function warmMascotThumbs(thumbs: readonly Thumb[]): () => void {
  if (!mascotSupported()) return () => {};
  const cancel = thumbs.map((thumb) => enqueue(() => void artOf(thumb), later));
  return () => cancel.forEach((stop) => stop());
}

/** Mascote parado, para as grades de escolha. */
export function MascotThumb({ spec, tint, px, focus }: { spec: MascotSpec; tint: string | null; px: number; focus?: Focus }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [supported] = useState(() => typeof document === "undefined" || mascotSupported());
  const [shown, setShown] = useState(false);
  const thumb = { spec, tint, px, focus };
  const { key, size } = keyOf(thumb);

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
      const art = artOf(thumb);
      if (art) show(art);
    });
  }, [key, supported]);

  if (!supported) return <ModularMascot spec={spec} hex={tint ?? "#2455d6"} uid={`t${key.replace(/\W/g, "")}`} detailed={false} />;
  return <canvas ref={ref} width={size} height={size} aria-hidden="true" className="cx-mascot-thumb" data-shown={shown || undefined} />;
}
