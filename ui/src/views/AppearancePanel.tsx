import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Icon, Segmented } from "../components/ui";
import { LIVE_BLUR, photoPosition, type Appearance } from "../lib/appearance";
import { core, inQt, pickFiles, wallpaperUrl } from "../lib/host";
import { Switch } from "./Page";
import type { Harness } from "./HarnessView";

// Aparencia (Configuracoes): cada mudanca aparece na hora e e gravada em seguida, sem botao Salvar.
// A prévia completa vai para a janela antes da gravação. A fila grava a versão mais recente, uma de cada vez.

type Look = Appearance & { wallpaper?: string; dim?: number; [k: string]: unknown };
type Reply = { ok?: boolean; error?: string } & Record<string, unknown>;
const call = (p: Promise<unknown>) => p.then((r) => r as Reply).catch((e: Error) => ({ ok: false, error: e.message }) as Reply);

export const PALETTES: Array<[id: string, label: string]> = [
  ["abismo", "Abismo"], ["oceano", "Oceano"], ["gelo", "Gelo"], ["brisa", "Brisa"], ["nevoa", "Névoa"],
  ["menta", "Menta"], ["matcha", "Matcha"], ["floresta", "Floresta"], ["fosforo", "Fósforo"], ["areia", "Areia"],
  ["sepia", "Sépia"], ["aurora", "Aurora"], ["coral", "Coral"], ["crepusculo", "Crepúsculo"], ["seda", "Seda"],
  ["ameixa", "Ameixa"], ["lavanda", "Lavanda"], ["neon", "Neon"], ["aurora-boreal", "Aurora boreal"], ["grafite", "Grafite"],
];
export const ACCENTS: Array<[hex: string, name: string]> = [
  ["#16897E", "Verde-água"], ["#0EA5A4", "Turquesa"], ["#2F6FDB", "Azul"], ["#4F46E5", "Anil"], ["#7A4FD6", "Violeta"],
  ["#A855F7", "Roxo neon"], ["#C2417A", "Magenta"], ["#E11D48", "Carmim"], ["#D9622B", "Laranja"], ["#B45309", "Âmbar"],
  ["#3F8F3A", "Verde"], ["#22C55E", "Fósforo"], ["#64748B", "Grafite"],
];
interface Combo { id: string; name: string; note: string; mode: string; palette: string; accent: string }
/** Combinacoes prontas do modo Luz: paleta e destaque proprios, um clique, uma gravacao. */
export const COMBOS: Combo[] = [
  { id: "abismo", name: "Abismo", note: "O padrão: escuro e calmo", mode: "escuro", palette: "abismo", accent: "#16897E" },
  { id: "terminal", name: "Terminal", note: "Verde de fósforo sobre preto", mode: "escuro", palette: "fosforo", accent: "#22C55E" },
  { id: "synthwave", name: "Synthwave", note: "Luzes de néon e roxo", mode: "escuro", palette: "neon", accent: "#A855F7" },
  { id: "brisa", name: "Brisa", note: "Claro e azulado", mode: "claro", palette: "brisa", accent: "#2F6FDB" },
  { id: "grafite", name: "Grafite", note: "Neutro, sem distração", mode: "claro", palette: "grafite", accent: "#7A4FD6" },
];

const same = (a: unknown, b: unknown) => String(a ?? "").toUpperCase() === String(b ?? "").toUpperCase();

/** Os dois modos do fundo: uma foto, ou só as luzes da paleta. */
export type BackdropMode = "foto" | "luz";
export const backdropMode = (wallpaper: string): BackdropMode => (wallpaper ? "foto" : "luz");
const MODE_NOTE: Record<BackdropMode, string> = {
  foto: "Uma paisagem da galeria ou uma imagem sua. Você escolhe o enquadramento e o quanto ela escurece.",
  luz: "Só as luzes da paleta, sem imagem.",
};

/** O padrão da Aparência. As fotos importadas não são tocadas. */
export const DEFAULT_LOOK = {
  mode: "escuro", palette: "abismo", accent: "#16897E", wallpaper: "", ambient: 0.55, dim: 0.35,
  focus: { x: 0.5, y: 0.5 }, radius: "suave", blur: true, motion: true,
};

