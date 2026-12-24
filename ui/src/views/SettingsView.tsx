import { useCallback, useEffect, useState } from "react";
import { Button, Spinner, StatusDot } from "../components/ui";
import { core } from "../lib/host";
import { useCoreStatus } from "../lib/useCore";
import { ModelProviders } from "./ModelProviders";
import { ConnectedMcpServers } from "./ConnectedMcpServers";
import { LearnedRoutines } from "./LearnedRoutines";
import { Row, Section, Switch } from "./Page";

// SettingsView: as secoes de Configuracoes que gravam em desktop/data/settings.json (saveSettings), separadas por
// aba como nos apps de desktop (Geral, Conversa, Modelos e chaves, Conexoes, Voz). HarnessView monta o menu.

interface Settings {
  instructions: string;
  plan_review: boolean;
  follow_through: boolean;
  keep_running: boolean;
  barge_in: boolean;
  earcon: boolean;
  live_conversation: boolean;
  splash: boolean;
  mini_chat: boolean;
  hotkeys?: { voice?: string; stop?: string; quick?: string };
}

interface Provider {
  name: string;
  use: string;
  configured: boolean;
  next: string;
}

const MAX_INSTRUCTIONS = 1500;

export type SettingsPart = "geral" | "conversa" | "modelos" | "conexoes" | "rotinas" | "voz";
interface LocalClient {
  client: string;
  name: string;
  installed: boolean;
  connected: boolean;
  how: string;
}

interface Connections {
  relay: { enabled: boolean; configured: boolean; connected: boolean; url: string; next: string; state: string; clients: string[] | null };
  gateway: { enabled: boolean; running: boolean };
  clients: LocalClient[];
  directory_mode: boolean;
}

const pretty = (k?: string) => (k ? k.split("+").map((x) => (x === "space" ? "Espaço" : x[0]!.toUpperCase() + x.slice(1))).join(" + ") : "—");

