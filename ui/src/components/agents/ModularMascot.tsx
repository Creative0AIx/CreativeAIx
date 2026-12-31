import { memo, type ReactNode } from "react";
import { CLOTH, FRAME, hex as rgb, luminance, partner } from "../../lib/m3d/scene";
import { silhouette } from "../../lib/m3d/shape";
import type { MascotSpec } from "../../lib/mascot";

// Mascote montável: camadas SVG com sombreado, na ordem em que são desenhadas
// (sombra, fundo, corpo, roupa, rosto, óculos, cabeça, acessório da frente).

// peças novas com um parente próximo no desenho antigo; as demais só existem em 3D
const ALIKE: Record<string, string> = { virado: "bone", touca: "gorro", bucket: "fedora", retro: "quadrado", oval: "redondo" };
const TOYS = ["vinil", "listras", "xadrez", "tiedye", "fosco"];
const IRIS: Record<string, string> = { azul: "#2f74d0", verde: "#2f9a5f", castanho: "#8a5a2b", cinza: "#6d7480" };

/** Mistura duas cores #rrggbb; t = 0 devolve a primeira. */
export function mix(a: string, b: string, t: number): string {
  const channel = (c: string, i: number) => parseInt(c.slice(1 + i * 2, 3 + i * 2), 16);
  return `#${[0, 1, 2].map((i) => Math.round(channel(a, i) * (1 - t) + channel(b, i) * t).toString(16).padStart(2, "0")).join("")}`;
}