/** Grupo de opcoes com setas do teclado (um item focavel por vez), como um grupo de botoes de radio. */
function RadioGroup({ label, className, children }: { label: string; className?: string; children: React.ReactNode }) {
  return (
    <div role="radiogroup" aria-label={label} className={className}
      onKeyDown={(event) => {
        const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
        if (!step) return;
        const items = [...event.currentTarget.querySelectorAll<HTMLElement>('[role="radio"]')];
        const index = items.indexOf(document.activeElement as HTMLElement);
        if (index < 0) return;
        event.preventDefault();
        const next = items[(index + step + items.length) % items.length]!;
        next.focus();
        next.click();
      }}>
      {children}
    </div>
  );
}

function Section({ title, note, children }: { title: string; note?: string; children: React.ReactNode }) {
  return (
    <section className="look-section">
      <header><h3>{title}</h3>{note && <p>{note}</p>}</header>
      {children}
    </section>
  );
}

export function AppearancePanel({ harness, writable, onPreview, onSaved }: {
  harness: Harness;
  writable: boolean;
  onPreview: (look: Look | null) => void;
  /** a gravacao mais recente terminou (o app aplica a aparencia e o papel de parede) */
  onSaved: (h: Harness) => void;
}) {
  const [look, setLook] = useState<Look>(() => ({ ...(harness.appearance as Look) }));
  const lookRef = useRef(look);
  const base = useRef(harness);
  useEffect(() => { base.current = harness; }, [harness]);
  const [error, setError] = useState("");
  const [status, setStatus] = useState<"" | "saving" | "saved">("");

  // Fila de gravacao: so a versao mais recente vai para o nucleo, uma por vez
  const queue = useRef<{ inflight: boolean; next: Look | null; timer: number }>({ inflight: false, next: null, timer: 0 });
  const flush = useCallback(async () => {
    const q = queue.current;
    if (q.inflight || !q.next) return;
    const appearance = q.next;
    q.next = null;
    q.inflight = true;
    setStatus("saving");
    try {
      const r = await call(core().call("harnessPatch", JSON.stringify({ appearance }), "Aparência"));
      if (r.ok) base.current = r.harness as Harness;
      if (q.next) return;                       // uma resposta antiga não deve substituir a prévia mais recente
      if (!r.ok) {
        setError(r.error || "Não deu para salvar a aparência.");
        lookRef.current = base.current.appearance;
        setLook(lookRef.current);
        setStatus("");
      } else {
        setError("");
        setStatus("saved");
      }
      onSaved(base.current);
      onPreview(null);
    } finally {
      q.inflight = false;
      if (q.next) void flush();
    }
  }, [onPreview, onSaved]);
  useEffect(() => () => {
    window.clearTimeout(queue.current.timer);
    void flush();
  }, [flush]);

  /** Muda uma ou mais opcoes: aparece na hora; grava em seguida (sliders esperam um pouco o fim do arraste). */
  const change = useCallback((patch: Partial<Look>, wait = 0) => {
    if (!writable) return;
    const next = { ...lookRef.current, ...patch };
    lookRef.current = next;
    setLook(next);
    onPreview(next);
    queue.current.next = next;
    window.clearTimeout(queue.current.timer);
    queue.current.timer = window.setTimeout(() => void flush(), wait);
  }, [flush, onPreview, writable]);

  // O estado de quando a tela abriu, para desfazer tudo de uma vez
  const opened = useRef<Look>({ ...(harness.appearance as Look) });
  const mode = String(look.mode ?? "escuro");
  const wallpaper = String(look.wallpaper ?? "");
  const customAccent = !ACCENTS.some(([hex]) => same(hex, look.accent));

  return (
    <div className="look-panel" aria-disabled={!writable || undefined}>
      <div className="look-status" role="status" aria-live="polite">
        {error ? <span className="text-bad-ink">{error}</span>
          : status === "saving" ? <><span className="look-dot" data-busy /> Salvando…</>
          : status === "saved" ? <><Icon name="check" size={14} /> Salvo. A versão anterior fica em Versões.</>
          : "Tudo aqui muda na hora e fica salvo sozinho."}
      </div>

      <AppearancePreview wallpaper={wallpaper} focus={look.focus}
        onFocusPick={wallpaper ? (focus) => change({ focus }) : undefined} />

      <Backdrops look={look} change={change} />

      <Section title="Tema">
        <Segmented label="Tema" value={mode as "escuro" | "claro"} onValueChange={(v) => change({ mode: v })}
          options={[{ value: "escuro", label: "Escuro" }, { value: "claro", label: "Claro" }]} />
      </Section>

      <Section title="Paleta" note="As cores de fundo e das luzes. Use as setas para percorrer.">
        <RadioGroup label="Paleta" className="look-palettes">
          {PALETTES.map(([id, label]) => {
            const on = same(look.palette, id);
            return (
              <button key={id} type="button" role="radio" aria-checked={on} tabIndex={on ? 0 : -1} className="look-palette"
                onClick={() => change({ palette: id })}>
                <span className="look-swatch" data-theme={mode} data-palette={id}><i /><i /><i /><i /></span>
                <span>{label}</span>
                {on && <Icon name="check" size={13} className="look-check" />}
              </button>
            );
          })}
        </RadioGroup>
      </Section>

      <Section title="Destaque" note="A cor de botões, seleções e foco.">
        <div className="look-accents">
          <RadioGroup label="Cor de destaque" className="contents">
            {ACCENTS.map(([hex, name]) => {
              const on = same(look.accent, hex);
              return (
                <button key={hex} type="button" role="radio" aria-checked={on} tabIndex={on || (customAccent && hex === ACCENTS[0]![0]) ? 0 : -1}
                  aria-label={name} title={name} className="look-accent" style={{ background: hex }} onClick={() => change({ accent: hex })}>
                  {on && <Icon name="check" size={14} />}
                </button>
              );
            })}
          </RadioGroup>
          <label className="look-accent look-accent-custom" data-on={customAccent || undefined} title="Escolher outra cor"
            style={customAccent ? { background: String(look.accent) } : undefined}>
            <input type="color" aria-label="Escolher outra cor de destaque" value={String(look.accent ?? "#16897E").toLowerCase()}
              onChange={(e) => change({ accent: e.target.value.toUpperCase() }, 250)} />
            {customAccent ? <Icon name="check" size={14} /> : <Icon name="plus" size={14} />}
          </label>
          <code className="look-hex">{String(look.accent ?? "").toUpperCase()}</code>
        </div>
      </Section>

      <Section title="Vidro e movimento">
        <div className="look-toggles">
          <div className="look-toggle">
            <span><strong>Desfoque</strong><small>{LIVE_BLUR
              ? "Barra lateral, painéis e a caixa de conversa viram vidro fosco sobre o fundo."
              : "Desligado no app: com o vidro fosco a barra lateral piscava ao trocar de seção. Os painéis ficam sólidos."}</small></span>
            {LIVE_BLUR && <Switch label="Vidro com desfoque" checked={look.blur !== false} onChange={(v) => change({ blur: v })} />}
          </div>
          <div className="look-toggle">
            <span><strong>Movimento</strong><small>Transições e animações. Desligado, tudo muda sem animar.</small></span>
            <Switch label="Movimento" checked={look.motion !== false} onChange={(v) => change({ motion: v })} />
          </div>
          <div className="look-toggle">
            <span><strong>Cantos</strong><small>Arredondamento de painéis e botões.</small></span>
            <Segmented label="Cantos" value={String(look.radius ?? "suave") as "suave" | "reto" | "redondo"} onValueChange={(v) => change({ radius: v })}
              options={[{ value: "reto", label: "Reto" }, { value: "suave", label: "Suave" }, { value: "redondo", label: "Redondo" }]} />
          </div>
        </div>
      </Section>

      <div className="look-restore">
        <Button size="compact" variant="ghost" icon="undo" onClick={() => change({ ...opened.current })}>Voltar ao que estava</Button>
        <Button size="compact" variant="ghost" onClick={() => change({ ...DEFAULT_LOOK })}>Restaurar o padrão</Button>
      </div>
    </div>
  );
}

