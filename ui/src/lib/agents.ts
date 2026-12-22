import type { IconName } from "../components/ui";
import { getAgentCustomization } from "./agentCustomization";

// Registro único de apresentação e identidade visual dos agentes.
// Preserva os IDs estáveis do núcleo (MAESTRO, FILE, CODE, DATA, DESKTOP, WEB e auxiliares)
// e centraliza nomes em português, função curta, PNGs transparentes em camadas (corpo, objetos, olhos),
// enquadramento óptico e fallback.

export const COMPANION_AGENT_IDS = ["MAESTRO", "FILE", "CODE", "DATA", "DESKTOP", "WEB"] as const;
export type CompanionAgentId = (typeof COMPANION_AGENT_IDS)[number];

export interface OpticalFrame {
  /** Fator de escala óptica para normalizar peso visual sem cortar livro, órbita ou cursor */
  scale: number;
  /** Ajuste horizontal em % */
  offsetX: number;
  /** Ajuste vertical em % (compensa sombra inferior suave nos PNGs transparentes) */
  offsetY: number;
}

export interface AgentLayeredRig {
  /** Corpo sem olhos + sombra suave em PNG transparente (recebe recoloração seletiva) */
  base: string;
  baseSm: string;
  /** Objetos claros, escleras e cursor verde-lima em PNG transparente (permanecem na cor original) */
  props: string;
  propsSm: string;
  /** Olhos ou pupilas 3D em PNG transparente (movem-se com o cursor e piscam) */
  eyes: string;
  eyesSm: string;
  /** Centro óptico horizontal dos olhos (%) para transform-origin */
  eyeOriginX: number;
  /** Centro óptico vertical dos olhos (%) para piscada natural sem deslocamento */
  eyeOriginY: number;
}

export interface AgentPresentation {
  id: string;
  name: string;
  role: string;
  visualRole: string;
  activityVerb: string;
  icon: IconName;
  /** Nome canônico do arquivo PNG transparente */
  expectedAsset: string | null;
  /** Caminho local em ui/public/agents (512x512 RGBA transparente); null quando ausente para acionar fallback */
  asset: string | null;
  /** Miniatura otimizada (128x128 RGBA transparente) para tamanhos compactos <= 64px */
  thumb: string | null;
  /** Camadas separadas para recoloração seletiva e animação real dos olhos */
  rig: AgentLayeredRig | null;
  /** Monograma curto exibido caso o asset não esteja disponível ou falhe no carregamento */
  fallback: string;
  optical: OpticalFrame;
  companion: boolean;
}

const DEFAULT_OPTICAL: OpticalFrame = { scale: 1, offsetX: 0, offsetY: -1 };

function makeRig(stem: string, eyeOriginX: number, eyeOriginY: number): AgentLayeredRig {
  return {
    base: `./agents/${stem}_base.png`,
    baseSm: `./agents/${stem}_base@sm.png`,
    props: `./agents/${stem}_props.png`,
    propsSm: `./agents/${stem}_props@sm.png`,
    eyes: `./agents/${stem}_eyes.png`,
    eyesSm: `./agents/${stem}_eyes@sm.png`,
    eyeOriginX,
    eyeOriginY,
  };
}

