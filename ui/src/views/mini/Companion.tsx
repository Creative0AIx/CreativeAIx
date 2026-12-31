import { useEffect, useState } from "react";
import { useChatAgent } from "../../components/agents/ChatAgentBadge";
import { Icon } from "../../components/ui";
import { useAllAgentCustomizations } from "../../lib/agentCustomization";
import type { AgentProfile } from "../../lib/agentProfiles";
import { useTask } from "../../lib/stores";
import type { TaskState } from "../../lib/taskStore";
import { setMiniExpanded } from "../../lib/windowing";
import { CompanionPanel } from "./CompanionPanel";
import { Face, faceName } from "./Face";

/** Janela do tamanho do mascote = recolhido; maior que isso, o painel. Quem manda no tamanho é o app. */
const PANEL_FROM = 200;
const isWide = () => typeof window !== "undefined" && window.innerWidth >= PANEL_FROM;

function useExpanded(): boolean {
  const [expanded, setExpanded] = useState(isWide);
  useEffect(() => {
    const fit = () => setExpanded(isWide());
    window.addEventListener("resize", fit);
    fit();
    return () => window.removeEventListener("resize", fit);
  }, []);
  return expanded;
}

export interface CompanionState {
  /** Trabalhando: aparecem os três pontinhos de "digitando", sem texto. */
  typing: boolean;
  /** Selo quando há algo para a pessoa: responder, ver o resultado ou um erro. */
  notice: "ask" | "done" | "fail" | null;
  /** Só para leitores de tela: recolhido, o mascote não escreve nada. */
  label: string;
}

export function companionState(s: Pick<TaskState, "busy" | "status" | "review">): CompanionState {
  if (s.review) return { typing: false, notice: "ask", label: "Esperando a sua confirmação" };
  if (s.busy) return { typing: true, notice: null, label: "Trabalhando" };
  if (s.status === "done") return { typing: false, notice: "done", label: "Concluído" };
  if (s.status === "failed") return { typing: false, notice: "fail", label: "Não deu certo" };
  if (s.status === "clarify") return { typing: false, notice: "ask", label: "Preciso de uma resposta" };
  if (s.status === "limited" || s.status === "partial" || s.status === "uncertain") {
    return { typing: false, notice: "ask", label: "Vale conferir o resultado" };
  }
  return { typing: false, notice: null, label: "Disponível" };
}

const NOTICE_ICON = { ask: "alert-triangle", done: "check", fail: "x" } as const;

/** "Digitando" por relógio: três trocas por segundo, em vez de uma animação redesenhando a janela a 60. */
function Typing() {
  const [on, setOn] = useState(0);
  useEffect(() => {
    const id = window.setInterval(() => setOn((n) => (n + 1) % 3), 350);
    return () => window.clearInterval(id);
  }, []);
  return (
    <span className="cx-companion__typing" aria-hidden="true">
      {[0, 1, 2].map((i) => <i key={i} data-on={i === on || undefined} />)}
    </span>
  );
}

export function CompanionBubble({ state, owner = null }: { state: CompanionState; owner?: AgentProfile | null }) {
  return (
    <button type="button" className="cx-companion" onClick={() => setMiniExpanded(true)}
      aria-label={`${faceName(owner)}: ${state.label}. Abrir o andamento`}>
      <Face owner={owner} size={88} celebrate={state.notice === "done"} />
      {state.typing && <Typing />}
      {state.notice && (
        <span className="cx-companion__notice" data-kind={state.notice} aria-hidden="true">
          <Icon name={NOTICE_ICON[state.notice]} size={13} weight={2.4} />
        </span>
      )}
    </button>
  );
}

export function Companion() {
  const s = useTask();
  const expanded = useExpanded();
  const { agent: owner } = useChatAgent();
  useAllAgentCustomizations();                       // trocar o mascote na janela principal troca aqui também
  // Uma confirmação deixa a tarefa parada esperando: o painel abre sozinho, uma vez por pedido de confirmação
  const review = s.review?.token;
  useEffect(() => {
    if (review) setMiniExpanded(true);
  }, [review]);
  return expanded ? <CompanionPanel s={s} owner={owner} /> : <CompanionBubble state={companionState(s)} owner={owner} />;
}