interface Photo { id: string; title: string; author?: string; license?: string }
type Change = (patch: Partial<Look>, wait?: number) => void;

function ComboGrid({ look, change }: { look: Look; change: Change }) {
  return (
    <RadioGroup label="Combinações prontas" className="look-combos">
      {COMBOS.map((combo, index) => {
        const on = same(look.palette, combo.palette) && same(look.mode, combo.mode) && same(look.accent, combo.accent) && !look.wallpaper;
        return (
          <button key={combo.id} type="button" role="radio" aria-checked={on} tabIndex={on || index === 0 ? 0 : -1} className="look-combo"
            onClick={() => change({ mode: combo.mode, palette: combo.palette, accent: combo.accent, wallpaper: "" })}>
            <span className="look-combo-art" data-theme={combo.mode} data-palette={combo.palette} style={{ "--accent": combo.accent } as React.CSSProperties}>
              <span className="look-lights" />
              <i />
            </span>
            <span className="look-combo-text"><strong>{combo.name}</strong><small>{combo.note}</small></span>
            {on && <Icon name="check" size={14} className="look-check" />}
          </button>
        );
      })}
    </RadioGroup>
  );
}

function Range({ label, value, min, max, step, onChange }: { label: string; value: number; min: number; max: number; step: number; onChange: (v: number) => void }) {
  return (
    <label className="look-slider">
      <span>{label}</span>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} aria-label={label} />
      <output>{Math.round(value * 100)}%</output>
    </label>
  );
}

