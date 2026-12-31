import { useState, type ReactNode } from "react";
import { ART_AGENTS, mascotTint, type AgentColorId } from "../../lib/agentCustomization";
import { getAgentPresentation } from "../../lib/agents";
import { characterFor, CHARACTERS, DEFAULT_MASCOT, isModular, mascotRender, randomMascot, serializeMascot } from "../../lib/mascot";
import { onRadioKeys } from "../../lib/radioKeys";
import { IconButton, Segmented } from "../ui";
import { MascotBuilder } from "./MascotBuilder";
import { MascotThumb } from "./MascotThumb";

type Tab = "originais" | "montar" | "movimento";
const TABS: ReadonlyArray<{ value: Tab; label: string }> = [
  { value: "originais", label: "Originais" }, { value: "montar", label: "Montar" }, { value: "movimento", label: "Movimento" },
];
const NAMES: Readonly<Record<string, string>> = { DESIGNER: "Designer", DETETIVE: "Detetive" };
const ORIGINALS = ART_AGENTS.map((id) => ({ id, label: NAMES[id] ?? getAgentPresentation(id).name, spec: CHARACTERS[id] }));

/** Escolha do mascote: um dos originais do app, a montagem peça por peça e, onde houver, o jeito de se mover. */
export function MascotPicker({ art, color, label, onChange, onColor, colorNote, motion }: {
  /** Nome de um original ("WEB") ou o texto de um mascote montado ("mod:..."). */
  art: string;
  color: AgentColorId;
  label: string;
  /** A cor só vem no sorteio, que escolhe as duas coisas. */
  onChange: (art: string, color?: AgentColorId) => void;
  onColor: (color: AgentColorId) => void;
  colorNote?: ReactNode;
  motion?: ReactNode;
}) {
  const [tab, setTab] = useState<Tab>(isModular(art) ? "montar" : "originais");
  const known = ORIGINALS.some((o) => o.id === art);

  return (
    <div className="cx-picker">
      <div className="flex items-center justify-between gap-2">
        <Segmented options={motion ? TABS : TABS.slice(0, 2)} value={tab} onValueChange={setTab} label="O que personalizar" />
        <IconButton icon="dice" label="Sortear um mascote" onClick={() => {
          const lucky = randomMascot();
          setTab("montar");
          onChange(serializeMascot(lucky.spec), lucky.color);
        }} />
      </div>
      {tab === "montar" ? (
        <MascotBuilder spec={characterFor(art, "") ?? DEFAULT_MASCOT} color={color} onChange={(next) => onChange(next)} onColor={onColor} colorNote={colorNote} />
      ) : tab === "movimento" ? <div className="cx-picker__body">{motion}</div> : (
        <div className="cx-picker__body">
          <div role="radiogroup" aria-label={label} className="cx-mascot-grid cx-mascot-grid--big" onKeyDown={onRadioKeys}>
            {ORIGINALS.map(({ id, label: name, spec }, index) => (
              <button key={id} type="button" role="radio" aria-checked={id === art} className="cx-mascot-tile"
                tabIndex={id === art || (!known && index === 0) ? 0 : -1} onClick={() => onChange(id)}>
                <span className="cx-mascot-tile__art">
                  <MascotThumb spec={spec} tint={mascotTint(spec, color)} px={120} still={mascotRender(id)?.thumb} />
                </span>
                <span className="cx-mascot-tile__label">{name}</span>
              </button>
            ))}
          </div>
          <p className="text-xs text-fg-muted">
            Quer outra cor, óculos ou chapéu?{" "}
            <button type="button" className="font-medium text-accent-ink hover:underline" onClick={() => setTab("montar")}>Ajustar este mascote</button>
          </p>
        </div>
      )}
    </div>
  );
}
