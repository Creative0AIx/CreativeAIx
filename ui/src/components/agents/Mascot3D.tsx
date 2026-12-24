import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import type { AgentMotionId } from "../../lib/agentCustomization";
import { registerLiveAvatar } from "../../lib/agentGaze";
import { REST_POSE, type Pose } from "../../lib/m3d/renderer";
import { drawMascot, mascotSupported, onMascotRestore } from "../../lib/m3d/studio";
import { serializeMascot, type MascotSpec } from "../../lib/mascot";

export interface Mascot3DProps {
  spec: MascotSpec;
  /** Cor do corpo; null mantém o metal prateado. */
  tint: string | null;
  px: number;
  motion: AgentMotionId;
  /** Olhar, piscada e cabeça em tempo real. Desligado, desenha um quadro só. */
  live: boolean;
  happy?: boolean;
  /** Imagem usada quando a máquina não tem WebGL2. */
  fallback: ReactNode;
}

/** Mascote 3D desenhado no próprio app, com as mesmas peças que o editor oferece. */
export function Mascot3D({ spec, tint, px, motion, live, happy = false, fallback }: Mascot3DProps) {
  const ref = useRef<HTMLCanvasElement>(null);
  const pose = useRef<Pose>(REST_POSE);
  const [supported] = useState(() => typeof document === "undefined" || mascotSupported());
  const density = typeof window === "undefined" ? 1 : Math.min(2, window.devicePixelRatio || 1);
  const size = Math.round(px * density);
  const key = `${serializeMascot(spec)}|${tint ?? ""}`;

  const draw = useRef(() => {});
  draw.current = () => {
    if (ref.current) drawMascot(ref.current, spec, tint, happy ? { ...pose.current, smile: 1 } : pose.current);
  };

  // antes da pintura, para o ícone nunca aparecer vazio
  useLayoutEffect(() => draw.current(), [key, size, happy, supported]);
  useEffect(() => onMascotRestore(() => draw.current()), []);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas || !live || !supported) return;
    const gap = px < 96 ? 30 : 0;                  // ícone pequeno não precisa de 60 quadros
    let unregister: (() => void) | null = null;
    let frame = 0;
    let last = 0;
    let drawn = "";
    const paint = () => {
      frame = 0;
      last = performance.now();
      draw.current();
    };
    // a pose já chega dentro de um quadro de animação: desenhar aqui mantém o olhar em passo com a tela
    const onPose = (next: Pose) => {
      const step = [next.gazeX, next.gazeY, next.open, next.yaw * 6, next.pitch * 6].map((v) => Math.round(v * 80)).join();
      if (step === drawn) return;                  // nada que o olho veja mudou
      drawn = step;
      pose.current = next;
      if (performance.now() - last >= gap) {
        if (frame) window.cancelAnimationFrame(frame);
        paint();
      } else if (!frame) {
        frame = window.requestAnimationFrame(paint);
      }
    };
    const start = () => {
      unregister ??= registerLiveAvatar(canvas, motion, px, onPose);
    };
    const stop = () => {
      unregister?.();
      unregister = null;
    };
    // fora da tela não anima
    const observer = typeof IntersectionObserver === "undefined" ? null
      : new IntersectionObserver((entries) => (entries[entries.length - 1]?.isIntersecting ? start() : stop()));
    if (observer) observer.observe(canvas);
    else start();
    return () => {
      observer?.disconnect();
      stop();
      if (frame) window.cancelAnimationFrame(frame);
      pose.current = REST_POSE;
      draw.current();
    };
  }, [live, supported, motion, px]);

  if (!supported) return <>{fallback}</>;
  return <canvas ref={ref} width={size} height={size} aria-hidden="true" className="cx-agent-avatar__canvas" />;
}