/** Fundo em dois modos. Cada um mostra só o que é dele; trocar de modo e voltar recupera a última foto. */
function Backdrops({ look, change }: { look: Look; change: Change }) {
  const current = String(look.wallpaper ?? "");
  const mode = backdropMode(current);
  const [shown, setShown] = useState<BackdropMode>(mode);
  useEffect(() => setShown(mode), [mode]);
  const lastPhoto = useRef("");
  if (current) lastPhoto.current = current;

  const [photos, setPhotos] = useState<Photo[]>([]);
  const [error, setError] = useState("");
  const [confirming, setConfirming] = useState("");
  const load = useCallback(() => {
    if (inQt) void call(core().call("wallpapersList")).then((r) => r.ok && setPhotos((r.items as Photo[]) ?? []));
  }, []);
  useEffect(load, [load]);

  const importPhoto = async () => {
    const [path] = await pickFiles();
    if (!path) return;
    const r = await call(core().call("wallpaperImport", path));
    if (!r.ok) return setError(r.error || "Não deu para importar.");
    setError("");
    load();
    const item = r.item as Photo | undefined;
    if (item?.id) change({ wallpaper: item.id, focus: { x: 0.5, y: 0.5 } });
  };
  const removePhoto = async (id: string) => {
    const r = await call(core().call("wallpaperRemove", id));
    setConfirming("");
    if (!r.ok || !r.removed) return setError(r.error || "Não deu para remover.");
    setError("");
    lastPhoto.current = "";
    change({ wallpaper: "" });
    load();
  };

  const pickMode = (next: BackdropMode) => {
    setShown(next);
    if (next === mode) return;
    if (next === "luz") change({ wallpaper: "" });
    else if (lastPhoto.current || photos[0]) change({ wallpaper: lastPhoto.current || photos[0]!.id });
  };
  const focus = { x: Number((look.focus as { x?: number } | undefined)?.x ?? 0.5), y: Number((look.focus as { y?: number } | undefined)?.y ?? 0.5) };

  return (
    <Section title="Fundo" note={MODE_NOTE[shown]}>
      <div className="look-backdrop-studio">
        <Segmented label="Modo do fundo" value={shown} onValueChange={pickMode}
          options={[{ value: "foto", label: "Foto" }, { value: "luz", label: "Luz" }]} />

        {shown === "luz" && <>
          <ComboGrid look={look} change={change} />
          <div className="look-sliders">
            <Range label="Intensidade das luzes" min={0} max={1} step={0.05} value={Number(look.ambient ?? 0.55)} onChange={(v) => change({ ambient: v }, 300)} />
          </div>
        </>}

        {shown === "foto" && <>
          {photos.length ? (
            <RadioGroup label="Foto" className="look-backdrops">
              {photos.map((photo, index) => {
                const on = photo.id === current;
                const url = wallpaperUrl(photo.id, true);
                return (
                  <button key={photo.id} type="button" role="radio" aria-checked={on} tabIndex={on || (mode !== "foto" && index === 0) ? 0 : -1}
                    className="look-backdrop" onClick={() => change({ wallpaper: photo.id, focus: { x: 0.5, y: 0.5 } })}>
                    <span className="look-backdrop-art">{url && <img src={url} alt="" decoding="async" loading="lazy" />}</span>
                    <span className="look-backdrop-text"><strong>{photo.title}</strong><small>{photo.author || "Sua imagem"}</small></span>
                    {on && <Icon name="check" size={14} className="look-check" />}
                  </button>
                );
              })}
            </RadioGroup>
          ) : <p className="text-sm text-fg-muted">{inQt ? "Nenhuma foto ainda. Importe uma imagem PNG, JPG ou WebP." : "As fotos ficam disponíveis no aplicativo."}</p>}
          {inQt && <div className="flex flex-wrap items-center gap-3">
            <Button size="compact" icon="image" onClick={() => void importPhoto()}>Importar foto</Button>
            {current.startsWith("personal:") && (confirming === current ? <>
              <Button size="compact" variant="danger" onClick={() => void removePhoto(current)}>Confirmar remoção</Button>
              <Button size="compact" variant="ghost" onClick={() => setConfirming("")}>Manter</Button>
              <small className="text-fg-muted">Apaga só a cópia guardada no app; o arquivo original continua onde está.</small>
            </> : <Button size="compact" variant="ghost" onClick={() => setConfirming(current)}>Remover esta foto</Button>)}
            {error && <span className="text-sm text-bad-ink" role="alert">{error}</span>}
          </div>}
          {mode === "foto" && <div className="look-sliders">
            <Range label="Enquadrar na horizontal" min={0} max={1} step={0.05} value={focus.x} onChange={(v) => change({ focus: { ...focus, x: v } }, 200)} />
            <Range label="Enquadrar na vertical" min={0} max={1} step={0.05} value={focus.y} onChange={(v) => change({ focus: { ...focus, y: v } }, 200)} />
            <Range label="Escurecer o fundo" min={0.15} max={0.85} step={0.05} value={Number(look.dim ?? 0.35)} onChange={(v) => change({ dim: v }, 300)} />
          </div>}
        </>}
      </div>
    </Section>
  );
}

