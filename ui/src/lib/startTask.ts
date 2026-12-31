// Começar um pedido: da caixa da conversa ou do mascote companheiro (no navegador, sem as duas janelas).

import { core } from "./host";
import { dispatchTask } from "./stores";
import type { ComposerOptions } from "../views/task/Composer";

export function startTask(raw: string, opts: ComposerOptions, heard?: string) {
  const text = raw.trim();
  dispatchTask({ type: "start", text, heard, dryRun: opts.dryRun, now: Date.now() });
  if (opts.tool) void core().call("executeWithTool", text, opts.tool, opts.folder || "", opts.dryRun, opts.report);
  else void core().call("executeTask", text, opts.dryRun, opts.report);
}
