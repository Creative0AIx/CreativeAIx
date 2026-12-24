import { memo, useEffect, useId, useRef, useState, type CSSProperties } from "react";
import { cn } from "../../lib/cn";
import { getAgentPresentation } from "../../lib/agents";
import {
  colorFilterId,
  getAgentColorPreset,
  useAgentCustomization,
  type AgentColorId,
  type AgentFormId,
  type AgentMotionId,
} from "../../lib/agentCustomization";
import { registerLiveAvatar } from "../../lib/agentGaze";
import { characterFor, characterId, fallbackRender, isModular, mascotRender } from "../../lib/mascot";
import { Mascot3D } from "./Mascot3D";
import { ModularMascot } from "./ModularMascot";

export type AvatarSize = "xs" | "sm" | "md" | "lg" | "xl" | number;

const SIZE_PX: Record<Exclude<AvatarSize, number>, number> = {
  xs: 24, // linha compacta / histórico (24-32 px)
  sm: 32, // subtarefa / mini chat (24-32 px)
  md: 44, // cabeçalho do chat ou lista (40-48 px)
  lg: 72, // seletor e cartões (64-88 px)
  xl: 128, // estado vazio ou detalhes (112-160 px)
};

function resolvePixels(size: AvatarSize): number {
  return typeof size === "number" ? Math.max(18, Math.round(size)) : SIZE_PX[size];
}

function radiusFor(px: number): number {
  if (px <= 26) return 7;
  if (px <= 36) return 9;
  if (px <= 52) return 12;
  if (px <= 92) return 16;
  return 24;
}

export interface AgentAvatarProps {
  agent: string;
  size?: AvatarSize;
  /** Quando o nome do agente já está adjacente, marca como decorativo para evitar leitura duplicada por leitores de tela */
  decorative?: boolean;
  label?: string;
  /** Sobrescrita opcional para testes de falha de carregamento */
  srcOverride?: string | null;
  /** Ativa rastreamento de olhar em camadas, inclinação 3D e reação ao clique mesmo em tamanhos médios */
  interactive?: boolean;
  /** Remove moldura externa para flutuação livre do PNG transparente em palcos grandes */
  frameless?: boolean;
  /** Sobrescritas de pré-visualização ao vivo (usadas no Estúdio Visual estilo Grok Bot) */
  colorOverride?: AgentColorId;
  formOverride?: AgentFormId;
  motionOverride?: AgentMotionId;
  artOverride?: string;
  /** Um instante de comemoração, quando o trabalho do agente termina. */
  celebrate?: boolean;
  className?: string;
}

export function GrokBotShapeSvg({
  form,
  hex,
  uid,
}: {
  form: Exclude<AgentFormId, "companion">;
  hex: string;
  uid: string;
}) {
  const gradId = `cx-grok-grad-${uid}`;
  return (
    <svg
      viewBox="0 0 100 100"
      width="100%"
      height="100%"
      aria-hidden="true"
      className="cx-agent-grok-svg"
    >
      <defs>
        <radialGradient id={gradId} cx="34%" cy="26%" r="72%">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.32" />
          <stop offset="38%" stopColor={hex} stopOpacity="0.06" />
          <stop offset="100%" stopColor="#000000" stopOpacity="0.24" />
        </radialGradient>
      </defs>
      {/* Sombra de contato suave */}
      <ellipse cx="50" cy="89" rx="26" ry="4.5" fill="rgba(0,0,0,0.22)" />
      {/* Corpo geométrico estilo Grok Bot */}
      <g className="cx-agent-grok-body">
        {form === "orb" && (
          <>
            <circle cx="50" cy="49" r="35" fill={hex} />
            <circle cx="50" cy="49" r="35" fill={`url(#${gradId})`} />
          </>
        )}
        {form === "blob" && (
          <>
            <path
              d="M54 14 C75 14 87 31 85 53 C83 74 66 84 46 83 C25 82 14 67 16 46 C18 25 34 14 54 14 Z"
              fill={hex}
            />
            <path
              d="M54 14 C75 14 87 31 85 53 C83 74 66 84 46 83 C25 82 14 67 16 46 C18 25 34 14 54 14 Z"
              fill={`url(#${gradId})`}
            />
          </>
        )}
        {form === "squircle" && (
          <g transform="rotate(-4 50 49)">
            <rect x="17" y="16" width="66" height="66" rx="21" fill={hex} />
            <rect x="17" y="16" width="66" height="66" rx="21" fill={`url(#${gradId})`} />
          </g>
        )}
        {form === "capsule" && (
          <>
            <rect x="12" y="26" width="76" height="47" rx="23.5" fill={hex} />
            <rect x="12" y="26" width="76" height="47" rx="23.5" fill={`url(#${gradId})`} />
          </>
        )}
        {form === "prism" && (
          <>
            <path
              d="M50 15 Q56 15 60 22 L83 66 Q88 75 79 80 Q74 82 68 82 L32 82 Q26 82 21 80 Q12 75 17 66 L40 22 Q44 15 50 15 Z"
              fill={hex}
            />
            <path
              d="M50 15 Q56 15 60 22 L83 66 Q88 75 79 80 Q74 82 68 82 L32 82 Q26 82 21 80 Q12 75 17 66 L40 22 Q44 15 50 15 Z"
              fill={`url(#${gradId})`}
            />
          </>
        )}
        {form === "hex" && (
          <>
            <path
              d="M46 14 Q50 12 54 14 L80 29 Q84 32 84 37 L84 61 Q84 66 80 69 L54 84 Q50 86 46 84 L20 69 Q16 66 16 61 L16 37 Q16 32 20 29 Z"
              fill={hex}
            />
            <path
              d="M46 14 Q50 12 54 14 L80 29 Q84 32 84 37 L84 61 Q84 66 80 69 L54 84 Q50 86 46 84 L20 69 Q16 66 16 61 L16 37 Q16 32 20 29 Z"
              fill={`url(#${gradId})`}
            />
          </>
        )}
        {form === "drop" && (
          <>
            <path
              d="M50 13 C55 13 79 40 81 58 C83 75 69 84 50 84 C31 84 17 75 19 58 C21 40 45 13 50 13 Z"
              fill={hex}
            />
            <path
              d="M50 13 C55 13 79 40 81 58 C83 75 69 84 50 84 C31 84 17 75 19 58 C21 40 45 13 50 13 Z"
              fill={`url(#${gradId})`}
            />
          </>
        )}
      </g>
      {/* Dois olhos em pílula inclinados estilo Grok Bot — movem-se com o cursor e piscam! */}
      <g className="cx-agent-grok-eyes">
        <g transform="rotate(14 54 57)">
          <rect x="38" y="48" width="8.5" height="17.5" rx="4.25" fill="#ffffff" />
          <rect x="55" y="48" width="8.5" height="17.5" rx="4.25" fill="#ffffff" />
        </g>
      </g>
    </svg>
  );
}

