import { useEffect, useRef, useState } from "react";
import { AppDialog, Button, EmptyState, GlassPanel, Segmented, Skeleton } from "../../components/ui";
import { AgentAvatar, AgentCustomizerDialog } from "../../components/agents";
import { getAgentBio, getAgentDisplayName, getAgentPresentation } from "../../lib/agents";
import { useAllAgentCustomizations } from "../../lib/agentCustomization";
import { cn } from "../../lib/cn";
import { core } from "../../lib/host";
import { AgentCode } from "./AgentCode";
import { AgentContext } from "./AgentContext";
import { AgentInstructions } from "./AgentInstructions";
import { AgentMemory } from "./AgentMemory";
import { AgentMemoryEditor } from "./AgentMemoryEditor";
import { MemoryList } from "./MemoryList";
import { AgentSpec } from "./AgentSpec";
import { AgentErrors, AgentRoute, AgentSkills } from "./AgentWork";
import { ScientificHistory } from "./ScientificHistory";
import { ReplayFidelity } from "./ReplayFidelity";
import { AgentList, LabHub, type LabArea } from "./LabHub";
import { LinkedAgents } from "./LinkedAgents";
import { AgentKnowledge } from "./AgentKnowledge";
import type { OpenedConversation } from "./AgentProfileDialogs";
import { HarnessPanorama } from "./HarnessPanorama";
import { useAgentKnowledge } from "./knowledge";
import { AGENT_LOOK, SPECIALISTS, call, type Memory, type Spec } from "./types";

// AI Research Lab: duas areas na entrada, cada uma SO com o que e dela.
//   Agentes -> Maestro e agentes da pessoa. Os especialistas trabalham por tras: so aparecem na Visao geral de quem
//              os usa, e dali se abre a ficha de cada um. A aba Aprendizado mostra as hipoteses do RSI e e onde a
//              pessoa promove ou rejeita cada uma
//   Memoria -> o sistema nervoso dos agentes (Maestro = cerebro) + navegacao e edicao das notas de cada agente
// Nada aqui amplia permissao: ferramentas e politicas continuam no codigo do executor.

type Area = "hub" | "agents" | "agent" | LabArea;
type Tab = "visao" | "instrucoes" | "memoria" | "contexto" | "rota" | "skills" | "erros" | "aprendizado" | "codigo";

const TABS: Array<{ id: Tab; label: string; hint: string }> = [
  { id: "visao", label: "Visão geral", hint: "Papel, ferramentas, modelo, limites e políticas" },
  { id: "instrucoes", label: "Instruções", hint: "Seu jeito de pedir: estilo e prioridades" },
  { id: "memoria", label: "Memória", hint: "Regras, como executar e falhas conhecidas" },
  { id: "contexto", label: "Contexto", hint: "Notas do Cérebro e texto extra para o prompt" },
  { id: "rota", label: "Rota", hint: "Por onde o pedido chega até o agente" },
  { id: "skills", label: "Skills", hint: "Manuais do Cérebro que o agente aplica" },
  { id: "erros", label: "Erros", hint: "Execuções que falharam e em que passo" },
  { id: "aprendizado", label: "Aprendizado", hint: "Hipóteses testadas e as decisões que esperam você" },
  { id: "codigo", label: "Código", hint: "Arquivos do agente e mudanças revisadas" },
];
const INTRO: Record<Area, string> = {
  hub: "Duas áreas, cada uma com um trabalho: editar os agentes e cuidar da memória.",
  agents: "Aqui ficam o Maestro e os agentes que você criar. Abra um deles para ver a visão geral, a memória e o contexto.",
  agent: "",
  memory: "O harness inteiro em 3D: por onde os pedidos passam, a memória de cada agente e o que o sistema aprendeu. Gire, aproxime e clique para abrir e editar as notas.",
};

type Move = { area?: Area; agent?: string; tab?: Tab; note?: string; from?: string };

