// Seletor de modelo da conversa, ao lado do envio: o Claude ou o Codex da assinatura da pessoa (sem API no app)
// ou qualquer modelo dos provedores configurados (Configurações > Modelos e chaves). Grava em settings.json:
// chat_brain e, para modelos de API, models.strong (o que planeja e conversa).
import * as Menu from "@radix-ui/react-dropdown-menu";
import { useCallback, useEffect, useState } from "react";
import { Icon } from "../../components/ui";
import { cn } from "../../lib/cn";
import { core } from "../../lib/host";

type Brain = "app" | "claude" | "codex";
interface Provider { name: string; label: string; configured: boolean; example: string }
interface Catalog { catalog: Provider[]; models: { strong: { chosen: string; default: string } } }

// Modelos da Anthropic pela API (o /models dela pede chave; a lista fica aqui, curta)
const ANTHROPIC = ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"];

export function shortModel(id: string): string {
  const bare = id.includes(":") ? id.slice(id.indexOf(":") + 1) : id;
  return bare.length > 26 ? bare.slice(0, 25) + "…" : bare;
}

export function ModelPicker({ disabled }: { disabled?: boolean }) {
  const [brain, setBrain] = useState<Brain>("app");
  const [strong, setStrong] = useState("");
  const [providers, setProviders] = useState<Provider[]>([]);
  const [lists, setLists] = useState<Record<string, string[] | "loading" | string>>({});
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    void Promise.all([core().call("getSettings"), core().call("providerStatus")])
      .then(([settings, status]) => {
        const s = settings as { chat_brain?: Brain };
        const c = status as Catalog;
        setBrain(s.chat_brain ?? "app");
        setStrong(c.models?.strong?.chosen || c.models?.strong?.default || "");
        setProviders((c.catalog ?? []).filter((p) => p.configured));
        setLoaded(true);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  // Carrega ao montar (rótulo) e de novo a cada abertura (pode ter mudado em Configurações)
  useEffect(load, [load]);

  const fetchModels = (p: Provider) => {
    if (p.name === "anthropic" || lists[p.name]) return;
    setLists((l) => ({ ...l, [p.name]: "loading" }));
    core()
      .call("providerModels", p.name)
      .then((r) => {
        const v = r as { ok?: boolean; models?: string[]; error?: string };
        setLists((l) => ({ ...l, [p.name]: v.ok ? (v.models ?? []).slice(0, 40) : v.error || "Não listou." }));
      })
      .catch((e: Error) => setLists((l) => ({ ...l, [p.name]: e.message })));
  };

  const choose = (next: Brain, model?: string) => {
    setError("");
    const payload: Record<string, unknown> = { chat_brain: next };
    if (model) payload.models = { strong: model };
    core()
      .call("saveSettings", JSON.stringify(payload))
      .then((r) => {
        const v = r as { ok?: boolean };
        if (!v.ok) return setError("Não deu para trocar o modelo.");
        setBrain(next);
        if (model) setStrong(model);
      })
      .catch((e: Error) => setError(e.message));
  };

  const label = brain === "claude" ? "Claude" : brain === "codex" ? "Codex" : shortModel(strong) || "Modelo";
  const item = "flex h-8 cursor-default items-center gap-2 rounded-r2 px-2.5 text-[13px] text-fg outline-none data-[highlighted]:bg-row-hover";
  const check = (on: boolean) => <Icon name="check" size={13} className={cn("shrink-0", on ? "text-accent-ink" : "opacity-0")} />;
  const models = (p: Provider): string[] => {
    if (p.name === "anthropic") return ANTHROPIC;
    const list = lists[p.name];
    const base = [p.example, strong.startsWith(p.name + ":") ? strong : ""].filter(Boolean);
    return [...new Set([...base, ...(Array.isArray(list) ? list : [])])];
  };

  return (
    <Menu.Root onOpenChange={(open) => open && load()}>
      <Menu.Trigger asChild disabled={disabled}>
        <button type="button" aria-label={`Modelo da conversa: ${label}`} title="Escolher o modelo da conversa"
          className="press motion-fast inline-flex h-7 max-w-[180px] shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 text-sm text-fg-muted transition-colors hover:bg-hover hover:text-fg disabled:opacity-40">
          <Icon name={brain === "app" ? "sparkle" : "bolt"} size={13} className="text-accent-ink" />
          <span className="truncate">{label}</span>
          <Icon name="chevron-down" size={12} />
        </button>
      </Menu.Trigger>
      <Menu.Portal>
        <Menu.Content sideOffset={6} align="end" collisionPadding={12}
          className="animate-enter z-50 max-h-[min(70vh,520px)] w-72 overflow-y-auto rounded-r3 border border-edge bg-glass-hi p-1 shadow-[0_12px_32px_var(--shadow)] backdrop-blur-2xl">
          <Menu.Label className="px-2.5 pb-1 pt-1.5 text-[11px] uppercase tracking-[0.08em] text-fg-subtle">Sua assinatura · sem API</Menu.Label>
          <Menu.Item className={item} onSelect={() => choose("claude")}>{check(brain === "claude")} Claude <span className="ml-auto text-xs text-fg-subtle">conversa e planos</span></Menu.Item>
          <Menu.Item className={item} onSelect={() => choose("codex")}>{check(brain === "codex")} Codex <span className="ml-auto text-xs text-fg-subtle">conta ChatGPT</span></Menu.Item>
          {providers.map((p) => (
            <Menu.Group key={p.name}>
              <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
              <Menu.Label className="flex items-center px-2.5 pb-1 pt-1.5 text-[11px] uppercase tracking-[0.08em] text-fg-subtle">
                {p.label} · API
                {p.name !== "anthropic" && !lists[p.name] && (
                  <button type="button" className="ml-auto normal-case tracking-normal text-accent-ink hover:underline" onClick={() => fetchModels(p)}>ver todos</button>
                )}
                {lists[p.name] === "loading" && <span className="ml-auto normal-case tracking-normal">carregando…</span>}
              </Menu.Label>
              {typeof lists[p.name] === "string" && lists[p.name] !== "loading" && (
                <p className="px-2.5 pb-1 text-xs text-bad-ink">{lists[p.name] as string}</p>
              )}
              {models(p).map((m) => (
                <Menu.Item key={m} className={item} onSelect={() => choose("app", m)}>
                  {check(brain === "app" && strong === m)} <span className="truncate">{shortModel(m)}</span>
                </Menu.Item>
              ))}
            </Menu.Group>
          ))}
          {providers.length === 0 && loaded && (
            <p className="px-2.5 py-2 text-xs text-fg-muted">Nenhum provedor de API com chave. Adicione em Configurações › Modelos e chaves.</p>
          )}
          {error && <p role="alert" className="px-2.5 py-2 text-xs text-bad-ink">{error}</p>}
        </Menu.Content>
      </Menu.Portal>
    </Menu.Root>
  );
}
