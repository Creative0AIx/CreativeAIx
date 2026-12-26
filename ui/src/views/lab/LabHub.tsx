import { useCallback, useEffect, useState, type CSSProperties } from "react";
import { AppDialog, Button, Icon } from "../../components/ui";
import { AgentAvatar, AgentCharacterCard, AgentCustomizerDialog, SphereSvg, useCharacterMood } from "../../components/agents";
import { ProfileAvatar } from "../../components/agents/ProfileAvatar";
import { agentProfiles, iconParts, toolsLabel, type AgentProfile, type AgentProfileDraft } from "../../lib/agentProfiles";
import { getAgentDisplayName, getAgentPresentation } from "../../lib/agents";
import {
  getAgentColorPreset,
  parseAgentColor,
  parseAgentForm,
  useAllAgentCustomizations,
  type AgentColorId,
} from "../../lib/agentCustomization";
import { core } from "../../lib/host";
import { AgentFormDialog, AgentProfileDialog, type OpenedConversation } from "./AgentProfileDialogs";
import { skillSlug } from "../../lib/skillNote";
import { DraftRoute } from "./DraftRoute";
import { AGENTS, AGENT_LOOK, call } from "./types";
import memoryArt from "./memory-art.png";

// Entrada do AI Research Lab: duas areas, cada uma so com o que e dela.
//   Agentes -> o Maestro (visao geral, instrucoes, memoria, contexto, aprendizado...) e os agentes da pessoa
//   Memoria -> so memoria e contexto: a arvore panoramica do Cerebro com cada agente e o editor da memoria

export type LabArea = "agents" | "memory";

const AREAS: Array<{ id: LabArea; title: string; lead: string; art?: (typeof AGENTS)[number]; print?: string; what: string; why: string; how: string }> = [
  { id: "agents", title: "Agentes", art: "MAESTRO", lead: "Seu Maestro e os agentes que você criar.",
    what: "Abrir o Maestro ou um agente seu para ver a visão geral, a memória e o contexto; e criar um agente novo.",
    why: "Corrigir de vez um jeito errado de agir, em vez de repetir a correção em toda conversa.",
    how: "Abra o Maestro ou um agente seu, ajuste e salve. Vale a partir do próximo pedido." },
  { id: "memory", title: "Memória", print: memoryArt, lead: "Veja e edite o que os agentes lembram.",
    what: "O harness em 3D: por onde os pedidos passam, a memória de cada agente e o que o sistema aprendeu, ao vivo.",
    why: "Entender de onde vem o contexto de uma resposta e limpar o que está velho ou errado.",
    how: "Gire e aproxime a cena, clique num agente ou numa nota e edite logo abaixo." },
];

/** Tela principal do AI Research Lab: Agentes com o personagem 3D; Memória com a ilustração em pontos. */
export function LabHub({ onOpen }: { onOpen: (area: LabArea) => void }) {
  return (
    <div className="lab-hub" role="list" aria-label="Áreas do laboratório">
      {AREAS.map((area) => (
        <button key={area.id} type="button" role="listitem" className="lab-hub-card" onClick={() => onOpen(area.id)}>
          {area.print ? (
            <span className="lab-hub-art lab-hub-print" aria-hidden><img src={area.print} alt="" /></span>
          ) : (
            <span className="lab-hub-art cx-agent-stage" style={{ "--cx-stage-tint": getAgentColorPreset("auto").hex } as CSSProperties} aria-hidden>
              <AgentAvatar agent={area.art!} size={220} decorative interactive frameless />
            </span>
          )}
          <span className="lab-hub-text">
            <strong>{area.title}</strong>
            <span className="lab-hub-lead">{area.lead}</span>
            <dl>
              <dt>O que dá para fazer</dt><dd>{area.what}</dd>
              <dt>Para que serve</dt><dd>{area.why}</dd>
              <dt>Como usar</dt><dd>{area.how}</dd>
            </dl>
            <span className="lab-hub-go">Abrir {area.title.toLowerCase()} <Icon name="arrow-right" size={14} /></span>
          </span>
        </button>
      ))}
    </div>
  );
}

export const DRAFTS_DIR = "10 Agentes/Rascunhos";
type Draft = { rel: string; name: string; color?: AgentColorId; form?: "orb"; icon?: string };

function parseDraftFrontmatter(text: string): Pick<Draft, "color" | "form" | "icon"> {
  const m = /^---\s*\n([\s\S]*?)\n---/.exec(text);
  if (!m) return {};
  const body = m[1]!;
  const colorMatch = /^cor:\s*"?(#[0-9a-fA-F]{6}|[a-z]+)"?\s*$/m.exec(body);
  const formMatch = /^forma:\s*([a-z]+)\s*$/m.exec(body);
  const color = parseAgentColor(colorMatch?.[1]);
  const form = parseAgentForm(formMatch?.[1]) === "orb" ? "orb" : undefined;
  const icon = /^icone:\s*(art:[A-Z]+)\s*$/m.exec(body)?.[1];
  return { color, form, icon };
}