export function GeneralSettings({ part = "geral" }: { part?: SettingsPart }) {
  const status = useCoreStatus();
  const [s, setS] = useState<Settings | null>(null);
  const [instructions, setInstructions] = useState("");
  const [providers, setProviders] = useState<Provider[]>([]);
  const [error, setError] = useState("");
  const [connections, setConnections] = useState<Connections | null>(null);
  const [busy, setBusy] = useState("");
  const [notice, setNotice] = useState("");

  const loadConnections = useCallback(() => {
    core()
      .call("connectionsStatus")
      .then((r) => setConnections(r as Connections))
      .catch((e: Error) => setError(e.message));
  }, []);

  useEffect(() => {
    if (status !== "open") return;
    core()
      .call("getSettings")
      .then((r) => {
        const v = r as Settings;
        setS(v);
        setInstructions(v.instructions || "");
      })
      .catch((e: Error) => setError(e.message));
    core()
      .call("providerStatus")
      .then((r) => setProviders((r as { providers?: Provider[] }).providers ?? []))
      .catch(() => {});
  }, [status]);

  // O relé conecta e reconecta sozinho: a tela acompanha enquanto está aberta
  useEffect(() => {
    if (status !== "open" || part !== "conexoes") return;
    loadConnections();
    const timer = window.setInterval(loadConnections, 4000);
    return () => window.clearInterval(timer);
  }, [status, part, loadConnections]);

  const revokeRemote = () => {
    setNotice("");
    core()
      .call("relayRevokeAll")
      .then((r) => {
        const v = r as { ok?: boolean; error?: string };
        setNotice(v.ok ? "Acessos revogados. Cada cliente precisa entrar de novo." : v.error || "Não deu certo.");
        loadConnections();
      })
      .catch((e: Error) => setNotice(e.message));
  };


  const toggleClient = (c: LocalClient) => {
    setBusy(c.client);
    setNotice("");
    core()
      .call("connectLocalClient", c.client, c.connected)
      .then((r) => {
        const v = r as { ok?: boolean; message?: string; error?: string };
        setNotice(v.ok ? v.message || "Pronto." : v.error || "Não deu certo.");
        loadConnections();
      })
      .catch((e: Error) => setNotice(e.message))
      .finally(() => setBusy(""));
  };


  const save = (patch: Partial<Settings>) => {
    core()
      .call("saveSettings", JSON.stringify(patch))
      .then((r) => {
        const v = r as Settings & { ok?: boolean };
        if (v.ok === false) setError("Não deu para salvar.");
        else setS((cur) => ({ ...(cur ?? v), ...v }));
      })
      .catch((e: Error) => setError(e.message));
  };

  return (
    <>
      {error && <p className="mb-4 rounded-r2 bg-bad/10 p-3 text-sm text-bad-ink">{error}</p>}

      {part === "modelos" && (
        <>
        <Section title="Núcleo" icon="bolt">
          <Row label="Núcleo Python" hint={status === "open" ? "Conectado por WebSocket local com token." : "Sem conexão com o núcleo."}>
            <StatusDot status={status === "open" ? "ok" : "warn"} />
          </Row>
          {providers.map((p) => (
            <Row key={p.name} label={p.name} hint={p.configured ? p.use : p.next}>
              <StatusDot status={p.configured ? "ok" : "warn"} />
            </Row>
          ))}
        </Section>

        {status === "open" && <ModelProviders />}
        {status === "open" && <ConnectedMcpServers />}
        </>
      )}

      {part === "conexoes" && <ConnectionsPanel connections={connections} busy={busy} notice={notice} onToggle={toggleClient} onRefresh={loadConnections} onRevoke={revokeRemote} />}
      {part === "conexoes" && status === "open" && <ConnectedMcpServers />}

      {part === "rotinas" && <LearnedRoutines />}

      {part === "modelos" || part === "conexoes" || part === "rotinas" ? null : !s ? (
        <Spinner />
      ) : (
        <>
          {part === "conversa" && <p>Os agentes nativos executam seus pedidos. Configure Claude e ChatGPT em Conexões.</p>}

          {part === "geral" && (<>
          <Section title="Instruções para todos os agentes" icon="pen" hint="Valem em todo pedido (tom, preferências, o que evitar). Para um agente só, use o AI Research Lab.">
            <div className="p-3">
              <textarea
                value={instructions}
                maxLength={MAX_INSTRUCTIONS}
                onChange={(e) => setInstructions(e.target.value)}
                rows={5}
                aria-label="Instruções para todos os agentes"
                placeholder="Ex.: responda em português, de forma direta."
                className="w-full select-text resize-y rounded-r2 border border-hairline bg-surface p-3 text-md text-fg outline-none focus:border-accent/45"
              />
              <div className="mt-2 flex items-center justify-between">
                <span className="text-xs tabular-nums text-fg-subtle">
                  {instructions.length} / {MAX_INSTRUCTIONS}
                </span>
                <Button size="compact" variant="primary" disabled={instructions === (s.instructions || "")} onClick={() => save({ instructions })}>
                  Salvar
                </Button>
              </div>
            </div>
          </Section>

          <Section title="Execução" icon="play">
            <Row label="Revisar o plano antes de executar" hint="O Maestro mostra o plano e espera sua aprovação.">
              <Switch label="Revisar o plano" checked={s.plan_review} onChange={(v) => save({ plan_review: v })} />
            </Row>
            <Row label="Conferir o resultado e continuar" hint="Quando uma ação falha ou depende de outra, o Maestro lê o resultado e segue, com até 3 ações por mensagem. Usa uma chamada de modelo a mais.">
              <Switch label="Conferir e continuar" checked={s.follow_through !== false} onChange={(v) => save({ follow_through: v })} />
            </Row>
          </Section>

          </>)}

          {part === "voz" && (
          <Section title="Voz" icon="mic">
            <Row label="Conversa em tempo real com GPT-Live" hint="Precisa de OPENAI_API_KEY. O microfone vai para a OpenAI durante a conversa.">
              <Switch label="GPT-Live" checked={s.live_conversation} onChange={(v) => save({ live_conversation: v })} />
            </Row>
            <Row label="Interromper falando" hint="Falar por cima faz o agente parar de falar.">
              <Switch label="Interromper falando" checked={s.barge_in} onChange={(v) => save({ barge_in: v })} />
            </Row>
            <Row label="Sinal sonoro ao terminar de falar">
              <Switch label="Sinal sonoro" checked={s.earcon} onChange={(v) => save({ earcon: v })} />
            </Row>
          </Section>
          )}


          {part === "geral" && (<>
          <Section title="Interface" icon="monitor">
            <Row label="Tela de abertura">
              <Switch label="Tela de abertura" checked={s.splash} onChange={(v) => save({ splash: v })} />
            </Row>
            <Row label="Mini chat quando o agente vai para outro app">
              <Switch label="Mini chat" checked={s.mini_chat} onChange={(v) => save({ mini_chat: v })} />
            </Row>
            <Row label="Continuar aberto ao fechar a janela"
              hint="O conector do Claude e do ChatGPT e os atalhos seguem ativos. O app fica no ícone ao lado do relógio; para encerrar, use Sair nele.">
              <Switch label="Continuar em segundo plano" checked={s.keep_running === true}
                onChange={(v) => save({ keep_running: v })} />
            </Row>
          </Section>

          <Section title="Atalhos" icon="command" hint="Os atalhos ficam em config.yaml (seções ui e voice).">
            <Row label="Gravar voz">
              <kbd className="text-sm text-fg-muted">{pretty(s.hotkeys?.voice)}</kbd>
            </Row>
            <Row label="Parar a tarefa (de qualquer app)">
              <kbd className="text-sm text-fg-muted">{pretty(s.hotkeys?.stop)}</kbd>
            </Row>
            <Row label="Acesso rápido">
              <kbd className="text-sm text-fg-muted">{pretty(s.hotkeys?.quick)}</kbd>
            </Row>
            <Row label="Nova conversa · Histórico · Cérebro · Configurações">
              <kbd className="text-sm text-fg-muted">Ctrl N · Ctrl H · Ctrl B · Ctrl ,</kbd>
            </Row>
          </Section>
          </>)}
        </>
      )}
    </>
  );
}

