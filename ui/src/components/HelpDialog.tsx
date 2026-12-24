import { useEffect, useState } from "react";
import { core, openExternal } from "../lib/host";
import { BrandMark } from "./BrandMark";
import { AppDialog, Button } from "./ui";

export const DISCORD_URL = "https://discord.gg/WG8uDXbav";

type Hotkeys = { voice?: string; stop?: string; quick?: string };

const pretty = (combo?: string) =>
  (combo || "").split("+").filter(Boolean).map((k) => (k === "space" ? "Espaço" : k.charAt(0).toUpperCase() + k.slice(1))).join(" ");

/** Atalhos que valem dentro da janela (App.tsx) e os globais, lidos do que está registrado agora. */
export function shortcutRows(hotkeys: Hotkeys): Array<[string, string]> {
  const rows: Array<[string, string]> = [
    ["Enter", "Enviar o pedido"],
    ["Shift Enter", "Nova linha"],
    ["Ctrl N", "Nova conversa"],
    ["Ctrl K", "Buscar páginas, conversas, temas e notas"],
    ["Ctrl \\", "Mostrar ou esconder a lista de conversas"],
    ["Ctrl H · Ctrl B · Ctrl ,", "Histórico · Cérebro · Configurações"],
    ["Esc", "Parar a tarefa em andamento"],
  ];
  if (hotkeys.voice) rows.push([pretty(hotkeys.voice), "Falar um pedido de qualquer app (grava e envia)"]);
  if (hotkeys.stop) rows.push([pretty(hotkeys.stop), "Parar a tarefa de qualquer app"]);
  if (hotkeys.quick) rows.push([pretty(hotkeys.quick), "Acesso rápido de qualquer app"]);
  return rows;
}

export function HelpDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const [hotkeys, setHotkeys] = useState<Hotkeys>({});
  useEffect(() => {
    if (!open) return;
    core().call("getSettings").then((s) => setHotkeys((s as { hotkeys?: Hotkeys } | null)?.hotkeys ?? {})).catch(() => {});
  }, [open]);
  return (
    <AppDialog open={open} onOpenChange={onOpenChange} title="Ajuda" actions={<Button variant="ghost" onClick={() => onOpenChange(false)}>Fechar</Button>}>
      <div className="flex items-start gap-3">
        <span className="mt-0.5 shrink-0 text-fg"><BrandMark size={32} /></span>
        <p className="text-sm text-fg-muted">
          Bem-vindo ao Creative AIx. Escreva o que você quer em linguagem natural: o Maestro planeja, os agentes executam e
          você aprova o que for sensível. No microfone da caixa, o que você fala vira rascunho para revisar.
        </p>
      </div>
      <dl className="mt-4 grid max-h-[40vh] grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 overflow-y-auto text-sm">
        {shortcutRows(hotkeys).map(([keys, what]) => (
          <div key={keys} className="contents">
            <dt><kbd className="whitespace-nowrap rounded-[5px] border border-hairline px-1.5 py-0.5 font-sans text-xs text-fg-muted">{keys}</kbd></dt>
            <dd className="self-center text-fg">{what}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-4 border-t border-hairline pt-3 text-sm text-fg-muted">
        Comunidade no Discord:{" "}
        <button type="button" onClick={() => void openExternal(DISCORD_URL)} className="text-accent-ink underline underline-offset-2">
          {DISCORD_URL.replace("https://", "")}
        </button>
      </p>
    </AppDialog>
  );
}