export const AgentAvatar = memo(function AgentAvatar({
  agent,
  size = "md",
  decorative = false,
  label,
  srcOverride,
  interactive = false,
  frameless = false,
  colorOverride,
  formOverride,
  motionOverride,
  artOverride,
  celebrate = false,
  className,
}: AgentAvatarProps) {
  const info = getAgentPresentation(agent);
  const reactId = useId().replace(/:/g, "");
  const saved = useAgentCustomization(info.id);
  const color = colorOverride ?? saved.color;
  // Só o desenho muda: nome e papel continuam os do agente
  const art = artOverride ?? saved.art;
  const form = formOverride ?? saved.form;
  const modular = isModular(art);
  // Personagem 3D: o do próprio agente, o escolhido ou o montado peça por peça
  const character = srcOverride === undefined && form === "companion" ? characterFor(art, info.id) : null;
  // "CLASSICO" e formas simples continuam com a escultura em camadas do agente
  const render = modular || art === "CLASSICO" ? null : mascotRender(art);
  const look = render
    ? { ...info, asset: render.asset, thumb: render.thumb, rig: null, optical: { scale: 1.04, offsetX: 0, offsetY: 0 } }
    : art && !modular && art !== "CLASSICO" ? getAgentPresentation(art) : info;
  const motion = motionOverride ?? saved.motion;
  const colorPreset = getAgentColorPreset(color);

  const px = resolvePixels(size);
  const compact = px <= 64;
  const primarySrc = srcOverride !== undefined ? srcOverride : compact ? look.thumb ?? look.asset : look.asset;
  const srcSet =
    srcOverride === undefined && compact && look.thumb && look.asset ? `${look.thumb} 1x, ${look.asset} 2x` : undefined;

  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const [reacting, setReacting] = useState(false);
  const rootRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    setFailedSrc(null);
  }, [agent, primarySrc]);

  // Ativa camadas separadas (olhos móveis + recoloração seletiva) quando:
  // - tamanho grande (> 64px), OU modo interactive explícito, OU cor personalizada
  const useLayered3D =
    !character &&
    !modular &&
    srcOverride === undefined &&
    form === "companion" &&
    Boolean(look.rig) &&
    failedSrc === null &&
    (px > 64 || interactive || colorPreset.matrix !== null);

  const useGrokForm = srcOverride === undefined && form !== "companion";

  // Registra rastreamento de olhar / piscada em avatares >= 36px (evita custo em listas densas de 24px).
  // O mascote 3D se registra sozinho, no próprio canvas.
  const enableLiveGaze = (useLayered3D || useGrokForm) && px >= 36 && motion !== "still";

  useEffect(() => {
    const el = rootRef.current;
    if (!el || !enableLiveGaze) return;
    return registerLiveAvatar(el, motion, px);
  }, [enableLiveGaze, motion, px]);

  useEffect(() => {
    if (!reacting) return;
    const id = window.setTimeout(() => setReacting(false), 580);
    return () => window.clearTimeout(id);
  }, [reacting]);

  const showImage = Boolean(primarySrc && failedSrc !== primarySrc);
  const displayName = saved.customName.trim() || info.name;
  const accessibleLabel = label ?? `Agente ${displayName}`;
  const fontSize = Math.max(10, Math.round(px * (info.fallback.length > 2 ? 0.3 : 0.38)));

  const isHeroFrameless = frameless || px >= 96;
  const filterId = colorPreset.matrix ? colorFilterId(color) : undefined;

  const frameStyle = {
    width: `${px}px`,
    height: `${px}px`,
    "--cx-avatar-radius": `${radiusFor(px)}px`,
    "--cx-agent-tint": colorPreset.hex,
    "--cx-agent-glow": colorPreset.glow,
  } as CSSProperties;

  const imgStyle = {
    "--cx-opt-scale": String(look.optical.scale),
    "--cx-opt-x": `${look.optical.offsetX}%`,
    "--cx-opt-y": `${look.optical.offsetY}%`,
  } as CSSProperties;

  const triggerReaction = () => {
    if (motion === "still" || px < 36) return;
    setReacting(true);
  };

  return (
    <span
      ref={rootRef}
      onPointerDown={triggerReaction}
      className={cn(
        "cx-agent-avatar",
        isHeroFrameless && "cx-agent-avatar--frameless",
        className,
      )}
      style={frameStyle}
      aria-hidden={decorative ? "true" : undefined}
      role={!decorative && (!showImage || useGrokForm || character) ? "img" : undefined}
      aria-label={!decorative && (!showImage || useGrokForm || character) ? accessibleLabel : undefined}
      data-mascot={character ? "3d" : undefined}
      data-character={character ? (modular ? "montado" : characterId(art || info.id)) : undefined}
      data-agent={info.id}
      data-color={color}
      data-form={form}
      data-motion-mode={motion}
      data-reacting={reacting ? "true" : undefined}
    >
      {filterId && colorPreset.matrix && !useGrokForm && !character && (
        <svg
          width="0"
          height="0"
          aria-hidden="true"
          className="cx-agent-svg-defs"
        >
          <defs>
            <filter id={filterId} colorInterpolationFilters="sRGB">
              <feColorMatrix type="matrix" values={colorPreset.matrix} />
            </filter>
          </defs>
        </svg>
      )}

      {character ? (
        <span className="cx-agent-avatar__rig cx-agent-avatar__rig--3d">
          <Mascot3D
            spec={character}
            tint={color === "auto" ? (character.body === "cor" ? colorPreset.hex : null) : colorPreset.hex}
            px={px}
            motion={motion}
            live={px >= 36 && motion !== "still"}
            happy={reacting || celebrate}
            fallback={modular ? (
              <ModularMascot spec={character} hex={colorPreset.hex} uid={`m${info.id.replace(/\W/g, "")}${px}${reactId}`} detailed={px >= 48} />
            ) : (
              <img src={(fallbackRender(art, info.id) ?? look)[compact ? "thumb" : "asset"] ?? undefined} alt="" draggable={false}
                className="cx-agent-avatar__canvas" />
            )}
          />
        </span>
      ) : useGrokForm ? (
        <span className="cx-agent-avatar__rig" style={imgStyle}>
          <GrokBotShapeSvg
            form={form as Exclude<AgentFormId, "companion">}
            hex={colorPreset.hex}
            uid={`${info.id}-${color}-${px}`}
          />
        </span>
      ) : useLayered3D && look.rig ? (
        <span className="cx-agent-avatar__rig" style={imgStyle}>
          <img
            src={px <= 88 ? look.rig.baseSm : look.rig.base}
            alt={decorative ? "" : accessibleLabel}
            width={px}
            height={px}
            draggable={false}
            className="cx-agent-avatar__layer cx-agent-avatar__layer--base"
            style={filterId ? { filter: `url(#${filterId})` } : undefined}
            onError={() => setFailedSrc(primarySrc ?? look.rig!.base)}
          />
          <img
            src={px <= 88 ? look.rig.propsSm : look.rig.props}
            alt=""
            aria-hidden="true"
            width={px}
            height={px}
            draggable={false}
            className="cx-agent-avatar__layer cx-agent-avatar__layer--props"
          />
          <img
            src={px <= 88 ? look.rig.eyesSm : look.rig.eyes}
            alt=""
            aria-hidden="true"
            width={px}
            height={px}
            draggable={false}
            className="cx-agent-avatar__layer cx-agent-avatar__layer--eyes"
            style={
              {
                "--cx-eye-ox": `${look.rig.eyeOriginX}%`,
                "--cx-eye-oy": `${look.rig.eyeOriginY}%`,
              } as CSSProperties
            }
          />
        </span>
      ) : showImage ? (
        <img
          src={primarySrc!}
          srcSet={srcSet}
          alt={decorative ? "" : accessibleLabel}
          width={px}
          height={px}
          decoding="async"
          draggable={false}
          className="cx-agent-avatar__img"
          style={imgStyle}
          onError={() => setFailedSrc(primarySrc!)}
        />
      ) : (
        <span className="cx-agent-avatar__fallback" style={{ fontSize: `${fontSize}px` }} aria-hidden="true">
          {info.fallback}
        </span>
      )}
    </span>
  );
});