export function LabView({ onOpenSource, onConversation, onNewConversation }: {
  onOpenSource?: (rel: string) => void;
  onConversation?: (conversation: OpenedConversation) => void;
  onNewConversation?: () => void;
}) {
  const [area, setArea] = useState<Area>("hub");
  const [agent, setAgent] = useState<string>("MAESTRO");
  const [tab, setTab] = useState<Tab>("visao");
  const [attempt, setAttempt] = useState(0);
  const [loadedSpec, setSpec] = useState<Spec | null>(null);
  const spec = loadedSpec?.agent === agent ? loadedSpec : null;
  const [memory, setMemory] = useState<Memory | null>(null);
  const [error, setError] = useState("");
  const [dirty, setDirty] = useState(false);
  const [pending, setPending] = useState<Move | null>(null);
  const [note, setNote] = useState("");
  const [memTab, setMemTab] = useState<"conhecimento" | "memoria">("conhecimento");
  const [memView, setMemView] = useState<"mapa" | "lista">("mapa");
  const [customizerOpen, setCustomizerOpen] = useState(false);
  const [from, setFrom] = useState("");            // agente criado de onde se abriu um especialista
  const custom = useAllAgentCustomizations();
  const { knowledge, error: knowledgeError, reload: reloadKnowledge } = useAgentKnowledge();
  const tabsRef = useRef<HTMLDivElement>(null);

  // A ficha so carrega quando esta aberta (e recarrega ao trocar de agente)
  useEffect(() => {
    if (area !== "agent") return;
    let active = true;
    setSpec(null);
    setError("");
    void call(core().call("studioAgent", agent)).then((r) => {
      if (!active) return;
      if (!r.ok) return setError(r.error || "Não deu para abrir o agente.");
      setSpec(r.spec as Spec);
      setMemory(r.memory as Memory);
    });
    return () => { active = false; };
  }, [agent, attempt, area]);

  const apply = (m: Move) => {
    if (m.agent) setAgent(m.agent);
    if (m.note !== undefined) {
      setNote(m.note);
      if (m.note) setMemTab("conhecimento");
    }
    else if (m.agent) setNote("");
    if (m.tab) setTab(m.tab);
    if (m.from !== undefined) setFrom(m.from);
    if (m.area) setArea(m.area);
  };
  // Sair de uma edicao nao salva pede confirmacao (vale para trocar de area, agente ou aba)
  const go = (m: Move) => (dirty ? setPending(m) : apply(m));

  const onTabKey = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    const i = TABS.findIndex((t) => t.id === tab);
    const next = TABS[(i + (e.key === "ArrowRight" ? 1 : TABS.length - 1)) % TABS.length]!;
    go({ tab: next.id });
    requestAnimationFrame(() => tabsRef.current?.querySelector<HTMLButtonElement>(`[data-tab="${next.id}"]`)?.focus());
  };

  const look = AGENT_LOOK[agent]!;
  return (
    <div className={cn("h-full", area === "agent" ? "overflow-y-auto px-4 md:px-8" : "lab-landing")}>
      {area === "hub" || area === "agents" || area === "memory" ? (
        <>
          <header className="lab-intro photo-ink">
            <h1 className="text-fg">{area === "hub" ? "AI Research Lab" : area === "agents" ? "Agentes" : "Memória"}</h1>
            <p className="text-fg-muted">{INTRO[area]}</p>
          </header>
          {area !== "hub" && <div className="lab-back"><Button size="compact" icon="arrow-left" onClick={() => go({ area: "hub" })}>Laboratório</Button></div>}
          {area === "hub" && <LabHub onOpen={(next) => go({ area: next, agent: "MAESTRO", from: "" })} />}
          {area === "agents" && <AgentList onConversation={onConversation} initialOpenId={from} onReopened={() => setFrom("")}
            onOpenMaestro={() => go({ agent: "MAESTRO", tab: "visao", area: "agent", from: "" })}
            onOpenSpecialist={(id, profileId) => go({ agent: id, tab: "visao", area: "agent", from: profileId })} />}
          {area === "memory" && (
            <div className="lab-memory">
              <Segmented label="Forma de ver a memória" value={memView} onValueChange={(v) => setMemView(v as "mapa" | "lista")}
                options={[{ value: "mapa", label: "Mapa 3D" }, { value: "lista", label: "Lista" }]} />
              {knowledgeError ? <MemoryUnavailable error={knowledgeError} /> : memView === "lista" ? (
                <MemoryList knowledge={knowledge} onOpen={(id, rel) => !dirty && (setMemTab("conhecimento"), go({ agent: id, note: rel }))} />
              ) : (
                <HarnessPanorama knowledge={knowledge} selected={agent} note={note} onOpenSource={onOpenSource}
                  onSelect={(id) => id !== agent && go({ agent: id })}
                  onNote={(id, rel) => go({ agent: id, note: rel })} />
              )}
              <section className="lab-memory-editor" aria-label={`Conhecimento de ${look.name}`}>
                <header>
                  <AgentAvatar agent={agent} size={44} decorative />
                  <div className="min-w-0">
                    <h2 className="text-lg font-semibold text-fg">{getAgentDisplayName(agent)}</h2>
                    <p className="text-xs text-fg-muted">{getAgentBio(agent)}</p>
                  </div>
                  {agent !== "MAESTRO" && <Button size="compact" icon="arrow-left" onClick={() => go({ agent: "MAESTRO" })}>Maestro</Button>}
                  <Segmented label="Parte da memória" value={memTab} onValueChange={(v) => !dirty ? setMemTab(v as typeof memTab) : undefined}
                    options={[{ value: "conhecimento", label: "Conhecimento" }, { value: "memoria", label: "Memória e contexto" }]} />
                </header>
                {memTab === "memoria" ? <AgentMemoryEditor key={agent} agent={agent} onDirty={setDirty} />
                  : knowledge ? <AgentKnowledge key={agent} agent={agent} knowledge={knowledge} rel={note}
                    onRel={(rel) => rel !== note && go({ note: rel })} onDirty={setDirty} onChanged={reloadKnowledge} />
                  : knowledgeError ? <MemoryUnavailable error={knowledgeError} /> : <Skeleton className="h-[420px] w-full rounded-r3" />}
              </section>
            </div>
          )}
        </>
      ) : (
        <div className="mx-auto max-w-[1450px] py-5">
          <section aria-label={`Agente ${look.name}`} className="lab-workbench">
            <header className="lab-workbench-title">
              {agent !== "MAESTRO" ? (
                <Button icon="arrow-left" size="compact"
                  onClick={() => go(from ? { area: "agents" } : { agent: "MAESTRO", tab: "visao" })}>{from ? "Voltar" : "Maestro"}</Button>
              ) : (
                <Button icon="arrow-left" size="compact" onClick={() => go({ area: "agents" })}>Agentes</Button>
              )}
              <AgentAvatar agent={agent} size={48} decorative />
              <div className="min-w-0 flex-1">
                <h2 className="truncate text-lg font-semibold text-fg">{getAgentDisplayName(agent)}</h2>
                <p className="truncate text-xs text-fg-muted">{custom[agent]?.bio.trim() || spec?.role || getAgentPresentation(agent).role}</p>
              </div>
              <Button size="compact" icon="palette" onClick={() => setCustomizerOpen(true)}>
                Personalizar visual
              </Button>
              {agent === "MAESTRO" && onNewConversation && (
                <Button size="compact" variant="primary" onClick={onNewConversation}>Nova conversa</Button>
              )}
            </header>
              <div ref={tabsRef} role="tablist" aria-label="Seções do agente" onKeyDown={onTabKey} className="no-scrollbar lab-editor-tabs flex gap-1 overflow-x-auto p-1">
                {TABS.map((t) => {
                  const on = t.id === tab;
                  return (
                    <button key={t.id} data-tab={t.id} type="button" role="tab" aria-selected={on} tabIndex={on ? 0 : -1} title={t.hint}
                      onClick={() => !on && go({ tab: t.id })}
                      className={cn("flex shrink-0 items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm transition-colors",
                        on ? "bg-primary font-medium text-fg-inverse" : "text-fg-muted hover:bg-hover hover:text-fg")}>
                      {t.label}
                    </button>
                  );
                })}
              </div>
              <div role="tabpanel" aria-label={TABS.find((t) => t.id === tab)?.label} key={`${agent}-${tab}`} className="lab-editor-panel">
                {tab === "visao" && agent === "MAESTRO" && (
                  <GlassPanel className="mb-5 p-5">
                    <h3 className="text-md font-semibold text-fg">Agentes vinculados</h3>
                    <p className="mt-1 text-sm text-fg-muted">Trabalham por trás do Maestro, conforme o pedido. Abra um para ver e ajustar.</p>
                    <div className="mt-4"><LinkedAgents ids={SPECIALISTS} onOpen={(id) => go({ agent: id, tab: "visao", from: "" })} /></div>
                  </GlassPanel>
                )}
                {tab === "aprendizado" ? <>
                  {/* Não depende da ficha: a decisão do RSI continua acessível se ela falhar ao carregar */}
                  {agent === "MAESTRO" && <ReplayFidelity />}
                  <ScientificHistory key={agent} agent={agent} />
                </> : error ? (
                  <EmptyState icon="alert-circle" title="Agente indisponível" action={<Button onClick={() => setAttempt((v) => v + 1)}>Tentar de novo</Button>}>{error}</EmptyState>
                ) : !spec || !memory ? (
                  <div className="space-y-4"><Skeleton className="h-40 rounded-r4" /><Skeleton className="h-64 rounded-r4" /></div>
                ) : tab === "visao" ? <AgentSpec spec={spec} onGo={(t) => go({ tab: t as Tab })} />
                  : tab === "instrucoes" ? <AgentInstructions agent={agent} examples={spec.examples} onDirty={setDirty} />
                  : tab === "memoria" ? <AgentMemory agent={agent} memory={memory} onSaved={setMemory} onDirty={setDirty} />
                  : tab === "contexto" ? <AgentContext agent={agent} memory={memory} onSaved={setMemory} onDirty={setDirty} />
                  : tab === "rota" ? <AgentRoute spec={spec} onInstructions={() => go({ tab: "instrucoes" })} />
                  : tab === "skills" ? <AgentSkills agent={agent} />
                  : tab === "erros" ? <AgentErrors agent={agent} />
                  : <AgentCode agent={agent} name={look.name} files={spec.files} />}
              </div>
          </section>
        </div>
      )}

      <AgentCustomizerDialog open={customizerOpen} onOpenChange={setCustomizerOpen} initialAgent={agent} />
      <AppDialog
        open={!!pending}
        onOpenChange={(o) => !o && setPending(null)}
        title="Descartar o que não foi salvo?"
        description="Você mudou algo e ainda não salvou. Se sair agora, a alteração se perde."
        actions={<>
          <Button variant="ghost" onClick={() => setPending(null)}>Continuar editando</Button>
          <Button variant="danger" onClick={() => { setDirty(false); if (pending) apply(pending); setPending(null); }}>Descartar</Button>
        </>}
      />
    </div>
  );
}

function MemoryUnavailable({ error }: { error: string }) {
  return <EmptyState icon="alert-circle" title="Memória indisponível">{error}</EmptyState>;
}
