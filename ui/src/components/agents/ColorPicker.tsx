import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import { AGENT_COLOR_PRESETS, getAgentColorPreset, parseAgentColor, type AgentColorId } from "../../lib/agentCustomization";
import { onRadioKeys } from "../../lib/radioKeys";
import { Field } from "../ui";

/** Paleta pronta mais uma cor própria em HEX. Só muda a cor quando o texto é um HEX completo. */
export function ColorPicker({ value, onChange, note }: {
  value: AgentColorId;
  onChange: (color: AgentColorId) => void;
  /** Ação ligada à cor, ao lado do campo HEX. */
  note?: ReactNode;
}) {
  const custom = value.startsWith("#");
  const [text, setText] = useState(custom ? value : "");
  useEffect(() => { setText(value.startsWith("#") ? value : ""); }, [value]);
  const typed = text.trim();
  const parsed = parseAgentColor(typed.startsWith("#") ? typed : `#${typed}`);
  const invalid = typed.replace("#", "").length >= 6 && !parsed;

  return (
    <div className="grid gap-2">
      <div role="radiogroup" aria-label="Cor do agente" className="cx-grok-swatches cx-grok-swatches--palette" onKeyDown={onRadioKeys}>
        {AGENT_COLOR_PRESETS.map((swatch) => {
          const checked = value === swatch.id;
          return (
            <button key={swatch.id} type="button" role="radio" aria-checked={checked} aria-label={swatch.label}
              title={swatch.label} data-swatch={swatch.id} tabIndex={checked || (custom && swatch.id === "auto") ? 0 : -1}
              onClick={() => onChange(swatch.id)} className="cx-grok-swatch"
              style={{ "--swatch-hex": swatch.hex } as CSSProperties} />
          );
        })}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 pl-1 text-xs text-fg-muted">
        <label className="flex flex-wrap items-center gap-2">
          <span aria-hidden className="cx-grok-swatch" data-custom={custom ? "on" : undefined}
            style={{ "--swatch-hex": getAgentColorPreset(parsed ?? value).hex, cursor: "default" } as CSSProperties} />
          <span>Cor própria</span>
          <Field aria-label="Cor própria em HEX" aria-invalid={invalid} placeholder="#1f7a4a" value={text} maxLength={7}
            spellCheck={false} style={{ width: 108 }}
            onChange={(e) => {
              const next = e.target.value;
              setText(next);
              const color = parseAgentColor(next.startsWith("#") ? next : `#${next}`);
              if (color) onChange(color);
            }} />
          {invalid && <span role="alert" className="text-bad-ink">Use 6 caracteres de 0 a 9 e de A a F.</span>}
        </label>
        {note}
      </div>
    </div>
  );
}
