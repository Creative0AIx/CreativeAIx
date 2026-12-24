import { useCallback, useEffect, useState, type CSSProperties } from "react";
import { MascotBuilder } from "../../components/agents/MascotBuilder";
import { ProfileAvatar } from "../../components/agents/ProfileAvatar";
import { DEFAULT_MASCOT, isModular, serializeMascot } from "../../lib/mascot";
import { AppDialog, Button, Field } from "../../components/ui";
import { AGENT_COLOR_PRESETS, getAgentColorPreset, type AgentColorId } from "../../lib/agentCustomization";
import { modelId } from "../../lib/chatResponse";
import { core, pickFolder } from "../../lib/host";
import { ANTHROPIC, shortModel } from "../task/ModelPicker";
import {
  AGENT_ICONS,
  AGENT_TOOLS,
  agentProfiles,
  type AgentProfile,
  type AgentProfileDraft,
  type AgentTool,
} from "../../lib/agentProfiles";
import { LinkedAgents } from "./LinkedAgents";
import { SPECIALISTS } from "./types";

export type OpenedConversation = { id?: string; turns?: Array<Record<string, unknown>> };

const EMPTY: AgentProfileDraft = { name: "", goal: "", instructions: "", icon: "art:MAESTRO", color: "auto", tools: [],
  model: "", folders: [], shares: [] };
type Provider = { name: string; label: string; configured: boolean; example: string };
const AREA = "w-full resize-y rounded-r2 border border-hairline bg-surface p-3 text-sm text-fg";
const message = (e: unknown) => (e instanceof Error ? e.message : String(e));

