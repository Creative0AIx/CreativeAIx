import type { AgentMotionId } from "./agentCustomization";

// Controlador unico e leve (singleton rAF) de olhar, piscada natural e inclinacao 3D dos agentes.
// Atualiza variaveis CSS diretamente no elemento DOM (--cx-eye-x, --cx-eye-y, --cx-eye-blink, --cx-tilt-x, --cx-tilt-y)
// sem causar re-renders do React. Pausa automaticamente com [data-motion="off"], prefers-reduced-motion ou aba oculta.

interface Subscriber {
  el: HTMLElement;
  motion: AgentMotionId;
  maxEyePx: number;
  rect: DOMRect | null;
  curX: number;
  curY: number;
  curTiltX: number;
  curTiltY: number;
  nextBlinkAt: number;
  blinkEndAt: number;
  idleTargetX: number;
  idleTargetY: number;
  nextIdleAt: number;
}

const subs = new Map<HTMLElement, Subscriber>();
let rafId: number | null = null;
let pointerX = -9999;
let pointerY = -9999;
let lastPointerAt = 0;
let listenersBound = false;
let rectsDirty = true;

function motionReduced(): boolean {
  if (typeof document === "undefined") return true;
  const root = document.documentElement;
  if (root.dataset.motion === "off" || root.dataset.pageHidden === "true" || document.hidden) return true;
  if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return true;
  }
  return false;
}

function resetVars(el: HTMLElement): void {
  el.style.setProperty("--cx-eye-x", "0px");
  el.style.setProperty("--cx-eye-y", "0px");
  el.style.setProperty("--cx-eye-blink", "1");
  el.style.setProperty("--cx-tilt-x", "0deg");
  el.style.setProperty("--cx-tilt-y", "0deg");
}

function onPointerMove(e: PointerEvent): void {
  pointerX = e.clientX;
  pointerY = e.clientY;
  lastPointerAt = performance.now();
  ensureLoop();
}

function markRectsDirty(): void {
  rectsDirty = true;
}

function bindGlobalListeners(): void {
  if (listenersBound || typeof window === "undefined") return;
  listenersBound = true;
  window.addEventListener("pointermove", onPointerMove, { passive: true });
  window.addEventListener("resize", markRectsDirty, { passive: true });
  window.addEventListener("scroll", markRectsDirty, { passive: true, capture: true });
  document.addEventListener("visibilitychange", ensureLoop);
}

function unbindGlobalListeners(): void {
  if (!listenersBound || typeof window === "undefined") return;
  listenersBound = false;
  window.removeEventListener("pointermove", onPointerMove);
  window.removeEventListener("resize", markRectsDirty);
  window.removeEventListener("scroll", markRectsDirty, { capture: true });
  document.removeEventListener("visibilitychange", ensureLoop);
}

function randomBetween(min: number, max: number): number {
  return min + Math.random() * (max - min);
}

