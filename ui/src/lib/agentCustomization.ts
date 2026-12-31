import { useSyncExternalStore } from "react";
import { isModular } from "./mascot";

// Personalização visual dos agentes:
//   1. Cor: paleta pronta ou um HEX próprio (recolore só o corpo, preservando olhos e objetos)
//   2. Mascote montado peça por peça (cada agente começa no personagem dele)
//   3. Modos de movimento
//   4. Apelido e bio opcionais por agente (preservando os IDs internos MAESTRO, FILE, CODE, DATA, DESKTOP, WEB)

export type AgentColorId =
  | "auto" | "crimson" | "wine" | "coral" | "orange" | "copper" | "earth" | "sand" | "amber" | "gold"
  | "lemon" | "olive" | "lime" | "emerald" | "forest" | "mint" | "teal" | "aqua" | "sky" | "cobalt"
  | "navy" | "indigo" | "violet" | "lilac" | "magenta" | "pink" | "rose" | "pearl" | "slate" | "graphite"
  | `#${string}`;                                  // cor própria, "#rrggbb"

export type AgentMotionId =
  | "immersive"
  | "eyes"
  | "float"
  | "playful"
  | "surf"
  | "bounce"
  | "jelly"
  | "still";

export interface AgentColorPreset {
  id: AgentColorId;
  label: string;
  hex: string;
  glow: string;
}

export interface AgentMotionPreset {
  id: AgentMotionId;
  label: string;
  hint: string;
}

export interface AgentVisualCustomization {
  color: AgentColorId;
  motion: AgentMotionId;
  customName: string;
  /** A linha embaixo do nome; "" = a função do agente. */
  bio: string;
  /** Um personagem do app ("WEB") ou um mascote montado ("mod:..."); "" = o do próprio agente. */
  art: string;
}

/** Os personagens do app, montados com as mesmas peças do editor. */
export const ART_AGENTS = ["MAESTRO", "FILE", "CODE", "DATA", "DESKTOP", "WEB", "DESIGNER", "DETETIVE"] as const;
const OLD_ART = ["PROGRAMADOR", "SURFISTA", "LEITOR", "CLASSICO"];        // perfis salvos antes; viram CODE, WEB, FILE e MAESTRO

/** Desenho válido para um agente: um render pronto ou um mascote montado ("mod:..."). */
export function isMascotArt(art: string): boolean {
  return (ART_AGENTS as readonly string[]).includes(art) || OLD_ART.includes(art) || isModular(art);
}

export const DEFAULT_AGENT_CUSTOMIZATION: Readonly<AgentVisualCustomization> = {
  color: "auto",
  motion: "immersive",
  customName: "",
  bio: "",
  art: "",
};

function channels(hex: string): [number, number, number] {
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number];
}

function preset({ id, label, hex }: { id: AgentColorId; label: string; hex: string }): AgentColorPreset {
  return { id, label, hex, glow: `rgba(${channels(hex).join(", ")}, 0.28)` };
}

// Ordem de tela: original, depois o círculo cromático e os neutros. A lista é a mesma de app/core/agent_profiles.py.
export const AGENT_COLOR_PRESETS: readonly AgentColorPreset[] = [
  // "Original": o metal prateado do 3D, sem recolorir
  preset({ id: "auto", label: "Original", hex: "#2455d6" }),
  preset({ id: "crimson", label: "Vermelho", hex: "#ff2a3c" }),
  preset({ id: "wine", label: "Vinho", hex: "#9e1b46" }),
  preset({ id: "coral", label: "Coral", hex: "#ff6f5e" }),
  preset({ id: "orange", label: "Laranja", hex: "#ff620a" }),
  preset({ id: "copper", label: "Cobre", hex: "#c4683a" }),
  preset({ id: "earth", label: "Terra", hex: "#8d5b34" }),
  preset({ id: "sand", label: "Areia", hex: "#c9a878" }),
  preset({ id: "amber", label: "Âmbar", hex: "#ff9d0a" }),
  preset({ id: "gold", label: "Dourado", hex: "#d9a514" }),
  preset({ id: "lemon", label: "Limão", hex: "#c3d91a" }),
  preset({ id: "olive", label: "Oliva", hex: "#7d8a2e" }),
  preset({ id: "lime", label: "Lima", hex: "#6cc91a" }),
  preset({ id: "emerald", label: "Verde", hex: "#15c45d" }),
  preset({ id: "forest", label: "Floresta", hex: "#1f7a4a" }),
  preset({ id: "mint", label: "Menta", hex: "#5fe0b0" }),
  preset({ id: "teal", label: "Turquesa", hex: "#0fb899" }),
  preset({ id: "aqua", label: "Água", hex: "#12c3d6" }),
  preset({ id: "sky", label: "Céu", hex: "#2aa6ff" }),
  preset({ id: "cobalt", label: "Azul", hex: "#2455d6" }),
  preset({ id: "navy", label: "Marinho", hex: "#243b86" }),
  preset({ id: "indigo", label: "Índigo", hex: "#5b4ee6" }),
  preset({ id: "violet", label: "Roxo", hex: "#8952ff" }),
  preset({ id: "lilac", label: "Lilás", hex: "#b48cff" }),
  preset({ id: "magenta", label: "Magenta", hex: "#d629c8" }),
  preset({ id: "pink", label: "Rosa", hex: "#ff2e93" }),
  preset({ id: "rose", label: "Rosé", hex: "#f48fb1" }),
  preset({ id: "pearl", label: "Pérola", hex: "#d9dde6" }),
  preset({ id: "slate", label: "Grafite", hex: "#737780" }),
  preset({ id: "graphite", label: "Carvão", hex: "#3a3f4b" }),
] as const;

