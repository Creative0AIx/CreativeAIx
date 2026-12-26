// Praia tropical: mar turquesa transparente sobre areia branca, coqueiros, vegetacao de restinga, ilhas verdes e
// nuvens de tarde.
// exposure: 0.8
// samples: 176
// saturation: 1.2
#define WATER_Y 0.0
#define STEPS 280
#define TMAX 900.0
#define MIE 0.8

vec3 sunDir() { return normalize(vec3(-0.55, 0.55, 0.2)); }
vec3 sunColor() { return sunlight(sunDir()) * 4.6; }
float sunSize() { return 0.01; }
vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.55; }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) + vec3(0.05, 0.06, 0.08); }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 14);
  vec4 cu = cloudLayer(ro, rd, 650.0, 0.0022, 0.55, sunColor() * 0.36, skyBase(vec3(0, 1, 0), 6) * 1.5 + 0.12);
  col = mix(col, cu.rgb, cu.a);
  vec4 hi = cloudLayer(ro, rd, 2500.0, 0.0005, 0.56, sunColor() * 0.22, skyBase(vec3(0, 1, 0), 6) * 1.2);
  return mix(col, hi.rgb, hi.a * 0.5);
}

float islands(vec2 xz) {
  float h = -20.0;
  vec2 a = (xz - vec2(-190.0, -420.0)) * vec2(1.0, 1.6);
  h = max(h, 34.0 * exp(-dot(a, a) / 7000.0) - 5.0);
  vec2 b = (xz - vec2(210.0, -330.0)) * vec2(1.0, 1.4);
  h = max(h, 46.0 * exp(-dot(b, b) / 8000.0) - 6.0);
  vec2 c = (xz - vec2(120.0, -520.0));
  h = max(h, 30.0 * exp(-dot(c, c) / 9000.0) - 5.0);
  return h > -4.0 ? h + 5.0 * (eroded(xz * 0.05, 6) - 0.7) : h;
}
float terrain(vec2 xz) {
  // praia em curva: seca embaixo a esquerda, rasa e turquesa para a direita, fundo que escurece ao longe
  float wrap_ = smoothstep(-34.0, -4.0, xz.y);
  float left = max(0.0, -xz.x - 2.0), right = max(0.0, xz.x - 6.0);
  float shore = xz.y - 8.0 + wrap_ * (0.06 * left * left / (1.0 + 0.04 * left) + 0.09 * right * right / (1.0 + 0.04 * right)) - 2.2 * sin(xz.x * 0.11 + 0.8) - 1.6 * (fbm(vec2(xz.x * 0.09, 1.0)) - 0.5);
  float h = shore > 0.0 ? min(0.11 * shore, 1.05 + 0.25 * noise(xz * 0.1)) : max(-4.5, 0.075 * shore);
  h += 0.07 * (fbm(xz * 0.35) - 0.5) + (shore < 0.0 ? 0.35 * (fbm(xz * 0.09 + 3.0) - 0.5) : 0.0);
  return max(h, islands(xz));
}