/** Nota de rascunho (testa a rota no laboratório antes de existir um agente). */
function draftNote(draft: AgentProfileDraft): string {
  const base = draft.tools.find((t) => t !== "BRAIN") ?? "DESKTOP";
  const parts = iconParts(draft.icon);
  return [
    "---",
    "tipo: agente-rascunho",
    `base: ${base}`,
    `cor: ${draft.color.startsWith("#") ? `"${draft.color}"` : draft.color}`,
    `forma: ${"form" in parts ? parts.form : "companion"}`,
    `icone: ${draft.icon}`,
    `criado: ${new Date().toLocaleDateString("sv-SE")}`,
    "---",
    `# ${draft.name.trim()}`, "", "> [!info] Rascunho", "> A rota pode ser testada no laboratório.", "",
    "## Papel", draft.goal.trim(), "",
    "## Ferramentas", `Mesmas de [[${AGENT_LOOK[base]!.name}]] (o executor valida o agente dono de cada ação).`, "",
    "## Instruções", draft.instructions.trim() || "-", "",
  ].join("\n");
}

/** Cartão do Maestro na entrada (os especialistas ficam por trás dele). */
function AppAgentCard({ id, onOpen, onCustomize }: { id: string; onOpen: () => void; onCustomize: () => void }) {
  const custom = useAllAgentCustomizations()[id];
  const mood = useCharacterMood(id);
  const displayName = getAgentDisplayName(id);
  return (
    <div role="listitem">
      <AgentCharacterCard name={displayName} role={getAgentPresentation(id).role} color={custom?.color ?? "auto"} mood={mood}
        onOpen={onOpen}
        character={<AgentAvatar agent={id} size={248} decorative interactive frameless celebrate={mood.celebrating} />}
        corner={
          <button type="button" className="lab-agent-customize-btn" aria-label={`Personalizar visual de ${displayName}`}
            title={`Personalizar cor, corpo e animação de ${displayName}`} onClick={onCustomize}>
            <Icon name="palette" size={14} />
          </button>
        } />
    </div>
  );
}

