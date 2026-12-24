import { useSyncExternalStore } from "react";
import { isModular } from "./mascot";

// Personalizacao visual dos agentes inspirada no criador de bots estilo Grok:
//   1. Paleta de 10 cores (recoloracao seletiva apenas do corpo 3D ou forma Grok, preservando olhos, livro, orbita e cursor)
//   2. 8 estilos/formas (Companion 3D original em PNG transparente + 7 silhuetas geometricas estilo Grok Bot com olhos vivos)
//   3. 5 modos de animacao imersiva (olhos + corpo, foco nos olhos, corpo flutuante, brincalhao, estatico)
//   4. Apelido opcional por agente (preservando os IDs internos MAESTRO, FILE, CODE, DATA, DESKTOP, WEB)

export type AgentColorId =
  | "auto"
  | "earth"
  | "crimson"
  | "orange"
  | "amber"
  | "emerald"
  | "teal"
  | "cobalt"
  | "violet"
  | "pink"
  | "slate";

export type AgentFormId =
  | "companion"
  | "orb"
  | "blob"
  | "squircle"
  | "capsule"
  | "prism"
  | "hex"
  | "drop";

export type AgentMotionId =
  | "immersive"
  | "eyes"
  | "float"
  | "playful"
  | "surf"
  | "bounce"
  | "still";

export interface AgentColorPreset {
  id: AgentColorId;
  label: string;
  hex: string;
  glow: string;
  /** Matriz 4x5 SVG <feColorMatrix> para recolorir a camada _base.png preservando iluminacao 3D e sombra preta pura */
  matrix: string | null;
}

export interface AgentFormPreset {
  id: AgentFormId;
  label: string;
  hint: string;
}

export interface AgentMotionPreset {
  id: AgentMotionId;
  label: string;
  hint: string;
}

export interface AgentVisualCustomization {
  color: AgentColorId;
  form: AgentFormId;
  motion: AgentMotionId;
  customName: string;
  /** Mascote 3D de outro agente usado no lugar do próprio ("" = o do agente). */
  art: string;
}

/** Os mascotes oferecidos ao criar um agente e ao personalizar um existente. CLASSICO é a escultura anterior. */
export const ART_AGENTS = ["MAESTRO", "FILE", "CODE", "DATA", "DESKTOP", "WEB", "DETETIVE", "CLASSICO"] as const;
const OLD_ART = ["PROGRAMADOR", "SURFISTA", "LEITOR"];        // perfis salvos antes; viram CODE, WEB e FILE

/** Desenho válido para um agente: um render pronto ou um mascote montado ("mod:..."). */
export function isMascotArt(art: string): boolean {
  return (ART_AGENTS as readonly string[]).includes(art) || OLD_ART.includes(art) || isModular(art);
}

export const DEFAULT_AGENT_CUSTOMIZATION: Readonly<AgentVisualCustomization> = {
  color: "auto",
  form: "companion",
  motion: "immersive",
  customName: "",
  art: "",
};

function buildColorMatrix(hex: string): string {
  const r = parseInt(hex.slice(1, 3), 16) / 255;
  const g = parseInt(hex.slice(3, 5), 16) / 255;
  const b = parseInt(hex.slice(5, 7), 16) / 255;
  const row = (t: number) => {
    const cR = (0.30 * t + 0.34 * (1 - t)).toFixed(4);
    const cG = (0.50 * t + 0.13 * (1 - t)).toFixed(4);
    const cB = (1.04 * t + 0.02 * (1 - t)).toFixed(4);
    return `${cR} ${cG} ${cB} 0 0`;
  };
  return `${row(r)}  ${row(g)}  ${row(b)}  0 0 0 1 0`;
}

