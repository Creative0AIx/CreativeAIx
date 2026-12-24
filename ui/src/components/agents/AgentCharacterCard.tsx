import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { deriveAgentExecution, type AgentStatusState } from "../../lib/agentExecution";
import { getAgentColorPreset, type AgentColorId } from "../../lib/agentCustomization";
import { useTask } from "../../lib/stores";
import { cn } from "../../lib/cn";
import { Button } from "../ui";
import { AgentStatus } from "./AgentStatus";

export interface CharacterMood {
  state: AgentStatusState;
  label: string;
  animate: boolean;
  /** Verdadeiro por um instante depois que o trabalho deste agente termina bem. */
  celebrating: boolean;
}

/** Estado real deste agente na tarefa em andamento: nada de atividade inventada. */
export function useCharacterMood(agent: string): CharacterMood {
  const derived = deriveAgentExecution(useTask());
  const mine = derived.agentId === agent;
  const state: AgentStatusState = mine ? derived.state : "available";
  const before = useRef(state);
  const [celebrating, setCelebrating] = useState(false);
  useEffect(() => {
    const done = state === "completed" && (before.current === "running" || before.current === "planning");
    before.current = state;
    if (!done) return;
    setCelebrating(true);
    const id = window.setTimeout(() => setCelebrating(false), 700);
    return () => window.clearTimeout(id);
  }, [state]);
  return { state, label: mine ? derived.label : "Disponível", animate: mine && derived.animate, celebrating };
}

export interface AgentCharacterCardProps {
  name: string;
  role: string;
  color: AgentColorId;
  mood: Pick<CharacterMood, "state" | "label" | "animate">;
  /** O personagem (avatar 3D ou forma); é decorativo, o texto do cartão é que identifica. */
  character: ReactNode;
  selected?: boolean;
  /** Texto da ação principal. */
  action?: string;
  onOpen: () => void;
  /** Ação secundária no canto (personalizar). */
  corner?: ReactNode;
  compact?: boolean;
}

export function AgentCharacterCard({ name, role, color, mood, character, selected = false, action = "Abrir", onOpen, corner,
  compact = false }: AgentCharacterCardProps) {
  return (
    <article className={cn("cx-char-card", compact && "cx-char-card--compact")} data-selected={selected || undefined}
      data-state={mood.state} style={{ "--cx-stage-tint": getAgentColorPreset(color).hex } as CSSProperties}>
      {/* a área do personagem também abre; quem usa teclado tem o botão */}
      <div className="cx-char-card__stage" data-gaze-scope onClick={onOpen} aria-hidden="true">{character}</div>
      {corner}
      <div className="cx-char-card__info">
        <h3 className="cx-char-card__name">
          {name}
          {selected && <span className="cx-char-card__selected">Selecionado</span>}
        </h3>
        <p className="cx-char-card__role">{role}</p>
        <div className="cx-char-card__foot">
          <AgentStatus state={mood.state} label={mood.label} animate={mood.animate} />
          <Button size="compact" variant="primary" onClick={onOpen} aria-label={`${action} ${name}`}>{action}</Button>
        </div>
      </div>
    </article>
  );
}
