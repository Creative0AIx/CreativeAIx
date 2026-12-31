// Agentes persistentes criados no AI Research Lab (app/core/agent_profiles.py).

import type { AgentColorId } from "./agentCustomization";
import { isModular, PLAIN_MASCOT } from "./mascot";
import { core } from "./host";

export type AgentTool = "FILE" | "DATA" | "CODE" | "WEB" | "DESKTOP" | "BRAIN";

export const AGENT_TOOLS: ReadonlyArray<{ id: AgentTool; label: string; hint: string }> = [
  { id: "FILE", label: "Arquivos", hint: "Ler, listar e organizar arquivos" },
  { id: "DATA", label: "Dados", hint: "Dados, gráficos e cálculos" },
  { id: "CODE", label: "Código", hint: "Criar e alterar projetos" },
  { id: "WEB", label: "Web", hint: "Pesquisar e usar sites" },
  { id: "DESKTOP", label: "Desktop", hint: "Usar programas do computador" },
  { id: "BRAIN", label: "Cérebro", hint: "Consultar as suas notas" },
];

export interface AgentProfile {
  id: string;
  name: string;
  goal: string;
  instructions: string;
  icon: string;
  color: AgentColorId;
  tools: AgentTool[];
  /** Modelo da conversa deste agente ("" = o do app). */
  model: string;
  /** Pastas autorizadas para arquivos (vazio = o mesmo de uma conversa comum). */
  folders: string[];
  /** Agentes cuja memória este também recebe, por escolha da pessoa. */
  shares: string[];
  status?: { state: "pronto" | "atencao"; problems: string[] };
  memory: Array<{ id: string; text: string; created?: number }>;
  created: number;
  updated: number;
}

export type AgentProfileDraft = Pick<AgentProfile,
  "name" | "goal" | "instructions" | "icon" | "color" | "tools" | "model" | "folders" | "shares"> & { id?: string };

/** O ícone do perfil ("art:WEB" ou "mod:...") como o mascote o entende. As formas simples de antes viram o mais simples. */
export function iconArt(icon: string): string {
  if (isModular(icon)) return icon;
  return icon.startsWith("art:") ? icon.slice(4) : PLAIN_MASCOT;
}

export const artIcon = (art: string): string => (isModular(art) ? art : `art:${art}`);

export function toolsLabel(tools: readonly AgentTool[]): string {
  const names = AGENT_TOOLS.filter((t) => tools.includes(t.id)).map((t) => t.label);
  return names.length ? names.join(" · ") : "Só conversa";
}

/** Uma chamada ao núcleo; erro vira exceção com a frase que ele devolveu. */
export async function agentProfiles(request: Record<string, unknown>): Promise<Record<string, unknown>> {
  const reply = (await core().call("agentProfiles", JSON.stringify(request))) as Record<string, unknown> | null;
  if (!reply || reply.ok === false) throw new Error(String(reply?.error ?? "O app não respondeu."));
  return reply;
}