// coqueiro: tronco curvo anelado e folhas arqueadas com foliolos
float frond(vec3 q, float len) {
  float s = q.x / len;
  if (s < -0.05 || s > 1.02) return length(q - vec3(clamp(q.x, 0.0, len), 0.0, 0.0)) * 0.8 + 0.05;
  float y = q.y - (q.x * 0.55 - q.x * q.x * 1.1 / len);
  float w = len * 0.16 * sin(PI * pow(sat(s), 0.75)) + 0.02;
  float leaf = fract((q.x - abs(q.z) * 0.85) * 3.1);
  float gap = smoothstep(0.0, 0.5, abs(q.z) / w) * step(0.62, leaf);
  float blade = max(abs(y + abs(q.z) * 0.45) - 0.018, abs(q.z) - w + gap * w * 0.85);
  float rib = max(length(vec2(y, q.z)) - 0.05 * (1.0 - s), 0.0);
  return min(blade, rib);
}
vec2 palm(vec3 p, vec3 root, float H, float lean, float seed) {
  vec3 top = root + vec3(lean, H, 0.0);
  float bound = sdCapsule(p, root, top, H * 0.5);
  if (bound > 0.8) return vec2(bound, 4.0);
  float h = sat((p.y - root.y) / H);
  vec3 axis = root + vec3(lean * h * h, p.y - root.y, 0.0);
  float ring = 0.018 * smoothstep(0.6, 1.0, fract((p.y - root.y) * 3.4));
  float trunk = max(length(p.xz - axis.xz) - (0.27 - 0.11 * h) - ring, max(root.y - p.y, p.y - top.y));
  vec2 res = vec2(trunk * 0.8, 4.0);
  vec3 q = p - top;
  float a = atan(q.z, q.x);
  for (int k = -1; k <= 1; k++) {
    float spread = TAU / 9.0;
    float idx = floor((a - seed) / spread + 0.5) + float(k);
    float ang = idx * spread + seed;
    float w = hash11(mod(idx, 9.0) + seed * 7.0);
    vec3 l = vec3(q.x * cos(ang) + q.z * sin(ang), q.y - 0.35 * (w - 0.3), -q.x * sin(ang) + q.z * cos(ang));
    l.xy = rot((w - 0.55) * 0.75) * l.xy;
    res = opU(res, vec2(frond(l, H * (0.38 + 0.08 * w)) * 0.55, 5.0));
  }
  float nuts = min(sdSphere(q - vec3(0.2, -0.22, 0.12), 0.2), sdSphere(q - vec3(-0.18, -0.26, -0.1), 0.2));
  return opU(res, vec2(nuts, 4.0));
}
vec2 palms(vec3 p) {
  vec2 r = palm(p, vec3(-13.0, 0.4, 8.0), 10.5, 3.4, 0.4);
  r = opU(r, palm(p, vec3(-17.0, 0.7, 3.0), 8.6, 2.2, 1.7));
  return opU(r, palm(p, vec3(18.5, 0.25, 1.0), 9.8, -4.2, 2.9));
}
float props(vec3 p) {
  float d = sdEllipsoid(p - vec3(12.5, -0.1, 4.5), vec3(1.3, 0.75, 1.0));
  d = min(d, sdEllipsoid(p - vec3(14.0, -0.2, 6.0), vec3(0.7, 0.5, 0.6)));
  if (d < 0.7) d += (fbm3(p * 2.2) - 0.5) * 0.35 + (vnoise3(p * 11.0) - 0.5) * 0.04;
  return d;
}
// Vegetacao de restinga nas laterais (o centro fica limpo, atras do texto do app): capim de duna, salsa-da-praia
// (folhas rasteiras e flores) e moitas de uva-da-praia. y e sempre a altura sobre a areia.
float tuft(vec3 q, float seed) {
  float bound = length(q - vec3(0.0, 0.65, 0.0)) - 1.6;
  if (bound > 0.2) return bound;
  float d = 1e5;
  for (int i = 0; i < 19; i++) {
    float fi = float(i);
    float a = fi * 2.39996 + seed * 6.0;                         // angulo aureo: folhas espalhadas sem repetir
    float r = 0.15 + 0.95 * hash11(fi + seed * 31.0);
    float len = 0.85 + 0.85 * hash11(fi * 3.1 + seed * 17.0);
    vec3 dir = vec3(cos(a), 0.0, sin(a));
    vec3 mid = dir * r * 0.35 + vec3(0.0, len * 0.78, 0.0);
    vec3 tip = dir * r + vec3(0.0, len * (1.0 - 0.5 * r), 0.0);
    d = min(d, sdTaper(q, dir * 0.08, mid, 0.05, 0.036));
    d = min(d, sdTaper(q, mid, tip, 0.036, 0.005));
  }
  return d;
}
const vec3 TUFTS[14] = vec3[](                                   // x, z, tamanho
  vec3(-9.0, 14.4, 1.05), vec3(-7.2, 16.4, 0.7), vec3(-11.0, 14.6, 1.2), vec3(-9.8, 16.8, 0.8),
  vec3(-14.6, 9.6, 1.1), vec3(-12.0, 10.2, 0.8), vec3(-16.4, 6.0, 1.2),
  vec3(10.2, 15.0, 1.0), vec3(11.8, 14.0, 1.25), vec3(8.4, 16.5, 0.65), vec3(12.8, 16.0, 0.85),
  vec3(17.2, 5.2, 1.1), vec3(19.8, 3.0, 1.0), vec3(15.8, 8.0, 0.8));