export const AGENT_MOTION_PRESETS: readonly AgentMotionPreset[] = [
  { id: "immersive", label: "Imersivo", hint: "Olhos seguem o cursor e piscam + corpo flutua e inclina em 3D" },
  { id: "eyes", label: "Só olhos", hint: "Corpo estável enquanto os olhos acompanham o cursor e piscam" },
  { id: "float", label: "Flutuante", hint: "Levitação suave do corpo inteiro e reação ao toque" },
  { id: "playful", label: "Brincalhão", hint: "Movimento elástico, olhares curiosos e salto ao clicar" },
  { id: "surf", label: "Surfe", hint: "Balança de um lado para o outro, como numa onda" },
  { id: "bounce", label: "Pulinho", hint: "Pulos curtos e animados" },
  { id: "jelly", label: "Gelatina", hint: "Achata, estica e treme como um brinquedo macio" },
  { id: "still", label: "Estático", hint: "Sem animação contínua" },
] as const;

const COLOR_MAP: Readonly<Record<string, AgentColorPreset | undefined>> = Object.fromEntries(
  AGENT_COLOR_PRESETS.map((c) => [c.id, c]),
);

const VALID_COLORS = new Set<string>(AGENT_COLOR_PRESETS.map((c) => c.id));
const CUSTOM_HEX = /^#[0-9a-f]{6}$/;

/** A cor como fica salva: id da paleta ou "#rrggbb" minúsculo; undefined quando não é uma cor. */
export function parseAgentColor(value: unknown): AgentColorId | undefined {
  if (typeof value !== "string") return undefined;
  if (VALID_COLORS.has(value)) return value as AgentColorId;
  const hex = value.trim().toLowerCase();
  return CUSTOM_HEX.test(hex) ? (hex as AgentColorId) : undefined;
}

const VALID_MOTIONS = new Set<string>(AGENT_MOTION_PRESETS.map((m) => m.id));

// As chaves anteriores ficam como estavam, para quem voltar de versão.
export const CUSTOMIZATION_STORAGE_KEY = "creative-aix.agent-visuals.v3";
const V2_STORAGE_KEY = "creative-aix.agent-visuals.v2";
const V1_STORAGE_KEY = "creative-aix.agent-visuals.v1";          // nele, "cobalt" era a cor original

type CustomizationMap = Readonly<Record<string, AgentVisualCustomization>>;

function normalizeKey(agent: string): string {
  return (agent || "MAESTRO").trim().toUpperCase() || "MAESTRO";
}

// O mascote liso que versões anteriores gravaram no lugar da esfera e das silhuetas: não foi escolha de ninguém, e o
// agente volta ao personagem dele ("pilula" nem existe mais no editor, então ninguém monta isto à mão).
const CONVERTED = "mod:vinil.pilula.nenhum.preto.nenhum.marrom.nenhuma.nenhuma.nenhum.nenhum.clara.nenhum.nenhum.seixo";

function sanitizeEntry(raw: unknown): AgentVisualCustomization {
  if (!raw || typeof raw !== "object") return { ...DEFAULT_AGENT_CUSTOMIZATION };
  const obj = raw as Record<string, unknown>;
  const color = parseAgentColor(obj.color) ?? DEFAULT_AGENT_CUSTOMIZATION.color;
  const motion = typeof obj.motion === "string" && VALID_MOTIONS.has(obj.motion)
    ? (obj.motion as AgentMotionId)
    : DEFAULT_AGENT_CUSTOMIZATION.motion;
  // sem trim: o texto é gravado a cada tecla, e aparar aqui impediria de digitar espaços (quem exibe apara)
  const customName = typeof obj.customName === "string" ? obj.customName.slice(0, 32) : "";
  const bio = typeof obj.bio === "string" ? obj.bio.slice(0, 80) : "";
  // "form" existia com a esfera e as silhuetas: o mascote salvo ao lado não era o que aparecia
  const old = typeof obj.form === "string" && obj.form !== "companion";
  // a escultura "CLASSICO" também era a do próprio agente
  const art = !old && typeof obj.art === "string" && obj.art !== "CLASSICO" && obj.art !== CONVERTED && isMascotArt(obj.art)
    ? obj.art : "";
  return { color, motion, customName, bio, art };
}

