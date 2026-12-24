import { useEffect, useState } from "react";
import { insertInComposer } from "../lib/composerInsert";
import { CopyButton } from "./CopyButton";

// Trecho selecionado numa mensagem: copiar, usar como contexto ou traduzir. Nada é enviado sozinho.
const AREA = "[data-chat-answer], [data-chat-said], [data-chat-feedback]";

export function SelectionActions() {
  const [pick, setPick] = useState<{ text: string; x: number; y: number } | null>(null);
  useEffect(() => {
    const read = () => {
      const selection = window.getSelection();
      const text = selection?.toString().trim() ?? "";
      const anchor = selection?.anchorNode;
      const node = anchor instanceof Element ? anchor : anchor?.parentElement;
      if (!selection?.rangeCount || !text || !node?.closest(AREA)) return setPick(null);
      const box = selection.getRangeAt(0).getBoundingClientRect?.();
      setPick({ text: text.slice(0, 4000), x: (box?.left ?? 0) + (box?.width ?? 0) / 2, y: box?.top ?? 0 });
    };
    const inside = (event: Event) => !!(event.target as Element | null)?.closest?.("[data-selection-actions]");
    const up = (event: Event) => { if (!inside(event)) setTimeout(read, 0); };
    const down = (event: Event) => { if (!inside(event)) setPick(null); };
    const hide = () => setPick(null);
    document.addEventListener("mouseup", up);
    document.addEventListener("keyup", up);
    document.addEventListener("mousedown", down);
    document.addEventListener("scroll", hide, true);
    return () => {
      document.removeEventListener("mouseup", up);
      document.removeEventListener("keyup", up);
      document.removeEventListener("mousedown", down);
      document.removeEventListener("scroll", hide, true);
    };
  }, []);

  if (!pick) return null;
  const quote = pick.text.split("\n").map((line) => `> ${line}`).join("\n");
  const use = (text: string) => { insertInComposer(text, true); setPick(null); };
  const button = "rounded-full px-2.5 py-1 text-xs text-fg-muted hover:bg-hover hover:text-fg";
  return (
    <div data-selection-actions role="toolbar" aria-label="Ações do trecho selecionado"
      onMouseDown={(event) => event.preventDefault()}
      className="surface-strong fixed z-50 flex -translate-x-1/2 items-center gap-0.5 rounded-full border border-edge px-1 py-0.5 shadow-lg"
      style={{ left: Math.min(Math.max(pick.x, 170), window.innerWidth - 170), top: Math.max(8, pick.y - 42) }}>
      <CopyButton text={pick.text} label="Copiar trecho" />
      <button type="button" className={button} onClick={() => use(`${quote}\n\n`)}>Usar como contexto</button>
      <button type="button" className={button} onClick={() => use(`Traduza para o português:\n${quote}\n`)}>Traduzir</button>
    </div>
  );
}
