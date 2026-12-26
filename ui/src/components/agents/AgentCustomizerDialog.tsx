import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import { AppDialog, Button, Field, Icon } from "../ui";
import { COMPANION_AGENT_IDS, getAgentPresentation } from "../../lib/agents";
import {
  AGENT_FORM_PRESETS,
  AGENT_MOTION_PRESETS,
  applyPresetAcrossAgents,
  ART_AGENTS,
  getAgentColorPreset,
  isDefaultCustomization,
  resetAgentCustomization,
  updateAgentCustomization,
  useAgentCustomization,
} from "../../lib/agentCustomization";
import { cn } from "../../lib/cn";
import { onRadioKeys } from "../../lib/radioKeys";
import { AgentAvatar, SphereSvg } from "./AgentAvatar";
import { ColorPicker } from "./ColorPicker";
import { MascotBuilder } from "./MascotBuilder";
import { characterFor, characterId, DEFAULT_MASCOT, isModular, serializeMascot } from "../../lib/mascot";
import { mascotLabel } from "../../lib/agentProfiles";
import { AgentStatus } from "./AgentStatus";

function Section({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return (
    <section className="cx-studio-section">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-xs font-semibold uppercase tracking-[0.06em] text-fg-muted">{title}</h3>
        {hint && <span className="text-xs text-fg-muted">{hint}</span>}
      </div>
      {children}
    </section>
  );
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
  const [pokeKey, setPokeKey] = useState(0);
  // o que "aplicar a todos" mudou, para desfazer; some quando a pessoa escolhe outra coisa
  const [applied, setApplied] = useState<{ agent: string; color: string; undo: () => void } | null>(null);
  const canUndo = applied?.agent === info.id && applied.color === custom.color;
  const mascot = custom.form === "companion" ? characterId(custom.art || info.id) : "";
  const anyMascot = (ART_AGENTS as readonly string[]).includes(mascot);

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
          <div
            className="cx-grok-stage"
            onClick={() => setPokeKey((v) => v + 1)}
            title="Clique para ver o agente reagir"
          >
            <AgentAvatar
              key={`${info.id}-${pokeKey}`}
              agent={info.id}
              size={156}
              interactive
              frameless
              label={`Pré-visualização de ${displayName}`}
            />
            <div className="text-center">
              <p className="text-base font-semibold text-fg">{displayName}</p>
              <p className="text-xs text-fg-muted">{info.role}</p>
            </div>
            <AgentStatus
              state="available"
              label={`${activeColor.label} · ${AGENT_FORM_PRESETS.find((f) => f.id === custom.form)!.label}`}
            />
          </div>
          <label className="grid gap-1 text-xs font-semibold uppercase tracking-[0.06em] text-fg-muted">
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

          <Section title="Corpo" hint={AGENT_FORM_PRESETS.find((f) => f.id === custom.form)!.hint}>
            <div role="radiogroup" aria-label="Corpo do agente" className="flex flex-wrap gap-2" onKeyDown={onRadioKeys}>
              {AGENT_FORM_PRESETS.map((preset) => {
                const checked = custom.form === preset.id;
                return (
                  <button
                    key={preset.id}
                    type="button"
                    role="radio"
                    aria-checked={checked}
                    tabIndex={checked ? 0 : -1}
                    title={preset.hint}
                    onClick={() => updateAgentCustomization(info.id, { form: preset.id })}
                    className="cx-grok-form-btn"
                    style={{ width: 92 }}
                  >
                    <span className="inline-flex h-[34px] w-[34px] items-center justify-center">
                      {preset.id === "companion" ? (
                        <AgentAvatar agent={info.id} size={34} decorative frameless colorOverride={custom.color}
                          formOverride="companion" motionOverride="still" />
                      ) : (
                        <SphereSvg hex={activeColor.hex} uid={`tile-${info.id}`} />
                      )}
                    </span>
                    <span className="cx-grok-form-label">{preset.label}</span>
                  </button>
                );
              })}
            </div>
          </Section>

          {/* Mascotes 3D: os mesmos oferecidos ao criar um agente */}
          <Section title="Mascote">
            <div className="flex flex-wrap gap-1.5">
              <div role="radiogroup" aria-label="Mascote 3D do agente" className="contents" onKeyDown={onRadioKeys}>
                {ART_AGENTS.map((id, index) => {
                  const own = id === info.id;
                  const checked = mascot === id;
                  const name = mascotLabel(id);
                  return (
                    <button
                      key={id}
                      type="button"
                      role="radio"
                      aria-checked={checked}
                      tabIndex={checked || (!anyMascot && index === 0) ? 0 : -1}
                      aria-label={name}
                      title={name}
                      onClick={() => updateAgentCustomization(info.id, { art: own ? "" : id, form: "companion" })}
                      className="cx-grok-form-btn"
                      style={{ width: "48px", padding: "4px 3px" }}
                    >
                      <AgentAvatar agent={info.id} size={34} decorative frameless colorOverride={custom.color}
                        formOverride="companion" artOverride={id} motionOverride="still" />
                    </button>
                  );
                })}
              </div>
              <button
                type="button"
                aria-pressed={custom.form === "companion" && isModular(custom.art)}
                onClick={() => updateAgentCustomization(info.id, {
                  // parte do desenho que está na tela: editar o personagem, não recomeçar do zero
                  art: isModular(custom.art) ? custom.art
                    : serializeMascot({ ...(characterFor(custom.art, info.id) ?? DEFAULT_MASCOT) }),
                  form: "companion" })}
                className={cn("inline-flex min-h-8 items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium",
                  isModular(custom.art) && custom.form === "companion" ? "border-accent bg-glass-hi text-fg" : "border-hairline text-fg-muted hover:bg-hover")}
              >
                <Icon name="sparkle" size={13} /> Montar o meu
              </button>
            </div>
            {custom.form === "companion" && isModular(custom.art) && (
              <MascotBuilder value={custom.art} color={custom.color} onChange={(art) => updateAgentCustomization(info.id, { art })} />
            )}
          </Section>

          <Section title="Movimento e olhar" hint={AGENT_MOTION_PRESETS.find((m) => m.id === custom.motion)?.hint}>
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
                    className={cn(
                      "inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors",
                      checked
                        ? "border-accent bg-glass-hi text-fg"
                        : "border-hairline bg-transparent text-fg-muted hover:bg-hover hover:text-fg",
                    )}
                  >
                    <Icon
                      name={m.id === "eyes" ? "eye" : m.id === "still" ? "stop" : "sparkle"}
                      size={13}
                    />
                    <span>{m.label}</span>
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
      description="Escolha a cor, o corpo, o mascote e como o agente se move. As mudanças valem na hora."
      actions={<Button variant="primary" onClick={() => onOpenChange(false)}>Concluir</Button>}
    >
      {/* cada janela personaliza o agente por onde foi aberta: os especialistas nao sao listados */}
      <AgentCustomizerStudio agent={agent} onAgentChange={setAgent} showAgentTabs={false} />
    </AppDialog>
  );
}
