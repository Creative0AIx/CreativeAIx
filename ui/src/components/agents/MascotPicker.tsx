import { useState, type ReactNode } from "react";
import type { AgentColorId } from "../../lib/agentCustomization";
import { characterFor, DEFAULT_MASCOT, randomMascot, serializeMascot } from "../../lib/mascot";
import { IconButton, Segmented } from "../ui";
import { MascotBuilder } from "./MascotBuilder";

type Tab = "agente" | "interacao";
const TABS: ReadonlyArray<{ value: Tab; label: string }> = [
  { value: "agente", label: "Agente" }, { value: "interacao", label: "Interação" },
];

/** O mascote montado peça por peça e, onde houver, como ele interage com a pessoa. */
export function MascotPicker({ art, color, onChange, onColor, colorNote, interaction }: {
  /** Nome de um personagem do app ("WEB") ou o texto de um mascote montado ("mod:..."). */
  art: string;
  color: AgentColorId;
  /** A cor só vem no sorteio, que escolhe as duas coisas. */
  onChange: (art: string, color?: AgentColorId) => void;
  onColor: (color: AgentColorId) => void;
  colorNote?: ReactNode;
  interaction?: ReactNode;
}) {
  const [tab, setTab] = useState<Tab>("agente");

  return (
    <div className="cx-picker">
      <div className="flex items-center justify-between gap-2">
        {interaction ? <Segmented options={TABS} value={tab} onValueChange={setTab} label="O que personalizar" /> : <span />}
        <IconButton icon="dice" label="Sortear um mascote" onClick={() => {
          const lucky = randomMascot();
          setTab("agente");
          onChange(serializeMascot(lucky.spec), lucky.color);
        }} />
      </div>
      {tab === "interacao" ? <div className="cx-picker__body">{interaction}</div> : (
        <MascotBuilder spec={characterFor(art, "") ?? DEFAULT_MASCOT} color={color} onChange={(next) => onChange(next)}
          onColor={onColor} colorNote={colorNote} />
      )}
    </div>
  );
}
