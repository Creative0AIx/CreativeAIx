// Agentes persistentes criados no AI Research Lab (app/core/agent_profiles.py).

import { AGENT_FORM_PRESETS, ART_AGENTS, type AgentColorId, type AgentFormId } from "./agentCustomization";
import { isModular } from "./mascot";
import { getAgentPresentation } from "./agents";
import { core } from "./host";

export type AgentTool = "FILE" | "DATA" | "CODE" | "WEB" | "DESKTOP" | "BRAIN";

export const AGENT_TOOLS: ReadonlyArray<{ id: AgentTool; label: string; hint: string }> = [
  { id: "FILE", label: "Arquivos", hint: "Ler, listar e organizar arquivos" },
  { id: "DATA", label: "Dados", hint: "Planilhas, gráficos e cálculos" },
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

export const mascotLabel = (id: string) =>
  id === "CLASSICO" ? "Clássico" : `3D ${id === "DETETIVE" ? "Detetive" : getAgentPresentation(id).name}`;

/** Todos os ícones disponíveis: os mascotes 3D dos agentes e as formas simples. */
export const AGENT_ICONS: ReadonlyArray<{ id: string; label: string }> = [
  ...ART_AGENTS.map((a) => ({ id: `art:${a}`, label: mascotLabel(a) })),
  ...AGENT_FORM_PRESETS.filter((f) => f.id !== "companion").map((f) => ({ id: `form:${f.id}`, label: f.label })),
];

export function iconParts(icon: string): { art: string } | { form: Exclude<AgentFormId, "companion"> } {
  if (isModular(icon)) return { art: icon };
  const [kind, value = ""] = icon.split(":");
  if (kind === "art") return { art: value };
  const form = AGENT_FORM_PRESETS.find((f) => f.id === value && f.id !== "companion");
  return { form: (form?.id ?? "orb") as Exclude<AgentFormId, "companion"> };
}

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