float grass(vec3 p, float y) {
  float d = 1e5;
  for (int i = 0; i < 14; i++) {
    vec3 t = TUFTS[i];
    vec3 q = vec3(p.x - t.x, y, p.z - t.y) / t.z;
    d = min(d, tuft(q, float(i) * 0.37) * t.z);
  }
  return d;
}
float patches(vec2 xz) {
  float m = 1.0 - length((xz - vec2(-9.2, 15.3)) / vec2(3.6, 2.4));
  m = max(m, 1.0 - length((xz - vec2(10.6, 14.6)) / vec2(4.0, 2.8)));
  m = max(m, 1.0 - length((xz - vec2(-13.8, 9.2)) / vec2(3.8, 2.6)));
  m = max(m, 1.0 - length((xz - vec2(17.6, 4.0)) / vec2(3.4, 3.2)));
  return m + 0.8 * (noise(xz * 1.3) - 0.5);
}
vec2 vines(vec3 p, float y) {
  if (y > 0.7) return vec2(y - 0.5, 7.0);
  if (patches(p.xz) < -0.7) return vec2(0.5, 7.0);
  const float C = 0.27;
  vec2 id = floor(p.xz / C), r = hash22(id);
  vec2 c = (id + 0.4 + 0.2 * r) * C;
  if (patches(c) < 0.14) return vec2(0.07, 7.0);
  vec3 q = vec3(p.x - c.x, y - 0.05 - 0.09 * hash12(id + 3.0), p.z - c.y);
  q.xy = rot((r.x - 0.5) * 1.0) * q.xy;
  q.zy = rot((r.y - 0.5) * 1.0) * q.zy;
  vec2 res = vec2(sdEllipsoid(q, vec3(0.108, 0.026, 0.108)), 7.0);
  if (hash12(id + 11.0) > 0.93) res = opU(res, vec2(sdEllipsoid(q - vec3(0.0, 0.11, 0.0), vec3(0.07, 0.048, 0.07)), 8.0));
  res.x = min(res.x, 0.07);                                       // nunca saltar a celula vizinha
  return res;
}
float bush(vec3 q, vec3 r) {
  float bound = sdEllipsoid(q, r);
  if (bound > 0.3) return bound;
  const float C = 0.4;
  vec3 id = floor(q / C), f = q - (id + 0.5) * C;
  float h = hash13(id + 1.3), h2 = hash13(id + 7.1);
  f.xy = rot((h - 0.5) * 2.2) * f.xy;
  f.zy = rot((h2 - 0.5) * 2.2) * f.zy;
  float leaf = hash13(id + 4.7) > 0.12 ? sdEllipsoid(f, vec3(0.19, 0.035, 0.19)) : 0.2;
  float core = sdEllipsoid(q, r * 0.55) + 0.25 * (vnoise3(q * 3.0) - 0.5);   // miolo fechado, sem ver atraves
  return min(max(min(leaf, C * 0.25), bound), core);
}
vec2 plants(vec3 p, float ground) {
  float y = p.y - ground;
  vec2 res = vec2(grass(p, y) * 0.85, 6.0);
  res = opU(res, vines(p, y));
  float b = bush(vec3(p.x + 13.4, y - 0.75, p.z - 12.4), vec3(2.3, 1.35, 1.8));
  b = min(b, bush(vec3(p.x + 17.0, y - 0.6, p.z - 7.0), vec3(2.4, 1.3, 1.8)));
  b = min(b, bush(vec3(p.x - 14.2, y - 0.7, p.z - 11.6), vec3(2.4, 1.3, 1.9)));
  b = min(b, bush(vec3(p.x - 21.0, y - 0.6, p.z - 2.0), vec3(2.6, 1.4, 2.0)));
  return opU(res, vec2(b * 0.9, 9.0));
}
vec2 map(vec3 p) {
  float h = terrain(p.xz);
  vec2 res = vec2((p.y - h) * 0.6, 1.0);
  if (p.z > -12.0 && p.y > -1.0) res = opU(res, palms(p));
  res = opU(res, vec2(props(p), 2.0));
  if (p.z > -1.0 && p.y < 4.0 && abs(p.x) < 26.0) res = opU(res, plants(p, h));
  return res;
}