export const AGENT_COLOR_PRESETS: readonly AgentColorPreset[] = [
  // "Original": o metal prateado do 3D (e o azul da escultura clássica), sem recolorir
  { id: "auto", label: "Original", hex: "#2455d6", glow: "rgba(36, 85, 214, 0.30)", matrix: null },
  { id: "earth", label: "Terra", hex: "#8d5b34", glow: "rgba(141, 91, 52, 0.28)", matrix: buildColorMatrix("#9a6236") },
  { id: "crimson", label: "Vermelho", hex: "#ff2a3c", glow: "rgba(255, 42, 60, 0.28)", matrix: buildColorMatrix("#ff2a3c") },
  { id: "orange", label: "Laranja", hex: "#ff620a", glow: "rgba(255, 98, 10, 0.28)", matrix: buildColorMatrix("#ff620a") },
  { id: "amber", label: "Âmbar", hex: "#ff9d0a", glow: "rgba(255, 157, 10, 0.28)", matrix: buildColorMatrix("#ff9d0a") },
  { id: "emerald", label: "Verde", hex: "#15c45d", glow: "rgba(21, 196, 93, 0.28)", matrix: buildColorMatrix("#15c45d") },
  { id: "teal", label: "Turquesa", hex: "#0fb899", glow: "rgba(15, 184, 153, 0.28)", matrix: buildColorMatrix("#0fb899") },
  { id: "cobalt", label: "Azul", hex: "#2455d6", glow: "rgba(36, 85, 214, 0.30)", matrix: null },
  { id: "violet", label: "Roxo", hex: "#8952ff", glow: "rgba(137, 82, 255, 0.30)", matrix: buildColorMatrix("#8952ff") },
  { id: "pink", label: "Rosa", hex: "#ff2e93", glow: "rgba(255, 46, 147, 0.28)", matrix: buildColorMatrix("#ff2e93") },
  { id: "slate", label: "Grafite", hex: "#737780", glow: "rgba(115, 119, 128, 0.28)", matrix: buildColorMatrix("#7c828d") },
] as const;

export const AGENT_FORM_PRESETS: readonly AgentFormPreset[] = [
  { id: "companion", label: "3D Original", hint: "Personagem 3D com objetos, olhar vivo e cor editável" },
  { id: "orb", label: "Esfera", hint: "Bot esférico minimalista estilo Grok com olhos expressivos" },
  { id: "blob", label: "Orgânico", hint: "Silhueta fluida inclinada estilo Grok Bot" },
  { id: "squircle", label: "Cubo", hint: "Bloco arredondado macio com olhos móveis" },
  { id: "capsule", label: "Cápsula", hint: "Formato pílula horizontal compacto" },
  { id: "prism", label: "Prisma", hint: "Triângulo suave geométrico" },
  { id: "hex", label: "Hexa", hint: "Hexágono arredondado técnico" },
  { id: "drop", label: "Gota", hint: "Gota orgânica flutuante" },
] as const;

export const AGENT_MOTION_PRESETS: readonly AgentMotionPreset[] = [
  { id: "immersive", label: "Imersivo", hint: "Olhos seguem o cursor e piscam + corpo flutua e inclina em 3D" },
  { id: "eyes", label: "Só olhos", hint: "Corpo estável enquanto os olhos acompanham o cursor e piscam" },
  { id: "float", label: "Flutuante", hint: "Levitação suave do corpo inteiro e reação ao toque" },
  { id: "playful", label: "Brincalhão", hint: "Movimento elástico, olhares curiosos e salto ao clicar" },
  { id: "surf", label: "Surfe", hint: "Balança de um lado para o outro, como numa onda" },
  { id: "bounce", label: "Pulinho", hint: "Pulos curtos e animados" },
  { id: "still", label: "Estático", hint: "Sem animação contínua" },
] as const;

const COLOR_MAP: Readonly<Record<AgentColorId, AgentColorPreset>> = Object.fromEntries(
  AGENT_COLOR_PRESETS.map((c) => [c.id, c]),
) as Record<AgentColorId, AgentColorPreset>;

const VALID_COLORS = new Set<string>(AGENT_COLOR_PRESETS.map((c) => c.id));
const VALID_FORMS = new Set<string>(AGENT_FORM_PRESETS.map((f) => f.id));
const VALID_MOTIONS = new Set<string>(AGENT_MOTION_PRESETS.map((m) => m.id));

