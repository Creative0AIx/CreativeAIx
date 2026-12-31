import { useEffect, useRef, useState, type CSSProperties } from "react";
import { AppDialog, Button, Field } from "../ui";
import { COMPANION_AGENT_IDS, getAgentPresentation } from "../../lib/agents";
import {
  AGENT_MOTION_PRESETS,
  applyPresetAcrossAgents,
  getAgentColorPreset,
  isDefaultCustomization,
  resetAgentCustomization,
  updateAgentCustomization,
  useAgentCustomization,
  type AgentMotionId,
} from "../../lib/agentCustomization";
import { cn } from "../../lib/cn";
import { onRadioKeys } from "../../lib/radioKeys";
import { AgentAvatar } from "./AgentAvatar";
import { MascotPicker } from "./MascotPicker";
import { characterId } from "../../lib/mascot";

/** Como o mascote reage à pessoa: os jeitos de se mover, cada um com o que faz. */
function MotionPicker({ value, onChange }: { value: AgentMotionId; onChange: (motion: AgentMotionId) => void }) {
  return (
    <div role="radiogroup" aria-label="Modo de animação do agente" className="cx-studio-choices" onKeyDown={onRadioKeys}>
      {AGENT_MOTION_PRESETS.map((m) => (
        <button key={m.id} type="button" role="radio" aria-checked={value === m.id} tabIndex={value === m.id ? 0 : -1}
          onClick={() => onChange(m.id)} className="cx-studio-choice">
          <strong>{m.label}</strong>
          <span>{m.hint}</span>
        </button>
      ))}
    </div>
  );
}

/** Verdadeiro por um instante depois que `look` muda: o mascote pula e sorri com a roupa nova. */
export function useDressUp(look: string): boolean {
  const seen = useRef(look);
  const [happy, setHappy] = useState(false);
  useEffect(() => {
    if (seen.current === look) return;
    seen.current = look;
    setHappy(true);
    const id = window.setTimeout(() => setHappy(false), 900);
    return () => window.clearTimeout(id);
  }, [look]);
  return happy;
}

export interface AgentCustomizerStudioProps {
  agent: string;
  onAgentChange?: (nextAgent: string) => void;
  showAgentTabs?: boolean;
}