Mat material(float id, vec3 p, inout vec3 n) {
  if (id > 8.5) return Mat(mix(vec3(0.016, 0.06, 0.008), vec3(0.085, 0.14, 0.024), noise(p.xz * 3.1 + p.y * 2.0)), 0.55, 0.03, 0.0, vec3(0), 0);
  if (id > 7.5) return matte(mix(vec3(0.55, 0.07, 0.3), vec3(0.75, 0.32, 0.6), noise(p.xz * 9.0)), 0.6);
  if (id > 6.5) return Mat(mix(vec3(0.022, 0.085, 0.012), vec3(0.08, 0.18, 0.03), noise(p.xz * 2.4)), 0.38, 0.04, 0.0, vec3(0), 0);
  if (id > 5.5) return matte(mix(vec3(0.11, 0.17, 0.035), vec3(0.5, 0.4, 0.13), smoothstep(0.35, 0.75, noise(p.xz * 1.7 + p.y))), 0.75);
  if (id > 4.5) return Mat(mix(vec3(0.025, 0.075, 0.012), vec3(0.09, 0.14, 0.02), noise(p.xz * 2.0 + p.y)), 0.42, 0.04, 0.0, vec3(0), 0);
  if (id > 3.5) return matte(mix(vec3(0.09, 0.055, 0.03), vec3(0.2, 0.14, 0.085), noise(vec2(p.y * 3.4, p.x * 8.0))), 0.85);
  if (id > 1.5) return matte(mix(vec3(0.06, 0.05, 0.04), vec3(0.19, 0.15, 0.11), fbm3(p * 2.6)), p.y < 0.2 ? 0.45 : 0.85);
  if (islands(p.xz) > -0.5 && p.z < -100.0) {
    if (p.y < 0.7) return matte(vec3(0.24, 0.2, 0.14), 0.9);
    n = normalize(n + 0.8 * (vec3(vnoise3(p * 0.8), vnoise3(p * 0.8 + 3.0), vnoise3(p * 0.8 + 7.0)) - 0.5));
    return matte(mix(vec3(0.012, 0.035, 0.008), vec3(0.055, 0.095, 0.022), fbm(p.xz * 0.14)), 0.95);
  }
  float wet = 1.0 - smoothstep(0.015, 0.2, p.y - 0.04 * noise(p.xz * 0.9));
  vec3 sand = mix(vec3(0.62, 0.5, 0.33), vec3(0.74, 0.63, 0.45), fbm(p.xz * 0.3)) * (0.9 + 0.2 * noise(p.xz * 26.0));
  float foam = smoothstep(0.07, 0.0, abs(p.y - 0.02 - 0.05 * (fbm(p.xz * 0.7) - 0.5))) * smoothstep(0.35, 0.65, fbm(p.xz * vec2(1.3, 3.0)));
  if (p.y < -0.1) {
    float reef = smoothstep(0.58, 0.72, fbm(p.xz * 0.11 + 9.0));
    return matte(mix(sand * 1.05, vec3(0.06, 0.09, 0.05), reef * smoothstep(-0.3, -1.4, p.y)), 0.95);
  }
  if (wet > 0.5) return Mat(mix(sand * 0.6, vec3(0.85), foam), mix(0.12, 0.7, foam), 0.04, 0.0, vec3(0), 0);
  n = normalize(n + 0.3 * (vec3(vnoise3(p * 3.5), 0.0, vnoise3(p * 3.5 + 7.0)) - vec3(0.5, 0.0, 0.5))
                  + 0.18 * (vec3(vnoise3(p * 14.0), 0.0, vnoise3(p * 14.0 + 3.0)) - vec3(0.5, 0.0, 0.5)));
  return matte(mix(sand, vec3(0.85), foam), 0.95);
}

float waveH(vec2 p) {
  float chop = (fbm(p * vec2(0.4, 0.75)) - 0.5) * 0.08 + (fbm(p * 2.0) - 0.5) * 0.02;
  return chop * smoothstep(10.0, -8.0, p.y) + (noise(p * 3.6) - 0.5) * 0.004;
}
vec3 waterAbsorb() { return vec3(0.62, 0.11, 0.1); }
vec3 waterScatter() { return vec3(0.003, 0.085, 0.11); }

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = skyBase(vec3(rd.x, 0.03, rd.z), 6);
  vec3 T = exp(-max(t - 40.0, 0.0) * vec3(0.0006, 0.0009, 0.0014));
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 6.2, 27.0), vec3(0.0, 4.4, -20.0), 52.0, 0.0, 30.0); }
