import { useEffect, useRef, useState } from "react";
import { AppDialog, Button, EmptyState, Segmented, Skeleton } from "../../components/ui";
import { AgentAvatar, AgentCard, AgentCustomizerDialog } from "../../components/agents";
import { getAgentDisplayName, getAgentPresentation } from "../../lib/agents";
import { useAllAgentCustomizations } from "../../lib/agentCustomization";
import { cn } from "../../lib/cn";
import { core } from "../../lib/host";
import { AgentCode } from "./AgentCode";
import { AgentContext } from "./AgentContext";
import { AgentInstructions } from "./AgentInstructions";
import { AgentMemory } from "./AgentMemory";
import { AgentMemoryEditor } from "./AgentMemoryEditor";
import { AgentSpec } from "./AgentSpec";
import { AgentErrors, AgentRoute, AgentSkills } from "./AgentWork";
import { Experiments } from "./Experiments";
import { ScientificHistory } from "./ScientificHistory";
import { ReplayFidelity } from "./ReplayFidelity";
import { AgentList, LabHub, type LabArea } from "./LabHub";
import { AgentKnowledge } from "./AgentKnowledge";
import { HarnessPanorama } from "./HarnessPanorama";
import { useAgentKnowledge } from "./knowledge";
import { AGENTS, AGENT_LOOK, call, type Memory, type Spec } from "./types";

// AI Research Lab: tres areas na entrada, cada uma SO com o que e dela (antes a ficha do agente misturava edicao,
// experimentos e evidencias numa barra so, e um clique num lado trocava o estado do outro).
//   Agentes      -> lista + ficha do agente (editar: visao, instrucoes, memoria, contexto, rota, skills, erros, codigo)
//   Experimentos -> testes de um agente (comparar versoes; evidencias das comparacoes)
//   Memoria      -> o sistema nervoso dos agentes (Maestro = cerebro) + navegacao e edicao das notas de cada agente
// Nada aqui amplia permissao: ferramentas e politicas continuam no codigo do executor.

type Area = "hub" | "agents" | "agent" | LabArea;
type Tab = "visao" | "instrucoes" | "memoria" | "contexto" | "rota" | "skills" | "erros" | "codigo";

const TABS: Array<{ id: Tab; label: string; hint: string }> = [
  { id: "visao", label: "Visão geral", hint: "Papel, ferramentas, modelo, limites e políticas" },
  { id: "instrucoes", label: "Instruções", hint: "Seu jeito de pedir: estilo e prioridades" },
  { id: "memoria", label: "Memória", hint: "Regras, como executar e falhas conhecidas" },
  { id: "contexto", label: "Contexto", hint: "Notas do Cérebro e texto extra para o prompt" },
  { id: "rota", label: "Rota", hint: "Por onde o pedido chega até o agente" },
  { id: "skills", label: "Skills", hint: "Manuais do Cérebro que o agente aplica" },
  { id: "erros", label: "Erros", hint: "Execuções que falharam e em que passo" },
  { id: "codigo", label: "Código", hint: "Arquivos do agente e mudanças revisadas" },
];
const INTRO: Record<Area, string> = {
  hub: "Três áreas, cada uma com um trabalho: editar os agentes, testar versões e cuidar da memória.",
  agents: "Escolha um agente para ajustar como ele trabalha, ou crie um novo.",
  agent: "",
  experiments: "Só testes: crie versões de um agente, rode os mesmos casos e compare com a versão ativa.",
  memory: "O harness inteiro em 3D: por onde os pedidos passam, a memória de cada agente e o que o sistema aprendeu. Gire, aproxime e clique para abrir e editar as notas.",
};

type Move = { area?: Area; agent?: string; tab?: Tab; note?: string };