/** Previa ao vivo no alto da secao: uma janela em miniatura com as cores e o fundo atuais. Numa foto, clicar
 *  escolhe o ponto que fica visivel (os controles de enquadramento fazem o mesmo pelo teclado). */
export function AppearancePreview({ wallpaper, focus, onFocusPick }: {
  wallpaper: string; focus?: unknown; onFocusPick?: (focus: { x: number; y: number }) => void;
}) {
  const url = wallpaperUrl(wallpaper);
  return (
    <div className="look-preview" aria-hidden data-pick={onFocusPick ? "true" : undefined}
      onClick={onFocusPick ? (e) => {
        const box = e.currentTarget.getBoundingClientRect();
        const at = (value: number) => Math.round(Math.max(0, Math.min(1, value)) * 100) / 100;
        onFocusPick({ x: at((e.clientX - box.left) / box.width), y: at((e.clientY - box.top) / box.height) });
      } : undefined}>
      <div className="look-preview-bg">
        {url ? <img src={url} alt="" style={{ objectPosition: photoPosition(focus as Appearance["focus"]) }} /> : <span className="look-lights" />}
      </div>
      <div className="look-preview-side"><i /><i /><i /><i /></div>
      <div className="look-preview-main">
        <span className="look-preview-bubble">Abra o site do projeto no navegador</span>
        <span className="look-preview-answer">Pronto! Abri o index.html.</span>
        <span className="look-preview-composer"><em>Escreva um pedido…</em><b /></span>
      </div>
    </div>
  );
}
