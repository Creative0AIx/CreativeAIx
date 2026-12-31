// Shaders dos mascotes. O rosto (olhos, pálpebras, sobrancelhas e boca) é desenhado na própria esfera:
// fica nítido em qualquer tamanho e o olhar anima sem remontar nenhuma malha.

export const VERTEX = `#version 300 es
layout(location=0) in vec3 aPos;
layout(location=1) in vec3 aNormal;
layout(location=2) in vec2 aUv;
uniform mat4 uModel, uViewProj, uLight;
out vec3 vPos, vNormal, vLocal;
out vec4 vShadow;
out vec2 vUv;
void main() {
  vec4 world = uModel * vec4(aPos, 1.0);
  vPos = world.xyz;
  // modelos sem escala desigual nas peças iluminadas: a própria matriz serve para as normais
  vNormal = mat3(uModel) * aNormal;
  vLocal = aPos;
  vShadow = uLight * world;
  vUv = aUv;
  gl_Position = uViewProj * world;
}`;

export const DEPTH_FRAGMENT = `#version 300 es
precision mediump float;
void main() {}`;

export const FRAGMENT = `#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 vPos, vNormal, vLocal;
in vec4 vShadow;
in vec2 vUv;
uniform vec3 uColor, uCamera, uIris;
uniform float uMetal, uRough, uOpacity, uGlow, uOpen, uSmile, uTilt;
uniform vec2 uGaze;
uniform int uKind;            // 0 comum, 1 pele (com rosto), 2 lente, 3 feltro, 4 sombra, 5 textura, 6 cabelo, 7 tela, 8 acrílico, 9 vidro
uniform int uBrows, uMouth, uTrait, uFinish;   // traço: 1 bochechas, 2 sardas, 3 cílios, 4 zinco, 5 curativo
                              // acabamento: 1 holográfico, 2 galáxia, 3 vinil, 4 listras, 5 xadrez, 6 tie-dye
uniform int uEyes;            // 0 realistas; simples: 1 pílula, 2 ponto, 3 risonho, 4 maresia, 5 bravo
uniform vec3 uInk, uSecond;   // cor dos olhos simples; segunda cor do vinil
uniform float uEyeX;
uniform sampler2D uMap;
uniform sampler2DShadow uShadow;
out vec4 outColor;

const vec3 KEY = vec3(-0.48, 0.70, 0.53);
const vec3 FILL = vec3(0.90, 0.10, 0.42);

vec3 linear(vec3 c) { return pow(c, vec3(2.2)); }
float sat(float x) { return clamp(x, 0.0, 1.0); }

float hash(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 45.164))) * 43758.5453); }
float noise(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + 1.0), f.x), f.y), f.z);
}

// Estúdio fotográfico calculado: chão quente, fundo claro, céu e três caixas de luz
float softbox(vec3 d, vec3 dir, vec2 size, float soft) {
  vec3 z = normalize(dir);
  vec3 x = normalize(cross(vec3(0.0, 1.0, 0.0), z));
  vec3 y = cross(z, x);
  float facing = dot(d, z);
  if (facing <= 0.0) return 0.0;
  vec2 p = vec2(dot(d, x), dot(d, y)) / facing;
  vec2 edge = smoothstep(size + soft, size - soft, abs(p));
  return edge.x * edge.y;
}
vec3 env(vec3 d, float rough) {
  float blur = 0.09 + rough * rough * 1.5;
  vec3 ground = vec3(0.13, 0.115, 0.11), wall = vec3(0.27, 0.28, 0.31), sky = vec3(0.62, 0.65, 0.72);
  vec3 c = mix(ground, wall, smoothstep(-0.35 - blur, 0.10 + blur, d.y));
  c = mix(c, sky, smoothstep(0.25 - blur * 0.5, 0.95, d.y));
  float spread = 1.0 / (1.0 + rough * rough * 2.6);
  c += vec3(3.6, 3.45, 3.25) * spread * softbox(d, vec3(-0.45, 0.72, 0.52), vec2(0.36, 0.22), blur);
  c += vec3(1.5, 1.62, 1.9) * spread * softbox(d, vec3(0.96, 0.12, 0.24), vec2(0.10, 0.62), blur);
  c += vec3(1.9, 1.7, 1.45) * spread * softbox(d, vec3(0.22, 0.42, -0.88), vec2(0.62, 0.20), blur);
  c += vec3(0.55, 0.50, 0.45) * spread * softbox(d, vec3(0.0, -0.62, 0.78), vec2(0.8, 0.14), blur + 0.35);
  return c;
}

vec3 tonemap(vec3 c) { return clamp((c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0); }

float shadow() {
  vec3 p = vShadow.xyz / vShadow.w * 0.5 + 0.5;
  if (p.x <= 0.0 || p.x >= 1.0 || p.y <= 0.0 || p.y >= 1.0) return 1.0;
  float sum = 0.0;
  vec2 texel = vec2(1.0 / 1024.0);
  // 3 x 3 amostras, cada uma já suavizada pela própria placa de vídeo
  for (int x = -1; x <= 1; x++)
    for (int y = -1; y <= 1; y++)
      sum += texture(uShadow, vec3(p.xy + vec2(x, y) * texel * 3.4, p.z - 0.0045));
  // sombra suave: num metal claro, sombra cheia de óculos e boné virava mancha no rosto
  return mix(0.4, 1.0, sum / 9.0);
}

// distância até a curva y = f(x) limitada a [a, b]
float band(float d, float half_, float aa) { return smoothstep(half_ + aa, half_ - aa, d); }

void brow(float ox, float qy, vec3 color, float aa, inout vec3 base, inout float rough, inout float metal) {
  float shape = sat(1.0 - pow(ox / 0.265, 2.0));
  float lift = uBrows == 2 ? 0.052 * shape : uBrows == 3 ? ox * 0.45 - 0.022 : uBrows == 4 ? 0.058 + 0.030 * shape : 0.012;
  float bx = clamp(ox, -0.20, 0.19);
  float by = 0.29 + (uBrows == 3 ? bx * 0.45 - 0.022 : lift);
  float dist = length(vec2(ox - bx, qy - by));
  float ink = band(dist, 0.014 + 0.012 * sat(1.0 - pow(bx / 0.2, 2.0)), aa);
  base = mix(base, color, ink);
  metal *= 1.0 - ink;
  rough = mix(rough, 0.5, ink);
}

/** Olho simples: quanto do ponto está pintado. ox é positivo para fora do rosto. */
float simpleEye(vec2 q, float ox, float aa) {
  float open = clamp(uOpen, 0.0, 1.1);
  float ax = clamp(q.x, -0.088, 0.088);
  float arc = band(length(vec2(q.x - ax, q.y - 0.050 + 7.5 * ax * ax)), 0.030, aa);         // "^"
  if (uEyes == 3) return arc;
  bool dot_ = uEyes == 2;
  float r = dot_ ? 0.076 : 0.064, tall = dot_ ? 0.076 : 0.140;
  float ry = max(0.022, tall * open);                                // piscar achata até virar um risco
  float round_ = min(r, ry);
  vec2 p = vec2(q.x - q.y * 0.17, q.y);                              // levemente inclinado, como quem anda para a frente
  vec2 d = vec2(abs(p.x) - (r - round_), abs(p.y) - (ry - round_));
  float eye = smoothstep(aa, -aa, length(max(d, 0.0)) + min(max(d.x, d.y), 0.0) - round_);
  if (uEyes == 4) {                                                  // pálpebra a meio, de fim de tarde
    vec2 h = vec2(q.x / 0.100, (q.y - 0.030) / max(0.03, 0.105 * open));
    eye = band(length(h), 1.0, aa / 0.1) * smoothstep(aa, -aa, q.y - 0.030);
    eye = max(eye, band(length(vec2(q.x - clamp(q.x, -0.105, 0.105), q.y - 0.030)), 0.024, aa));
  }
  if (uEyes == 5) eye *= smoothstep(aa, -aa, q.y - 0.045 - 0.75 * ox);
  return mix(eye, arc, smoothstep(0.35, 0.65, uSmile));
}

/** Desenha o rosto sobre a pele. Devolve a cor do olho e quanto do ponto é abertura do olho. */
float face(vec3 p, inout vec3 base, inout float rough, inout float metal, inout vec3 emit, float aa) {
  if (p.z < 0.25) return 0.0;
  float eyeMask = 0.0;
  vec3 ink = vec3(0.006, 0.007, 0.009);
  vec3 stroke = uEyes > 0 ? linear(uInk) : uFinish == 2 ? vec3(0.60, 0.56, 0.95) : ink;   // no corpo escuro, traço claro
  if (uEyes > 0) {
    for (int i = 0; i < 2; i++) {
      float side = i == 0 ? -1.0 : 1.0;
      vec2 q = p.xy - vec2(side * uEyeX + uGaze.x * 0.085, 0.082 + uGaze.y * 0.060);
      eyeMask = max(eyeMask, simpleEye(q, q.x * side, aa));
      if (uBrows > 0) brow(q.x * side, q.y - uGaze.y * 0.02 + 0.045, stroke, aa, base, rough, metal);
    }
    emit = uInk.r > 0.5 ? vec3(2.4) : stroke;
  } else for (int i = 0; i < 2; i++) {
    float side = i == 0 ? -1.0 : 1.0;
    vec2 c = vec2(side * 0.362, 0.078);
    vec2 q = p.xy - c;
    float ox = q.x * side;                        // positivo para fora do rosto
    float W = 0.265;
    float nx = ox / W;
    float shape = sat(1.0 - nx * nx);
    float open = clamp(uOpen, 0.0, 1.2);
    float tilt = uTilt * ox * 0.55;
    float yu = 0.192 * open * pow(shape, 0.50) + tilt + 0.008;
    float yl = -0.146 * min(open, 1.0) * (1.0 - 0.5 * uSmile) * pow(shape, 0.72) + uSmile * 0.062 * shape - 0.004;
    float within = 1.0 - abs(nx);
    float d = min(min(yu - q.y, q.y - yl), within * W);
    float inside = smoothstep(-aa, aa, d);

    // órbita: a pele escurece um pouco em volta, a pálpebra de cima tem volume e vinco
    float reach = smoothstep(1.22, 0.95, abs(nx));
    base *= 1.0 - 0.20 * exp(-max(-d, 0.0) / 0.030) * reach;
    float above = q.y - yu;
    float lidline = 0.020 * (1.0 - 0.45 * abs(nx)) + max(uTilt, 0.0) * 0.010;
    if (abs(nx) < 1.12) {
      float line = smoothstep(-aa, aa, above) * band(above, lidline, aa) * smoothstep(1.12, 0.96, abs(nx));
      base = mix(base, ink, line * 0.96);
      rough = mix(rough, 0.25, line);
      metal *= 1.0 - line;
      float lid = smoothstep(lidline, lidline + 0.012, above) * smoothstep(lidline + 0.060, lidline + 0.026, above) * reach;
      base *= 1.0 + 0.30 * lid;
      base *= 1.0 - 0.34 * exp(-pow((above - lidline - 0.070) / 0.012, 2.0)) * reach;
      float below = yl - q.y;
      base *= 1.0 + 0.34 * exp(-pow((below - 0.016) / 0.008, 2.0)) * reach;
      base = mix(base, ink, 0.55 * smoothstep(-aa, aa, below) * band(below, 0.006, aa) * reach);
    }

    if (uTrait == 3) {                              // três cílios no canto de fora
      float lash = 0.0;
      for (int j = 0; j < 3; j++) {
        float k = float(j), bx = W * (0.50 + 0.23 * k), rise = sat(1.0 - pow(bx / W, 2.0));
        vec2 a = vec2(bx, 0.192 * open * pow(rise, 0.5) + uTilt * bx * 0.55 + 0.024);
        vec2 b = a + vec2(0.045 + 0.028 * k, 0.092 - 0.026 * k);
        vec2 pa = vec2(ox, q.y) - a, ba = b - a;
        float h = sat(dot(pa, ba) / dot(ba, ba));
        lash = max(lash, band(length(pa - ba * h), 0.018 * (1.0 - 0.7 * h), aa));
      }
      base = mix(base, stroke, lash);
      metal *= 1.0 - lash;
      rough = mix(rough, 0.4, lash);
    }

    if (inside > 0.0) {
      vec3 white = linear(vec3(0.945, 0.955, 0.975));
      white *= 1.0 - 0.52 * exp(-max(yu - q.y, 0.0) / 0.040);          // sombra da pálpebra
      white *= 1.0 - 0.24 * smoothstep(0.45, 1.0, abs(nx));
      white *= 1.0 - 0.10 * exp(-max(q.y - yl, 0.0) / 0.020);
      vec2 center = c + vec2(uGaze.x * 0.078, uGaze.y * 0.056 - 0.008);
      vec2 r = p.xy - center;
      float rr = length(r);
      float R = 0.128;
      float a = atan(r.y, r.x);
      float fibers = 0.80 + 0.40 * noise(vec3(a * 16.0, rr * 40.0, side));
      vec3 iris = uIris * mix(1.6, 0.50, smoothstep(0.036, R, rr)) * fibers + vec3(0.012);
      iris += uIris * 1.6 * smoothstep(0.018, -0.090, r.y) * smoothstep(R, 0.052, rr);      // luz que atravessa a íris
      iris *= 1.0 - 0.55 * smoothstep(-0.012, 0.10, r.y);
      iris = mix(iris, uIris * 0.10, smoothstep(R - 0.024, R - 0.005, rr));                    // anel do limbo
      iris = mix(iris, vec3(0.002), band(rr, 0.062, aa));                                     // pupila
      vec3 eye = mix(white, iris, band(rr, R, aa));
      eye *= 1.0 - 0.45 * exp(-max(yu - q.y, 0.0) / 0.028);
      // reflexos: uma janela grande no alto e um ponto embaixo, presos à luz (andam menos que a íris)
      vec2 k = p.xy - (center * 0.55 + c * 0.45) - vec2(-0.046, 0.054);
      float win = smoothstep(aa * 2.0, -aa, max(abs(k.x + k.y * 0.25) - 0.026, abs(k.y) - 0.021) - 0.008);
      vec2 k2 = p.xy - (center * 0.7 + c * 0.3) - vec2(0.040, -0.036);
      float dot_ = band(length(k2), 0.012, aa);
      float light = 0.80 + 0.28 * sat(dot(normalize(vec3(q / 0.34, 1.0)), KEY));
      emit = mix(emit, eye * light * 0.86 + vec3(2.6) * win + vec3(0.9) * dot_, inside);
      eyeMask = max(eyeMask, inside);
    }

    if (uBrows > 0) brow(ox, q.y, stroke * 1.6, aa, base, rough, metal);
  }

  if (uMouth > 0) {
    // no rosto simples a boca é menor e fica perto dos olhos
    vec2 m = uEyes > 0 ? (p.xy - vec2(uGaze.x * 0.05, -0.205 + uGaze.y * 0.035)) / 0.62 : p.xy - vec2(0.0, -0.44);
    if (uEyes > 0) aa /= 0.62;
    float groove = 0.0, lip = 0.0, hollow = 0.0;
    if (uMouth <= 3) {
      float a0 = uMouth == 2 ? -0.155 : -0.19, a1 = uMouth == 2 ? 0.205 : uMouth == 3 ? 0.14 : 0.19;
      if (uMouth == 3) a0 = -0.14;
      float x = clamp(m.x, a0, a1);
      float y = uMouth == 1 ? 1.55 * x * x - 0.034 : uMouth == 2 ? 1.05 * x * x + 0.15 * x - 0.024 : -0.006 + 0.10 * x * x;
      float t = sat(1.0 - pow((x - 0.5 * (a0 + a1)) / (0.5 * (a1 - a0)), 2.0));
      float w = 0.005 + 0.012 * pow(t, 0.6);
      if (uEyes > 0) w = 0.036;                      // traço de caneta, da mesma espessura dos olhos
      float dist = length(vec2(m.x - x, m.y - y));
      groove = band(dist, w, aa);
      lip = exp(-pow((m.y - y + w + 0.010) / 0.008, 2.0)) * smoothstep(0.03, 0.0, abs(m.x - x));
      base *= 1.0 - 0.22 * exp(-pow((m.y - y - w - 0.012) / 0.014, 2.0)) * smoothstep(0.03, 0.0, abs(m.x - x));
    } else if (uMouth == 4) {
      float x = m.x / 0.175;
      float top = 0.020 * x * x - 0.002, bottom = -0.140 * sat(1.0 - x * x) + 0.020 * x * x;
      float d = min(top - m.y, m.y - bottom);
      d = min(d, (1.0 - abs(x)) * 0.175);
      hollow = smoothstep(-aa, aa, d);
      lip = exp(-pow((bottom - m.y - 0.010) / 0.009, 2.0)) * sat(1.0 - x * x);
      float tongue = band(length(vec2(m.x / 1.55, m.y + 0.118)), 0.055, aa) * hollow;
      base = mix(base, vec3(0.022, 0.003, 0.005), hollow);
      base = mix(base, linear(vec3(0.86, 0.36, 0.44)), tongue);
      metal *= 1.0 - hollow;
      rough = mix(rough, 0.55, hollow);
    } else {
      float dist = abs(length(m + vec2(0.0, 0.01)) - 0.058);
      groove = band(dist, uEyes > 0 ? 0.030 : 0.019, aa);
      hollow = band(length(m + vec2(0.0, 0.01)), 0.050, aa);
      base = mix(base, vec3(0.020, 0.003, 0.005), hollow);
    }
    if (uEyes > 0) {
      eyeMask = max(eyeMask, groove);
      aa *= 0.62;
    } else {
      base = mix(base, stroke, groove * 0.97);
      metal *= 1.0 - groove;
      base *= 1.0 + 0.50 * lip * (1.0 - groove);
    }
  }

  if (uTrait == 1 || uTrait == 2) {
    vec2 near = uEyes > 0 ? vec2(0.12, -0.12) : vec2(0.0);           // acompanham os olhos mais juntos
    for (int i = 0; i < 2; i++) {
      float side = i == 0 ? -1.0 : 1.0;
      if (uTrait == 1) {                             // bochechas coradas
        vec2 d = (p.xy - vec2(side * (0.60 - near.x), -0.26 - near.y)) / vec2(0.17, 0.11);
        float blush = exp(-dot(d, d) * 1.8);
        base = mix(base, uFinish >= 3 ? mix(linear(uSecond), vec3(1.0, 0.72, 0.74), 0.55) : linear(vec3(1.0, 0.40, 0.50)), blush * 0.9);
        metal *= 1.0 - blush * 0.75;
        rough = mix(rough, 0.62, blush);
      } else {                                       // sardas
        float spots = 0.0;
        for (int j = 0; j < 5; j++) {
          vec2 at = j == 0 ? vec2(0.48, -0.22) : j == 1 ? vec2(0.60, -0.20) : j == 2 ? vec2(0.55, -0.30)
                  : j == 3 ? vec2(0.67, -0.29) : vec2(0.42, -0.30);
          spots = max(spots, band(length(p.xy - vec2(side * (at.x - near.x), at.y - near.y)), j > 2 ? 0.017 : 0.022, aa));
        }
        base = mix(base, linear(vec3(0.42, 0.20, 0.10)), spots * 0.9);
        metal *= 1.0 - spots;
      }
    }
  }
  if (uTrait == 4) {                                 // zinco de surfista: dois riscos de dedo em cada bochecha
    float cheek = uEyes > 0 ? uEyeX + 0.20 : 0.60;
    for (int i = 0; i < 4; i++) {
      float side = i < 2 ? -1.0 : 1.0, row = float(i % 2);
      vec2 d = p.xy - vec2(side * (cheek + 0.012 * row), -0.115 - 0.098 * row);
      d.y -= d.x * side * 0.22;
      d.x -= clamp(d.x, -0.088, 0.088);
      float smear = band(length(d), 0.031 + 0.007 * (noise(p * 26.0) - 0.5), aa);
      base = mix(base, linear(row > 0.5 ? vec3(0.97, 0.96, 0.92) : vec3(0.78, 0.96, 0.17)), smear * 0.97);
      rough = mix(rough, 0.75, smear);
      metal *= 1.0 - smear;
    }
  }
  if (uTrait == 5) {                                 // curativo atravessado, de quem caiu do skate
    vec2 d = p.xy - vec2(uEyes > 0 ? uEyeX + 0.22 : 0.60, -0.15);
    d = mat2(0.86, 0.51, -0.51, 0.86) * d;
    vec2 e = abs(d) - vec2(0.095, 0.010);
    float strip = band(length(max(e, 0.0)) + min(max(e.x, e.y), 0.0), 0.046, aa);
    float pad = smoothstep(aa, -aa, max(abs(d.x) - 0.045, abs(d.y) - 0.040));
    vec2 hole = abs(abs(d) - vec2(0.098, 0.018));
    vec3 tape = mix(linear(vec3(0.93, 0.74, 0.55)), linear(vec3(0.97, 0.86, 0.72)), pad);
    tape *= 1.0 - 0.55 * band(length(hole), 0.007, aa);
    base = mix(base, tape, strip);
    rough = mix(rough, 0.8, strip);
    metal *= 1.0 - strip;
  }
  return eyeMask;
}

/** Vinil de brinquedo: cor viva com uma luz da segunda cor por dentro, e as estampas de praia e de rua por cima. */
void toy(vec3 p, vec3 n, inout vec3 base, inout float rough, float aa) {
  vec3 second = linear(uSecond), sand = linear(vec3(0.965, 0.925, 0.83));
  // a luz de dentro mora embaixo e segue o olhar de leve
  vec2 g = p.xy - vec2(0.10 + uGaze.x * 0.30, -0.95 + uGaze.y * 0.22);
  float inner = exp(-dot(g, g) * 1.25);
  vec3 deep = base * mix(0.62, 1.0, smoothstep(1.05, 0.25, p.y));
  if (uFinish == 3) {
    base = mix(deep, second, inner * 0.92);
  } else if (uFinish == 4) {                         // faixas de prancha e de van dos anos 70, subindo de um lado ao outro
    float wave = p.y + 0.60 - 0.30 * smoothstep(-0.75, 0.95, p.x) - 0.10 * sin(p.x * 2.3 + 0.6);
    base = mix(deep, second, inner * 0.35);
    vec3 stripes[4] = vec3[4](sand, second, mix(base, vec3(0.0), 0.45), sand);
    for (int i = 0; i < 4; i++) {
      float at = wave + 0.115 * float(i);
      float line = smoothstep(-aa, aa, at) * smoothstep(-aa, aa, 0.094 - at);
      base = mix(base, stripes[i], line);
    }
  } else if (uFinish == 5) {                         // barra xadrez
    base = mix(deep, second, inner * 0.30);
    float turn = atan(p.x, p.z) / 6.28318 * 28.0, row = (p.y + 0.34) / 0.185;
    float even = (step(0.5, fract(turn * 0.5)) - 0.5) * (step(0.5, fract(row * 0.5)) - 0.5) > 0.0 ? 1.0 : 0.0;
    float zone = smoothstep(aa, -aa, p.y + 0.34);
    base = mix(base, mix(linear(vec3(0.09, 0.10, 0.12)), sand, even), zone);
    base = mix(base, second, zone * smoothstep(aa, -aa, abs(p.y + 0.36) - 0.022));
  } else {                                           // tie-dye: espiral torcida a partir do ombro
    vec2 c = p.xy - vec2(-0.30, 0.42);
    float r = length(c);
    float swirl = sin(atan(c.y, c.x) * 3.0 + r * 6.5 + noise(p * 4.0) * 1.7);
    float bleed = noise(p * 9.0) * 0.35;
    base = mix(deep, second, smoothstep(-0.15, 0.45, swirl + bleed - 0.15) * 0.95);
    base = mix(base, sand, smoothstep(0.80, 1.05, swirl + bleed) * 0.55);
    rough = 0.42;
  }
}

void main() {
  if (uKind == 4) {
    float r = length(vLocal.xy) / 1.05;
    float a = uOpacity * pow(max(0.0, 1.0 - r), 1.5) + 0.35 * uOpacity * pow(max(0.0, 1.0 - r * 1.9), 2.0);
    outColor = vec4(uColor * a, a);
    return;
  }
  vec3 n = normalize(vNormal);
  vec3 v = normalize(uCamera - vPos);
  if (dot(n, v) < 0.0) n = -n;
  vec3 base = linear(uColor);
  float rough = uRough, metal = uMetal, alpha = uOpacity;
  vec3 emit = vec3(0.0);
  float eyeMask = 0.0, star = 0.0;
  float aa = max(length(fwidth(vLocal.xy)) * 0.65, 0.0015);

  if (uKind == 1) {
    if (uFinish < 3) {                               // grão do metal acetinado
      float grain = noise(vLocal * 120.0) - 0.5;
      base *= 1.0 + 0.11 * grain + 0.05 * (noise(vLocal * 9.0) - 0.5);
      rough = sat(rough + 0.08 * grain);
    } else toy(vLocal, n, base, rough, aa);
    if (uFinish == 1) {                              // holográfico: a cor muda com o ângulo
      float h = sat(dot(n, v)) * 1.35 + vLocal.y * 0.34 + vLocal.x * 0.24 + noise(vLocal * 2.6) * 0.32;
      base = mix(base, 0.56 + 0.44 * cos(6.28318 * (h + vec3(0.0, 0.33, 0.67))), 0.80);
    } else if (uFinish == 2) {                       // galáxia: nebulosas e estrelas presas ao corpo
      float cloud = noise(vLocal * 2.4) * 0.65 + noise(vLocal * 6.0) * 0.35;
      base = mix(base, linear(vec3(0.52, 0.20, 0.72)), smoothstep(0.42, 0.76, cloud));
      base = mix(base, linear(vec3(0.08, 0.50, 0.70)), smoothstep(0.55, 0.86, noise(vLocal * 3.3 + 7.0)) * 0.8);
      vec3 cell = floor(vLocal * 14.0), off = fract(vLocal * 14.0) - 0.5;
      off -= (vec3(hash(cell + 1.0), hash(cell + 2.0), hash(cell + 5.0)) - 0.5) * 0.7;      // fora da grade
      float twinkle = hash(cell + 3.0);
      star = step(0.70, hash(cell)) * smoothstep(0.10 + 0.24 * twinkle, 0.03, length(off)) * (0.35 + twinkle);
    }
    eyeMask = face(vLocal, base, rough, metal, emit, aa);
  }
  if (uKind == 5) base *= linear(texture(uMap, vUv).rgb);
  if (uKind == 3) {                                  // feltro: fibras e penugem na borda
    vec3 g = vec3(noise(vPos * 70.0), noise(vPos * 70.0 + 9.1), noise(vPos * 70.0 + 23.7)) - 0.5;
    n = normalize(n + g * 0.30);
    base *= 0.80 + 0.42 * noise(vPos * 190.0) + 0.10 * (noise(vPos * 14.0) - 0.5);
    rough = 0.95;
  }
  if (uKind == 6) {                                  // fios ao longo de cada mecha
    float strand = noise(vec3(vUv.x * 58.0, vUv.y * 3.0, 4.0)) * 0.65 + noise(vec3(vUv.x * 150.0, vUv.y * 5.0, 11.0)) * 0.35;
    base *= 0.18 + 1.9 * strand * strand;
    rough = 0.26 + 0.34 * strand;
  }

  vec3 r = reflect(-v, n);
  float nv = sat(dot(n, v));
  float vis = shadow();
  vec3 key = normalize(KEY), fill = normalize(FILL);
  vec3 f0 = mix(vec3(0.045), base, metal);
  vec3 fresnel = f0 + (max(vec3(1.0 - rough), f0) - f0) * pow(1.0 - nv, 5.0);
  float ndl = max(0.0, dot(n, key));
  vec3 irradiance = env(n, 1.0) * 0.50 + vec3(1.25, 1.17, 1.05) * ndl * vis + vec3(0.22, 0.27, 0.36) * max(0.0, dot(n, fill));
  irradiance += vec3(0.20, 0.15, 0.11) * max(0.0, -n.y);                               // luz que volta da mesa
  vec3 color = base * irradiance * (1.0 - metal) + env(r, rough) * fresnel * mix(0.62, 1.0, vis);
  color += base * metal * (0.42 * ndl * vis + 0.04) * rough * 1.9;
  // brilho principal (GGX)
  vec3 h = normalize(key + v);
  float a2 = max(0.002, rough * rough * rough * rough);
  float nh = max(0.0, dot(n, h));
  float den = nh * nh * (a2 - 1.0) + 1.0;
  float ggx = a2 / max(1e-4, 3.14159 * den * den);
  color += fresnel * min(ggx, 14.0) * 0.30 * ndl * vis;
  // contraluz que separa a silhueta do fundo
  color += vec3(0.55, 0.62, 0.78) * pow(1.0 - nv, 3.0) * max(0.0, dot(n, normalize(vec3(0.65, 0.35, -0.68)))) * 0.55;
  if (uKind == 3) color += base * pow(1.0 - nv, 2.2) * 0.75;
  if (uKind == 6) {                                  // reflexo alongado do cabelo
    float sheen = pow(sat(1.0 - abs(dot(n, normalize(vec3(-0.2, 0.55, 0.8))) - 0.82) * 4.0), 3.0);
    color += vec3(0.16, 0.14, 0.12) * sheen * vis;
  }
  // sombra de contato: escurece onde o corpo chega perto do chão
  color *= mix(0.55, 1.0, smoothstep(-1.18, -0.40, vPos.y));
  color += base * uGlow;
  if (uKind == 1 && uFinish >= 3) {                 // a borda acende como borracha translúcida
    color += base * (0.16 + 0.55 * pow(1.0 - nv, 2.0)) + linear(uSecond) * 0.30 * pow(1.0 - nv, 3.0) * sat(0.4 - n.y);
  }
  if (uKind == 1 && uFinish == 2) color += vec3(1.5, 1.4, 1.7) * star + linear(vec3(0.46, 0.36, 0.96)) * pow(1.0 - nv, 2.4) * 0.8;

  if (eyeMask > 0.0) color = mix(color, emit * mix(0.58, 1.0, vis) + env(r, 0.02) * 0.035, eyeMask);

  if (uKind == 2) {                                   // lente e acrílico: tinta + reflexo por cima
    float edge = pow(1.0 - nv, 3.0);
    vec3 shine = env(r, 0.03);
    // coordenadas da própria peça: o reflexo fica preso ao vidro quando a cabeça gira
    vec2 side = vec2(vLocal.x < 0.0 ? vLocal.x + 0.372 : vLocal.x - 0.372, vLocal.y - 0.082);
    // reflexo de janela: dois vidros no alto da lente
    float sx = side.x - side.y * 0.30;
    float pane = smoothstep(0.010, -0.006, max(abs(sx + 0.085) - 0.045, abs(side.y - 0.070) - 0.042))
               + smoothstep(0.010, -0.006, max(abs(sx - 0.020) - 0.040, abs(side.y - 0.070) - 0.042));
    if (metal > 0.5) {                                // espelhada: pôr do sol refletido
      float y = sat((side.y + 0.13) / 0.27);
      float cloud = noise(vec3(vLocal.x * 9.0, vLocal.y * 34.0, 2.0)) * 0.6 + noise(vec3(vLocal.x * 22.0, vLocal.y * 60.0, 7.0)) * 0.4;
      vec3 low = base * 0.20, mid = base * 1.15;
      vec3 high = mix(base, linear(vec3(1.0, 0.80, 0.30)), 0.82) * 1.5;
      color = mix(low, mid, smoothstep(0.05, 0.45, y));
      color = mix(color, high, smoothstep(0.38, 0.62, y) * smoothstep(0.82, 0.58, y));
      color = mix(color, base * 0.55, smoothstep(0.66, 0.95, y));
      color *= 0.82 + 0.45 * smoothstep(0.35, 0.75, cloud) * smoothstep(0.3, 0.6, y);
      color += shine * base * 0.35 + vec3(0.55) * pane * 0.55;
    } else {
      color = base * (0.42 + uGlow) + shine * (0.07 + edge) + vec3(0.66, 0.78, 1.0) * pane * 0.85;
      color += vec3(0.30, 0.45, 0.80) * smoothstep(0.02, 0.16, side.y) * 0.12;
      alpha = clamp(alpha + edge * 0.55 + pane * 0.42 + dot(shine, vec3(0.02)), 0.0, 0.96);
    }
  }
  if (uKind == 8) {                                   // acrílico colorido: cor funda, borda acesa e janelas refletidas
    float streak = smoothstep(0.035, 0.0, abs(vLocal.x + vLocal.y * 1.4 - 0.02) - 0.07)
                 + 0.7 * smoothstep(0.025, 0.0, abs(vLocal.x + vLocal.y * 1.4 - 0.28) - 0.03);
    color = base * (0.08 + 0.34 * ndl + 0.14 * sat(n.y)) + base * pow(1.0 - nv, 2.0) * 0.75;
    color += env(r, 0.03) * 0.035 + vec3(0.45, 0.9, 0.55) * streak * 0.14;
  }
  if (uKind == 7) {                                   // óculos-tela: olhos de pixel que seguem o olhar
    vec2 q = vec2(vLocal.x < 0.0 ? vLocal.x + 0.372 : vLocal.x - 0.372, vLocal.y - 0.082);
    float cell = 0.040;
    vec2 look = vec2(uGaze.x * 0.065, uGaze.y * 0.045);
    vec2 g = (floor((q - look) / cell) + 0.5) * cell;
    float open = clamp(uOpen, 0.08, 1.0);
    float arch = 0.075 * open * (1.0 - pow(g.x / 0.115, 2.0)) * (uSmile > 0.5 ? 1.0 : 0.0);
    float on = uSmile > 0.5
      ? step(abs(g.y - arch + 0.02), cell * 0.75) * step(abs(g.x), 0.115)
      : step(abs(g.x), 0.065) * step(abs(g.y), 0.100 * open);
    vec2 inner = abs(fract((q - look) / cell) - 0.5);
    float pixel = step(max(inner.x, inner.y), 0.40);
    color = vec3(0.004, 0.012, 0.006) + env(r, 0.04) * 0.035;
    color += linear(vec3(0.62, 1.0, 0.30)) * on * pixel * 1.5;
    color += linear(vec3(0.3, 0.8, 0.2)) * 0.06 * step(0.5, fract(q.y / 0.016));
    alpha = 1.0;
  }
  if (uKind == 9) {                                   // vidro de capacete: quase invisível de frente, brilho na borda
    float edge = pow(1.0 - nv, 2.4);
    vec3 shine = env(r, 0.02);
    color = base * (0.10 + edge * 0.9) + shine * (0.35 + edge * 0.9);
    alpha = clamp(alpha + edge * 0.6 + dot(shine, vec3(0.05)), 0.0, 0.92);
  }
  color = pow(tonemap(color * 0.96), vec3(1.0 / 2.2));
  outColor = vec4(color * alpha, alpha);              // alfa pré-multiplicado
}`;
