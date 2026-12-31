import { useState } from "react";
import { ART_AGENTS, mascotTint, type AgentColorId } from "../../lib/agentCustomization";
import { getAgentPresentation } from "../../lib/agents";
import { characterFor, DEFAULT_MASCOT, isModular, randomMascot, serializeMascot } from "../../lib/mascot";
import { onRadioKeys } from "../../lib/radioKeys";
import { IconButton, Segmented } from "../ui";
import { AgentAvatar } from "./AgentAvatar";
import { MascotBuilder } from "./MascotBuilder";
import { MascotThumb } from "./MascotThumb";

type Tab = "originais" | "montar";
const TABS: ReadonlyArray<{ value: Tab; label: string }> = [
  { value: "originais", label: "Originais" }, { value: "montar", label: "Montar" },
];
const NAMES: Readonly<Record<string, string>> = { CLASSICO: "Clássico", DETETIVE: "Detetive" };
const ORIGINALS = ART_AGENTS.map((id) => ({ id, label: NAMES[id] ?? getAgentPresentation(id).name, spec: characterFor(id, id) }));

/** Escolha do mascote: um dos originais do app ou a montagem peça por peça. */
export function MascotPicker({ art, color, label, onChange }: {
  /** Nome de um original ("WEB") ou o texto de um mascote montado ("mod:..."). */
  art: string;
  color: AgentColorId;
  label: string;
  /** A cor só vem no sorteio, que escolhe as duas coisas. */
  onChange: (art: string, color?: AgentColorId) => void;
}) {
  const [tab, setTab] = useState<Tab>(isModular(art) ? "montar" : "originais");
  const chosen = ORIGINALS.some((o) => o.id === art);

  return (
    <div className="grid gap-3.5">
      <div className="flex items-center justify-between gap-2">
        <Segmented options={TABS} value={tab} onValueChange={setTab} label="Tipo de mascote" />
        <IconButton icon="dice" label="Sortear um mascote" onClick={() => {
          const lucky = randomMascot();
          setTab("montar");
          onChange(serializeMascot(lucky.spec), lucky.color);
        }} />
      </div>
      {tab === "montar" ? (
        <MascotBuilder spec={characterFor(art, "") ?? DEFAULT_MASCOT} color={color} onChange={(next) => onChange(next)} />
      ) : (
        <div role="radiogroup" aria-label={label} className="cx-mascot-grid cx-mascot-grid--big" onKeyDown={onRadioKeys}>
          {ORIGINALS.map(({ id, label: name, spec }, index) => (
            <button key={id} type="button" role="radio" aria-checked={id === art} className="cx-mascot-tile"
              tabIndex={id === art || (!chosen && index === 0) ? 0 : -1} onClick={() => onChange(id)}>
              <span className="cx-mascot-tile__art">
                {spec ? <MascotThumb spec={spec} tint={mascotTint(spec, color)} px={104} />
                  : <AgentAvatar agent="MAESTRO" size={84} decorative frameless colorOverride={color} artOverride={id} motionOverride="still" />}
              </span>
              <span className="cx-mascot-tile__label">{name}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