/** Entrada dos agentes: o Maestro, os que a pessoa criou, rascunhos e "+". */
export function AgentList({ onOpenMaestro, onOpenSpecialist, initialOpenId = "", onReopened, onConversation }: {
  onOpenMaestro: () => void;
  /** Abrir um especialista a partir de um agente criado (volta para ele depois). */
  onOpenSpecialist?: (agent: string, profileId: string) => void;
  initialOpenId?: string;
  onReopened?: () => void;
  onConversation?: (conversation: OpenedConversation) => void;
}) {
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [profiles, setProfiles] = useState<AgentProfile[]>([]);
  const [unreadable, setUnreadable] = useState(0);
  const [openId, setOpenId] = useState(initialOpenId);
  useEffect(() => { if (initialOpenId) onReopened?.(); }, []);      // reabre uma vez, na volta de um especialista
  const [editing, setEditing] = useState<AgentProfile>();
  const [notice, setNotice] = useState("");
  const [creating, setCreating] = useState(false);
  const [customizing, setCustomizing] = useState(false);
  const [view, setView] = useState<{ rel: string; text: string } | null>(null);

  const loadProfiles = useCallback(async () => {
    try {
      const r = await agentProfiles({ action: "list" });
      setProfiles((r.agents as AgentProfile[]) ?? []);
      setUnreadable(Number(r.unreadable ?? 0));
    } catch (e) {
      setNotice(e instanceof Error ? e.message : String(e));
    }
  }, []);
  useEffect(() => { void loadProfiles(); }, [loadProfiles]);

  const load = useCallback(async () => {
    const ov = await call(core().call("brainOverview"));
    const notes = ((ov.notes as Array<{ rel: string; folder: string }>) ?? []).filter((n) => n.folder === DRAFTS_DIR);
    const loaded = await Promise.all(
      notes.map(async (n) => {
        const name = n.rel.split("/").pop()!.replace(/\.md$/i, "");
        try {
          const r = await call(core().call("brainRead", n.rel));
          const meta = parseDraftFrontmatter(String(r.text ?? ""));
          return { rel: n.rel, name, ...meta };
        } catch {
          return { rel: n.rel, name };
        }
      }),
    );
    setDrafts(loaded);
  }, []);
  useEffect(() => { void load(); }, [load]);

  return (
    <>
      <div className="lab-agents" role="list" aria-label="Agentes">
        <AppAgentCard id="MAESTRO" onOpen={onOpenMaestro} onCustomize={() => setCustomizing(true)} />
        {profiles.map((p) => (
          <div key={p.id} role="listitem">
            <AgentCharacterCard name={p.name} role={`${p.goal} · ${toolsLabel(p.tools)}`} color={p.color}
              mood={{ state: p.status?.state === "atencao" ? "awaiting_approval" : "available",
                label: p.status?.state === "atencao" ? "Precisa de atenção" : "Seu agente", animate: false }}
              onOpen={() => setOpenId(p.id)}
              character={<ProfileAvatar icon={p.icon} color={p.color} size={"art" in iconParts(p.icon) ? 248 : 168} />} />
          </div>
        ))}
        {drafts.map((d) => {
          const hex = getAgentColorPreset(d.color ?? "auto").hex;
          return (
            <button key={d.rel} type="button" role="listitem" className="lab-agent-card lab-agent-draft"
              onClick={() => void call(core().call("brainRead", d.rel)).then((r) => setView({ rel: d.rel, text: String(r.text ?? "") }))}>
              <span
                className="lab-agent-art cx-agent-stage"
                style={{ "--cx-stage-tint": hex } as CSSProperties}
                aria-hidden
              >
                {d.icon ? (
                  <ProfileAvatar icon={d.icon} color={d.color ?? "auto"} size={132} />
                ) : d.form ? (
                  <span className="inline-flex h-[132px] w-[132px] items-center justify-center">
                    <SphereSvg hex={hex} uid={`draft-${d.rel}`} />
                  </span>
                ) : (
                  <Icon name="file-text" size={34} weight={1.3} />
                )}
              </span>
              <strong>{d.name}<small>Rascunho</small></strong>
            </button>
          );
        })}
        <button type="button" role="listitem" className="lab-agent-card lab-agent-add" onClick={() => setCreating(true)} aria-label="Adicionar um agente">
          <span className="lab-agent-art" aria-hidden><Icon name="plus" size={40} weight={1.4} /></span>
          <strong>Novo agente</strong>
        </button>
      </div>
      {unreadable > 0 && (
        <p role="status" className="mx-auto mt-3 max-w-[1280px] px-[18px] text-sm text-fg-muted">
          {unreadable === 1 ? "1 agente salvo não pôde ser lido" : `${unreadable} agentes salvos não puderam ser lidos`} (arquivo
          danificado ou de uma versão mais nova). Nada foi apagado.
        </p>
      )}
      {notice && <p role="alert" className="mx-auto mt-3 max-w-[1280px] px-[18px] text-sm text-bad-ink">{notice}</p>}
      <AgentCustomizerDialog open={customizing} onOpenChange={setCustomizing} initialAgent="MAESTRO" />
      <AgentFormDialog open={creating || !!editing} agent={editing} others={profiles.filter((p) => p.id !== editing?.id)}
        onOpenChange={(o) => { if (!o) { setCreating(false); setEditing(undefined); } }}
        onSaved={(saved) => { setCreating(false); setEditing(undefined); void loadProfiles().then(() => setOpenId(saved.id)); }}
        onSaveDraft={async (draft) => {
          const r = await call(core().call("brainCreate", `${DRAFTS_DIR}/${skillSlug(draft.name) || "agente"}.md`, draftNote(draft)));
          if (!r.ok) return r.error || "O rascunho não foi criado.";
          setCreating(false);
          void load();
          return "";
        }} />
      <AgentProfileDialog agent={profiles.find((p) => p.id === openId) ?? null} onClose={() => setOpenId("")}
        others={profiles.filter((p) => p.id !== openId)}
        onChanged={() => void loadProfiles()} onEdit={(agent) => { setOpenId(""); setEditing(agent); }}
        onOpenSpecialist={(specialist) => { const owner = openId; setOpenId(""); onOpenSpecialist?.(specialist, owner); }}
        onConversation={(conversation) => { setOpenId(""); onConversation?.(conversation); }} />
      <AppDialog open={!!view} onOpenChange={(o) => !o && setView(null)} title={view?.rel.split("/").pop()?.replace(/\.md$/i, "") ?? ""}
        description="Revise o rascunho e teste a rota com pedidos sintéticos no laboratório."
        actions={<>
          <Button variant="danger" onClick={() => view && void call(core().call("brainDelete", view.rel)).then(() => { setView(null); void load(); })}>Excluir rascunho</Button>
          <Button onClick={() => view && void agentProfiles({ action: "fromDraft", note: view.rel })
            .then((r) => { setView(null); setNotice(""); void loadProfiles().then(() => setOpenId((r.agent as AgentProfile).id)); })
            .catch((e: Error) => { setView(null); setNotice(e.message); })}>Transformar em agente</Button>
          <Button onClick={() => setView(null)}>Fechar</Button>
        </>}>
        {view && <DraftRoute key={view.rel} note={view.rel} />}
        <details className="mt-4 text-sm text-fg-muted">
          <summary>Ver descrição do rascunho</summary>
          <pre className="mt-2 max-h-[30vh] overflow-auto whitespace-pre-wrap rounded-r2 bg-surface p-3 text-xs">{view?.text}</pre>
        </details>
      </AppDialog>
    </>
  );
}
