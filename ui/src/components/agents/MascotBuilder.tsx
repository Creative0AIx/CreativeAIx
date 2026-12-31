import { Fragment, useEffect, useState, type CSSProperties, type ReactNode } from "react";
import { getAgentColorPreset, mascotTint, type AgentColorId } from "../../lib/agentCustomization";
import { CLOTH, FRAME } from "../../lib/m3d/scene";
import type { Focus } from "../../lib/m3d/renderer";
import { DEFAULT_MASCOT, MASCOT_PARTS, serializeMascot, type MascotPartKey, type MascotSpec } from "../../lib/mascot";
import { onRadioKeys } from "../../lib/radioKeys";
import { ColorPicker } from "./ColorPicker";
import { MascotThumb, warmMascotThumbs } from "./MascotThumb";

/** Peças que são só uma cor: aparecem como bolinhas. */
const SWATCHES: Partial<Record<MascotPartKey, Readonly<Record<string, string>>>> = {
  eyes: { azul: "radial-gradient(circle, #05070c 30%, #1c7fe0 34% 62%, #0c3f86 72%)", verde: "radial-gradient(circle, #05070c 30%, #4f9c3a 34% 62%, #1f4d18 72%)",
    castanho: "radial-gradient(circle, #05070c 30%, #9a6230 34% 62%, #4b2a10 72%)", cinza: "radial-gradient(circle, #05070c 30%, #7f8a9c 34% 62%, #39424f 72%)" },
  hatColor: CLOTH,
  frame: { ...FRAME, tartaruga: "linear-gradient(135deg, #7a4320 20%, #d08a3c 48%, #4a2612 78%)" },
  lens: { clara: "linear-gradient(135deg, #ffffff66, #a9c4e022)", fume: "#1b1d23", azul: "#6fb0ee",
    vermelha: "linear-gradient(160deg, #ffb02e, #e8401f 55%, #5a1420)", espelhada: "linear-gradient(150deg, #f4f7fb, #7f8da3 50%, #dfe6ef)" },
};

/** Listas longas, separadas pelo que a pessoa procura; as outras peças aparecem numa grade só.
 *  Toda opção da peça precisa estar num grupo, senão ninguém a encontra (agentProfiles.test.tsx confere). */
export const SETS: Partial<Record<MascotPartKey, ReadonlyArray<readonly [label: string, ids: readonly string[]]>>> = {
  glasses: [["Do dia a dia", ["nenhum", "quadrado", "fino", "redondo", "oval", "retro", "monoculo"]],
    ["Divertidos", ["esportivo", "pixel", "estrela", "coracao"]]],
  hat: [["Bonés e gorros", ["nenhum", "bone", "virado", "viseira", "gorro", "touca", "bandana"]],
    ["Chapéus", ["fedora", "cowboy", "bucket", "boina", "formatura", "mago", "coroa"]],
    ["Cabelo e enfeites", ["topete", "fones", "flores", "hibisco", "palmeira", "antena", "astronauta"]]],
  outfit: [["Clássicas", ["nenhum", "gravata", "borboleta", "terno", "cachecol", "capa", "medalha"]],
    ["Praia e rua", ["moletom", "corrente", "conchas", "havaiano", "pochete"]]],
  accessory: [["Trabalho", ["nenhum", "lapis", "livro", "notebook", "tablet", "mesa", "grafico"]],
    ["Ideias", ["lupa", "paleta", "lampada", "blocos", "foguete", "balao", "cafe"]],
    ["Praia e rua", ["prancha", "skate", "violao", "radio", "fita", "spray", "coco"]]],
};

const GROUPS: ReadonlyArray<{ id: string; label: string; parts: readonly MascotPartKey[] }> = [
  { id: "corpo", label: "Corpo", parts: ["shape", "body"] },
  { id: "rosto", label: "Rosto", parts: ["eyes", "look", "brows", "mouth", "face"] },
  { id: "oculos", label: "Óculos", parts: ["glasses", "frame", "lens"] },
  { id: "cabeca", label: "Cabeça", parts: ["hat", "hatColor"] },
  { id: "roupa", label: "Roupa", parts: ["outfit"] },
  { id: "objetos", label: "Objetos", parts: ["accessory", "pet"] },
];
const TILE_PX = 72;
/** Peças com duas ou três opções: miniaturas grandes, lado a lado. */
const WIDE: readonly MascotPartKey[] = ["shape", "body"];
const ZOOM: Partial<Record<MascotPartKey, Focus>> = { look: "rosto", brows: "rosto", mouth: "rosto", face: "rosto", glasses: "rosto", outfit: "roupa" };

const HATS_WITHOUT_COLOR = ["nenhum", "astronauta", "flores", "coroa"];
/** Por que uma cor não muda nada agora. A linha continua no lugar, apagada: sumir com ela mexeria no resto da tela. */
function idle(key: MascotPartKey, spec: MascotSpec): string {
  if (key === "hatColor" && HATS_WITHOUT_COLOR.includes(spec.hat)) return spec.hat === "nenhum" ? "Escolha algo para a cabeça" : "Esta peça tem cor própria";
  if ((key === "frame" || key === "lens") && spec.glasses === "nenhum") return "Escolha um modelo de óculos";
  return key === "lens" && spec.glasses === "pixel" ? "O modelo Pixel usa a própria tela" : "";
}

