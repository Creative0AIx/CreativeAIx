import { useState, type CSSProperties } from "react";
import { mascotTint, type AgentColorId } from "../../lib/agentCustomization";
import { CLOTH, FRAME } from "../../lib/m3d/scene";
import { DEFAULT_MASCOT, MASCOT_PARTS, serializeMascot, type MascotPartKey, type MascotSpec } from "../../lib/mascot";
import { onRadioKeys } from "../../lib/radioKeys";
import { MascotThumb } from "./MascotThumb";

/** Peças que são só uma cor: aparecem como bolinhas, e apenas quando há o que colorir. */
const SWATCHES: Partial<Record<MascotPartKey, Readonly<Record<string, string>>>> = {
  hatColor: CLOTH,
  frame: { ...FRAME, tartaruga: "linear-gradient(135deg, #7a4320 20%, #d08a3c 48%, #4a2612 78%)" },
  lens: { clara: "linear-gradient(135deg, #ffffff66, #a9c4e022)", fume: "#1b1d23", azul: "#6fb0ee",
    vermelha: "linear-gradient(160deg, #ffb02e, #e8401f 55%, #5a1420)", espelhada: "linear-gradient(150deg, #f4f7fb, #7f8da3 50%, #dfe6ef)" },
};
const PLAIN_HATS = ["nenhum", "astronauta", "flores", "coroa"];
const FACE: readonly MascotPartKey[] = ["eyes", "glasses", "mouth", "brows", "face"];

const GROUPS: ReadonlyArray<{ id: string; label: string; parts: readonly MascotPartKey[] }> = [
  { id: "corpo", label: "Corpo", parts: ["shape", "body"] },
  { id: "rosto", label: "Rosto", parts: ["eyes", "mouth", "brows", "face"] },
  { id: "oculos", label: "Óculos", parts: ["glasses", "frame", "lens"] },
  { id: "cabeca", label: "Cabeça", parts: ["hat", "hatColor"] },
  { id: "roupa", label: "Roupa", parts: ["outfit"] },
  { id: "objetos", label: "Objetos", parts: ["accessory", "pet"] },
];

const isRelevant = (key: MascotPartKey, spec: MascotSpec) =>
  key === "hatColor" ? !PLAIN_HATS.includes(spec.hat) : key === "frame" || key === "lens" ? spec.glasses !== "nenhum" : true;

/** O mesmo corpo da pessoa só com a peça em questão: a miniatura mostra a peça, não a fantasia inteira. */
function sample(spec: MascotSpec, key: MascotPartKey, id: string): MascotSpec {
  return { ...DEFAULT_MASCOT, glasses: "nenhum", brows: "nenhuma", mouth: "nenhuma", shape: spec.shape, eyes: spec.eyes,
    body: spec.shape === "classico" ? spec.body : "vinil", frame: spec.frame, lens: spec.lens, hatColor: spec.hatColor, [key]: id };
}

/** Escolha peça por peça: um grupo de cada vez, com a peça desenhada em vez de só o nome. */
export function MascotBuilder({ spec, color, onChange }: {
  spec: MascotSpec;
  color: AgentColorId;
  onChange: (next: string) => void;
}) {
  const [group, setGroup] = useState(GROUPS[0]!);
  return (
    <div className="grid gap-3.5">
      <div role="radiogroup" aria-label="Parte do mascote" className="cx-mascot-groups" onKeyDown={onRadioKeys}>
        {GROUPS.map((g) => (
          <button key={g.id} type="button" role="radio" aria-checked={g === group} tabIndex={g === group ? 0 : -1}
            onClick={() => setGroup(g)}>{g.label}</button>
        ))}
      </div>
      {group.parts.filter((key) => isRelevant(key, spec)).map((key) => {
        const part = MASCOT_PARTS.find((p) => p.key === key)!;
        const swatches = SWATCHES[key];
        // a cabeça redonda só aparece para quem já a usa; "cor do agente" só difere do metal quando a cor é a original
        const options = part.options.filter(([id]) => id === spec[key] || (id !== "classico" && (id !== "cor" || color === "auto")));
        return (
          <div key={key} className="grid gap-2">
            <div className="flex items-baseline justify-between gap-2 text-xs">
              <span className="font-medium text-fg">{part.label}</span>
              <span className="text-fg-muted">{part.options.find(([id]) => id === spec[key])?.[1]}</span>
            </div>
            <div role="radiogroup" aria-label={part.label} onKeyDown={onRadioKeys}
              className={swatches ? "cx-grok-swatches" : "cx-mascot-grid"}>
              {options.map(([id, label]) => {
                const checked = spec[key] === id;
                const common = { type: "button", role: "radio", "aria-checked": checked, tabIndex: checked ? 0 : -1, title: label,
                  onClick: () => onChange(serializeMascot({ ...spec, [key]: id })) } as const;
                if (swatches) return (
                  <button key={id} {...common} aria-label={label} className="cx-grok-swatch"
                    style={{ "--swatch-hex": "var(--text-primary)", background: swatches[id] } as CSSProperties} />
                );
                const look = sample(spec, key, id);
                return (
                  <button key={id} {...common} className="cx-mascot-tile" data-zoom={FACE.includes(key) ? "rosto" : key === "outfit" ? "roupa" : undefined}>
                    <span className="cx-mascot-tile__art"><MascotThumb spec={look} tint={mascotTint(look, color)} px={96} /></span>
                    <span className="cx-mascot-tile__label">{label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
}
