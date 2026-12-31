import { afterEach, describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { AgentAvatar, AgentCard, AgentCustomizerStudio, AgentStatus } from "../components/agents";
import {
  AGENT_REGISTRY,
  agentLabel,
  COMPANION_AGENT_IDS,
  getAgentBio, getAgentDisplayName,
  getAgentPresentation,
  resolveAuthorAgentId,
} from "./agents";
import {
  AGENT_COLOR_PRESETS,
  type AgentColorId,
  type AgentVisualCustomization,
  AGENT_MOTION_PRESETS,
  applyPresetAcrossAgents,
  getAgentCustomization,
  resetAgentCustomization,
  resetAllAgentCustomizations,
  updateAgentCustomization,
} from "./agentCustomization";
import { deriveAgentExecution, deriveTurnAgent } from "./agentExecution";
import { wirePageVisibility } from "./appearance";
import { initialTaskState, taskReducer, type TaskAction, type TaskState } from "./taskStore";

const ev = (name: string, payload: unknown, now = 1000): TaskAction => ({ type: "event", name, payload, now });
const run = (actions: TaskAction[], from: TaskState = initialTaskState) => actions.reduce(taskReducer, from);

function srgbChannel(hex2: string): number {
  const c = parseInt(hex2, 16) / 255;
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

function luminance(hex: string): number {
  const h = hex.replace("#", "");
  const r = srgbChannel(h.slice(0, 2));
  const g = srgbChannel(h.slice(2, 4));
  const b = srgbChannel(h.slice(4, 6));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrastRatio(a: string, b: string): number {
  const l1 = luminance(a);
  const l2 = luminance(b);
  const [hi, lo] = l1 > l2 ? [l1, l2] : [l2, l1];
  return (hi + 0.05) / (lo + 0.05);
}

describe("identidade visual e personalização", () => {
  afterEach(() => {
    resetAllAgentCustomizations();
  });

  it("mantém os seis IDs estáveis e a imagem parada de cada agente", () => {
    expect(COMPANION_AGENT_IDS).toEqual(["MAESTRO", "FILE", "CODE", "DATA", "DESKTOP", "WEB"]);
    expect(agentLabel("CODE")).toBe("Código");
    expect(agentLabel("FILE")).toBe("Arquivos");
    expect(agentLabel("MAESTRO")).toBe("Maestro");

    for (const id of COMPANION_AGENT_IDS) {
      const info = getAgentPresentation(id);
      expect(info.id).toBe(id);
      expect(info.role.length).toBeGreaterThan(8);
      expect(info.expectedAsset).toMatch(/^CreativeAIx_Agente_\w+\.png$/);
      expect(info.asset).toMatch(/^\.\/agents\/CreativeAIx_Agente_\w+\.png$/);
      expect(info.thumb).toMatch(/^\.\/agents\/CreativeAIx_Agente_\w+@sm\.png$/);
      expect(info.optical.scale).toBeGreaterThanOrEqual(0.9);
      expect(info.optical.scale).toBeLessThanOrEqual(1.15);
    }
    expect(AGENT_REGISTRY.CODE?.fallback).toBe("</>");
  });

  it("renderiza o personagem 3D em qualquer tamanho e fallback resiliente", () => {
    // O padrão é o personagem 3D, desenhado no canvas e com nome acessível
    const live = renderToStaticMarkup(<AgentAvatar agent="WEB" size={44} />);
    expect(live).toContain('data-character="WEB"');
    expect(live).toContain("<canvas");
    expect(live).toContain('aria-label="Agente Web"');

    // sem 3D para aquele desenho, a imagem parada, nítida em tela densa
    const still = renderToStaticMarkup(<AgentAvatar agent="WEB" size={44} srcOverride="./agents/x.png" />);
    expect(still).toContain('width="44"');
    expect(still).toContain('height="44"');
    expect(still).toContain('alt="Agente Web"');

    const decorative = renderToStaticMarkup(<AgentAvatar agent="FILE" size="xs" decorative />);
    expect(decorative).toContain('aria-hidden="true"');
    expect(decorative).not.toContain("aria-label=");

    // quem tinha a escultura clássica salva vê um personagem 3D
    expect(renderToStaticMarkup(<AgentAvatar agent="CODE" size={64} artOverride="CLASSICO" />)).toContain('data-character="MAESTRO"');

    // No 3D a cor vai direto no material, sem filtro por cima da imagem
    const tinted3d = renderToStaticMarkup(<AgentAvatar agent="DATA" size={72} colorOverride="violet" />);
    expect(tinted3d).not.toContain("feColorMatrix");
    expect(tinted3d).toContain('data-color="violet"');

    const fallback = renderToStaticMarkup(<AgentAvatar agent="CODE" size={64} srcOverride={null} />);
    expect(fallback).toContain("cx-agent-avatar__fallback");
    expect(fallback).toContain("&lt;/&gt;");
    expect(fallback).toContain('role="img"');
    expect(fallback).toContain('aria-label="Agente Código"');
  });

  it("permite personalizar cor, mascote, modo de movimento e apelido com restauração limpa", () => {
    expect(AGENT_COLOR_PRESETS.length).toBeGreaterThanOrEqual(25);          // 24 cores além do original
    expect(AGENT_COLOR_PRESETS[0]?.id).toBe("auto");
    expect(new Set(AGENT_COLOR_PRESETS.map((c) => c.id)).size).toBe(AGENT_COLOR_PRESETS.length);
    expect(AGENT_MOTION_PRESETS).toHaveLength(8);

    updateAgentCustomization("CODE", {
      color: "emerald",
      motion: "playful",
      customName: "DevBot",
    });
    expect(getAgentCustomization("CODE")).toEqual({
      color: "emerald",
      motion: "playful",
      customName: "DevBot",
      bio: "",
      art: "",
    });
    expect(getAgentDisplayName("CODE")).toBe("DevBot");
    expect(agentLabel("CODE")).toBe("DevBot");

    const studioHtml = renderToStaticMarkup(<AgentCustomizerStudio agent="CODE" />);
    expect(studioHtml).toContain("DevBot");
    // duas abas, abrindo na montagem; a cor fica num lugar só (Agente › Corpo)
    expect(studioHtml).toContain(">Agente<");
    expect(studioHtml).toContain(">Interação<");
    expect(studioHtml).not.toMatch(/Originais|Movimento<|Detetive/);
    expect(studioHtml.match(/aria-label="Cor do agente"/g)).toHaveLength(1);
    expect(studioHtml).not.toContain('aria-label="Modo de animação do agente"');
    updateAgentCustomization("MAESTRO", { art: "DATA" });
    const other = renderToStaticMarkup(<AgentAvatar agent="MAESTRO" size={72} />);
    expect(other).toContain('data-agent="MAESTRO"');
    expect(other).toContain('data-character="DATA"');
    resetAgentCustomization("MAESTRO");

    const undo = applyPresetAcrossAgents(COMPANION_AGENT_IDS, { color: "pink" });
    expect(getAgentCustomization("MAESTRO").color).toBe("pink");
    expect(getAgentCustomization("WEB").color).toBe("pink");
    undo();
    expect(getAgentCustomization("WEB").color).toBe("auto");
    expect(getAgentCustomization("CODE").color).toBe("emerald");           // volta ao que cada um tinha

    resetAgentCustomization("CODE");
    expect(getAgentDisplayName("CODE")).toBe("Código");
    expect(getAgentCustomization("CODE").art).toBe("");
  });

  it("quem usava a esfera ou uma silhueta antiga volta ao personagem do agente, na mesma cor", () => {
    for (const form of ["orb", "capsule"]) {
      // como ficou salvo antes: a forma valia mais que o mascote guardado ao lado
      const saved = { color: "teal", form, motion: "surf", customName: "Lia", art: "WEB" } as unknown as AgentVisualCustomization;
      updateAgentCustomization("WEB", saved);
      expect(getAgentCustomization("WEB")).toEqual({ color: "teal", motion: "surf", customName: "Lia", bio: "", art: "" });
    }
    updateAgentCustomization("WEB", { art: "DATA" });                        // e escolher outro depois funciona
    expect(getAgentCustomization("WEB").art).toBe("DATA");
    updateAgentCustomization("CODE", { form: "companion", art: "DATA" } as unknown as AgentVisualCustomization);
    expect(getAgentCustomization("CODE").art).toBe("DATA");
  });

  it("o mascote liso gravado por uma conversão antiga não conta como escolha", () => {
    updateAgentCustomization("DATA", {
      color: "amber",
      art: "mod:vinil.pilula.nenhum.preto.nenhum.marrom.nenhuma.nenhuma.nenhum.nenhum.clara.nenhum.nenhum.seixo",
    });
    expect(getAgentCustomization("DATA")).toMatchObject({ color: "amber", art: "" });
  });

  it("a bio e o apelido aceitam espaços enquanto se digita", () => {
    updateAgentCustomization("DATA", { customName: "Meu ", bio: "Cuida das " });
    expect(getAgentCustomization("DATA")).toMatchObject({ customName: "Meu ", bio: "Cuida das " });
    expect(getAgentDisplayName("DATA")).toBe("Meu");
    expect(getAgentBio("DATA")).toBe("Cuida das");
    updateAgentCustomization("DATA", { bio: "   " });
    expect(getAgentBio("DATA")).toBe("Analisa e interpreta dados");
    resetAgentCustomization("DATA");
  });

  it("quem usava a escultura clássica volta ao mascote do próprio agente", () => {
    updateAgentCustomization("DATA", { color: "teal", art: "CLASSICO" });
    expect(getAgentCustomization("DATA")).toMatchObject({ color: "teal", art: "" });
  });

  it("aceita cor própria em HEX", () => {
    updateAgentCustomization("DATA", { color: "#1F7A4A" as AgentColorId });
    expect(getAgentCustomization("DATA").color).toBe("#1f7a4a");
    updateAgentCustomization("DATA", { color: "verde-limão" as AgentColorId });
    expect(getAgentCustomization("DATA").color).toBe("auto");               // texto que não é cor não fica salvo
  });

  it("renderiza AgentCard com semântica acessível, seleção não dependente apenas de cor e estado indisponível", () => {
    const selected = renderToStaticMarkup(<AgentCard agent="DATA" selected avatarSize={64} />);
    expect(selected).toContain('aria-pressed="true"');
    expect(selected).toContain("Ativo");
    expect(selected).toContain("Analisa e interpreta dados");

    const unavailable = renderToStaticMarkup(
      <AgentCard agent="DESKTOP" unavailable unavailableLabel="Sem sessão gráfica" />,
    );
    expect(unavailable).toContain("disabled");
    expect(unavailable).toContain('data-state="unavailable"');
    expect(unavailable).toContain("Sem sessão gráfica");
  });

  it("separa planejamento, delegação real, aprovação (sem pulso) e encerramento em estados terminais", () => {
    const planning = run([
      { type: "start", text: "analise a planilha", dryRun: false, now: 10 },
      ev("phaseChanged", { run_id: 42, msg: "Planejando etapas" }),
    ]);
    expect(deriveAgentExecution(planning)).toEqual({
      agentId: "MAESTRO",
      state: "planning",
      label: "Planejando",
      animate: true,
      delegatedFrom: null,
    });

    const delegated = run(
      [
        ev("planReady", {
          run_id: 42,
          plan: { route: "maestro", steps: [{ description: "[DATA] Calcular margens" }] },
        }),
        ev("stepStart", { run_id: 42, step: 1, total: 1, desc: "[DATA] Calcular margens" }),
      ],
      planning,
    );
    const execRunning = deriveAgentExecution(delegated);
    expect(execRunning).toEqual({
      agentId: "DATA",
      state: "running",
      label: "Analisando dados",
      animate: true,
      delegatedFrom: "MAESTRO",
    });

    const awaiting = run(
      [ev("planReview", { run_id: 42, token: "tok-1", effect: true, plan: { steps: ["Salvar planilha"] } })],
      delegated,
    );
    const execApproval = deriveAgentExecution(awaiting);
    expect(execApproval.state).toBe("awaiting_approval");
    expect(execApproval.animate).toBe(false);
    const statusHtml = renderToStaticMarkup(
      <AgentStatus state={execApproval.state} label={execApproval.label} animate={execApproval.animate} />,
    );
    expect(statusHtml).toContain('data-animate="false"');

    const completed = run(
      [
        ev("planReview", { run_id: 42, token: "" }),
        ev("stepDone", { run_id: 42, step: 1, ok: true, result: "ok" }),
        ev("answerReady", { run_id: 42, msg: "Margem calculada." }),
        ev("executionFinished", { run_id: 42, success: true }),
      ],
      awaiting,
    );
    expect(deriveAgentExecution(completed)).toMatchObject({
      agentId: "DATA",
      state: "completed",
      animate: false,
    });
    expect(deriveTurnAgent(completed)).toBe("DATA");
  });

  it("impede que eventos atrasados de outra execução ou troca de conversa contaminem o agente ativo", () => {
    const runningWeb = run([
      { type: "start", text: "pesquise notícias", dryRun: false, now: 1 },
      ev("phaseChanged", { run_id: 10 }),
      ev("stepStart", { run_id: 10, step: 1, desc: "[WEB] Abrir página" }),
    ]);
    expect(deriveAgentExecution(runningWeb).agentId).toBe("WEB");

    const cancelled = run([ev("cancelled", { run_id: 10 }), ev("executionFinished", { run_id: 10, status: "cancelled", success: false })], runningWeb);
    expect(deriveAgentExecution(cancelled).animate).toBe(false);

    const switched = taskReducer(cancelled, {
      type: "showConversation",
      turns: [{ said: "oi", reply: "olá", kind: "chat" }],
    });
    expect(deriveAgentExecution(switched)).toMatchObject({ agentId: "MAESTRO", state: "available", animate: false });
    expect(resolveAuthorAgentId(switched.turns[0]?.agent)).toBe("MAESTRO");

    const nextRun = run(
      [
        { type: "start", text: "leia contrato.pdf", dryRun: false, now: 2 },
        ev("phaseChanged", { run_id: 11 }),
        ev("stepStart", { run_id: 11, step: 1, desc: "[FILE] Ler PDF" }),
        ev("stepStart", { run_id: 10, step: 2, desc: "[DESKTOP] Clique atrasado" }),
      ],
      switched,
    );
    expect(deriveAgentExecution(nextRun).agentId).toBe("FILE");
    expect(resolveAuthorAgentId("CHAT")).toBe("MAESTRO");
  });

  it("sincroniza e remove listener de visibilidade da página ao desmontar", () => {
    const listeners: Record<string, () => void> = {};
    const doc = {
      hidden: false,
      addEventListener: (name: string, fn: () => void) => {
        listeners[name] = fn;
      },
      removeEventListener: (name: string, fn: () => void) => {
        if (listeners[name] === fn) delete listeners[name];
      },
    };
    const root = { dataset: {} as Record<string, string> } as unknown as HTMLElement;
    const onWindow: Record<string, () => void> = {};
    const win = {
      addEventListener: (name: string, fn: () => void) => { onWindow[name] = fn; },
      removeEventListener: (name: string) => { delete onWindow[name]; },
    };
    const stop = wirePageVisibility(doc as never, root, win as never);
    expect(root.dataset.pageHidden).toBe("false");
    expect(root.dataset.windowFocus).toBe("true");
    let focused = false;
    (doc as { hasFocus?: () => boolean }).hasFocus = () => focused;
    onWindow.blur?.();
    expect(root.dataset.windowFocus).toBe("false");
    focused = true;
    onWindow.focus?.();
    expect(root.dataset.windowFocus).toBe("true");
    doc.hidden = true;
    listeners.visibilitychange?.();
    expect(root.dataset.pageHidden).toBe("true");
    stop();
    expect(listeners.visibilitychange).toBeUndefined();
    expect(root.dataset.pageHidden).toBeUndefined();
  });

  it("cumpre contraste WCAG AA (>= 4.5:1) para textos e status nos temas claro e escuro", () => {
    for (const bg of ["#ffffff", "#f4f7f4"]) {
      for (const fg of ["#1c2224", "#525d60", "#2455d6", "#8a5a00", "#1f6a43", "#b3261e", "#545f63"]) {
        expect(contrastRatio(fg, bg), `${fg} on ${bg}`).toBeGreaterThanOrEqual(4.5);
      }
    }

    for (const bg of ["#141517", "#08090a"]) {
      for (const fg of ["#f4f2e9", "#b8c1c3", "#7da1ff", "#f0b954", "#6bd49c", "#ff8a80", "#9aa4a8"]) {
        expect(contrastRatio(fg, bg), `${fg} on ${bg}`).toBeGreaterThanOrEqual(4.5);
      }
    }
  });
});