export function AgentCustomizerStudio({
  agent,
  onAgentChange,
  showAgentTabs = true,
}: AgentCustomizerStudioProps) {
  const info = getAgentPresentation(agent);
  const custom = useAgentCustomization(info.id);
  const activeColor = getAgentColorPreset(custom.color);
  const displayName = custom.customName.trim() || info.name;
  const bio = custom.bio.trim() || info.role;
  const customized = !isDefaultCustomization(custom);
  const mascot = characterId(custom.art || info.id);
  const happy = useDressUp(`${info.id}|${mascot}`);
  // o que "aplicar a todos" mudou, para desfazer; some quando a pessoa escolhe outra coisa
  const [applied, setApplied] = useState<{ agent: string; color: string; undo: () => void } | null>(null);
  const canUndo = applied?.agent === info.id && applied.color === custom.color;

  return (
    <div
      className="cx-grok-studio cx-grok-studio--fixed"
      style={{ "--cx-studio-hex": activeColor.hex } as CSSProperties}
    >
      {showAgentTabs && onAgentChange && (
        <div
          role="tablist"
          aria-label="Escolher agente para personalizar"
          className="no-scrollbar flex flex-wrap gap-1.5"
        >
          {COMPANION_AGENT_IDS.map((id) => {
            const item = getAgentPresentation(id);
            const on = id === info.id;
            return (
              <button
                key={id}
                type="button"
                role="tab"
                aria-selected={on}
                onClick={() => onAgentChange(id)}
                className={cn(
                  "inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-xs font-medium transition-colors",
                  on
                    ? "border-accent bg-glass-hi text-fg"
                    : "border-hairline bg-transparent text-fg-muted hover:bg-hover hover:text-fg",
                )}
              >
                <AgentAvatar agent={id} size={22} decorative />
                <span>{item.name}</span>
              </button>
            );
          })}
        </div>
      )}

      <div className="cx-studio-cols">
        {/* Prévia: fica parada enquanto as opções rolam */}
        <div className="cx-studio-preview">
          <div className="cx-grok-stage" title="Clique no mascote para ver como ele reage">
            <AgentAvatar
              agent={info.id}
              size={184}
              frameless
              celebrate={happy}
              label={`Pré-visualização de ${displayName}`}
            />
            <div className="text-center">
              <p className="text-base font-semibold text-fg">{displayName}</p>
              <p className="break-words text-xs text-fg-muted">{bio}</p>
            </div>
          </div>
          <label className="grid gap-1.5 text-xs font-medium text-fg-muted">
            Nome de exibição
            <Field
              aria-label="Nome de exibição do agente"
              placeholder={info.name}
              value={custom.customName}
              maxLength={32}
              onChange={(e) => updateAgentCustomization(info.id, { customName: e.target.value })}
            />
          </label>
          <label className="grid gap-1.5 text-xs font-medium text-fg-muted">
            Bio
            <Field
              aria-label="Bio do agente"
              placeholder={info.role}
              value={custom.bio}
              maxLength={80}
              onChange={(e) => updateAgentCustomization(info.id, { bio: e.target.value })}
            />
          </label>
          <Button
            variant="ghost"
            icon="refresh"
            disabled={!customized}
            onClick={() => resetAgentCustomization(info.id)}
          >
            Restaurar padrão
          </Button>
        </div>

        <div className="cx-studio-options">
          <MascotPicker art={mascot} color={custom.color}
            onChange={(art, color) => updateAgentCustomization(info.id, { art: art === info.id ? "" : art, ...(color && { color }) })}
            onColor={(color) => updateAgentCustomization(info.id, { color })}
            interaction={<>
              <p className="text-xs text-fg-muted">Como ele reage a você. Passe o cursor e clique nele ao lado para testar.</p>
              <MotionPicker value={custom.motion} onChange={(motion) => updateAgentCustomization(info.id, { motion })} />
            </>}
            colorNote={
              <span className="flex items-center gap-2">
                {canUndo ? (
                  <>
                    <span role="status">Aplicada em todos.</span>
                    <button type="button" className="font-medium text-accent-ink hover:underline"
                      onClick={() => { applied!.undo(); setApplied(null); }}>Desfazer</button>
                  </>
                ) : (
                  <button type="button" className="font-medium text-accent-ink hover:underline"
                    title="Vale para o Maestro e os especialistas; os agentes que você criou não mudam."
                    onClick={() => setApplied({ agent: info.id, color: custom.color,
                      undo: applyPresetAcrossAgents(COMPANION_AGENT_IDS, { color: custom.color }) })}>
                    Usar em todos os agentes
                  </button>
                )}
              </span>
            } />
        </div>
      </div>
    </div>
  );
}

export interface AgentCustomizerDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  initialAgent?: string;
}

export function AgentCustomizerDialog({
  open,
  onOpenChange,
  initialAgent = "MAESTRO",
}: AgentCustomizerDialogProps) {
  const [agent, setAgent] = useState<string>(initialAgent);

  useEffect(() => {
    if (open && initialAgent) setAgent(initialAgent);
  }, [open, initialAgent]);

  return (
    <AppDialog
      wide
      open={open}
      onOpenChange={onOpenChange}
      title="Personalizar agente"
      description="Monte o mascote e escolha como ele interage com você. As mudanças valem na hora."
      actions={<Button variant="primary" onClick={() => onOpenChange(false)}>Concluir</Button>}
    >
      {/* cada janela personaliza o agente por onde foi aberta: os especialistas nao sao listados */}
      <AgentCustomizerStudio agent={agent} onAgentChange={setAgent} showAgentTabs={false} />
    </AppDialog>
  );
}
