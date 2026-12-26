import * as Menu from "@radix-ui/react-dropdown-menu";
import { useCallback, useEffect, useState } from "react";
import { Icon } from "../../components/ui";
import { cn } from "../../lib/cn";
import { core } from "../../lib/host";
import { mcpPromptArgument, modelId, type ChatResponse, type McpResponseTool } from "../../lib/chatResponse";

interface Provider { name: string; label: string; configured: boolean; example: string; local?: boolean }
interface Catalog { catalog: Provider[] }
interface McpChoice { server: string; tool: string }
export const ANTHROPIC = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"];

const SUBSCRIPTIONS = { claude: "Claude · assinatura", codex: "ChatGPT · assinatura" } as const;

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
  const [query, setQuery] = useState("");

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
      setLists((l) => ({ ...l, [p.name]: r.ok ? (r.models ?? []) : r.error || "Não foi possível listar os modelos." }));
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
  const label = selection.mode === "platform" ? "Agentes da plataforma" : selection.mode === "api" ? shortModel(selection.model)
    : selection.mode === "cli" ? SUBSCRIPTIONS[selection.tool] : `${selection.server} · MCP`;
  const check = (yes: boolean) => <Icon name="check" size={13} className={cn("shrink-0", yes ? "text-accent-ink" : "opacity-0")} />;
  const q = query.trim().toLowerCase();
  const groups = providers.map((p) => {
    const list = lists[p.name];
    const current = selection.mode === "api" && (selection.model.startsWith(p.name + ":") || p.name === "anthropic" && !selection.model.includes(":")) ? selection.model : "";
    const all = [...new Set([p.example, current, ...(p.name === "anthropic" ? ANTHROPIC : []), ...(Array.isArray(list) ? list : [])].filter(Boolean).map((m) => modelId(p.name, m)))];
    const found = q ? all.filter((m) => m.toLowerCase().includes(q) || p.label.toLowerCase().includes(q)) : all;
    return { p, list, found };
  });
  // Nome exato que nenhuma lista tem (modelo novo, ou lista ainda não buscada): a pessoa usa mesmo assim.
  const typed = q && groups.every((g) => g.found.length === 0) && /^[a-z0-9][a-z0-9_.:/@+-]*$/.test(q) ? query.trim() : "";

  return <Menu.Root onOpenChange={(open) => { if (open) load(); else setQuery(""); }}>
    <Menu.Trigger asChild disabled={disabled || saving}>
      <button type="button" aria-label={`Quem responde: ${label}`} title="Escolher quem responde ao chat" className="composer-source">
        <Icon name={selection.mode === "platform" ? "layers" : selection.mode === "api" ? "sparkle" : "globe"} size={14} />
        <span>{saving ? "Salvando…" : label}</span><Icon name="chevron-down" size={12} />
      </button>
    </Menu.Trigger>
    <Menu.Portal><Menu.Content side="top" sideOffset={10} align="start" collisionPadding={12} className="composer-menu" aria-label="Fontes de resposta">
      {providers.length > 0 && <input type="search" aria-label="Buscar modelo" placeholder="Buscar modelo ou provedor…" className="composer-menu-search"
        value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => { if (e.key !== "Escape") e.stopPropagation(); }} />}
      {!q && <>
      <Menu.Label className="composer-menu-label">Plataforma</Menu.Label>
      <Menu.Item className="composer-menu-item" onSelect={() => choose({ mode: "platform" })}>
        {check(selection.mode === "platform")}<Icon name="layers" size={14} /> Agentes da plataforma
      </Menu.Item>
      <p className="composer-menu-note">Nossos agentes pensam com o modelo local deste computador, lembrando do que já deu certo. Nenhuma API é chamada.</p>
      <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
      <Menu.Label className="composer-menu-label">Claude, ChatGPT e conexões MCP</Menu.Label>
      {mcp.map((choice) => <Menu.Item key={`${choice.server}/${choice.tool}`} className="composer-menu-item" onSelect={() => choose({ mode: "mcp", ...choice })}>
        {check(selection.mode === "mcp" && selection.server === choice.server && selection.tool === choice.tool)}
        <span className="min-w-0 truncate">{choice.server} / {choice.tool}</span>
      </Menu.Item>)}
      {(Object.keys(SUBSCRIPTIONS) as Array<keyof typeof SUBSCRIPTIONS>).map((tool) => <Menu.Item key={tool} className="composer-menu-item" onSelect={() => choose({ mode: "cli", tool })}>
        {check(selection.mode === "cli" && selection.tool === tool)}<Icon name="globe" size={14} /> {SUBSCRIPTIONS[tool]}
      </Menu.Item>)}
      <p className="composer-menu-note">Quem você marcar planeja e os agentes executam; se falhar, ele corrige uma vez. Assinatura: pelo Claude Code ou Codex instalado, com as últimas mensagens da conversa. MCP: só a mensagem atual. Anexos não vão.</p>
      {mcpError && <p className="composer-menu-note">{mcpError}</p>}
      </>}
      {groups.filter((g) => !q || g.found.length > 0 || (typed && g.p.name !== "anthropic") || typed.startsWith("claude")).map(({ p, list, found }) => {
        const limit = q ? 40 : 12;
        return <Menu.Group key={p.name}>
          <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
          <Menu.Label className="composer-menu-label">{p.label} · {p.local ? "API local" : "API"}</Menu.Label>
          {found.slice(0, limit).map((m) => <Menu.Item key={m} className="composer-menu-item" title={m} onSelect={() => choose({ mode: "api", model: m })}>
            {check(selection.mode === "api" && selection.model === m)}<span className="min-w-0 truncate">{shortModel(m)}</span>
          </Menu.Item>)}
          {found.length > limit && <p className="composer-menu-note">Mais {found.length - limit} modelos: digite na busca para filtrar.</p>}
          {typed && (p.name === "anthropic") === typed.startsWith("claude") && <Menu.Item className="composer-menu-item" onSelect={() => choose({ mode: "api", model: modelId(p.name, typed) })}>
            {check(false)}<span className="min-w-0 truncate">Usar “{typed}”</span>
          </Menu.Item>}
          {!Array.isArray(list) && <Menu.Item className="composer-menu-item" disabled={list === "loading"} onSelect={(e) => { e.preventDefault(); fetchModels(p); }}>
            {list === "loading" ? "Carregando modelos…" : "Buscar modelos disponíveis"}
          </Menu.Item>}
          {typeof list === "string" && list !== "loading" && <p role="alert" className="composer-menu-note">{list}</p>}
        </Menu.Group>;
      })}
      {loading && <p role="status" className="composer-menu-note">Carregando fontes…</p>}
      {!loading && !providers.length && <p className="composer-menu-note">Configure uma API em Configurações › Modelos e chaves.</p>}
      <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
      {providers.length > 0 && <p className="composer-menu-note">Modelo de API: faz o plano e os agentes executam. O provedor cobra.</p>}
      <p className="composer-menu-note">Ações no computador continuam sob as políticas e confirmações do app.</p>
    </Menu.Content></Menu.Portal>
    {error && <span role="alert" className="max-w-44 text-xs text-bad-ink">{error}</span>}
  </Menu.Root>;
}
