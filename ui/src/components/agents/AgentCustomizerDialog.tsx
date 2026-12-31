import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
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
} from "../../lib/agentCustomization";
import { cn } from "../../lib/cn";
import { onRadioKeys } from "../../lib/radioKeys";
import { AgentAvatar } from "./AgentAvatar";
import { ColorPicker } from "./ColorPicker";
import { MascotPicker } from "./MascotPicker";
import { characterId } from "../../lib/mascot";

function Section({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <section className="cx-studio-section">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-sm font-semibold text-fg">{title}</h3>
        {hint && <span className="text-xs text-fg-muted">{hint}</span>}
      </div>
      {children}
    </section>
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
  const customized = !isDefaultCustomization(custom);
  const mascot = characterId(custom.art || info.id);
  const happy = useDressUp(`${info.id}|${mascot}`);
  // o que "aplicar a todos" mudou, para desfazer; some quando a pessoa escolhe outra coisa
  const [applied, setApplied] = useState<{ agent: string; color: string; undo: () => void } | null>(null);
  const canUndo = applied?.agent === info.id && applied.color === custom.color;

  return (
    <div
      className="cx-grok-studio"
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
              interactive
              frameless
              celebrate={happy}
              label={`Pré-visualização de ${displayName}`}
            />
            <div className="text-center">
              <p className="text-base font-semibold text-fg">{displayName}</p>
              <p className="text-xs text-fg-muted">{info.role}</p>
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
          <Section title="Mascote">
            <MascotPicker art={mascot} color={custom.color} label="Mascote 3D do agente"
              onChange={(art, color) => updateAgentCustomization(info.id, { art: art === info.id ? "" : art, ...(color && { color }) })} />
          </Section>

          <Section title="Cor" hint={activeColor.label}>
            <ColorPicker value={custom.color} onChange={(color) => updateAgentCustomization(info.id, { color })} />
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
              <button
                type="button"
                onClick={() => setApplied({
                  agent: info.id,
                  color: custom.color,
                  undo: applyPresetAcrossAgents(COMPANION_AGENT_IDS, { color: custom.color }),
                })}
                className="text-xs font-medium text-accent-ink hover:underline"
              >
                Aplicar esta cor aos agentes do app
              </button>
              <span role="status" className="text-xs text-fg-muted">
                {canUndo
                  ? "Cor aplicada ao Maestro e aos especialistas."
                  : "Vale para o Maestro e os especialistas; os agentes que você criou não mudam."}
              </span>
              {canUndo && (
                <button type="button" className="text-xs font-medium text-accent-ink hover:underline"
                  onClick={() => { applied!.undo(); setApplied(null); }}>
                  Desfazer
                </button>
              )}
            </div>
          </Section>

          <Section title="Movimento" hint={AGENT_MOTION_PRESETS.find((m) => m.id === custom.motion)?.hint}>
            <div
              role="radiogroup"
              aria-label="Modo de animação do agente"
              className="flex flex-wrap gap-1.5"
              onKeyDown={onRadioKeys}
            >
              {AGENT_MOTION_PRESETS.map((m) => {
                const checked = custom.motion === m.id;
                return (
                  <button
                    key={m.id}
                    type="button"
                    role="radio"
                    aria-checked={checked}
                    tabIndex={checked ? 0 : -1}
                    onClick={() => updateAgentCustomization(info.id, { motion: m.id })}
                    className="cx-studio-chip"
                  >
                    {m.label}
                  </button>
                );
              })}
            </div>
          </Section>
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
      description="Escolha o mascote, a cor e o jeito de se mover. As mudanças valem na hora."
      actions={<Button variant="primary" onClick={() => onOpenChange(false)}>Concluir</Button>}
    >
      {/* cada janela personaliza o agente por onde foi aberta: os especialistas nao sao listados */}
      <AgentCustomizerStudio agent={agent} onAgentChange={setAgent} showAgentTabs={false} />
    </AppDialog>
  );
}
