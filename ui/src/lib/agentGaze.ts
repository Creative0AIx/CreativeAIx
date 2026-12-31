import type { AgentMotionId } from "./agentCustomization";
import { REST_POSE, type Pose } from "./m3d/renderer";

// Controlador unico e leve (singleton rAF) de olhar, piscada natural e inclinacao 3D dos agentes.
// Atualiza variaveis CSS diretamente no elemento DOM (--cx-eye-x, --cx-eye-y, --cx-eye-blink, --cx-tilt-x, --cx-tilt-y)
// sem causar re-renders do React. Pausa com [data-motion="off"], prefers-reduced-motion, aba oculta ou janela sem foco,
// e dorme entre uma piscada e outra: quadro a quadro só enquanto algo está de fato se mexendo.
// A suavização é por tempo decorrido (não por quadro): o movimento é o mesmo em 60 Hz, 144 Hz ou com engasgos.

interface Subscriber {
  el: HTMLElement;
  /** Dentro de um cartão, só segue o cursor enquanto ele está sobre o próprio personagem. */
  scope: Element | null;
  /** Mascote 3D: recebe o mesmo olhar em forma de pose, para redesenhar. */
  onPose?: (pose: Pose) => void;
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
let sleepTimer: ReturnType<typeof setTimeout> | null = null;
let pointerX = -9999;
let pointerY = -9999;
let lastPointerAt = 0;
let listenersBound = false;
let rectsDirty = true;
let rectsAt = 0;
let lastTickAt = 0;
let reduceQuery: MediaQueryList | null = null;

/** Quanto do caminho até o alvo se anda em `dt` ms, com constante de tempo `tau`. */
const approach = (dt: number, tau: number): number => 1 - Math.exp(-dt / tau);

function motionReduced(): boolean {
  if (typeof document === "undefined") return true;
  const root = document.documentElement;
  if (root.dataset.motion === "off" || root.dataset.pageHidden === "true" || document.hidden) return true;
  if (root.dataset.windowFocus === "false") return true;      // janela atrás de outra: nada a acompanhar
  if (typeof window !== "undefined" && typeof window.matchMedia === "function") {
    reduceQuery ??= window.matchMedia("(prefers-reduced-motion: reduce)");
    if (reduceQuery.matches) return true;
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

function reset(sub: Subscriber): void {
  resetVars(sub.el);
  sub.onPose?.(REST_POSE);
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
  // wirePageVisibility (lib/appearance) registra antes e já atualizou data-window-focus quando estes rodam
  window.addEventListener("focus", ensureLoop);
  window.addEventListener("blur", ensureLoop);
}

function unbindGlobalListeners(): void {
  if (!listenersBound || typeof window === "undefined") return;
  listenersBound = false;
  window.removeEventListener("pointermove", onPointerMove);
  window.removeEventListener("resize", markRectsDirty);
  window.removeEventListener("scroll", markRectsDirty, { capture: true });
  document.removeEventListener("visibilitychange", ensureLoop);
  window.removeEventListener("focus", ensureLoop);
  window.removeEventListener("blur", ensureLoop);
}

function randomBetween(min: number, max: number): number {
  return min + Math.random() * (max - min);
}

function tick(now: number): void {
  rafId = null;
  if (subs.size === 0) return;

  if (motionReduced()) {
    for (const sub of subs.values()) reset(sub);
    return;
  }

  // a posição muda sem rolar nem redimensionar (painel abrindo, troca de tela): confere de tempos em tempos
  if (rectsDirty || now - rectsAt > 500) {
    for (const sub of subs.values()) {
      sub.rect = sub.el.getBoundingClientRect();
    }
    rectsDirty = false;
    rectsAt = now;
  }
  // depois de dormir, o primeiro passo não dá um salto
  const dt = Math.max(4, Math.min(34, now - lastTickAt));
  lastTickAt = now;

  const pointerFresh = now - lastPointerAt < 4200 && pointerX > -9000;
  let anyActive = false;
  let moving = false;                                  // algo ainda em trânsito pede o próximo quadro
  let wakeAt = pointerFresh ? lastPointerAt + 4200 : Infinity;

  for (const sub of subs.values()) {
    if (sub.motion === "still") {
      reset(sub);
      continue;
    }
    anyActive = true;
    const rect = sub.rect ?? (sub.rect = sub.el.getBoundingClientRect());
    const cx = rect.left + rect.width * 0.5;
    const cy = rect.top + rect.height * 0.5;

    const tracksEyes = sub.motion === "immersive" || sub.motion === "eyes" || sub.motion === "playful" || sub.motion === "jelly";
    const tiltsBody = sub.motion === "immersive" || sub.motion === "float" || sub.motion === "playful" || sub.motion === "jelly";

    let targetX = 0;
    let targetY = 0;
    let targetTiltX = 0;
    let targetTiltY = 0;

    const follow = pointerFresh && (sub.scope === null || sub.scope.matches(":hover"));
    if (tracksEyes) {
      if (follow) {
        const dx = pointerX - cx;
        const dy = pointerY - cy;
        const dist = Math.hypot(dx, dy) || 1;
        // perto do rosto o olhar é suave; de longe encosta no limite sem degrau
        const reach = Math.tanh(dist / 210);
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

    if (tiltsBody && follow) {
      const dx = (pointerX - cx) / 280;
      const dy = (pointerY - cy) / 280;
      const maxDeg = sub.motion === "playful" ? 9 : 6;
      targetTiltY = Math.max(-1, Math.min(1, dx)) * maxDeg;
      targetTiltX = Math.max(-1, Math.min(1, -dy)) * (maxDeg * 0.75);
    }

    // o olho chega primeiro e a cabeça vem atrás, como em gente
    const eyeStep = approach(dt, sub.motion === "playful" ? 55 : 75);
    const headStep = approach(dt, 170);
    sub.curX += (targetX - sub.curX) * eyeStep;
    sub.curY += (targetY - sub.curY) * eyeStep;
    sub.curTiltX += (targetTiltX - sub.curTiltX) * headStep;
    sub.curTiltY += (targetTiltY - sub.curTiltY) * headStep;

    // Piscada organica: fecha rápido e abre mais devagar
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
        // 1 -> 0.08 em 40% do tempo, de volta a 1 no resto
        const closeAmt = progress < 0.4 ? progress / 0.4 : 1 - (progress - 0.4) / 0.6;
        blinkScale = Math.max(0.08, 1 - closeAmt * 0.92);
      }
    }

    if (sub.blinkEndAt !== 0 || Math.abs(targetX - sub.curX) > 0.05 || Math.abs(targetY - sub.curY) > 0.05
        || Math.abs(targetTiltX - sub.curTiltX) > 0.05 || Math.abs(targetTiltY - sub.curTiltY) > 0.05) {
      moving = true;
    }
    wakeAt = Math.min(wakeAt, sub.nextBlinkAt, tracksEyes && !follow ? sub.nextIdleAt : Infinity);

    sub.el.style.setProperty("--cx-eye-x", `${sub.curX.toFixed(2)}px`);
    sub.el.style.setProperty("--cx-eye-y", `${sub.curY.toFixed(2)}px`);
    sub.el.style.setProperty("--cx-eye-blink", blinkScale.toFixed(3));
    sub.el.style.setProperty("--cx-tilt-x", `${sub.curTiltX.toFixed(2)}deg`);
    sub.el.style.setProperty("--cx-tilt-y", `${sub.curTiltY.toFixed(2)}deg`);
    // a cabeça 3D gira no máximo ~7°; o olhar é quem acompanha de verdade
    const turn = (deg: number) => (deg * (5 / 6) * Math.PI) / 180;
    sub.onPose?.({ gazeX: sub.curX / sub.maxEyePx, gazeY: -sub.curY / sub.maxEyePx, open: (blinkScale - 0.08) / 0.92,
      yaw: turn(sub.curTiltY), pitch: turn(sub.curTiltX), smile: 0 });
  }

  if (!anyActive) return;
  if (moving) rafId = window.requestAnimationFrame(tick);
  else sleepTimer = setTimeout(ensureLoop, Math.max(16, wakeAt - now));
}

function wake(): void {
  if (sleepTimer !== null) {
    clearTimeout(sleepTimer);
    sleepTimer = null;
  }
}

function ensureLoop(): void {
  if (typeof window === "undefined") return;
  wake();
  if (subs.size === 0 || motionReduced()) {
    if (rafId !== null) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
    for (const sub of subs.values()) reset(sub);
    return;
  }
  if (rafId === null) {
    rafId = window.requestAnimationFrame(tick);
  }
}

export function registerLiveAvatar(el: HTMLElement, motion: AgentMotionId, pixelSize: number,
  onPose?: (pose: Pose) => void): () => void {
  bindGlobalListeners();
  const now = typeof performance !== "undefined" ? performance.now() : 0;
  // Deslocamento maximo proporcional ao diametro renderizado (~1.55% do quadro 512px -> ~8px em 512, ~3.5px em 220, ~1.9px em 116)
  const maxEyePx = Math.max(1.4, Math.min(9.5, pixelSize * 0.0175));
  subs.set(el, {
    el,
    scope: typeof el.closest === "function" ? el.closest("[data-gaze-scope]") : null,
    onPose,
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
    const gone = subs.get(el);
    subs.delete(el);
    if (gone) reset(gone);
    if (subs.size === 0) {
      wake();
      if (rafId !== null && typeof window !== "undefined") {
        window.cancelAnimationFrame(rafId);
        rafId = null;
      }
      unbindGlobalListeners();
    }
  };
}