/** Estado do conector remoto. A autorização fica no relé: cair a conexão ou fechar o app não a apaga. */
function relayView(relay: Connections["relay"]): { label: string; hint: string; dot: "ok" | "warn" | "failed" } {
  if (!relay.configured) return { label: "Relé não publicado", hint: relay.next, dot: "failed" };
  if (!relay.enabled) return { label: "Relé desligado", hint: "Ligue mcp.relay no config.yaml e reabra o app.", dot: "failed" };
  if (relay.state === "conectado") {
    return { label: "Conectado ao relé", hint: "Adicione a URL abaixo como conector personalizado no Claude ou no ChatGPT.", dot: "ok" };
  }
  if (relay.state === "recusado") {
    return { label: "Autenticação necessária", hint: "O segredo deste computador não vale no relé. Rode python app/scripts/deploy_relay.py e reabra o app.", dot: "failed" };
  }
  if (relay.state === "conectando") return { label: "Conectando", hint: "Abrindo a conexão com o relé.", dot: "warn" };
  if (relay.state === "reconectando") {
    return { label: "Reconectando", hint: "Sem conexão com o relé agora; o app tenta de novo sozinho. Quem já entrou continua autorizado.", dot: "warn" };
  }
  return { label: "Conector desligado", hint: "Ligue mcp.gateway e mcp.relay no config.yaml e reabra o app.", dot: "failed" };
}

function ConnectionsPanel({ connections: c, busy, notice, onToggle, onRefresh, onRevoke }: {
  connections: Connections | null;
  busy: string;
  notice: string;
  onToggle: (client: LocalClient) => void;
  onRefresh: () => void;
  onRevoke: () => void;
}) {
  const [confirming, setConfirming] = useState(false);
  if (!c) return <Spinner />;
  const relay = c.relay;
  const view = relayView(relay);
  return (
    <>
      <Section title="Usar no Claude e no ChatGPT (conector remoto)" icon="globe"
        hint="O Claude ou o ChatGPT planejam; os agentes deste computador executam, com aprovação aqui no app.">
        <Row label={view.label} hint={view.hint}>
          <StatusDot status={view.dot} />
        </Row>
        {relay.connected && (
          <Row label="Clientes autorizados" hint={relay.clients === null ? "O relé ainda não informou a lista."
            : relay.clients.length ? relay.clients.join(", ") : "Nenhum cliente entrou ainda."}>
            {confirming ? (
              <div className="flex items-center gap-2">
                <Button size="compact" variant="primary" onClick={() => { setConfirming(false); onRevoke(); }}>Confirmar revogação</Button>
                <Button size="compact" onClick={() => setConfirming(false)}>Cancelar</Button>
              </div>
            ) : (
              <Button size="compact" disabled={relay.clients?.length === 0} onClick={() => setConfirming(true)}>Revogar acessos</Button>
            )}
          </Row>
        )}
        {relay.url && (
          <Row label="URL do conector" hint="Claude: Configurações > Conectores > Adicionar conector personalizado.">
            <code className="select-text text-sm text-fg">{relay.url}</code>
          </Row>
        )}
        <Row label="Modo diretório" hint="Esconde as ferramentas genéricas, como exigem os diretórios de conectores (config.yaml: mcp.generic_tools).">
          <StatusDot status={c.directory_mode ? "ok" : "warn"} />
        </Row>
        <Row label="Atualizar estado">
          <Button size="compact" icon="refresh" onClick={onRefresh}>Atualizar</Button>
        </Row>
      </Section>

      <Section title="Apps neste computador (MCP local)" icon="link"
        hint={c.gateway.running ? "Claude Desktop usa a plataforma pelo app aberto; toda mudança pede aprovação." : "Ligue mcp.gateway no config.yaml para os apps locais usarem a plataforma."}>
        {c.clients.map((client) => (
          <Row key={client.client} label={client.name}
            hint={!client.installed ? "Não encontrado neste computador." : client.connected ? "Ligado ao Creative AIx." : client.how}>
            <div className="flex items-center gap-3">
              <StatusDot status={client.connected ? "ok" : client.installed ? "warn" : "failed"} />
              <Button size="compact" disabled={!client.installed || busy !== ""} onClick={() => onToggle(client)}>
                {busy === client.client ? "Aguarde..." : client.connected ? "Desligar" : "Ligar"}
              </Button>
            </div>
          </Row>
        ))}
      </Section>
      {notice && <p role="status" className="px-4 py-3 text-sm text-fg-muted">{notice}</p>}
    </>
  );
}