function tick(now: number): void {
  rafId = null;
  if (subs.size === 0) return;

  if (motionReduced()) {
    for (const sub of subs.values()) resetVars(sub.el);
    return;
  }

  if (rectsDirty) {
    for (const sub of subs.values()) {
      sub.rect = sub.el.getBoundingClientRect();
    }
    rectsDirty = false;
  }

  const pointerFresh = now - lastPointerAt < 4200 && pointerX > -9000;
  let anyActive = false;

  for (const sub of subs.values()) {
    if (sub.motion === "still") {
      resetVars(sub.el);
      continue;
    }
    anyActive = true;
    const rect = sub.rect ?? (sub.rect = sub.el.getBoundingClientRect());
    const cx = rect.left + rect.width * 0.5;
    const cy = rect.top + rect.height * 0.5;

    const tracksEyes = sub.motion === "immersive" || sub.motion === "eyes" || sub.motion === "playful";
    const tiltsBody = sub.motion === "immersive" || sub.motion === "float" || sub.motion === "playful";

    let targetX = 0;
    let targetY = 0;
    let targetTiltX = 0;
    let targetTiltY = 0;

    if (tracksEyes) {
      if (pointerFresh) {
        const dx = pointerX - cx;
        const dy = pointerY - cy;
        const dist = Math.hypot(dx, dy) || 1;
        const reach = Math.min(1, dist / 260);
        const gain = sub.motion === "playful" ? 1.18 : 1.0;
        targetX = (dx / dist) * sub.maxEyePx * reach * gain;
        targetY = (dy / dist) * sub.maxEyePx * 0.82 * reach * gain;
      } else {
        // Olhares curiosos sutis quando o mouse esta parado
        if (now >= sub.nextIdleAt) {
          const spread = sub.motion === "playful" ? 0.85 : 0.55;
          sub.idleTargetX = Math.random() < 0.35 ? 0 : randomBetween(-sub.maxEyePx * spread, sub.maxEyePx * spread);
          sub.idleTargetY = Math.random() < 0.35 ? 0 : randomBetween(-sub.maxEyePx * 0.5 * spread, sub.maxEyePx * 0.5 * spread);
          sub.nextIdleAt = now + randomBetween(2100, 4400);
        }
        targetX = sub.idleTargetX;
        targetY = sub.idleTargetY;
      }
    }

    if (tiltsBody && pointerFresh) {
      const dx = (pointerX - cx) / 280;
      const dy = (pointerY - cy) / 280;
      const maxDeg = sub.motion === "playful" ? 9 : 6;
      targetTiltY = Math.max(-1, Math.min(1, dx)) * maxDeg;
      targetTiltX = Math.max(-1, Math.min(1, -dy)) * (maxDeg * 0.75);
    }

    const ease = sub.motion === "playful" ? 0.18 : 0.12;
    sub.curX += (targetX - sub.curX) * ease;
    sub.curY += (targetY - sub.curY) * ease;
    sub.curTiltX += (targetTiltX - sub.curTiltX) * 0.1;
    sub.curTiltY += (targetTiltY - sub.curTiltY) * 0.1;

    // Piscada organica (150ms fechando e abrindo suavemente)
    let blinkScale = 1;
    if (now >= sub.nextBlinkAt) {
      if (sub.blinkEndAt === 0) {
        sub.blinkEndAt = now + 155;
      }
      const progress = (now - sub.nextBlinkAt) / 155;
      if (progress >= 1) {
        sub.blinkEndAt = 0;
        const doubleBlink = sub.motion === "playful" && Math.random() < 0.28;
        sub.nextBlinkAt = now + (doubleBlink ? 180 : randomBetween(2800, 6200));
      } else {
        // Curva triangular suave: 1 -> 0.08 -> 1
        const closeAmt = 1 - Math.abs(progress * 2 - 1);
        blinkScale = Math.max(0.08, 1 - closeAmt * 0.92);
      }
    }

    sub.el.style.setProperty("--cx-eye-x", `${sub.curX.toFixed(2)}px`);
    sub.el.style.setProperty("--cx-eye-y", `${sub.curY.toFixed(2)}px`);
    sub.el.style.setProperty("--cx-eye-blink", blinkScale.toFixed(3));
    sub.el.style.setProperty("--cx-tilt-x", `${sub.curTiltX.toFixed(2)}deg`);
    sub.el.style.setProperty("--cx-tilt-y", `${sub.curTiltY.toFixed(2)}deg`);
  }

  if (anyActive) {
    rafId = window.requestAnimationFrame(tick);
  }
}

function ensureLoop(): void {
  if (typeof window === "undefined") return;
  if (subs.size === 0 || motionReduced()) {
    if (rafId !== null) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
    for (const sub of subs.values()) resetVars(sub.el);
    return;
  }
  if (rafId === null) {
    rafId = window.requestAnimationFrame(tick);
  }
}

export function registerLiveAvatar(el: HTMLElement, motion: AgentMotionId, pixelSize: number): () => void {
  bindGlobalListeners();
  const now = typeof performance !== "undefined" ? performance.now() : 0;
  // Deslocamento maximo proporcional ao diametro renderizado (~1.55% do quadro 512px -> ~8px em 512, ~3.5px em 220, ~1.9px em 116)
  const maxEyePx = Math.max(1.4, Math.min(9.5, pixelSize * 0.0175));
  subs.set(el, {
    el,
    motion,
    maxEyePx,
    rect: null,
    curX: 0,
    curY: 0,
    curTiltX: 0,
    curTiltY: 0,
    nextBlinkAt: now + randomBetween(900, 3800),
    blinkEndAt: 0,
    idleTargetX: 0,
    idleTargetY: 0,
    nextIdleAt: now + randomBetween(1200, 2800),
  });
  rectsDirty = true;
  ensureLoop();

  return () => {
    subs.delete(el);
    resetVars(el);
    if (subs.size === 0) {
      if (rafId !== null && typeof window !== "undefined") {
        window.cancelAnimationFrame(rafId);
        rafId = null;
      }
      unbindGlobalListeners();
    }
  };
}