function readFromStorage(): CustomizationMap {
  try {
    let raw = localStorage.getItem(CUSTOMIZATION_STORAGE_KEY) ?? localStorage.getItem(V2_STORAGE_KEY);
    let v1 = false;
    if (!raw) {
      raw = localStorage.getItem(V1_STORAGE_KEY);
      v1 = true;
    }
    if (!raw) return {};
    const parsed = JSON.parse(raw) as unknown;
    if (!parsed || typeof parsed !== "object") return {};
    const out: Record<string, AgentVisualCustomization> = {};
    for (const [k, v] of Object.entries(parsed as Record<string, unknown>)) {
      const key = normalizeKey(k);
      const entry = sanitizeEntry(v);
      if (v1 && entry.color === "cobalt") entry.color = "auto";
      if (!isDefaultCustomization(entry)) out[key] = entry;
    }
    return out;
  } catch {
    return {};
  }
}

function writeToStorage(map: CustomizationMap): void {
  try {
    // "{}" também é gravado: sem isso a próxima abertura traria de volta o que estava na v2
    localStorage.setItem(CUSTOMIZATION_STORAGE_KEY, JSON.stringify(map));
  } catch {
    /* sem localStorage disponivel: mantem em memoria na sessao */
  }
}

export function isDefaultCustomization(c: AgentVisualCustomization): boolean {
  return (
    c.color === DEFAULT_AGENT_CUSTOMIZATION.color &&
    c.motion === DEFAULT_AGENT_CUSTOMIZATION.motion &&
    c.customName.trim() === "" &&
    c.bio.trim() === "" &&
    !c.art
  );
}

let state: CustomizationMap = typeof window !== "undefined" ? readFromStorage() : {};
const listeners = new Set<() => void>();

function emit(): void {
  for (const fn of listeners) fn();
}

if (typeof window !== "undefined") {
  window.addEventListener("storage", (e) => {
    if (e.key === CUSTOMIZATION_STORAGE_KEY || e.key === null) {
      state = readFromStorage();
      emit();
    }
  });
}

export function subscribeAgentCustomizations(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function getAgentCustomizationsSnapshot(): CustomizationMap {
  return state;
}

export function getAgentCustomization(agent: string): AgentVisualCustomization {
  const key = normalizeKey(agent);
  return state[key] ?? DEFAULT_AGENT_CUSTOMIZATION;
}

export function useAgentCustomization(agent: string): AgentVisualCustomization {
  const snap = useSyncExternalStore(
    subscribeAgentCustomizations,
    getAgentCustomizationsSnapshot,
    getAgentCustomizationsSnapshot,
  );
  const key = normalizeKey(agent);
  return snap[key] ?? DEFAULT_AGENT_CUSTOMIZATION;
}

export function useAllAgentCustomizations(): CustomizationMap {
  return useSyncExternalStore(
    subscribeAgentCustomizations,
    getAgentCustomizationsSnapshot,
    getAgentCustomizationsSnapshot,
  );
}

export function updateAgentCustomization(
  agent: string,
  patch: Partial<AgentVisualCustomization>,
): AgentVisualCustomization {
  const key = normalizeKey(agent);
  const prev = getAgentCustomization(key);
  const next = sanitizeEntry({ ...prev, ...patch });
  const copy: Record<string, AgentVisualCustomization> = { ...state };
  if (isDefaultCustomization(next)) {
    delete copy[key];
  } else {
    copy[key] = next;
  }
  state = copy;
  writeToStorage(state);
  emit();
  return next;
}

export function resetAgentCustomization(agent: string): void {
  const key = normalizeKey(agent);
  if (!(key in state)) return;
  const copy: Record<string, AgentVisualCustomization> = { ...state };
  delete copy[key];
  state = copy;
  writeToStorage(state);
  emit();
}

export function resetAllAgentCustomizations(): void {
  state = {};
  writeToStorage(state);
  emit();
}

/** Aplica nos agentes dados e devolve o desfazer, que só repõe o que esta chamada mudou. */
export function applyPresetAcrossAgents(
  agents: readonly string[],
  patch: Partial<Pick<AgentVisualCustomization, "color" | "motion">>,
): () => void {
  const before = agents.map((raw) => [normalizeKey(raw), getAgentCustomization(raw)] as const);
  for (const [key] of before) updateAgentCustomization(key, patch);
  return () => {
    for (const [key, entry] of before) updateAgentCustomization(key, entry);
  };
}

export function getAgentColorPreset(color: AgentColorId): AgentColorPreset {
  const known = COLOR_MAP[color];
  if (known) return known;
  return CUSTOM_HEX.test(color) ? preset({ id: color, label: `Cor própria ${color}`, hex: color }) : COLOR_MAP.auto!;
}

/** Cor do corpo no 3D; null deixa a do material: prata no acabamento normal, azul da marca no vinil. */
export function mascotTint(color: AgentColorId): string | null {
  return color === "auto" ? null : getAgentColorPreset(color).hex;
}
