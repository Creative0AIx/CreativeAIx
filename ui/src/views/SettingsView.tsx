import { useCallback, useEffect, useState } from "react";
import { Button, Segmented, Spinner, StatusDot } from "../components/ui";
import { core } from "../lib/host";
import { useCoreEvent, useCoreStatus } from "../lib/useCore";
import { ModelProviders } from "./ModelProviders";
import { ConnectedMcpServers } from "./ConnectedMcpServers";
import { LearnedRoutines } from "./LearnedRoutines";
import { Row, Section, Switch } from "./Page";

// SettingsView: as secoes de Configuracoes que gravam em desktop/data/settings.json (saveSettings), separadas por
// aba como nos apps de desktop (Geral, Conversa, Modelos e chaves, Conexoes, Voz). HarnessView monta o menu.

interface Settings {
  instructions: string;
  plan_review: boolean;
  barge_in: boolean;
  earcon: boolean;
  live_conversation: boolean;
  splash: boolean;
  mini_chat: boolean;
  coding_mcp: boolean;
  chat_brain?: Brain;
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
type Brain = "app" | "claude" | "codex";

const BRAINS: ReadonlyArray<{ value: Brain; label: string }> = [
  { value: "app", label: "Modelos do app" },
  { value: "claude", label: "Claude" },
  { value: "codex", label: "Codex" },
];
const BRAIN_HINT: Record<Brain, string> = {
  app: "A conversa usa os modelos configurados em Modelos e chaves (cobrança pela API).",
  claude: "Cada pedido vai ao Claude da sua assinatura (pela sessão do Claude Code, sem ferramentas): ele responde ou monta o plano, e os agentes do app executam. Sem custo de API no app.",
  codex: "Cada pedido vai ao Codex com a sua sessão do ChatGPT: ele responde ou monta o plano, e os agentes do app executam. Sem custo de API no app.",
};

interface LocalClient {
  client: string;
  name: string;
  installed: boolean;
  connected: boolean;
  how: string;
}

interface Connections {
  relay: { enabled: boolean; configured: boolean; connected: boolean; url: string; next: string };
  gateway: { enabled: boolean; running: boolean };
  clients: LocalClient[];
  directory_mode: boolean;
}

interface CodingTool {
  tool: string;
  name: string;
  installed: boolean;
  version: string;
  logged_in: boolean;
  detail: string;
  login_help: string;
  install_help: string;
}

const mcpHint = (m: unknown) => {
  const v = (m ?? {}) as { ok?: boolean; tools?: string[]; error?: string };
  return v.ok ? `Respondendo com ${v.tools?.length ?? 0} ferramentas.` : v.error || "Não respondeu.";
};
const pretty = (k?: string) => (k ? k.split("+").map((x) => (x === "space" ? "Espaço" : x[0]!.toUpperCase() + x.slice(1))).join(" + ") : "—");

export function GeneralSettings({ part = "geral" }: { part?: SettingsPart }) {
  const status = useCoreStatus();
  const [s, setS] = useState<Settings | null>(null);
  const [instructions, setInstructions] = useState("");
  const [providers, setProviders] = useState<Provider[]>([]);
  const [coding, setCoding] = useState<Record<string, unknown> | null>(null);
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

  useEffect(() => {
    if (status === "open" && part === "conexoes") loadConnections();
  }, [status, part, loadConnections]);

  useEffect(() => {
    // Conversa: o estado das CLIs aparece sem a pessoa precisar clicar em "Conferir"
    if (status === "open" && part === "conversa" && coding === null) void core().call("codingAgentsCheck");
  }, [status, part, coding]);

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

  useCoreEvent("codingStatus", useCallback((p: unknown) => setCoding(p as Record<string, unknown>), []));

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

      {part === "conexoes" && <ConnectionsPanel connections={connections} busy={busy} notice={notice} onToggle={toggleClient} onRefresh={loadConnections} />}
      {part === "conexoes" && status === "open" && <ConnectedMcpServers />}

      {part === "rotinas" && <LearnedRoutines />}

      {part === "modelos" || part === "conexoes" || part === "rotinas" ? null : !s ? (
        <Spinner />
      ) : (
        <>
          {part === "conversa" && (
            <Section title="Quem pensa na conversa" icon="messages" hint={BRAIN_HINT[s.chat_brain ?? "app"]}>
              <div className="flex flex-wrap items-center gap-3 p-4">
                <Segmented label="Cérebro da conversa" options={BRAINS} value={s.chat_brain ?? "app"} onValueChange={(v) => save({ chat_brain: v })} />
              </div>
              <Row label="Pedido avulso" hint="Mesmo com os modelos do app, comece a mensagem com /claude ou /codex para usar a CLI só naquele pedido.">
                <kbd className="text-sm text-fg-muted">/claude · /codex</kbd>
              </Row>
            </Section>
          )}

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

          {part === "conversa" && (
          <Section title="Sessões do Claude e do Codex" icon="terminal">
            <Row label="Deixar o Claude e o Codex consultarem o Cérebro (MCP)">
              <Switch label="MCP do Cérebro" checked={s.coding_mcp} onChange={(v) => save({ coding_mcp: v })} />
            </Row>
            <Row label="Conferir as CLIs instaladas" hint={coding?.ok === false ? String(coding.error ?? "Falhou.") : "Leva cerca de 1 s por CLI."}>
              <Button size="compact" icon="shield-check" onClick={() => void core().call("codingAgentsCheck")}>
                Conferir
              </Button>
            </Row>
            {Array.isArray(coding?.tools) &&
              (coding.tools as CodingTool[]).map((t) => (
                <Row
                  key={t.tool}
                  label={`${t.name}${t.version ? ` · ${t.version}` : ""}`}
                  hint={!t.installed ? t.install_help : !t.logged_in ? t.login_help : t.detail || "Instalado e com sessão."}
                >
                  <StatusDot status={t.installed && t.logged_in ? "ok" : t.installed ? "warn" : "failed"} />
                </Row>
              ))}
            {coding?.mcp != null && (
              <Row label="Servidor MCP do Cérebro" hint={mcpHint(coding.mcp)}>
                <StatusDot status={(coding.mcp as { ok?: boolean }).ok ? "ok" : "warn"} />
              </Row>
            )}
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

function ConnectionsPanel({ connections: c, busy, notice, onToggle, onRefresh }: {
  connections: Connections | null;
  busy: string;
  notice: string;
  onToggle: (client: LocalClient) => void;
  onRefresh: () => void;
}) {
  if (!c) return <Spinner />;
  const relay = c.relay;
  const relayStatus = relay.connected ? "ok" : relay.configured && relay.enabled ? "warn" : "failed";
  return (
    <>
      <Section title="Usar no Claude e no ChatGPT (conector remoto)" icon="globe"
        hint="O Claude ou o ChatGPT planejam; os agentes deste computador executam, com aprovação aqui no app.">
        <Row label={relay.connected ? "Conectado ao relé" : relay.configured ? "Relé publicado, app desconectado" : "Relé não publicado"}
          hint={relay.connected ? "Adicione a URL abaixo como conector personalizado no Claude ou no ChatGPT." : relay.next}>
          <StatusDot status={relayStatus} />
        </Row>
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
        hint={c.gateway.running ? "Claude Desktop, Claude Code e Codex usam a plataforma pelo app aberto; toda mudança pede aprovação." : "Ligue mcp.gateway no config.yaml para os apps locais usarem a plataforma."}>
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
        {notice && <p className="px-4 py-3 text-sm text-fg-muted">{notice}</p>}
      </Section>
    </>
  );
}
