import { useEffect, useState, type CSSProperties } from "react";
import { AppDialog, Button, Field, Icon } from "../ui";
import { COMPANION_AGENT_IDS, getAgentPresentation } from "../../lib/agents";
import {
  AGENT_COLOR_PRESETS,
  AGENT_FORM_PRESETS,
  AGENT_MOTION_PRESETS,
  applyPresetAcrossAgents,
  ART_AGENTS,
  getAgentColorPreset,
  isDefaultCustomization,
  resetAgentCustomization,
  updateAgentCustomization,
  useAgentCustomization,
  type AgentFormId,
} from "../../lib/agentCustomization";
import { cn } from "../../lib/cn";
import { AgentAvatar, GrokBotShapeSvg } from "./AgentAvatar";
import { MascotBuilder } from "./MascotBuilder";
import { characterFor, characterId, DEFAULT_MASCOT, isModular, serializeMascot } from "../../lib/mascot";
import { mascotLabel } from "../../lib/agentProfiles";
import { AgentStatus } from "./AgentStatus";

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

      {/* Palco interativo estilo Grok Bot */}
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
        <div className="flex flex-wrap items-center justify-center gap-3 pt-0.5">
          <AgentStatus
            state="available"
            label={`${activeColor.label} · ${AGENT_FORM_PRESETS.find((f) => f.id === custom.form)?.label ?? "3D"}`}
          />
          <span className="text-[11px] text-fg-muted">
            Mova o cursor para guiar o olhar · clique para reagir
          </span>
        </div>
      </div>

      {/* Linha 1: 10 cores circulares estilo Grok Bot */}
      <div className="grid gap-2">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-[0.06em] text-fg-muted">
            Cor do agente
          </span>
          <button
            type="button"
            onClick={() => applyPresetAcrossAgents(COMPANION_AGENT_IDS, { color: custom.color })}
            className="text-xs font-medium text-accent-ink hover:underline"
          >
            Aplicar cor aos 6 agentes
          </button>
        </div>
        <div
          role="radiogroup"
          aria-label="Cor do agente"
          className="cx-grok-swatches py-1"
        >
          {AGENT_COLOR_PRESETS.map((swatch) => {
            const checked = custom.color === swatch.id;
            return (
              <button
                key={swatch.id}
                type="button"
                role="radio"
                aria-checked={checked}
                aria-label={swatch.label}
                title={swatch.label}
                data-swatch={swatch.id}
                onClick={() => updateAgentCustomization(info.id, { color: swatch.id })}
                className="cx-grok-swatch"
                style={{ "--swatch-hex": swatch.hex } as CSSProperties}
              />
            );
          })}
        </div>
      </div>

      {/* Mascotes 3D: os mesmos oferecidos ao criar um agente */}
      <div className="grid gap-2">
        <span className="text-xs font-semibold uppercase tracking-[0.06em] text-fg-muted">Mascote 3D</span>
        <div role="radiogroup" aria-label="Mascote 3D do agente" className="flex flex-wrap gap-1.5">
          {ART_AGENTS.map((id) => {
            const own = id === info.id;
            const checked = custom.form === "companion" && characterId(custom.art || info.id) === id;
            const name = mascotLabel(id);
            return (
              <button
                key={id}
                type="button"
                role="radio"
                aria-checked={checked}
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
          <button
            type="button"
            aria-pressed={custom.form === "companion" && isModular(custom.art)}
            onClick={() => updateAgentCustomization(info.id, {
              // parte do desenho que está na tela: editar o personagem, não recomeçar do zero
              art: isModular(custom.art) ? custom.art
                : serializeMascot({ ...(characterFor(custom.art, info.id) ?? DEFAULT_MASCOT) }),
              form: "companion" })}
            className={cn("inline-flex items-center gap-1.5 rounded-full border px-3 text-xs font-medium",
              isModular(custom.art) && custom.form === "companion" ? "border-accent bg-glass-hi text-fg" : "border-hairline text-fg-muted hover:bg-hover")}
          >
            <Icon name="sparkle" size={13} /> Montar o meu
          </button>
        </div>
        {custom.form === "companion" && isModular(custom.art) && (
          <MascotBuilder value={custom.art} color={custom.color} onChange={(art) => updateAgentCustomization(info.id, { art })} />
        )}
      </div>

      {/* Linha 2: 8 formas / estilos (3D transparente + 7 silhuetas Grok Bot) */}
      <div className="grid gap-2">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-[0.06em] text-fg-muted">
            Estilo &amp; forma
          </span>
          <span className="text-xs text-fg-muted">
            {AGENT_FORM_PRESETS.find((f) => f.id === custom.form)?.hint}
          </span>
        </div>
        <div
          role="radiogroup"
          aria-label="Estilo e forma do agente"
          className="cx-grok-forms"
        >
          {AGENT_FORM_PRESETS.map((preset) => {
            const checked = custom.form === preset.id;
            return (
              <button
                key={preset.id}
                type="button"
                role="radio"
                aria-checked={checked}
                title={preset.hint}
                onClick={() => updateAgentCustomization(info.id, { form: preset.id })}
                className="cx-grok-form-btn"
              >
                {preset.id === "companion" ? (
                  <AgentAvatar
                    agent={info.id}
                    size={34}
                    decorative
                    frameless
                    colorOverride={custom.color}
                    formOverride="companion"
                    motionOverride="still"
                  />
                ) : (
                  <span className="inline-flex h-[34px] w-[34px] items-center justify-center">
                    <GrokBotShapeSvg
                      form={preset.id as Exclude<AgentFormId, "companion">}
                      hex={activeColor.hex}
                      uid={`tile-${info.id}-${preset.id}`}
                    />
                  </span>
                )}
                <span className="cx-grok-form-label">{preset.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Linha 3: Animação dos olhos e do corpo */}
      <div className="grid gap-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-[0.06em] text-fg-muted">
            Movimento &amp; olhar
          </span>
          <span className="text-xs text-fg-muted">
            {AGENT_MOTION_PRESETS.find((m) => m.id === custom.motion)?.hint}
          </span>
        </div>
        <div
          role="radiogroup"
          aria-label="Modo de animação do agente"
          className="flex flex-wrap gap-1.5"
        >
          {AGENT_MOTION_PRESETS.map((m) => {
            const checked = custom.motion === m.id;
            return (
              <button
                key={m.id}
                type="button"
                role="radio"
                aria-checked={checked}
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
      </div>

      {/* Linha 4: Nome / Apelido opcional (como "Name" no Grok Bot) + Restaurar */}
      <div className="flex flex-wrap items-end gap-2.5 border-t border-hairline pt-3">
        <label className="grid min-w-[200px] flex-1 gap-1 text-xs font-semibold uppercase tracking-[0.06em] text-fg-muted">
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
      open={open}
      onOpenChange={onOpenChange}
      title="Personalizar agente"
      description="Escolha cor, formato estilo Grok Bot e como os olhos e o corpo interagem."
      actions={<Button variant="primary" onClick={() => onOpenChange(false)}>Concluir</Button>}
    >
      {/* cada janela personaliza o agente por onde foi aberta: os especialistas nao sao listados */}
      <AgentCustomizerStudio agent={agent} onAgentChange={setAgent} showAgentTabs={false} />
    </AppDialog>
  );
}