export function LabView({ onOpenSource }: { onOpenSource?: (rel: string) => void }) {
  const [area, setArea] = useState<Area>("hub");
  const [agent, setAgent] = useState<string>("MAESTRO");
  const [tab, setTab] = useState<Tab>("visao");
  const [evidence, setEvidence] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [loadedSpec, setSpec] = useState<Spec | null>(null);
  const spec = loadedSpec?.agent === agent ? loadedSpec : null;
  const [memory, setMemory] = useState<Memory | null>(null);
  const [error, setError] = useState("");
  const [dirty, setDirty] = useState(false);
  const [pending, setPending] = useState<Move | null>(null);
  const [note, setNote] = useState("");
  const [memTab, setMemTab] = useState<"conhecimento" | "memoria">("conhecimento");
  const [customizerOpen, setCustomizerOpen] = useState(false);
  useAllAgentCustomizations();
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
  const pickerRef = useRef<HTMLDivElement>(null);
  const onAgentKey = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    const i = AGENTS.indexOf(agent as (typeof AGENTS)[number]);
    const next = AGENTS[(i + (e.key === "ArrowRight" ? 1 : AGENTS.length - 1)) % AGENTS.length]!;
    go({ agent: next });
    requestAnimationFrame(() => pickerRef.current?.querySelector<HTMLButtonElement>(`[data-agent-card="${next}"]`)?.focus());
  };
  const agentPicker = (
    <div
      ref={pickerRef}
      role="tablist"
      aria-label="Selecionar agente"
      onKeyDown={onAgentKey}
      className="no-scrollbar grid w-full grid-cols-2 gap-2 py-2 sm:grid-cols-3 lg:grid-cols-6"
    >
      {AGENTS.map((id) => {
        const selected = id === agent;
        return (
          <AgentCard
            key={id}
            agent={id}
            role="tab"
            selectionMode="selected"
            selected={selected}
            tabIndex={selected ? 0 : -1}
            avatarSize={44}
            onClick={() => !selected && go({ agent: id })}
          />
        );
      })}
    </div>
  );

  return (
    <div className={cn("h-full", area === "agent" || area === "experiments" ? "overflow-y-auto px-4 md:px-8" : "lab-landing")}>
      {area === "hub" || area === "agents" || area === "memory" ? (
        <>
          <header className="lab-intro photo-ink">
            <h1 className="text-fg">{area === "hub" ? "AI Research Lab" : area === "agents" ? "Agentes" : "Memória dos agentes"}</h1>
            <p className="text-fg-muted">{INTRO[area]}</p>
          </header>
          {area !== "hub" && <div className="lab-back"><Button size="compact" icon="arrow-left" onClick={() => go({ area: "hub" })}>Laboratório</Button></div>}
          {area === "hub" && <LabHub onOpen={(next) => go({ area: next })} />}
          {area === "agents" && <AgentList onOpen={(id) => go({ agent: id, tab: "visao", area: "agent" })} />}
          {area === "memory" && (
            <div className="lab-memory">
              {knowledgeError ? <MemoryUnavailable error={knowledgeError} /> : (
                <HarnessPanorama knowledge={knowledge} selected={agent} note={note} onOpenSource={onOpenSource}
                  onSelect={(id) => id !== agent && go({ agent: id })}
                  onNote={(id, rel) => go({ agent: id, note: rel })} />
              )}
              <section className="lab-memory-editor" aria-label={`Conhecimento de ${look.name}`}>
                <header>
                  <AgentAvatar agent={agent} size={44} decorative interactive />
                  <div className="min-w-0">
                    <h2 className="text-lg font-semibold text-fg">{getAgentDisplayName(agent)}</h2>
                    <p className="text-xs text-fg-muted">{getAgentPresentation(agent).role}</p>
                  </div>
                  <Segmented label="Parte da memória" value={memTab} onValueChange={(v) => !dirty ? setMemTab(v as typeof memTab) : undefined}
                    options={[{ value: "conhecimento", label: "Conhecimento" }, { value: "memoria", label: "Memória e contexto" }]} />
                </header>
                {agentPicker}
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
          <section aria-label={area === "agent" ? `Agente ${look.name}` : `Experimentos de ${look.name}`} className="lab-workbench">
            <header className="lab-workbench-title">
              <Button icon="arrow-left" size="compact" onClick={() => go({ area: area === "agent" ? "agents" : "hub" })}>
                {area === "agent" ? "Agentes" : "Laboratório"}
              </Button>
              <AgentAvatar agent={agent} size={48} decorative interactive />
              <div className="min-w-0 flex-1">
                <h2 className="truncate text-lg font-semibold text-fg">{area === "agent" ? getAgentDisplayName(agent) : `Experimentos · ${getAgentDisplayName(agent)}`}</h2>
                <p className="truncate text-xs text-fg-muted">{area === "agent" ? spec?.role || getAgentPresentation(agent).role : "Variantes, casos e comparação com a versão ativa"}</p>
              </div>
              <Button size="compact" icon="palette" onClick={() => setCustomizerOpen(true)}>
                Personalizar visual
              </Button>
            </header>
            <div className="px-3">{agentPicker}</div>

            {area === "agent" ? <>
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
                {error ? (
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
            </> : <>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-hairline px-3 py-2">
                <Segmented label="Parte dos experimentos" value={evidence ? "evidencias" : "comparar"} onValueChange={(v) => setEvidence(v === "evidencias")}
                  options={[{ value: "comparar", label: "Comparar versões" }, { value: "evidencias", label: "Evidências" }]} />
              </div>
              <div className="lab-editor-panel">
                <><ReplayFidelity />
                <ScientificHistory key={"science-" + agent} agent={agent} />
                <Experiments key={agent} agent={agent} evidence={evidence} onEvidence={() => setEvidence(true)} onExperiments={() => setEvidence(false)} /></>
              </div>
            </>}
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