export const AGENT_REGISTRY: Readonly<Record<string, AgentPresentation>> = {
  MAESTRO: {
    id: "MAESTRO",
    name: "Maestro",
    role: "Coordena tarefas e especialistas",
    visualRole: "Presença principal e orquestração",
    activityVerb: "Coordenando etapas",
    icon: "route",
    expectedAsset: "CreativeAIx_Agente_Maestro.png",
    asset: "./agents/CreativeAIx_Agente_Maestro.png",
    thumb: "./agents/CreativeAIx_Agente_Maestro@sm.png",
    rig: makeRig("CreativeAIx_Agente_Maestro", 55.5, 45.5),
    fallback: "M",
    optical: { scale: 1.02, offsetX: 0, offsetY: -1 },
    companion: true,
  },
  FILE: {
    id: "FILE",
    name: "Arquivos",
    role: "Lê e organiza documentos",
    visualRole: "Livro e consulta",
    activityVerb: "Lendo documentos",
    icon: "folder",
    expectedAsset: "CreativeAIx_Agente_Arquivos.png",
    asset: "./agents/CreativeAIx_Agente_Arquivos.png",
    thumb: "./agents/CreativeAIx_Agente_Arquivos@sm.png",
    rig: makeRig("CreativeAIx_Agente_Arquivos", 57.1, 39.2),
    fallback: "AR",
    optical: { scale: 0.98, offsetX: 0.5, offsetY: -1 },
    companion: true,
  },
  CODE: {
    id: "CODE",
    name: "Código",
    role: "Desenvolve e revisa código",
    visualRole: "Símbolos de programação",
    activityVerb: "Trabalhando no código",
    icon: "code",
    expectedAsset: "CreativeAIx_Agente_Codigo.png",
    asset: "./agents/CreativeAIx_Agente_Codigo.png",
    thumb: "./agents/CreativeAIx_Agente_Codigo@sm.png",
    rig: makeRig("CreativeAIx_Agente_Codigo", 53.5, 43.0),
    fallback: "</>",
    optical: { scale: 1.01, offsetX: -1.5, offsetY: -1 },
    companion: true,
  },
  DATA: {
    id: "DATA",
    name: "Dados",
    role: "Analisa e interpreta dados",
    visualRole: "Barras e análise",
    activityVerb: "Analisando dados",
    icon: "chart",
    expectedAsset: "CreativeAIx_Agente_Dados.png",
    asset: "./agents/CreativeAIx_Agente_Dados.png",
    thumb: "./agents/CreativeAIx_Agente_Dados@sm.png",
    rig: makeRig("CreativeAIx_Agente_Dados", 44.0, 39.8),
    fallback: "DA",
    optical: { scale: 1.05, offsetX: 0, offsetY: -1 },
    companion: true,
  },
  DESKTOP: {
    id: "DESKTOP",
    name: "Desktop",
    role: "Atua nos aplicativos do computador",
    visualRole: "Monitor e interação local",
    activityVerb: "Interagindo no computador",
    icon: "monitor",
    expectedAsset: "CreativeAIx_Agente_Desktop.png",
    asset: "./agents/CreativeAIx_Agente_Desktop.png",
    thumb: "./agents/CreativeAIx_Agente_Desktop@sm.png",
    rig: makeRig("CreativeAIx_Agente_Desktop", 60.3, 41.2),
    fallback: "PC",
    optical: { scale: 1.07, offsetX: 1, offsetY: -1 },
    companion: true,
  },
  WEB: {
    id: "WEB",
    name: "Web",
    role: "Pesquisa e atua no navegador",
    visualRole: "Órbita e navegação",
    activityVerb: "Navegando",
    icon: "globe",
    expectedAsset: "CreativeAIx_Agente_Web.png",
    asset: "./agents/CreativeAIx_Agente_Web.png",
    thumb: "./agents/CreativeAIx_Agente_Web@sm.png",
    rig: makeRig("CreativeAIx_Agente_Web", 58.9, 37.1),
    fallback: "WB",
    optical: { scale: 0.99, offsetX: -0.5, offsetY: -1 },
    companion: true,
  },
  CHAT: {
    id: "CHAT",
    name: "Conversa",
    role: "Responde e consulta fontes locais",
    visualRole: "Conversa direta",
    activityVerb: "Respondendo",
    icon: "sparkle",
    expectedAsset: null,
    asset: "./agents/CreativeAIx_Agente_Maestro.png",
    thumb: "./agents/CreativeAIx_Agente_Maestro@sm.png",
    rig: makeRig("CreativeAIx_Agente_Maestro", 55.5, 45.5),
    fallback: "M",
    optical: { scale: 1.02, offsetX: 0, offsetY: -1 },
    companion: false,
  },
  EXTCODE: {
    id: "EXTCODE",
    name: "Claude / Codex",
    role: "Delega programação a agentes externos",
    visualRole: "Terminal externo",
    activityVerb: "Executando agente externo",
    icon: "terminal",
    expectedAsset: null,
    asset: null,
    thumb: null,
    rig: null,
    fallback: ">_",
    optical: DEFAULT_OPTICAL,
    companion: false,
  },
  MEMORY: {
    id: "MEMORY",
    name: "Memória",
    role: "Organiza notas e aprendizados do Cérebro",
    visualRole: "Memória persistente",
    activityVerb: "Consultando memória",
    icon: "brain",
    expectedAsset: null,
    asset: null,
    thumb: null,
    rig: null,
    fallback: "ME",
    optical: DEFAULT_OPTICAL,
    companion: false,
  },
  SYSTEM: {
    id: "SYSTEM",
    name: "Sistema",
    role: "Verificação e políticas da plataforma",
    visualRole: "Núcleo",
    activityVerb: "Verificando",
    icon: "sparkle",
    expectedAsset: null,
    asset: null,
    thumb: null,
    rig: null,
    fallback: "CX",
    optical: DEFAULT_OPTICAL,
    companion: false,
  },
};

export function normalizeAgentId(name: string): string {
  return (name || "").trim().toUpperCase();
}

export function getAgentPresentation(name: string): AgentPresentation {
  const key = normalizeAgentId(name);
  if (key && key in AGENT_REGISTRY) return AGENT_REGISTRY[key]!;
  const label = (name || "").trim() || "Maestro";
  return {
    ...AGENT_REGISTRY.MAESTRO!,
    id: key || "MAESTRO",
    name: key ? label : "Maestro",
    asset: key ? null : AGENT_REGISTRY.MAESTRO!.asset,
    thumb: key ? null : AGENT_REGISTRY.MAESTRO!.thumb,
    rig: key ? null : AGENT_REGISTRY.MAESTRO!.rig,
    fallback: (key || label).slice(0, 2).toUpperCase(),
    companion: false,
  };
}

/** Nome exibido na interface, respeitando apelido personalizado quando definido pelo usuário. */
export function getAgentDisplayName(name: string): string {
  const info = getAgentPresentation(name);
  const custom = getAgentCustomization(info.id).customName.trim();
  return custom || info.name;
}

/** Resolve o agente exibido na autoria do chat: conversa direta ou coordenador vazio apresenta o Maestro. */
export function resolveAuthorAgentId(name?: string | null): string {
  const key = normalizeAgentId(name || "");
  if (!key || key === "CHAT" || key === "SYSTEM") return "MAESTRO";
  return key in AGENT_REGISTRY ? key : "MAESTRO";
}

export function agentLabel(name: string): string {
  const key = normalizeAgentId(name);
  if (!key) return "";
  const custom = getAgentCustomization(key).customName.trim();
  if (custom) return custom;
  return AGENT_REGISTRY[key]?.name ?? name ?? "";
}

export function agentIcon(name: string): IconName {
  const key = normalizeAgentId(name);
  return AGENT_REGISTRY[key]?.icon ?? "sparkle";
}
