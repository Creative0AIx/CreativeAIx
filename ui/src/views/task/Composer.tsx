import { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import * as Menu from "@radix-ui/react-dropdown-menu";
import { ModelPicker } from "./ModelPicker";
import { Hint, Icon, IconButton, TogglePill } from "../../components/ui";
import { cn } from "../../lib/cn";
import { useVoice } from "../../lib/stores";
import { core, inApp, pickFiles, pickFolder } from "../../lib/host";
import { parseSlash, SLASH_COMMANDS, slashMatches, toolName, type SlashTool } from "../../lib/slash";
import { AttachmentError, messageWithAttachments } from "../../lib/messageAttachments";
import { insertInComposer } from "../../lib/composerInsert";
import { useDictation } from "../../lib/useDictation";

// Editor da memoria dos agentes (o mesmo do Lab), carregado so quando a pessoa abre: nao pesa na conversa
const AgentMemoryDialog = lazy(() => import("../lab/AgentMemoryDialog"));

// Caixa de pedido. Enter envia, Shift+Enter quebra linha. Microfone grava e envia como mensagem de audio;
// "Conversa" deixa o microfone aberto. Simular e Relatorio vao junto do pedido.
//
// "/claude" e "/codex" chamam o Claude Code ou o Codex so para este pedido. Com a ferramenta escolhida, a
// bandeja de cima pede a pasta do projeto; sem ela, a bandeja de baixo mostra as ferramentas disponiveis.
// As bandejas deslizam por tras da caixa (referencia: o composer que troca a faixa de baixo pela de cima).

// Modo de aprovacao de efeitos sensiveis (config.yaml > execution.authorization), lido uma vez.
// So leitura de proposito: desligar a porta de aprovacao nao pode ser um clique na tela de conversa.
type AuthMode = "enforce" | "shadow" | "off";
let authOnce: Promise<AuthMode> | null = null;
const loadAuth = () =>
  (authOnce ??= core()
    .call("getSettings")
    .then((r) => ((r as { authorization?: AuthMode }).authorization ?? "enforce"))
    .catch(() => "enforce" as AuthMode));

const AUTH: Record<AuthMode, { icon: "hand" | "shield" | "eye"; label: string; hint: string; tone: string }> = {
  enforce: {
    icon: "hand",
    label: "Pede aprovação",
    hint: "Enviar, comprar, pagar, excluir ou publicar só acontece depois que você confirmar.",
    tone: "text-fg-muted hover:bg-hover hover:text-fg",
  },
  shadow: {
    icon: "eye",
    label: "Só registra efeitos",
    hint: "Modo de observação: efeitos sensíveis não pedem aprovação, só ficam registrados. Ajuste em config.yaml.",
    tone: "bg-warn/15 text-warn-ink",
  },
  off: {
    icon: "shield",
    label: "Acesso irrestrito",
    hint: "A porta de aprovação está desligada: o agente pode enviar, pagar ou excluir sem perguntar. Ajuste em config.yaml.",
    tone: "bg-bad/12 text-bad-ink",
  },
};

export interface ComposerOptions {
  dryRun: boolean;
  report: boolean;
  /** /claude ou /codex: vai à parte do texto (o pedido aparece como foi digitado). Sem pasta, a CLI planeja
   *  com os agentes do app; com pasta, trabalha no projeto. */
  tool?: SlashTool | null;
  folder?: string;
}

const baseName = (p: string) => p.replace(/[\\/]+$/, "").split(/[\\/]/).pop() || p;

export function Composer({
  running,
  compact,
  home,
  placeholder = "Descreva uma tarefa...",
  onSubmit,
  autoFocus,
  prefill,
}: {
  running: boolean;
  compact?: boolean;
  home?: boolean;
  placeholder?: string;
  onSubmit: (text: string, opts: ComposerOptions) => void | Promise<void>;
  autoFocus?: boolean;
  prefill?: { text: string; at: number } | null;
}) {
  const [text, setText] = useState("");
  const [dryRun, setDryRun] = useState(false);
  const [report, setReport] = useState(false);
  const [tool, setTool] = useState<SlashTool | null>(null);
  const [memoryOpen, setMemoryOpen] = useState(false);
  const [folder, setFolder] = useState("");
  const [menuIndex, setMenuIndex] = useState(0);
  const input = useRef<HTMLTextAreaElement>(null);
  const voice = useVoice();
  const recording = voice.state === "recording";
  const dictating = !!voice.dictation;
  const dictationNote = useDictation("principal");
  const [sending, setSending] = useState(false);
  const sendingRef = useRef(false);
  const [sendError, setSendError] = useState("");
  const [pauseNotice, setPauseNotice] = useState("");
  useEffect(() => { if (!running) setPauseNotice(""); }, [running]);
  const [recSeconds, setRecSeconds] = useState(0);
  const [attachments, setAttachments] = useState<string[]>([]);
  // Durante uma tarefa dá para falar (andamento, "para", uma pergunta), sem anexo nem ferramenta
  const canSend = !sending && text.trim().length > 0 && (!running || (!tool && attachments.length === 0));
  const [auth, setAuth] = useState<AuthMode | null>(null);
  const matches = useMemo(() => (tool ? [] : slashMatches(text)), [text, tool]);
  const menuOpen = matches.length > 0;

  useEffect(() => {
    if (!compact) void loadAuth().then(setAuth);
  }, [compact]);
  useEffect(() => setMenuIndex(0), [matches.length]);

  // Ctrl+V com o foco fora de um campo (acabou de abrir, clicou na conversa): o texto vai para o pedido
  useEffect(() => {
    const onPaste = (event: ClipboardEvent) => {
      const field = input.current;
      const target = event.target as HTMLElement | null;
      if (!field || event.defaultPrevented || getComputedStyle(field).visibility === "hidden"
          || target?.closest?.("input, textarea, [contenteditable], [role='dialog']")) return;
      const pasted = event.clipboardData?.getData("text/plain");
      if (pasted && insertInComposer(pasted, false, field)) event.preventDefault();
    };
    document.addEventListener("paste", onPaste);
    return () => document.removeEventListener("paste", onPaste);
  }, []);

  const addFiles = (paths: string[]) => {
    if (sendingRef.current) return;
    setAttachments((cur) => [...cur, ...paths.filter((p) => p && !cur.includes(p))].slice(-6));
    input.current?.focus();
  };

  useEffect(() => {
    if (prefill) {
      onText(prefill.text);
      input.current?.focus();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [prefill]);

  useEffect(() => {
    if (!recording) return;
    const t = setInterval(() => setRecSeconds(Math.floor((Date.now() - voice.recStartedAt) / 1000)), 250);
    return () => clearInterval(t);
  }, [recording, voice.recStartedAt]);

  // A caixa cresce com o texto (ate um limite)
  useEffect(() => {
    const el = input.current;
    if (!el) return;
    if (!text) {
      el.style.height = "";
      return;
    }
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`;
  }, [text]);

  /** Texto digitado: "/codex " no inicio vira a ficha da ferramenta e sai do texto. */
  function onText(value: string) {
    if (sendingRef.current) return;
    setSendError("");
    if (!text.trim() && value.trim()) void core().call("warmModel");     // o modelo local carrega enquanto se escreve
    const parsed = compact ? null : parseSlash(value);
    if (parsed && /\s/.test(value.slice(parsed.tool.length + 1, parsed.tool.length + 2))) {
      setTool(parsed.tool);
      setText(parsed.rest);
      return;
    }
    setText(value);
  }

  const chooseTool = (t: SlashTool) => {
    if (sendingRef.current) return;
    setTool(t);
    setText((cur) => (slashMatches(cur).length ? "" : cur));
    requestAnimationFrame(() => input.current?.focus());
  };

  const clearTool = () => {
    if (sendingRef.current) return;
    setTool(null);
    setFolder("");
    input.current?.focus();
  };

  const askFolder = async () => {
    if (sendingRef.current) return;
    const picked = await pickFolder().catch(() => "");
    if (picked) setFolder(picked);
    input.current?.focus();
  };

  const send = async () => {
    if (!canSend || sendingRef.current) return;
    sendingRef.current = true;
    setSending(true);
    setSendError("");
    try {
      if (running) {
        // Não passa por onSubmit: a tarefa que está na tela continua lá
        await core().call("executeTask", text.trim(), false, false);
        setText("");
        return;
      }
      const t = await messageWithAttachments(text.trim(), attachments,
        (paths) => core().call("attachFiles", JSON.stringify(paths)));
      await onSubmit(t, { dryRun, report, tool, folder: tool ? folder : "" });
      setAttachments([]);
      setText("");
      // A ferramenta vale só para este pedido; a pasta continua disponível para o próximo.
      setTool(null);
    } catch (error) {
      setSendError(error instanceof AttachmentError ? error.message : "Não foi possível enviar o pedido. Tente novamente.");
    } finally {
      sendingRef.current = false;
      setSending(false);
    }
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (menuOpen) {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        setMenuIndex((i) => (i + (e.key === "ArrowDown" ? 1 : matches.length - 1)) % matches.length);
        return;
      }
      if (e.key === "Enter" || e.key === "Tab") {
        e.preventDefault();
        const pick = matches[menuIndex] ?? matches[0];
        if (pick) chooseTool(pick.tool);
        return;
      }
      if (e.key === "Escape") {
        e.preventDefault();
        setText("");
        return;
      }
    }
    if (e.key === "Backspace" && tool && !text && e.currentTarget.selectionStart === 0) {
      e.preventDefault();
      clearTool();
      return;
    }
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void send();
    }
  };

  const a = auth ? AUTH[auth] : null;
  const full = !compact;

  // @container: os rotulos encolhem pela largura da propria caixa (com a barra lateral aberta a janela engana)
  return (
    <div className="@container relative" data-wallpaper-safe>
      {/* Bandeja de cima: pasta do projeto (so com /claude ou /codex) */}
      {full && (
        <div className="tray" data-open={!!tool} aria-hidden={!tool}>
          <div className="tray-inner">
            <div className="composer-tray -mb-5 flex h-[54px] items-start gap-2 rounded-t-composer px-4 pt-2.5 text-[13px]">
              <button
                type="button"
                tabIndex={tool ? 0 : -1}
                onClick={() => void askFolder()}
                className="press motion-fast flex min-w-0 items-center gap-2 rounded-full px-1.5 py-0.5 text-fg-muted transition-colors hover:text-fg"
              >
                <Icon name="folder" size={15} className="shrink-0 text-accent-ink" />
                <span className="truncate">{folder ? baseName(folder) : "Pasta do projeto (opcional)"}</span>
              </button>
              {folder ? (
                <>
                  <span className="hidden min-w-0 truncate text-xs leading-6 text-fg-subtle @lg:block" title={folder}>
                    {folder}
                  </span>
                  <button type="button" tabIndex={tool ? 0 : -1} aria-label="Tirar a pasta do projeto"
                    onClick={() => setFolder("")}
                    className="grid size-6 shrink-0 place-items-center rounded-full text-fg-subtle hover:bg-hover hover:text-fg">
                    <Icon name="x" size={12} />
                  </button>
                </>
              ) : (
                <span className="hidden truncate text-xs leading-6 text-fg-subtle @lg:block">
                  sem pasta, {tool ? toolName(tool) : "ele"} conversa e comanda os agentes do app
                </span>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Menu dos comandos com barra */}
      {menuOpen && (
        <ul role="listbox" aria-label="Comandos" className="animate-pop absolute inset-x-3 bottom-[calc(100%+8px)] z-30 rounded-r3 border border-hairline-hi bg-surface p-1.5 shadow-[0_18px_40px_var(--shadow)]">
          {matches.map((c, i) => (
            <li key={c.tool} role="option" aria-selected={i === menuIndex}>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onMouseEnter={() => setMenuIndex(i)}
                onClick={() => chooseTool(c.tool)}
                className={cn("motion-fast flex w-full items-center gap-3 rounded-r2 px-3 py-2 text-left transition-colors", i === menuIndex ? "bg-row-hover" : "hover:bg-hover")}
              >
                <span className="grid size-8 place-items-center rounded-r2 bg-chip text-accent-ink">
                  <Icon name={c.icon} size={15} />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block text-md font-medium text-fg">
                    {c.command} <span className="font-normal text-fg-muted">· {c.name}</span>
                  </span>
                  <span className="block truncate text-xs text-fg-muted">{c.hint}</span>
                </span>
                {i === menuIndex && <span className="text-xs text-fg-subtle">Enter</span>}
              </button>
            </li>
          ))}
        </ul>
      )}

      {/* A caixa */}
      <div
        className={cn(
          "composer surface-strong relative z-10 rounded-[22px]", home && "home-composer", compact && "composer-compact",
          "motion-normal transition-[border-color,box-shadow] focus-within:border-[color-mix(in_oklab,var(--accent)_45%,var(--edge))]",
        )}
      >
        {/* A caixa continua montada durante a gravação: o ditado entra onde estava o cursor */}
        {recording && (
          <div className="flex min-h-[40px] items-center gap-3 px-4 pt-1" role="status" aria-live="polite">
            <span className="size-2.5 animate-pulse rounded-full bg-bad" />
            <span className="text-md text-fg">{dictating ? "Ditando" : "Gravando"}… {recSeconds}s</span>
            {voice.device && <span className="max-w-[220px] truncate text-xs text-fg-subtle">{voice.device}</span>}
            <span aria-hidden className="h-1.5 flex-1 overflow-hidden rounded-full bg-chip">
              <span className="block h-full rounded-full bg-accent transition-[width] duration-100" style={{ width: `${Math.min(100, voice.level * 100)}%` }} />
            </span>
            <button type="button" onClick={() => void core().call("voiceRecordCancel")} className="text-sm text-fg-muted hover:text-fg">
              Cancelar
            </button>
          </div>
        )}
        <div className="composer-input-wrap items-start gap-2">
          {tool && (
            <span className="animate-pop mt-px inline-flex shrink-0 items-center gap-1 rounded-full bg-accent/14 py-0.5 pl-2 pr-1 text-[13px] font-medium text-accent-ink">
              <Icon name={tool === "claude" ? "bolt" : "terminal"} size={12} />/{tool}
              <button type="button" aria-label={`Tirar ${toolName(tool)}`} onClick={clearTool} className="grid size-4 place-items-center rounded-full hover:bg-hover">
                <Icon name="x" size={9} />
              </button>
            </span>
          )}
          <textarea
            className="composer-input"
            ref={input}
            rows={1}
            value={text}
            disabled={sending}
            autoFocus={autoFocus}
            onChange={(e) => onText(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder={
              voice.live
                ? "Conversa ao vivo: pode falar (ou digitar)..."
                : running
                  ? "Pergunte o andamento ou diga \"para\""
                : tool
                  ? folder
                    ? `O que o ${toolName(tool)} deve fazer no projeto?`
                    : `Pergunte ao ${toolName(tool)} ou peça uma tarefa`
                  : placeholder
            }
            aria-label="Pedido"
            aria-autocomplete="list"
            aria-expanded={menuOpen}
            aria-describedby="composer-keyboard-hint"
          />
        </div>
        {dictating && voice.state === "thinking" && <p role="status" className="px-4 pb-1 text-sm text-fg-muted">Transcrevendo…</p>}
        {dictationNote && !recording && <p role="status" className="px-4 pb-1 text-sm text-warn-ink">{dictationNote}</p>}
        {voice.error && <p className="px-4 pb-1 text-sm text-bad-ink">{voice.error}</p>}
        {running && pauseNotice && <p role="status" className="px-4 pb-1 text-sm text-fg-muted">{pauseNotice}</p>}
        {sendError && <p role="alert" className="px-4 pb-1 text-sm text-bad-ink">{sendError}</p>}
        {attachments.length > 0 && (
          <ul className="flex flex-wrap gap-1.5 px-3 pb-1" aria-label="Anexos">
            {attachments.map((f) => (
              <li key={f} className="animate-pop flex items-center gap-1.5 rounded-full bg-chip py-1 pl-2.5 pr-1 text-xs text-fg" title={f}>
                <Icon name="file" size={12} />
                <span className="max-w-[180px] truncate">{baseName(f)}</span>
                <button type="button" disabled={sending} aria-label={`Remover ${f}`} onClick={() => setAttachments((c) => c.filter((x) => x !== f))} className="grid size-5 place-items-center rounded-full hover:bg-hover">
                  <Icon name="x" size={10} />
                </button>
              </li>
            ))}
          </ul>
        )}
        {full && (dryRun || report) && <div className="flex flex-wrap gap-2 px-3 pb-1" aria-label="Opções do pedido">
          {dryRun && <TogglePill disabled={sending} checked onCheckedChange={setDryRun} icon="eye" aria-label="Simular">Simular</TogglePill>}
          {report && <TogglePill disabled={sending} checked onCheckedChange={setReport} icon="file-text" aria-label="Relatório">Relatório</TogglePill>}
        </div>}
        <div className="composer-toolbar">
          {full && <Menu.Root>
            <Menu.Trigger asChild>
              <IconButton icon="plus" label="Anexos e opções" flat disabled={sending} className="composer-tool" />
            </Menu.Trigger>
            <Menu.Portal><Menu.Content side="top" align="start" sideOffset={10} collisionPadding={12} className="composer-menu"
              onCloseAutoFocus={(e) => { if (tool) { e.preventDefault(); input.current?.focus(); } }}>
              <Menu.Label className="composer-menu-label">Pedido</Menu.Label>
              <Menu.Item disabled={!inApp} onSelect={() => void pickFiles().then(addFiles)} className="composer-menu-item">
                <Icon name="file" size={15} /> Anexar arquivos
              </Menu.Item>
              <Menu.CheckboxItem checked={dryRun} onCheckedChange={setDryRun} className="composer-menu-item">
                <Icon name="eye" size={15} /> Simular sem executar <Menu.ItemIndicator className="ml-auto"><Icon name="check" size={14} /></Menu.ItemIndicator>
              </Menu.CheckboxItem>
              <Menu.CheckboxItem checked={report} onCheckedChange={setReport} className="composer-menu-item">
                <Icon name="file-text" size={15} /> Gerar relatório <Menu.ItemIndicator className="ml-auto"><Icon name="check" size={14} /></Menu.ItemIndicator>
              </Menu.CheckboxItem>
              <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
              <Menu.Label className="composer-menu-label">Quem atende só este pedido</Menu.Label>
              {SLASH_COMMANDS.map((c) => (
                <Menu.Item key={c.tool} onSelect={() => chooseTool(c.tool)} className="composer-menu-item" title={c.hint}>
                  <Icon name={c.icon} size={15} /> {c.name} <span className="ml-auto text-xs text-fg-subtle">{c.command}</span>
                </Menu.Item>
              ))}
              <Menu.Separator className="mx-2 my-1 h-px bg-hairline" />
              <Menu.Item onSelect={() => setMemoryOpen(true)} className="composer-menu-item"><Icon name="brain" size={15} /> Memória do Maestro</Menu.Item>
            </Menu.Content></Menu.Portal>
          </Menu.Root>}
          {full && <ModelPicker disabled={sending || running} />}
          <span className="min-w-0 flex-1" />
          <TogglePill
            checked={voice.live}
            onCheckedChange={(on) => void core().call("setLiveConversation", on)}
            icon="messages"
            aria-label="Conversa por voz"
            title="Conversa por voz: microfone aberto, cada fala vira um pedido"
            className="composer-live shrink-0 whitespace-nowrap"
          >
            <span>Voz ao vivo</span>
          </TogglePill>
          {voice.queued > 0 && <span className="whitespace-nowrap text-xs text-fg-muted">{voice.queued} na fila</span>}
          <Hint text={voice.live ? "Desligue a Voz ao vivo para ditar" : "Ditar: o texto entra na caixa para você revisar"}>
            <IconButton
              icon="mic"
              label={recording ? (dictating ? "Concluir ditado" : "Enviar áudio") : "Ditar"}
              flat
              disabled={voice.live}
              onClick={() => void core().call("voiceDictateToggle", "principal")}
              className={cn("composer-tool", recording && "bg-bad/15 text-bad-ink hover:text-bad-ink")}
            />
          </Hint>
          {running && (
            <>
            <button type="button" className="composer-pause rounded-r2 px-2 py-1 text-xs text-fg-muted hover:bg-row-hover"
              title="Pausar uma sequência de arquivos após conferir a etapa atual"
              onClick={() => void core().call("pauseFileTask").then(ok => setPauseNotice(ok
                ? "Pausa solicitada. Após a confirmação, retome pelo Histórico."
                : "Pausa disponível durante sequências de arquivos com etapas pendentes."))
                .catch(() => setPauseNotice("Não foi possível solicitar a pausa."))}>
              Pausar
            </button>
            <IconButton icon="stop" label="Parar (Esc)" onClick={() => void core().call("forceStop")} className="bg-primary text-fg-inverse hover:bg-primary hover:text-fg-inverse" />
            </>
          )}
          {(!running || canSend) && (
            <button
              type="button"
              onClick={() => void send()}
              disabled={!canSend}
              aria-label={sending ? "Enviando pedido" : "Enviar pedido"}
              className="composer-send press motion-normal grid size-[34px] shrink-0 place-items-center rounded-full bg-primary text-fg-inverse transition-[opacity,transform] disabled:scale-95 disabled:opacity-30"
            >
              <Icon name="arrow-up" size={16} weight={2} />
            </button>
          )}
        </div>
      </div>

      <div className="composer-footer">
        {full && a && <Hint text={a.hint}><span tabIndex={0} className={cn("composer-authorization", a.tone)}><Icon name={a.icon} size={12} />{a.label}</span></Hint>}
        <span id="composer-keyboard-hint" className="composer-keyboard-hint">Enter envia <span aria-hidden>·</span> Shift+Enter quebra linha{full && <> <span aria-hidden>·</span> / chama Claude ou Codex</>}</span>
      </div>
      {memoryOpen && <Suspense fallback={null}><AgentMemoryDialog open={memoryOpen} onOpenChange={setMemoryOpen} /></Suspense>}
    </div>
  );
}
