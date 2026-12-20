import * as Menu from "@radix-ui/react-dropdown-menu";
import { useCallback, useEffect, useState } from "react";
import { Icon } from "../../components/ui";
import { cn } from "../../lib/cn";
import { core } from "../../lib/host";
import { mcpPromptArgument, modelId, type ChatResponse, type McpResponseTool } from "../../lib/chatResponse";

interface Provider { name: string; label: string; configured: boolean; example: string; local?: boolean }
interface Catalog { catalog: Provider[] }
interface McpChoice { server: string; tool: string }
const ANTHROPIC = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"];

export function shortModel(id: string): string {
  const bare = id.includes(":") ? id.slice(id.indexOf(":") + 1) : id;
  return bare.length > 26 ? bare.slice(0, 25) + "…" : bare;
}

/** Preferência própria: nunca grava models.strong ou troca os modelos dos executores. */
export function ModelPicker({ disabled }: { disabled?: boolean }) {
  const [selection, setSelection] = useState<ChatResponse>({ mode: "platform" });
  const [providers, setProviders] = useState<Provider[]>([]);
  const [mcp, setMcp] = useState<McpChoice[]>([]);
  const [lists, setLists] = useState<Record<string, string[] | string>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [mcpError, setMcpError] = useState("");

  const load = useCallback(() => {
    setLoading(true);
    setMcpError("");
    void Promise.all([core().call("getSettings"), core().call("providerStatus")])
      .then(([settings, status]) => {
        setSelection((settings as { chat_response?: ChatResponse }).chat_response ?? { mode: "platform" });
        setProviders(((status as Catalog).catalog ?? []).filter((p) => p.configured));
      }).catch(() => setError("Não foi possível carregar as fontes de resposta."))
      .finally(() => setLoading(false));
    void core().call("mcpClients").then(async (result) => {
      const servers = ((result as { servers?: Array<{ id: string; status: string }> } | null)?.servers ?? []).filter((s) => s.status === "conectado");
      const results = await Promise.allSettled(servers.map(async (server) => {
        const result = await core().call("mcpClientTools", server.id) as { tools?: McpResponseTool[] };
        return (result.tools ?? []).filter((tool) => mcpPromptArgument(tool)).map((tool) => ({ server: server.id, tool: tool.name }));
      }));
      setMcp(results.flatMap((r) => r.status === "fulfilled" ? r.value : []));
      if (results.some((r) => r.status === "rejected")) setMcpError("Uma conexão não pôde ser consultada.");
    }).catch(() => { setMcp([]); setMcpError("Não foi possível consultar as conexões MCP."); });
  }, []);
  useEffect(load, [load]);

  const fetchModels = (p: Provider) => {
    setLists((l) => ({ ...l, [p.name]: "loading" }));
    void core().call("providerModels", p.name).then((result) => {
      const r = result as { ok?: boolean; models?: string[]; error?: string };
      setLists((l) => ({ ...l, [p.name]: r.ok ? (r.models ?? []).slice(0, 80) : r.error || "Não foi possível listar os modelos." }));
    }).catch(() => setLists((l) => ({ ...l, [p.name]: "Falha ao listar. Tente novamente." })));
  };
  const choose = (next: ChatResponse) => {
    setSaving(true);
    setError("");
    void core().call("saveSettings", JSON.stringify({ chat_response: next }))
      .then((result) => {
        if (!(result as { ok?: boolean }).ok) throw new Error();
        setSelection(next);
      }).catch(() => setError("Não foi possível trocar a fonte. A escolha anterior foi mantida."))
      .finally(() => setSaving(false));
  };
  const label = selection.mode === "platform" ? "Agentes da plataforma" : selection.mode === "api" ? shortModel(selection.model) : `${selection.server} · MCP`;
  const check = (yes: boolean) => <Icon name="check" size={13} className={cn("shrink-0", yes ? "text-accent-ink" : "opacity-0")} />;

  return <Menu.Root onOpenChange={(open) => open && load()}>
    <Menu.Trigger asChild disabled={disabled || saving}>
      <button type="button" aria-label={`Quem responde: ${label}`} title="Escolher quem responde ao chat" className="composer-source">
        <Icon name={selection.mode === "platform" ? "layers" : selection.mode === "mcp" ? "globe" : "sparkle"} size={14} />
        <span>{saving ? "Salvando…" : label}</span><Icon name="chevron-down" size={12} />
      </button>
    </Menu.Trigger>
    <Menu.Portal><Menu.Content side="top" sideOffset={10} align="start" collisionPadding={12} className="composer-menu" aria-label="Fontes de resposta">
      <Menu.Label className="composer-menu-label">Plataforma</Menu.Label>
      <Menu.Item className="composer-menu-item" onSelect={() => choose({ mode: "platform" })}>
        {check(selection.mode === "platform")}<Icon name="layers" size={14} /> Agentes da plataforma
      </Menu.Item>
      <p className="composer-menu-note">Conversa e planejamento nativos, com os modelos configurados dos agentes.</p>
      <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
      <Menu.Label className="composer-menu-label">Conexões MCP · resposta externa</Menu.Label>
      {mcp.map((choice) => <Menu.Item key={`${choice.server}/${choice.tool}`} className="composer-menu-item" onSelect={() => choose({ mode: "mcp", ...choice })}>
        {check(selection.mode === "mcp" && selection.server === choice.server && selection.tool === choice.tool)}
        <span className="min-w-0 truncate">{choice.server} / {choice.tool}</span>
      </Menu.Item>)}
      {mcp.length === 0 && <>
        <Menu.Item disabled className="composer-menu-item"><Icon name="globe" size={14} /> Claude · MCP <span className="ml-auto text-xs">Sem resposta conectada</span></Menu.Item>
        <Menu.Item disabled className="composer-menu-item"><Icon name="globe" size={14} /> ChatGPT · MCP <span className="ml-auto text-xs">Sem resposta conectada</span></Menu.Item>
      </>}
      <p className="composer-menu-note">Envia só esta mensagem, sem histórico ou conteúdo dos anexos. Custo externo não medido.</p>
      {mcpError && <p className="composer-menu-note">{mcpError}</p>}
      {providers.map((p) => {
        const list = lists[p.name];
        const current = selection.mode === "api" && (selection.model.startsWith(p.name + ":") || p.name === "anthropic" && !selection.model.includes(":")) ? selection.model : "";
        const models = [...new Set([p.example, current, ...(p.name === "anthropic" ? ANTHROPIC : []), ...(Array.isArray(list) ? list : [])].filter(Boolean).map((m) => modelId(p.name, m)))];
        return <Menu.Group key={p.name}>
          <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
          <Menu.Label className="composer-menu-label">{p.label} · {p.local ? "API local" : "API"}</Menu.Label>
          {models.map((m) => <Menu.Item key={m} className="composer-menu-item" onSelect={() => choose({ mode: "api", model: m })}>
            {check(selection.mode === "api" && selection.model === m)}<span className="min-w-0 truncate">{shortModel(m)}</span>
          </Menu.Item>)}
          {p.name !== "anthropic" && <Menu.Item className="composer-menu-item" disabled={list === "loading"} onSelect={(e) => { e.preventDefault(); fetchModels(p); }}>
            {list === "loading" ? "Carregando modelos…" : "Buscar modelos disponíveis"}
          </Menu.Item>}
          {typeof list === "string" && list !== "loading" && <p role="alert" className="composer-menu-note">{list}</p>}
        </Menu.Group>;
      })}
      {loading && <p role="status" className="composer-menu-note">Carregando fontes…</p>}
      {!loading && !providers.length && <p className="composer-menu-note">Configure uma API em Configurações › Modelos e chaves.</p>}
      <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
      <p className="composer-menu-note">Ações no computador continuam sob as políticas e confirmações do app.</p>
    </Menu.Content></Menu.Portal>
    {error && <span role="alert" className="max-w-44 text-xs text-bad-ink">{error}</span>}
  </Menu.Root>;
}