export const CUSTOMIZATION_STORAGE_KEY = "creative-aix.agent-visuals.v2";
const OLD_STORAGE_KEY = "creative-aix.agent-visuals.v1";          // nele, "cobalt" era a cor original

type CustomizationMap = Readonly<Record<string, AgentVisualCustomization>>;

function normalizeKey(agent: string): string {
  return (agent || "MAESTRO").trim().toUpperCase() || "MAESTRO";
}

function sanitizeEntry(raw: unknown): AgentVisualCustomization {
  if (!raw || typeof raw !== "object") return { ...DEFAULT_AGENT_CUSTOMIZATION };
  const obj = raw as Record<string, unknown>;
  const color = typeof obj.color === "string" && VALID_COLORS.has(obj.color)
    ? (obj.color as AgentColorId)
    : DEFAULT_AGENT_CUSTOMIZATION.color;
  const form = typeof obj.form === "string" && VALID_FORMS.has(obj.form)
    ? (obj.form as AgentFormId)
    : DEFAULT_AGENT_CUSTOMIZATION.form;
  const motion = typeof obj.motion === "string" && VALID_MOTIONS.has(obj.motion)
    ? (obj.motion as AgentMotionId)
    : DEFAULT_AGENT_CUSTOMIZATION.motion;
  const customName = typeof obj.customName === "string" ? obj.customName.trim().slice(0, 32) : "";
  const art = typeof obj.art === "string" && isMascotArt(obj.art) ? obj.art : "";
  return { color, form, motion, customName, art };
}

function readFromStorage(): CustomizationMap {
  try {
    let raw = localStorage.getItem(CUSTOMIZATION_STORAGE_KEY);
    let old = false;
    if (!raw) {
      raw = localStorage.getItem(OLD_STORAGE_KEY);
      old = true;
    }
    if (!raw) return {};
    const parsed = JSON.parse(raw) as unknown;
    if (!parsed || typeof parsed !== "object") return {};
    const out: Record<string, AgentVisualCustomization> = {};
    for (const [k, v] of Object.entries(parsed as Record<string, unknown>)) {
      const key = normalizeKey(k);
      const entry = sanitizeEntry(v);
      if (old && entry.color === "cobalt") entry.color = "auto";
      if (!isDefaultCustomization(entry)) out[key] = entry;
    }
    return out;
  } catch {
    return {};
  }
}

function writeToStorage(map: CustomizationMap): void {
  try {
    localStorage.removeItem(OLD_STORAGE_KEY);
    if (Object.keys(map).length === 0) {
      localStorage.removeItem(CUSTOMIZATION_STORAGE_KEY);
    } else {
      localStorage.setItem(CUSTOMIZATION_STORAGE_KEY, JSON.stringify(map));
    }
  } catch {
    /* sem localStorage disponivel: mantem em memoria na sessao */
  }
}

export function isDefaultCustomization(c: AgentVisualCustomization): boolean {
  return (
    c.color === DEFAULT_AGENT_CUSTOMIZATION.color &&
    c.form === DEFAULT_AGENT_CUSTOMIZATION.form &&
    c.motion === DEFAULT_AGENT_CUSTOMIZATION.motion &&
    c.customName.trim() === "" &&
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

export function applyPresetAcrossAgents(
  agents: readonly string[],
  patch: Partial<Pick<AgentVisualCustomization, "color" | "form" | "motion">>,
): void {
  const copy: Record<string, AgentVisualCustomization> = { ...state };
  for (const rawId of agents) {
    const key = normalizeKey(rawId);
    const prev = copy[key] ?? DEFAULT_AGENT_CUSTOMIZATION;
    const next = sanitizeEntry({ ...prev, ...patch });
    if (isDefaultCustomization(next)) delete copy[key];
    else copy[key] = next;
  }
  state = copy;
  writeToStorage(state);
  emit();
}

export function getAgentColorPreset(color: AgentColorId): AgentColorPreset {
  return COLOR_MAP[color] ?? COLOR_MAP.auto;
}

export function colorFilterId(color: AgentColorId): string {
  return `cx-agent-tint-${color}`;
}