function Hat({ kind, color, uid }: { kind: string; color: string; uid: string }) {
  const fill = `url(#${uid}-hat)`;
  const dark = mix(color, "#000000", 0.38);
  const light = mix(color, "#ffffff", 0.28);
  const art: Record<string, ReactNode> = {
    fedora: (
      <>
        <ellipse cx="100" cy="58" rx="70" ry="13" fill={dark} />
        <ellipse cx="100" cy="55" rx="68" ry="11" fill={fill} />
        <path d="M60 54 Q56 14 80 14 Q92 24 100 20 Q108 24 120 14 Q144 14 140 54 Q100 64 60 54 Z" fill={fill} />
        <path d="M59 42 Q100 52 141 42 L140 54 Q100 64 60 54 Z" fill="#15161b" />
        <path d="M122 43 l11 6 -5 1 3 6 -3 1.5 -3 -6 -3.5 3.5 Z" fill="#8fe04a" />
      </>
    ),
    bone: (
      <>
        <path d="M54 66 Q52 24 100 22 Q148 24 146 66 Q100 48 54 66 Z" fill={fill} />
        <path d="M96 56 Q150 44 182 66 Q184 72 174 72 Q140 62 100 64 Z" fill={dark} />
        <path d="M100 23 Q84 40 82 56 M100 23 Q116 40 118 56" stroke={dark} strokeWidth="1.6" fill="none" />
        <circle cx="100" cy="22" r="4.5" fill={light} />
      </>
    ),
    viseira: (
      <>
        <path d="M40 74 Q44 48 100 46 Q156 48 160 74 Q166 92 138 91 Q100 79 62 91 Q34 92 40 74 Z" fill={color} fillOpacity="0.88" />
        <path d="M40 74 Q100 44 160 74" stroke="#d9b34a" strokeWidth="7" fill="none" strokeLinecap="round" />
        <path d="M54 79 Q100 64 146 79" stroke="#ffffff" strokeOpacity="0.5" strokeWidth="3" fill="none" strokeLinecap="round" />
        <circle cx="41" cy="74" r="6" fill="#e8c766" /><circle cx="159" cy="74" r="6" fill="#e8c766" />
      </>
    ),
    gorro: (
      <>
        <path d="M46 72 Q46 22 100 20 Q154 22 154 72 Q100 52 46 72 Z" fill={fill} />
        <path d="M44 66 Q100 44 156 66 L153 82 Q100 62 47 82 Z" fill={dark} />
        {[64, 82, 100, 118, 136].map((x) => <path key={x} d={`M${x} ${x === 100 ? 55 : 59} l0 13`} stroke={light} strokeOpacity="0.35" strokeWidth="3" />)}
        <circle cx="100" cy="17" r="10" fill={light} />
      </>
    ),
    fones: (
      <>
        <path d="M34 108 Q28 30 100 30 Q172 30 166 108" stroke={dark} strokeWidth="11" fill="none" strokeLinecap="round" />
        <path d="M34 108 Q28 30 100 30 Q172 30 166 108" stroke={fill} strokeWidth="6" fill="none" strokeLinecap="round" />
        <rect x="22" y="92" width="22" height="42" rx="11" fill={fill} /><rect x="156" y="92" width="22" height="42" rx="11" fill={fill} />
        <rect x="38" y="96" width="9" height="34" rx="4.5" fill={dark} /><rect x="153" y="96" width="9" height="34" rx="4.5" fill={dark} />
      </>
    ),
    topete: (
      <>
        <path d="M46 78 Q40 40 76 30 Q70 40 82 38 Q92 12 128 20 Q114 24 122 30 Q148 20 160 40 Q146 36 148 46 Q166 54 160 84 Q146 54 118 52 Q92 50 74 56 Q58 62 46 78 Z" fill={fill} />
        <path d="M84 40 Q104 22 130 28 M96 46 Q118 34 146 42 M66 48 Q76 38 90 38" stroke={light} strokeOpacity="0.55" strokeWidth="2.6" fill="none" strokeLinecap="round" />
      </>
    ),
    cowboy: (
      <>
        <path d="M18 54 Q34 36 68 52 Q100 62 132 52 Q166 36 182 54 Q164 76 100 74 Q36 76 18 54 Z" fill={fill} />
        <path d="M66 56 Q62 16 82 14 Q100 28 118 14 Q138 16 134 56 Q100 66 66 56 Z" fill={fill} />
        <path d="M66 46 Q100 56 134 46 L134 56 Q100 66 66 56 Z" fill={dark} />
      </>
    ),
    mago: (
      <>
        <path d="M52 62 Q78 46 90 28 Q102 6 140 2 Q120 16 126 36 Q132 56 148 62 Q100 74 52 62 Z" fill={fill} />
        <ellipse cx="100" cy="62" rx="60" ry="9" fill={dark} />
        {[[92, 44], [116, 28], [112, 52]].map(([x, y]) => <path key={x} d={`M${x} ${y! - 6} l1.8 4.2 4.2 1.8 -4.2 1.8 -1.8 4.2 -1.8 -4.2 -4.2 -1.8 4.2 -1.8 Z`} fill="#ffe58a" />)}
      </>
    ),
    coroa: (
      <>
        <path d="M64 54 L58 20 L82 38 L100 10 L118 38 L142 20 L136 54 Q100 44 64 54 Z" fill={`url(#${uid}-gold)`} stroke="#a87a1c" strokeWidth="1.6" strokeLinejoin="round" />
        <path d="M65 48 Q100 38 135 48" stroke="#a87a1c" strokeWidth="2" fill="none" />
        <circle cx="100" cy="36" r="4.5" fill="#e0405a" /><circle cx="78" cy="45" r="3.2" fill="#3f8ae0" /><circle cx="122" cy="45" r="3.2" fill="#3fbf7f" />
      </>
    ),
  };
  return <>{art[kind] ?? null}</>;
}

