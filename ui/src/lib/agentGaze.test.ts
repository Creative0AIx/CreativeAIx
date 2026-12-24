import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { registerLiveAvatar } from "./agentGaze";

// O laço dos olhos custava CPU mesmo com o app parado atrás de outra janela.
describe("laço dos olhos dos mascotes", () => {
  let frames = 0;
  let dataset: Record<string, string>;
  let listeners: Map<string, () => void>;
  let stop = () => {};

  beforeEach(() => {
    vi.useFakeTimers();
    frames = 0;
    dataset = {};
    listeners = new Map();
    const on = (name: string, run: () => void) => void listeners.set(name, run);
    vi.stubGlobal("document", { hidden: false, documentElement: { dataset }, addEventListener: on, removeEventListener: () => {} });
    vi.stubGlobal("window", {
      addEventListener: on,
      removeEventListener: () => {},
      requestAnimationFrame: (run: (now: number) => void) => (frames++, setTimeout(() => run(performance.now()), 16) as unknown as number),
      cancelAnimationFrame: (id: number) => clearTimeout(id),
    });
  });

  afterEach(() => {
    stop();
    vi.unstubAllGlobals();
    vi.useRealTimers();
  });

  const avatar = () => ({
    style: { setProperty: () => {} },
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }),
  }) as unknown as HTMLElement;

  it("dorme entre piscadas em vez de pedir quadro o tempo todo", () => {
    stop = registerLiveAvatar(avatar(), "immersive", 100);
    vi.advanceTimersByTime(20_000);
    expect(frames).toBeGreaterThan(0);                 // ainda pisca e olha em volta
    expect(frames).toBeLessThan(20_000 / 16 / 2);      // menos da metade de um laço contínuo
  });

  it("para com a janela sem foco e volta com o foco", () => {
    stop = registerLiveAvatar(avatar(), "immersive", 100);
    dataset.windowFocus = "false";
    listeners.get("blur")!();
    frames = 0;
    vi.advanceTimersByTime(20_000);
    expect(frames).toBe(0);
    dataset.windowFocus = "true";
    listeners.get("focus")!();
    vi.advanceTimersByTime(20_000);
    expect(frames).toBeGreaterThan(0);
  });
});
