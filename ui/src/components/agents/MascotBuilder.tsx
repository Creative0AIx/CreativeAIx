import type { CSSProperties } from "react";
import { getAgentColorPreset, type AgentColorId } from "../../lib/agentCustomization";
import { Mascot3D } from "./Mascot3D";
import { MASCOT_PARTS, MASCOT_PRESETS, parseMascot, serializeMascot, type MascotPartKey } from "../../lib/mascot";
import { cn } from "../../lib/cn";
import { ModularMascot } from "./ModularMascot";

const chip = (on: boolean) => cn(
  "rounded-full border px-2.5 py-1 text-xs font-medium transition-colors",
  on ? "border-accent bg-glass-hi text-fg" : "border-hairline bg-transparent text-fg-muted hover:bg-hover hover:text-fg",
);

/** Escolha peça por peça do mascote montável. `value` é o texto "mod:..." atual. */
export function MascotBuilder({ value, color, onChange }: {
  value: string;
  color: AgentColorId;
  onChange: (next: string) => void;
}) {
  const spec = parseMascot(value);
  // um mascote salvo antes das peças novas tem o texto mais curto, mas é o mesmo modelo
  const current = value.startsWith("mod:") ? serializeMascot(spec) : "";
  const hex = getAgentColorPreset(color).hex;
  const pick = (key: MascotPartKey, id: string) => onChange(serializeMascot({ ...spec, [key]: id }));

  return (
    <div className="grid gap-2.5">
      <div role="radiogroup" aria-label="Modelos prontos de mascote" className="flex flex-wrap gap-1.5">
        {MASCOT_PRESETS.map((preset) => {
          const art = serializeMascot(preset.spec);
          return (
            <button key={preset.id} type="button" role="radio" aria-checked={art === current} aria-label={`Modelo ${preset.label}`}
              title={preset.label} onClick={() => onChange(art)} className="cx-grok-form-btn"
              style={{ width: "62px", padding: "4px 3px", "--cx-studio-hex": hex } as CSSProperties}>
              <span className="inline-flex h-[44px] w-[44px]">
                <Mascot3D spec={preset.spec} tint={color === "auto" && preset.spec.body !== "cor" ? null : hex} px={44}
                  motion="still" live={false}
                  fallback={<ModularMascot spec={preset.spec} hex={hex} uid={`preset-${preset.id}`} detailed={false} />} />
              </span>
              <span className="cx-grok-form-label">{preset.label}</span>
            </button>
          );
        })}
      </div>
      {MASCOT_PARTS.map((part) => (
        <div key={part.key} className="grid gap-1">
          <span className="text-xs font-semibold uppercase tracking-[0.06em] text-fg-muted">{part.label}</span>
          <div role="radiogroup" aria-label={part.label} className="flex flex-wrap gap-1">
            {part.options.map(([id, label]) => (
              <button key={id} type="button" role="radio" aria-checked={spec[part.key] === id} className={chip(spec[part.key] === id)}
                onClick={() => pick(part.key, id)}>{label}</button>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