function Glasses({ kind, color, uid }: { kind: string; color: string; uid: string }) {
  const temples = <path d="M58 98 L36 92 M142 98 L164 92" stroke={color} strokeWidth="4" strokeLinecap="round" fill="none" />;
  const lens = "rgba(150,200,255,0.16)";
  const shine = <path d="M64 93 L77 93 L66 107 L64 106 Z M108 93 L121 93 L110 107 L108 106 Z" fill="#ffffff" fillOpacity="0.34" />;
  if (kind === "quadrado") return (
    <>
      {temples}
      <rect x="56" y="87" width="40" height="30" rx="8" fill={lens} stroke={color} strokeWidth="4.6" />
      <rect x="104" y="87" width="40" height="30" rx="8" fill={lens} stroke={color} strokeWidth="4.6" />
      <path d="M96 98 Q100 93 104 98" stroke={color} strokeWidth="4.2" fill="none" />
      {shine}
    </>
  );
  if (kind === "redondo") return (
    <>
      {temples}
      <circle cx="78" cy="102" r="18" fill={lens} stroke={color} strokeWidth="2.8" />
      <circle cx="122" cy="102" r="18" fill={lens} stroke={color} strokeWidth="2.8" />
      <path d="M96 100 Q100 95 104 100" stroke={color} strokeWidth="2.6" fill="none" />
      {shine}
    </>
  );
  if (kind === "esportivo") return (
    <>
      {temples}
      <path d="M52 89 Q100 80 148 89 Q152 108 134 117 Q116 123 107 107 Q100 100 93 107 Q84 123 66 117 Q48 108 52 89 Z" fill={`url(#${uid}-lens)`} stroke={color} strokeWidth="4" strokeLinejoin="round" />
      <path d="M62 93 Q76 90 88 93 M112 93 Q124 90 138 93" stroke="#ffe9c2" strokeOpacity="0.85" strokeWidth="2.6" fill="none" strokeLinecap="round" />
    </>
  );
  if (kind === "pixel") return (
    <>
      <path d="M44 90 H156 V97 H144 V112 H138 V118 H112 V112 H106 V97 H94 V112 H88 V118 H62 V112 H56 V97 H44 Z" fill={color} />
      <path d="M62 100 h6 v6 h6 v6 h-6 v-6 h-6 Z M112 100 h6 v6 h6 v6 h-6 v-6 h-6 Z" fill={color === FRAME.branco ? "#8a93a3" : "#ffffff"} fillOpacity="0.85" />
    </>
  );
  if (kind === "monoculo") return (
    <>
      <circle cx="122" cy="102" r="19" fill={lens} stroke={color} strokeWidth="3.6" />
      <path d="M139 111 Q156 136 136 164" stroke={color} strokeWidth="1.8" fill="none" strokeDasharray="3 2.4" />
      <path d="M110 95 L120 91" stroke="#ffffff" strokeOpacity="0.5" strokeWidth="2.6" strokeLinecap="round" />
    </>
  );
  return null;
}

function Outfit({ kind }: { kind: string }) {
  const collar = <path d="M62 144 L98 152 L82 170 Z M138 144 L102 152 L118 170 Z" fill="#f6f7fa" stroke="#cfd3dc" strokeWidth="1.2" />;
  const tie = <path d="M93 151 L107 151 L104 160 L112 178 L100 190 L88 178 L96 160 Z" fill="#b3262f" />;
  if (kind === "gravata") return <>{collar}{tie}</>;
  if (kind === "borboleta") return (
    <>
      <path d="M100 160 L78 149 Q74 160 78 171 Z M100 160 L122 149 Q126 160 122 171 Z" fill="#b3262f" />
      <rect x="94" y="154" width="12" height="12" rx="3" fill="#8d1c26" />
    </>
  );
  if (kind === "cachecol") return (
    <>
      <path d="M32 138 Q100 176 168 138 L170 160 Q100 198 30 160 Z" fill="#d9662b" />
      <path d="M40 148 Q100 180 160 148" stroke="#ffd7a8" strokeWidth="3.4" strokeDasharray="10 8" fill="none" />
      <path d="M62 164 L58 196 L78 196 L80 170 Z" fill="#c4571f" />
    </>
  );
  if (kind === "moletom") return (
    <>
      <path d="M26 140 Q54 164 100 164 Q146 164 174 140 L176 200 L24 200 Z" fill="#414a5e" />
      <path d="M40 148 Q66 162 100 162 Q134 162 160 148" stroke="#5b6680" strokeWidth="6" fill="none" />
      <path d="M90 162 L86 184 M110 162 L114 184" stroke="#e9ecf3" strokeWidth="2.4" strokeLinecap="round" />
    </>
  );
  if (kind === "terno") return (
    <>
      <path d="M24 146 L80 144 L100 176 L120 144 L176 146 L176 200 L24 200 Z" fill="#222a3c" />
      <path d="M80 144 L100 176 L120 144 Z" fill="#f6f7fa" />
      <path d="M96 150 L104 150 L102 156 L106 170 L100 176 L94 170 L98 156 Z" fill="#2456b8" />
      <path d="M80 144 L74 162 L90 168 L100 180 M120 144 L126 162 L110 168 L100 180" stroke="#3a455f" strokeWidth="2" fill="none" />
    </>
  );
  return null;
}

