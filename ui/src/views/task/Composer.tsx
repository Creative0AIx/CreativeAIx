import { lazy, Suspense, useEffect, useRef, useState } from "react";
import * as Menu from "@radix-ui/react-dropdown-menu";
import { ModelPicker } from "./ModelPicker";
import { Hint, Icon, IconButton, TogglePill } from "../../components/ui";
import { cn } from "../../lib/cn";
import { useVoice } from "../../lib/stores";
import { core, inApp, pickFiles } from "../../lib/host";
import { AttachmentError, messageWithAttachments } from "../../lib/messageAttachments";

// Editor da memoria dos agentes (o mesmo do Lab), carregado so quando a pessoa abre: nao pesa na conversa
const AgentMemoryDialog = lazy(() => import("../lab/AgentMemoryDialog"));

// Caixa de pedido. Enter envia, Shift+Enter quebra linha. Microfone grava e envia como mensagem de audio;
// "Conversa" deixa o microfone aberto. Simular e Relatorio vao junto do pedido.
//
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
  const [memoryOpen, setMemoryOpen] = useState(false);
  const input = useRef<HTMLTextAreaElement>(null);
  const voice = useVoice();
  const recording = voice.state === "recording";
  const [sending, setSending] = useState(false);
  const sendingRef = useRef(false);
  const [sendError, setSendError] = useState("");
  const [pauseNotice, setPauseNotice] = useState("");
  useEffect(() => { if (!running) setPauseNotice(""); }, [running]);
  const canSend = !running && !sending && text.trim().length > 0;
  const [recSeconds, setRecSeconds] = useState(0);
  const [attachments, setAttachments] = useState<string[]>([]);
  const [auth, setAuth] = useState<AuthMode | null>(null);

  useEffect(() => {
    if (!compact) void loadAuth().then(setAuth);
  }, [compact]);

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

  function onText(value: string) {
    if (sendingRef.current) return;
    setSendError("");
    setText(value);
  }

  const send = async () => {
    if (!canSend || sendingRef.current) return;
    sendingRef.current = true;
    setSending(true);
    setSendError("");
    try {
      const t = await messageWithAttachments(text.trim(), attachments,
        (paths) => core().call("attachFiles", JSON.stringify(paths)));
      await onSubmit(t, { dryRun, report });
      setAttachments([]);
      setText("");
    } catch (error) {
      setSendError(error instanceof AttachmentError ? error.message : "Não foi possível enviar o pedido. Tente novamente.");
    } finally {
      sendingRef.current = false;
      setSending(false);
    }
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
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

      {/* A caixa */}
      <div
        className={cn(
          "composer surface-strong relative z-10 rounded-[22px]", home && "home-composer", compact && "composer-compact",
          "motion-normal transition-[border-color,box-shadow] focus-within:border-[color-mix(in_oklab,var(--accent)_45%,var(--edge))]",
        )}
      >
        {recording ? (
          <div className="flex min-h-[52px] items-center gap-3 px-4" role="status" aria-live="polite">
            <span className="size-2.5 animate-pulse rounded-full bg-bad" />
            <span className="text-md text-fg">Gravando… {recSeconds}s</span>
            <span aria-hidden className="h-1.5 flex-1 overflow-hidden rounded-full bg-chip">
              <span className="block h-full rounded-full bg-accent transition-[width] duration-100" style={{ width: `${Math.min(100, voice.level * 100)}%` }} />
            </span>
            <button type="button" onClick={() => void core().call("voiceRecordCancel")} className="text-sm text-fg-muted hover:text-fg">
              Cancelar
            </button>
          </div>
        ) : (
          <div className="composer-input-wrap">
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
                    : placeholder
              }
              aria-label="Pedido"
              aria-describedby="composer-keyboard-hint"
            />
          </div>
        )}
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
            <Menu.Portal><Menu.Content side="top" align="start" sideOffset={10} collisionPadding={12} className="composer-menu">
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
              <Menu.Item onSelect={() => setMemoryOpen(true)} className="composer-menu-item"><Icon name="brain" size={15} /> Memória dos agentes</Menu.Item>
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
          <Hint text={voice.hotkey ? `Gravar voz (${voice.hotkey})` : "Gravar voz"}>
            <IconButton
              icon="mic"
              label={recording ? "Enviar áudio" : "Gravar voz"}
              flat
              onClick={() => void core().call("voiceRecordToggle")}
              className={cn("composer-tool", recording && "bg-bad/15 text-bad-ink hover:text-bad-ink")}
            />
          </Hint>
          {running ? (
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
          ) : (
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
        <span id="composer-keyboard-hint" className="composer-keyboard-hint">Enter envia <span aria-hidden>·</span> Shift+Enter quebra linha</span>
      </div>
      {memoryOpen && <Suspense fallback={null}><AgentMemoryDialog open={memoryOpen} onOpenChange={setMemoryOpen} /></Suspense>}
    </div>
  );
}