/** Criar ou editar um agente: ícone (todos os 3D e as formas), cor, objetivo, instruções e ferramentas. */
export function AgentFormDialog({ open, agent, others = [], onOpenChange, onSaved, onSaveDraft }: {
  open: boolean;
  agent?: AgentProfile;
  /** Os outros agentes: a pessoa escolhe de quais este também recebe a memória. */
  others?: AgentProfile[];
  onOpenChange: (open: boolean) => void;
  onSaved: (agent: AgentProfile) => void;
  onSaveDraft?: (draft: AgentProfileDraft) => Promise<string>;
}) {
  const [draft, setDraft] = useState<AgentProfileDraft>(EMPTY);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [providers, setProviders] = useState<Provider[]>([]);
  useEffect(() => {
    if (!open) return;
    setError("");
    setDraft(agent ? { id: agent.id, name: agent.name, goal: agent.goal, instructions: agent.instructions,
      icon: agent.icon, color: agent.color, tools: agent.tools, model: agent.model ?? "",
      folders: agent.folders ?? [], shares: agent.shares ?? [] } : EMPTY);
    let active = true;
    void Promise.resolve(core().call("providerStatus")).then((status) => {
      const catalog = (status as { catalog?: Provider[] } | null)?.catalog ?? [];
      if (active) setProviders(catalog.filter((p) => p.configured));
    }).catch(() => { if (active) setProviders([]); });
    return () => { active = false; };
  }, [open, agent]);

  const models = providers.flatMap((p) => [p.example, ...(p.name === "anthropic" ? ANTHROPIC : [])]
    .filter(Boolean).map((m) => ({ id: modelId(p.name, m), label: `${p.label} · ${shortModel(m)}` })));
  const options = [...new Map(models.map((m) => [m.id, m])).values()];
  if (draft.model && !options.some((m) => m.id === draft.model)) options.push({ id: draft.model, label: shortModel(draft.model) });
  const addFolder = async () => {
    const picked = await pickFolder().catch(() => "");
    if (picked) setDraft((d) => ({ ...d, folders: [...new Set([...d.folders, picked])] }));
  };

  const set = (patch: Partial<AgentProfileDraft>) => setDraft((d) => ({ ...d, ...patch }));
  const ready = draft.name.trim().length >= 3 && draft.goal.trim().length >= 10 && !busy;
  const toggle = (tool: AgentTool) =>
    set({ tools: draft.tools.includes(tool) ? draft.tools.filter((t) => t !== tool) : [...draft.tools, tool] });

  const save = async () => {
    setError("");
    setBusy(true);
    try {
      onSaved((await agentProfiles({ action: "save", agent: draft })).agent as AgentProfile);
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppDialog open={open} onOpenChange={onOpenChange} title={agent ? "Editar agente" : "Novo agente"}
      description="O agente fica salvo com conversas e memória próprias."
      actions={<>
        {onSaveDraft && !agent && (
          <Button variant="ghost" disabled={!ready} title="Guarda só uma nota para testar a rota no laboratório"
            onClick={() => void onSaveDraft(draft).then(setError)}>Salvar como rascunho</Button>
        )}
        <Button variant="ghost" onClick={() => onOpenChange(false)}>Cancelar</Button>
        <Button variant="primary" disabled={!ready} onClick={() => void save()}>{agent ? "Salvar" : "Criar agente"}</Button>
      </>}>
      <div className="grid max-h-[62vh] gap-3.5 overflow-y-auto pr-1" style={{ "--cx-studio-hex": getAgentColorPreset(draft.color).hex } as CSSProperties}>
        <div className="flex flex-col items-center gap-2.5 rounded-r3 border border-hairline bg-surface/50 p-3">
          <ProfileAvatar icon={draft.icon} color={draft.color} size={96} />
          <div className="cx-grok-swatches" role="radiogroup" aria-label="Cor do agente">
            {AGENT_COLOR_PRESETS.map((c) => (
              <button key={c.id} type="button" role="radio" aria-checked={draft.color === c.id} aria-label={c.label} title={c.label}
                data-swatch={c.id} onClick={() => set({ color: c.id as AgentColorId })} className="cx-grok-swatch"
                style={{ "--swatch-hex": c.hex, width: "26px", height: "26px" } as CSSProperties} />
            ))}
          </div>
          <div className="flex flex-wrap justify-center gap-1.5" role="radiogroup" aria-label="Ícone do agente">
            {AGENT_ICONS.map((i) => (
              <button key={i.id} type="button" role="radio" aria-checked={draft.icon === i.id} aria-label={i.label} title={i.label}
                onClick={() => set({ icon: i.id })} className="cx-grok-form-btn" style={{ width: "48px", padding: "4px 3px" }}>
                <ProfileAvatar icon={i.id} color={draft.color} size={34} />
              </button>
            ))}
          </div>
          {isModular(draft.icon) ? (
            <div className="w-full border-t border-hairline pt-2">
              <MascotBuilder value={draft.icon} color={draft.color} onChange={(icon) => set({ icon })} />
            </div>
          ) : (
            <Button variant="ghost" icon="sparkle" onClick={() => set({ icon: serializeMascot({ ...DEFAULT_MASCOT }) })}>
              Montar um mascote (óculos, chapéu, roupa, acessório)
            </Button>
          )}
        </div>

        <Field aria-label="Nome do agente" placeholder="Nome (ex.: Agenda)" value={draft.name} maxLength={40} onChange={(e) => set({ name: e.target.value })} />
        <Field aria-label="Objetivo do agente" placeholder="Objetivo (ex.: marcar e conferir compromissos)" value={draft.goal} maxLength={200} onChange={(e) => set({ goal: e.target.value })} />
        {(draft.name.trim().length < 3 || draft.goal.trim().length < 10) && (
          <p className="text-xs text-fg-muted">
            Para {agent ? "salvar" : "criar"}: nome com pelo menos 3 letras e objetivo com pelo menos 10.
          </p>
        )}
        <textarea className={AREA} rows={3} maxLength={2000} aria-label="Instruções do agente"
          placeholder="Instruções: estilo, prioridades, o que conferir antes de concluir"
          value={draft.instructions} onChange={(e) => set({ instructions: e.target.value })} />
        <fieldset className="grid gap-1.5 text-sm text-fg">
          <legend className="mb-1 text-fg-muted">Agentes vinculados (o que ele pode fazer)</legend>
          {AGENT_TOOLS.map((t) => (
            <label key={t.id} className="flex items-center gap-2">
              <input type="checkbox" checked={draft.tools.includes(t.id)} onChange={() => toggle(t.id)} />
              {t.label} <span className="text-fg-muted">— {t.hint}</span>
            </label>
          ))}
          <p className="text-xs text-fg-muted">
            Sem nenhum marcado, o agente só conversa. As confirmações do app continuam valendo. A limitação é do que o app
            executa, não um isolamento do disco.
          </p>
        </fieldset>
        <label className="grid gap-1 text-sm text-fg-muted">Modelo da conversa
          <select aria-label="Modelo do agente" className="h-9 rounded-r2 border border-hairline bg-surface px-2 text-fg"
            value={draft.model} onChange={(e) => set({ model: e.target.value })}>
            <option value="">Padrão do app</option>
            {options.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
          </select>
        </label>
        <fieldset className="grid gap-1.5 text-sm text-fg">
          <legend className="mb-1 text-fg-muted">Pastas autorizadas</legend>
          {draft.folders.map((folder) => (
            <div key={folder} className="flex items-center gap-2 rounded-r2 border border-hairline px-3 py-1.5">
              <span className="min-w-0 flex-1 break-all">{folder}</span>
              <Button size="compact" variant="ghost" aria-label={`Remover ${folder}`}
                onClick={() => set({ folders: draft.folders.filter((f) => f !== folder) })}>Remover</Button>
            </div>
          ))}
          <Button className="justify-self-start" size="compact" disabled={draft.folders.length >= 8}
            onClick={() => void addFolder()}>Adicionar pasta</Button>
          <p className="text-xs text-fg-muted">
            Sem pastas, vale o mesmo de uma conversa comum. Com pastas, o agente pode ler o que está nelas sem você
            repetir o caminho, e a leitura na conversa e a ferramenta Arquivos ficam só nelas. Código, Desktop e Web
            não são limitados por pasta.
          </p>
        </fieldset>
        {others.length > 0 && (
          <fieldset className="grid gap-1.5 text-sm text-fg">
            <legend className="mb-1 text-fg-muted">Usar também a memória de</legend>
            {others.map((other) => (
              <label key={other.id} className="flex items-center gap-2">
                <input type="checkbox" checked={draft.shares.includes(other.id)}
                  onChange={(e) => set({ shares: e.target.checked ? [...draft.shares, other.id]
                    : draft.shares.filter((s) => s !== other.id) })} />
                {other.name}
              </label>
            ))}
            <p className="text-xs text-fg-muted">Só este agente passa a receber; o outro não recebe nada dele.</p>
          </fieldset>
        )}
        {error && <p role="alert" className="text-sm text-bad-ink">{error}</p>}
      </div>
    </AppDialog>
  );
}

type Row = { id: string; title: string; updated_at: number; turns: number };
type TaskRow = { id: string; task: string; success: boolean; started_at: string; state: string };

/** O agente aberto: conversar, retomar conversas, ver e corrigir a memória, editar e excluir. */
export function AgentProfileDialog({ agent, others = [], onClose, onChanged, onEdit, onOpenSpecialist, onConversation }: {
  agent: AgentProfile | null;
  others?: AgentProfile[];
  onClose: () => void;
  onChanged: () => void;
  onEdit: (agent: AgentProfile) => void;
  onOpenSpecialist: (specialist: string) => void;
  onConversation: (conversation: OpenedConversation) => void;
}) {
  const [rows, setRows] = useState<Row[]>([]);
  const [tasks, setTasks] = useState<TaskRow[]>([]);
  const [text, setText] = useState("");
  const [editing, setEditing] = useState<{ id: string; text: string } | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");
  const id = agent?.id ?? "";

  useEffect(() => {
    setRows([]); setTasks([]); setText(""); setEditing(null); setConfirming(false); setError("");
    if (!id) return;
    let active = true;
    agentProfiles({ action: "conversations", id })
      .then((r) => { if (active) setRows((r.items as Row[]) ?? []); })
      .catch((e) => { if (active) setError(message(e)); });
    agentProfiles({ action: "tasks", id })
      .then((r) => { if (active) setTasks((r.items as TaskRow[]) ?? []); })
      .catch(() => { if (active) setTasks([]); });
    return () => { active = false; };
  }, [id]);

  const run = useCallback(async (request: Record<string, unknown>) => {
    setError("");
    try {
      return await agentProfiles({ id, ...request });
    } catch (e) {
      setError(message(e));
      return null;
    }
  }, [id]);

  const converse = async (session?: string) => {
    const r = await run({ action: "converse", session });
    if (r) onConversation(r.conversation as OpenedConversation);
  };
  const memory = async (op: "add" | "edit" | "remove", memoryId = "", value = "") => {
    const r = await run({ action: "memory", op, memory_id: memoryId, text: value });
    if (!r) return;
    setText(""); setEditing(null);
    onChanged();
  };
  const remove = async () => {
    if (!confirming) return setConfirming(true);
    if (await run({ action: "delete", confirmed: true })) { onChanged(); onClose(); }
  };

  return (
    <AppDialog open={!!agent} onOpenChange={(o) => !o && onClose()} title={agent?.name ?? ""} description={agent?.goal}
      actions={<>
        <Button variant="danger" onClick={() => void remove()}>{confirming ? "Confirmar exclusão" : "Excluir agente"}</Button>
        <Button variant="ghost" onClick={() => agent && onEdit(agent)}>Editar</Button>
        <Button variant="primary" onClick={() => void converse()}>Nova conversa</Button>
      </>}>
      {agent && (
        <div className="grid max-h-[55vh] gap-4 overflow-y-auto pr-1 text-sm">
          <section aria-label="Visão geral" className="grid gap-2">
            <div className="flex items-center gap-3">
              <ProfileAvatar icon={agent.icon} color={agent.color} size={72} />
              <div className="min-w-0">
                <h3 className="font-medium text-fg">Visão geral</h3>
                <p className="line-clamp-3 whitespace-pre-wrap text-fg-muted">{agent.instructions || "Sem instruções."}</p>
              </div>
            </div>
            <h4 className="text-fg-muted">
              Agentes vinculados{agent.tools.includes("BRAIN") ? " · consulta o Cérebro" : ""}
            </h4>
            <LinkedAgents ids={SPECIALISTS.filter((s) => (agent.tools as readonly string[]).includes(s))} onOpen={onOpenSpecialist} />
            <p className="text-xs text-fg-muted">
              Para vincular ou desvincular, use Editar. Os ajustes feitos dentro de um agente vinculado valem para todos que o usam.
            </p>
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
              <dt className="text-fg-muted">Estado</dt>
              <dd className="text-fg">{agent.status?.problems.length ? agent.status.problems.join(". ") : "Pronto"}</dd>
              <dt className="text-fg-muted">Modelo</dt>
              <dd className="text-fg">{agent.model ? shortModel(agent.model) : "Padrão do app"}</dd>
              <dt className="text-fg-muted">Pastas</dt>
              <dd className="break-all text-fg">{agent.folders?.length ? agent.folders.join("; ") : "Sem restrição própria"}</dd>
              <dt className="text-fg-muted">Memória de outros</dt>
              <dd className="text-fg">
                {others.filter((o) => agent.shares?.includes(o.id)).map((o) => o.name).join(", ") || "Nenhuma"}
              </dd>
            </dl>
          </section>
          {confirming && (
            <p role="alert" className="text-fg-muted">
              O agente sai da lista (o arquivo fica guardado em agents/_excluidos). As conversas continuam salvas, sem ferramentas.
            </p>
          )}
          <section aria-label="Conversas do agente" className="grid gap-1.5">
            <h3 className="font-medium text-fg">Conversas</h3>
            {rows.length === 0 && <p className="text-fg-muted">Ainda não há conversas com este agente.</p>}
            {rows.map((row) => (
              <button key={row.id} type="button" onClick={() => void converse(row.id)}
                className="flex items-center justify-between gap-3 rounded-r2 border border-hairline px-3 py-2 text-left hover:bg-surface">
                <span className="truncate text-fg">{row.title}</span>
                <span className="shrink-0 text-fg-muted">{new Date(row.updated_at * 1000).toLocaleDateString("pt-BR")}</span>
              </button>
            ))}
          </section>
          {tasks.length > 0 && (
            <section aria-label="Tarefas do agente" className="grid gap-1.5">
              <h3 className="font-medium text-fg">Tarefas recentes</h3>
              {tasks.slice(0, 5).map((t) => (
                <div key={t.id} className="flex items-center justify-between gap-3 rounded-r2 border border-hairline px-3 py-2">
                  <span className="truncate text-fg">{t.task}</span>
                  <span className="shrink-0 text-fg-muted">{t.state || (t.success ? "concluída" : "não concluída")}</span>
                </div>
              ))}
            </section>
          )}
          <section aria-label="Memória do agente" className="grid gap-1.5">
            <h3 className="font-medium text-fg">Memória</h3>
            <p className="text-fg-muted">O que você escrever aqui só este agente recebe.</p>
            {agent.memory.map((m) => editing?.id === m.id ? (
              <form key={m.id} className="flex gap-2" onSubmit={(e) => { e.preventDefault(); void memory("edit", m.id, editing.text); }}>
                <Field aria-label="Corrigir lembrança" className="min-w-0 flex-1" value={editing.text} maxLength={300}
                  onChange={(e) => setEditing({ id: m.id, text: e.target.value })} />
                <Button size="compact" type="submit">Salvar</Button>
              </form>
            ) : (
              <div key={m.id} className="flex items-start gap-2 rounded-r2 border border-hairline px-3 py-2">
                <span className="min-w-0 flex-1 whitespace-pre-wrap break-words text-fg">{m.text}</span>
                <Button size="compact" variant="ghost" onClick={() => setEditing({ id: m.id, text: m.text })}>Corrigir</Button>
                <Button size="compact" variant="ghost" onClick={() => void memory("remove", m.id)}>Apagar</Button>
              </div>
            ))}
            <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (text.trim()) void memory("add", "", text); }}>
              <Field aria-label="Nova lembrança" className="min-w-0 flex-1" placeholder="Algo que ele deve lembrar" value={text}
                maxLength={300} onChange={(e) => setText(e.target.value)} />
              <Button size="compact" type="submit" disabled={!text.trim()}>Guardar</Button>
            </form>
          </section>
          {error && <p role="alert" className="text-bad-ink">{error}</p>}
        </div>
      )}
    </AppDialog>
  );
}