/** Desenhado atrás do corpo. */
function BackAccessory({ kind, uid }: { kind: string; uid: string }) {
  if (kind === "prancha") return (
    <g transform="rotate(-9 40 110)">
      <path d="M38 12 Q66 42 66 112 Q66 170 40 188 Q14 170 14 112 Q14 42 38 12 Z" fill={`url(#${uid}-board)`} stroke="#d8c9a4" strokeWidth="1.6" />
      <path d="M18 70 Q34 56 44 70 Q48 80 38 82 M16 108 Q36 92 50 108 Q54 120 42 122 M18 146 Q34 132 46 146" stroke="#1f6fc0" strokeWidth="6" fill="none" strokeLinecap="round" />
      <path d="M40 20 L40 180" stroke="#c9a96a" strokeWidth="1.4" />
    </g>
  );
  if (kind === "balao") return (
    <g className="cx-mascot-float">
      <path d="M168 62 Q158 92 164 112 Q168 124 152 138" stroke="#8b8f99" strokeWidth="1.4" fill="none" />
      <ellipse cx="170" cy="36" rx="20" ry="25" fill="#e0475a" />
      <path d="M166 60 L174 60 L170 66 Z" fill="#b92f42" />
      <ellipse cx="163" cy="26" rx="5" ry="8" fill="#ffffff" fillOpacity="0.45" />
    </g>
  );
  if (kind === "foguete") return (
    <g className="cx-mascot-float">
      <g transform="rotate(38 168 40)">
        <path d="M168 10 Q182 26 179 54 L157 54 Q154 26 168 10 Z" fill="#eef0f5" stroke="#c7ccd6" strokeWidth="1.4" />
        <circle cx="168" cy="32" r="6" fill="#4aa3e8" stroke="#8b93a3" strokeWidth="2" />
        <path d="M157 44 L148 62 L159 56 Z M179 44 L188 62 L177 56 Z" fill="#d8434f" />
        <path d="M161 55 Q168 78 175 55 Z" fill="#ff9d2e" />
      </g>
    </g>
  );
  return null;
}