/** A peça em questão sobre um rosto neutro, com o formato e as cores da pessoa. Olhar, sobrancelha e boca escolhidos
 *  ficam de fora: senão trocar um deles redesenhava as miniaturas de todas as outras peças. */
export function sample(spec: MascotSpec, key: MascotPartKey, id: string): MascotSpec {
  return { ...DEFAULT_MASCOT, shape: spec.shape, body: spec.body, eyes: spec.eyes, frame: spec.frame, lens: spec.lens, hatColor: spec.hatColor,
    glasses: "nenhum", brows: "nenhuma", [key]: id };
}

function PartHeader({ title, value }: { title: string; value?: string }) {
  return (
    <div className="cx-part__head">
      <span className="font-medium text-fg">{title}</span>
      {value && <span className="text-fg-muted">{value}</span>}
    </div>
  );
}

function PartOptions({ part: key, spec, color, onChange }: {
  part: MascotPartKey;
  spec: MascotSpec;
  color: AgentColorId;
  onChange: (next: string) => void;
}) {
  const part = MASCOT_PARTS.find((p) => p.key === key)!;
  const options = part.options as ReadonlyArray<readonly [string, string]>;
  const swatches = SWATCHES[key];
  const current = spec[key], off = idle(key, spec);
  const button = (id: string) => {
    const label = options.find((o) => o[0] === id)![1];
    const checked = current === id;
    const common = { type: "button", role: "radio", "aria-checked": checked, tabIndex: checked ? 0 : -1, disabled: Boolean(off),
      onClick: () => onChange(serializeMascot({ ...spec, [key]: id })) } as const;
    if (swatches) return (
      <button key={id} {...common} aria-label={label} title={label} className="cx-grok-swatch"
        style={{ "--swatch-hex": "var(--text-primary)", background: swatches[id] } as CSSProperties} />
    );
    const look = sample(spec, key, id);
    return (
      <button key={id} {...common} className="cx-mascot-tile">
        <span className="cx-mascot-tile__art"><MascotThumb spec={look} tint={mascotTint(color)} px={TILE_PX} focus={ZOOM[key]} /></span>
        <span className="cx-mascot-tile__label">{label}</span>
      </button>
    );
  };
  return (
    <div className="cx-part" data-off={off ? "" : undefined}>
      <PartHeader title={part.label} value={off || options.find(([id]) => id === current)?.[1]} />
      <div role="radiogroup" aria-label={part.label} onKeyDown={onRadioKeys}
        className={swatches ? "cx-grok-swatches" : WIDE.includes(key) ? "cx-mascot-grid cx-mascot-grid--shapes" : "cx-mascot-grid"}>
        {SETS[key] ? SETS[key]!.map(([label, ids]) => [
          <span key={label} className="cx-mascot-grid__label">{label}</span>, ...ids.map(button),
        ]) : options.map(([id]) => button(id))}
      </div>
    </div>
  );
}

/** Escolha peça por peça: um grupo de cada vez, com a peça desenhada em vez de só o nome. */
export function MascotBuilder({ spec, color, onChange, onColor, colorNote }: {
  spec: MascotSpec;
  color: AgentColorId;
  onChange: (next: string) => void;
  onColor: (color: AgentColorId) => void;
  /** O que mais dá para fazer com a cor (por exemplo, usá-la nos outros agentes). */
  colorNote?: ReactNode;
}) {
  const [group, setGroup] = useState(GROUPS[0]!);
  // as outras abas são desenhadas nas folgas, depois que a escolha assenta: trocar de aba não mostra quadrados vazios
  const chosen = serializeMascot(spec);
  useEffect(() => {
    let stop = () => {};
    const wait = window.setTimeout(() => {
      const tint = mascotTint(color);
      stop = warmMascotThumbs(GROUPS.flatMap((g) => g.parts).filter((key) => !SWATCHES[key]).flatMap((key) =>
        MASCOT_PARTS.find((p) => p.key === key)!.options.map(([id]) => ({ spec: sample(spec, key, id), tint, px: TILE_PX, focus: ZOOM[key] }))));
    }, 400);
    return () => { window.clearTimeout(wait); stop(); };
  }, [chosen, color]);
  return (
    <>
      <div role="radiogroup" aria-label="Parte do mascote" className="cx-mascot-groups" onKeyDown={onRadioKeys}>
        {GROUPS.map((g) => (
          <button key={g.id} type="button" role="radio" aria-checked={g === group} tabIndex={g === group ? 0 : -1}
            onClick={() => setGroup(g)}>{g.label}</button>
        ))}
      </div>
      {/* a chave volta a rolagem ao topo quando a parte muda */}
      <div key={group.id} className="cx-picker__body">
        {group.parts.map((key) => (
          <Fragment key={key}>
            <PartOptions part={key} spec={spec} color={color} onChange={onChange} />
            {key === "shape" && (
              <div className="cx-part">
                <PartHeader title="Cor" value={getAgentColorPreset(color).label} />
                <ColorPicker value={color} onChange={onColor} note={colorNote} />
              </div>
            )}
          </Fragment>
        ))}
      </div>
    </>
  );
}
