import type { KeyboardEvent } from "react";

const STEP: Record<string, number> = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };

/** Teclado de um role="radiogroup": as setas andam, escolhem e levam o foco; Home e End vão às pontas. */
export function onRadioKeys(event: KeyboardEvent<HTMLElement>): void {
  const items = [...event.currentTarget.querySelectorAll<HTMLElement>('[role="radio"]')];
  const at = items.indexOf(event.target as HTMLElement);
  if (at < 0) return;
  const next = event.key === "Home" ? 0 : event.key === "End" ? items.length - 1
    : event.key in STEP ? (at + STEP[event.key]! + items.length) % items.length : -1;
  if (next < 0) return;
  event.preventDefault();
  items[next]!.focus();
  items[next]!.click();
}