/** Desenhado na frente do corpo. */
function FrontAccessory({ kind }: { kind: string }) {
  if (kind === "lapis") return (
    <g transform="rotate(32 160 148)">
      <rect x="153" y="96" width="15" height="12" rx="4" fill="#e8737f" />
      <rect x="153" y="107" width="15" height="9" fill="#c4c8d0" />
      <rect x="153" y="116" width="15" height="52" fill="#f4b620" />
      <rect x="158" y="116" width="5" height="52" fill="#1f4bb0" />
      <path d="M153 168 L168 168 L160.5 188 Z" fill="#e7bd8b" />
      <path d="M157.4 180 L163.6 180 L160.5 188 Z" fill="#2b2b30" />
    </g>
  );
  if (kind === "livro") return (
    <>
      <path d="M38 148 Q70 140 100 160 Q130 140 162 148 L152 188 Q124 180 100 194 Q76 180 48 188 Z" fill="#1d3a8a" />
      <path d="M44 144 Q74 134 100 154 L100 184 Q74 168 50 176 Z" fill="#f6ecd2" />
      <path d="M156 144 Q126 134 100 154 L100 184 Q126 168 150 176 Z" fill="#fbf3dd" />
      <path d="M54 150 Q76 146 92 158 M56 160 Q76 156 92 167 M146 150 Q124 146 108 158 M144 160 Q124 156 108 167" stroke="#c9bd9c" strokeWidth="1.5" fill="none" />
      <path d="M130 143 L140 141 L139 164 L134 159 L130 166 Z" fill="#7cc43c" />
    </>
  );
  if (kind === "prancha") return (
    <g className="cx-mascot-float">
      <path d="M6 184 Q16 166 30 176 Q38 160 48 174 Q58 168 66 180 Q76 176 84 188 Q44 196 6 184 Z" fill="#59b4ee" />
      <path d="M12 182 Q22 172 30 180 Q38 168 46 178 Q56 172 64 184" stroke="#eaf7ff" strokeWidth="3" fill="none" strokeLinecap="round" />
      <circle cx="12" cy="162" r="3" fill="#bfe4fb" /><circle cx="70" cy="166" r="2.4" fill="#bfe4fb" /><circle cx="24" cy="150" r="2" fill="#bfe4fb" />
    </g>
  );
  if (kind === "skate") return (
    <>
      <path d="M30 172 Q40 182 56 182 L144 182 Q160 182 170 172 Q178 176 168 186 Q156 190 144 190 L56 190 Q44 190 32 186 Q22 176 30 172 Z" fill="#e0612f" />
      <path d="M52 186 L148 186" stroke="#ffd9a0" strokeWidth="2.4" strokeDasharray="12 7" />
      <circle cx="60" cy="193" r="6.5" fill="#22232a" /><circle cx="140" cy="193" r="6.5" fill="#22232a" />
      <circle cx="60" cy="193" r="2.2" fill="#c9ccd4" /><circle cx="140" cy="193" r="2.2" fill="#c9ccd4" />
    </>
  );
  if (kind === "cafe") return (
    <>
      <path className="cx-mascot-float" d="M152 138 q-6 -8 0 -16 M165 138 q-6 -8 0 -16" stroke="#cfd3dc" strokeWidth="2.6" fill="none" strokeLinecap="round" />
      <path d="M172 150 q14 2 10 14 q-3 9 -13 7" stroke="#e8eaf0" strokeWidth="5" fill="none" />
      <path d="M142 144 H174 V170 Q174 182 158 182 Q142 182 142 170 Z" fill="#f4f5f8" />
      <ellipse cx="158" cy="145" rx="16" ry="4" fill="#5a3521" />
      <path d="M150 160 h16" stroke="#2f74d0" strokeWidth="4" strokeLinecap="round" />
    </>
  );
  if (kind === "lupa") return (
    <>
      <path d="M164 164 L186 188" stroke="#5b4320" strokeWidth="10" strokeLinecap="round" />
      <circle cx="151" cy="150" r="21" fill="rgba(160,210,255,0.28)" stroke="#c99b35" strokeWidth="6" />
      <path d="M140 144 Q144 136 153 136" stroke="#ffffff" strokeOpacity="0.75" strokeWidth="3" fill="none" strokeLinecap="round" />
    </>
  );
  if (kind === "notebook") return (
    <>
      <rect x="60" y="146" width="80" height="40" rx="5" fill="#2b2f3b" stroke="#8d93a1" strokeWidth="2.4" />
      <path d="M70 156 h26 M70 164 h44 M78 172 h30" stroke="#7fe0a0" strokeWidth="2.6" strokeLinecap="round" />
      <path d="M112 156 h16" stroke="#6fb2ff" strokeWidth="2.6" strokeLinecap="round" />
      <path d="M48 186 H152 L146 194 H54 Z" fill="#b7bcc7" />
    </>
  );
  return null;
}

/** Olhos chapados das silhuetas novas: pílula, ponto, risonho, maresia e bravo. */
function simpleEye(kind: string, cx: number, inner: number): string | null {
  if (kind === "pilula") return `M${cx - 5} 94 a5 5 0 0 1 10 0 v14 a5 5 0 0 1 -10 0 Z`;
  if (kind === "ponto") return `M${cx - 6} 102 a6 6 0 1 0 12 0 a6 6 0 1 0 -12 0 Z`;
  if (kind === "risonho") return `M${cx - 11} 107 Q${cx} 89 ${cx + 11} 107 L${cx + 7} 109 Q${cx} 98 ${cx - 7} 109 Z`;
  if (kind === "maresia") return `M${cx - 11} 98 H${cx + 11} Q${cx + 9} 110 ${cx} 110 Q${cx - 9} 110 ${cx - 11} 98 Z`;
  if (kind === "bravo") return `M${cx - 8 * inner} 92 L${cx + 7 * inner} 100 Q${cx + 6 * inner} 112 ${cx} 112 Q${cx - 8 * inner} 111 ${cx - 8 * inner} 92 Z`;
  return null;
}

export interface ModularMascotProps {
  spec: MascotSpec;
  /** Cor do agente, usada quando o corpo é "cor". */
  hex: string;
  /** Prefixo único dos gradientes. */
  uid: string;
  /** Detalhes pequenos (selo) somem nos tamanhos de lista. */
  detailed?: boolean;
}

export const ModularMascot = memo(function ModularMascot({ spec, hex, uid, detailed = true }: ModularMascotProps) {
  const toy = TOYS.includes(spec.body);
  const second = `#${partner(rgb(hex)).map((c) => Math.round(c * 255).toString(16).padStart(2, "0")).join("")}`;
  const outline = silhouette(spec.shape) || "M30 112 a70 70 0 1 0 140 0 a70 70 0 1 0 -140 0 Z";
  const ink = toy && luminance(rgb(hex)) <= 0.62 ? "#ffffff" : "#13171f";
  const base = toy ? [mix(hex, "#ffffff", 0.5), mix(hex, "#ffffff", 0.14), hex, mix(hex, second, 0.7), second]
    : spec.body === "cor"
    ? [mix(hex, "#ffffff", 0.82), mix(hex, "#ffffff", 0.42), hex, mix(hex, "#000000", 0.3), mix(hex, "#000000", 0.55)]
    : ["#ffffff", "#e6e8ee", "#b1b5bf", "#7d818c", "#53565f"];
  const lid = base[2]!;
  const hat = CLOTH[spec.hatColor] ?? CLOTH.marrom!;
  const iris = IRIS[spec.eyes] ?? IRIS.azul!;
  const frame = FRAME[spec.frame] ?? FRAME.preto!;
  const angry = spec.brows === "franzidas";
  const brow: Record<string, (cx: number, inner: number) => string> = {
    retas: (cx) => `M${cx - 13} 82 L${cx + 13} 82`,
    arqueadas: (cx) => `M${cx - 13} 85 Q${cx} 74 ${cx + 13} 85`,
    franzidas: (cx, inner) => `M${cx - 13 * inner} 77 L${cx + 13 * inner} 87`,
    levantadas: (cx) => `M${cx - 13} 78 Q${cx} 69 ${cx + 13} 78`,
  };
  return (
    <svg viewBox="0 0 200 200" width="100%" height="100%" aria-hidden="true" className="cx-agent-grok-svg">
      <defs>
        <radialGradient id={`${uid}-body`} cx="36%" cy="28%" r="78%">
          {[0, 0.16, 0.52, 0.82, 1].map((offset, i) => <stop key={offset} offset={offset} stopColor={base[i]} />)}
        </radialGradient>
        <radialGradient id={`${uid}-shine`}>
          <stop offset="0" stopColor="#ffffff" stopOpacity="0.95" /><stop offset="1" stopColor="#ffffff" stopOpacity="0" />
        </radialGradient>
        <radialGradient id={`${uid}-shadow`}>
          <stop offset="0" stopColor="#0d0b10" stopOpacity="0.42" /><stop offset="1" stopColor="#0d0b10" stopOpacity="0" />
        </radialGradient>
        <linearGradient id={`${uid}-hat`} x1="0" y1="0" x2="0.4" y2="1">
          <stop offset="0" stopColor={mix(hat, "#ffffff", 0.26)} /><stop offset="0.55" stopColor={hat} /><stop offset="1" stopColor={mix(hat, "#000000", 0.3)} />
        </linearGradient>
        <linearGradient id={`${uid}-gold`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffe48a" /><stop offset="1" stopColor="#d49c25" />
        </linearGradient>
        <linearGradient id={`${uid}-lens`} x1="0" y1="0" x2="0.3" y2="1">
          <stop offset="0" stopColor="#ffb02e" /><stop offset="0.45" stopColor="#e8401f" /><stop offset="1" stopColor="#3a0d14" />
        </linearGradient>
        <linearGradient id={`${uid}-board`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#fdf6e3" /><stop offset="1" stopColor="#e9dcb8" />
        </linearGradient>
        <clipPath id={`${uid}-clip`}><path d={outline} /></clipPath>
      </defs>
      <ellipse cx="100" cy="185" rx="62" ry="10" fill={`url(#${uid}-shadow)`} />
      <g className="cx-agent-grok-body">
        <BackAccessory kind={spec.accessory} uid={uid} />
        <path d={outline} fill={`url(#${uid}-body)`} />
        <g clipPath={`url(#${uid}-clip)`}><Outfit kind={spec.outfit} /></g>
        <ellipse cx="70" cy="72" rx="24" ry="14" transform="rotate(-34 70 72)" fill={`url(#${uid}-shine)`} />
        <path clipPath={`url(#${uid}-clip)`} d="M48 154 Q72 178 100 180" stroke="#ffffff" strokeOpacity="0.22" strokeWidth="4" fill="none" strokeLinecap="round" />
        {detailed && (
          <g transform="translate(146 122)" opacity="0.95">
            <rect x="5" y="-5" width="14" height="12" rx="2" fill="none" stroke="#ffffff" strokeWidth="1.8" />
            <rect x="0" y="0" width="14" height="12" rx="2" fill={lid} stroke="#ffffff" strokeWidth="1.8" />
            <path d="M8 6 l10 5 -4.4 1 2.6 5 -2.8 1.4 -2.6 -5 -3 3 Z" fill="#8fe04a" />
          </g>
        )}
      </g>
      <g className="cx-agent-grok-eyes">
        {([[78, 1], [122, -1]] as const).map(([cx, inner]) => simpleEye(spec.eyes, cx, inner) ? (
          <path key={cx} d={simpleEye(spec.eyes, cx, inner)!} fill={ink} />
        ) : (
          <g key={cx}>
            <ellipse cx={cx} cy="102" rx="14.5" ry="12" fill="#f7f8fb" />
            <circle cx={cx} cy="103" r="7.6" fill={iris} />
            <circle cx={cx} cy="103" r="4" fill="#121319" />
            <circle cx={cx + 2.6} cy="100" r="2.1" fill="#ffffff" />
            {/* pálpebra: olhar atento como nos renders, recortada no formato do olho */}
            <clipPath id={`${uid}-eye${cx}`}><ellipse cx={cx} cy="102" rx="14.5" ry="12" /></clipPath>
            <path clipPath={`url(#${uid}-eye${cx})`} d={angry ? `M${cx - 16 * inner} 88 L${cx + 16 * inner} 88 L${cx + 16 * inner} 102 L${cx - 16 * inner} 93 Z`
              : `M${cx - 16} 88 H${cx + 16} V97 Q${cx} 92 ${cx - 16} 97 Z`} fill={lid} />
            <path d={angry ? `M${cx - 14 * inner} 94 L${cx + 14 * inner} 101` : `M${cx - 14} 97 Q${cx} 92 ${cx + 14} 97`}
              stroke="#3a3c45" strokeWidth="2.2" fill="none" strokeLinecap="round" />
          </g>
        ))}
      </g>
      {brow[spec.brows] && [[78, 1], [122, -1]].map(([cx, inner]) => (
        <path key={cx} d={brow[spec.brows]!(cx!, inner!)} stroke="#2a2c34" strokeWidth="4.6" fill="none" strokeLinecap="round" />
      ))}
      {spec.mouth === "sorriso" && <path d="M84 136 Q100 149 116 136" stroke="#2a2129" strokeWidth="4" fill="none" strokeLinecap="round" />}
      {spec.mouth === "canto" && <path d="M86 140 Q106 146 118 132" stroke="#2a2129" strokeWidth="4" fill="none" strokeLinecap="round" />}
      {spec.mouth === "neutra" && <path d="M89 140 Q100 138 111 140" stroke="#2a2129" strokeWidth="4" fill="none" strokeLinecap="round" />}
      {spec.mouth === "aberta" && (
        <>
          <path d="M84 134 Q100 159 116 134 Z" fill="#2a1a22" />
          <path d="M92 145 Q100 140 108 145 Q101 151 92 145 Z" fill="#e8687c" />
        </>
      )}
      {spec.mouth === "surpresa" && <ellipse cx="100" cy="141" rx="7" ry="9" fill="#2a1a22" />}
      <Glasses kind={ALIKE[spec.glasses] ?? spec.glasses} color={frame} uid={uid} />
      <Hat kind={ALIKE[spec.hat] ?? spec.hat} color={hat} uid={uid} />
      <FrontAccessory kind={spec.accessory} />
    </svg>
  );
});
