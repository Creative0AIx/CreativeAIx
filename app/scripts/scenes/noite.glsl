// Via Lactea sobre um lago de montanha: cumes nevados ao luar, barraca acesa na margem e o ceu refletido.
// exposure: 1.35
// samples: 256
// saturation: 1.2
// bloom: 0.07
#define WATER_Y 0.0
#define STEPS 280
#define TMAX 700.0
#define LIGHTS 1
#define BOUNCES 3

vec3 sunDir() { return normalize(vec3(-0.55, 0.5, 0.35)); }         // luar
vec3 sunColor() { return vec3(0.075, 0.11, 0.2); }
float sunSize() { return 0.006; }

vec3 nightGradient(vec3 rd) {
  float y = max(rd.y, 0.0);
  vec3 col = mix(vec3(0.035, 0.062, 0.11), vec3(0.008, 0.016, 0.042), smoothstep(0.0, 0.35, y));
  col = mix(col, vec3(0.003, 0.006, 0.02), smoothstep(0.3, 0.9, y));
  col += vec3(0.05, 0.028, 0.02) * exp(-y * 14.0) * sat(rd.x * 1.4);          // clarao distante de vila
  return col;
}
vec3 skyLight(vec3 rd) { return nightGradient(rd) * 1.35; }

const vec3 BAND_N = vec3(0.55, 0.65, 0.24);
float starLayer(vec3 rd, float scale, float rarity) {
  vec3 p = rd * scale;
  vec3 i = floor(p), f = fract(p) - 0.5;
  float h = hash13(i);
  if (h < rarity) return 0.0;
  vec3 o = vec3(hash13(i + 11.0), hash13(i + 23.0), hash13(i + 37.0)) - 0.5;
  float d = length(f - o * 0.6);
  float m = (h - rarity) / (1.0 - rarity);
  return smoothstep(0.16, 0.02, d) * m * m * m;
}
vec3 stars(vec3 rd) {
  vec3 n = normalize(BAND_N);
  float b = dot(rd, n);
  float band = exp(-b * b * 38.0);
  vec3 core = normalize(vec3(0.3, 0.16, -0.94));
  float c = exp(-(1.0 - dot(rd, core)) * 7.0);
  float cloud = fbm3(rd * 7.0 + 3.0);
  float fine = fbm3(rd * 23.0);
  float dust = smoothstep(0.46, 0.66, fbm3(rd * 9.0 + 11.0 + 0.6 * fbm3(rd * 20.0)));
  float lane = exp(-b * b * 120.0);
  vec3 glow = mix(vec3(0.05, 0.07, 0.12), vec3(0.2, 0.14, 0.11), c) * band * (0.25 + 1.6 * cloud * cloud + 0.7 * fine * cloud);
  glow += vec3(0.16, 0.1, 0.085) * c * band * cloud * 1.6;
  glow *= 1.0 - 0.82 * dust * (0.35 + 0.65 * lane);
  float s = starLayer(rd, 260.0, 0.93) * 2.6 + starLayer(rd, 520.0, 0.88 - 0.14 * band) * 1.1 + starLayer(rd, 90.0, 0.985) * 6.0;
  float s2 = starLayer(rd, 700.0, 0.9 - 0.35 * band * (0.4 + cloud)) * 0.6 * (1.0 - 0.7 * dust * lane);
  vec3 tint = mix(vec3(0.75, 0.84, 1.0), vec3(1.0, 0.86, 0.68), hash13(floor(rd * 260.0)));
  return glow * 1.15 + tint * (s + s2) * 1.6;
}
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = nightGradient(rd);
  float horizon = smoothstep(0.0, 0.12, rd.y);
  return col + stars(rd) * horizon;
}

float terrain(vec2 xz) {
  float d = length((xz - vec2(2.0, -30.0)) / vec2(50.0, 60.0)) + 0.22 * (fbm(xz * 0.045 + 5.0) - 0.5);
  float shore = smoothstep(0.82, 1.18, d);
  float h = mix(-6.0, 0.5, shore) + 0.2 * (noise(xz * 0.6) - 0.5) * shore;
  h += smoothstep(1.1, 2.6, d) * (eroded(xz * 0.02 + 9.0, 7) * 10.0 - 2.0);
  float far = smoothstep(100.0, 270.0, -xz.y);
  if (far > 0.0) {
    float m = eroded(xz * 0.0068 + vec2(8.3, 1.9), 9);
    float peak = exp(-pow((xz.x + 30.0) / 120.0, 2.0));
    float ridge = 1.0 - abs(noise(xz * 0.011 + 1.0) * 2.0 - 1.0);
    h += far * (pow(m, 1.8) * 52.0 + ridge * ridge * 22.0 + peak * 26.0 * m);
  }
  // praia de onde se olha, a direita, com a barraca
  float spit = 1.0 - smoothstep(6.0, 10.0, length((xz - vec2(11.0, 6.0)) * vec2(0.8, 1.0)) + 1.5 * noise(xz * 0.3));
  return max(h, mix(-3.0, 0.45 + 0.12 * fbm(xz * 1.2), spit));
}

float pine(vec3 p, float s) {
  float crown = 1e3;
  for (int i = 0; i < 4; i++) {
    float f = float(i);
    crown = min(crown, sdCone(vec3(p.x, p.y - (0.9 + f * 0.62) * s, p.z), 0.52 * s, (0.86 - f * 0.18) * s, 0.02));
  }
  return crown + (vnoise3(p * 7.0) - 0.5) * 0.22 * s;
}
float forest(vec3 p, float h) {
  if (p.y - h > 6.0) return max(p.y - h - 5.0, 0.6);
  const float C = 2.2;
  vec2 cell = floor(p.xz / C);
  vec2 r = hash22(cell + 5.0);
  vec2 center = (cell + 0.5 + (r - 0.5) * 0.4) * C;
  float d = length((center - vec2(2.0, -30.0)) / vec2(50.0, 60.0));
  if (d < 1.04 || d > 2.4 || h < 0.3 || h > 14.0 || noise(center * 0.07) < 0.36 || (center.y > -4.0 && center.x > -20.0 && center.x < 26.0)) return 0.8;
  return pine(p - vec3(center.x, h - 0.3, center.y), 0.5 + 0.7 * r.x) * 0.75;
}

vec3 tentLocal(vec3 p) {
  vec3 q = p - vec3(10.2, 0.45, 4.0);
  q.xz = rot(0.55) * q.xz;
  return q;
}
float tent(vec3 p) {
  vec3 q = tentLocal(p);
  float side = dot(vec2(abs(q.x), q.y), normalize(vec2(1.0, 0.72))) - 0.95 + 0.06 * (1.0 - pow(sat(abs(q.z) / 1.4), 2.0));
  return max(side, max(-q.y, abs(q.z) - 1.45));
}
float camper(vec3 p) {
  vec3 q = p - vec3(7.3, 0.5, 4.6);
  if (length(q - vec3(0.0, 0.9, 0.0)) > 1.6) return length(q - vec3(0.0, 0.9, 0.0)) - 1.3;
  float legs = min(sdTaper(q, vec3(-0.12, 0.0, 0.0), vec3(-0.08, 0.85, 0.0), 0.075, 0.11), sdTaper(q, vec3(0.16, 0.0, 0.03), vec3(0.08, 0.85, 0.0), 0.075, 0.11));
  float torso = sdTaper(q, vec3(0.0, 0.85, 0.0), vec3(0.0, 1.45, 0.02), 0.17, 0.22);
  float head = sdSphere(q - vec3(0.0, 1.78, 0.03), 0.145);
  float arms = min(sdCapsule(q, vec3(-0.2, 1.4, 0.0), vec3(-0.27, 0.85, 0.05), 0.065), sdCapsule(q, vec3(0.2, 1.4, 0.0), vec3(0.27, 0.85, 0.05), 0.065));
  return smin(min(legs, arms), smin(torso, head, 0.08), 0.05);
}

vec2 map(vec3 p) {
  float h = terrain(p.xz);
  vec2 res = vec2((p.y - h) * (p.z < -95.0 ? 0.42 : 0.55), 1.0);
  if (p.z > -120.0) res = opU(res, vec2(forest(p, h), 2.0));
  res = opU(res, vec2(tent(p), 3.0));
  float stones = min(sdEllipsoid(p - vec3(6.4, 0.42, 8.6), vec3(0.75, 0.32, 0.55)), sdEllipsoid(p - vec3(13.4, 0.5, 8.0), vec3(1.05, 0.45, 0.8)));
  stones = min(stones, sdEllipsoid(p - vec3(-10.0, 0.0, 9.0), vec3(1.7, 0.6, 1.1)));
  if (stones < 0.6) stones += (fbm3(p * 2.3) - 0.5) * 0.3;
  res = opU(res, vec2(stones, 1.0));
  return opU(res, vec2(camper(p), 4.0));
}

void light(int i, out vec3 pos, out vec3 color, out float radius) {
  vec3 q = vec3(0.0, 0.5, 2.1);
  q.xz = q.xz * rot(0.55);
  pos = vec3(10.2, 0.45, 4.0) + q;
  color = vec3(9.0, 3.6, 0.9);
  radius = 0.3;
}

Mat material(float id, vec3 p, inout vec3 n) {
  if (id > 3.5) return matte(vec3(0.01, 0.012, 0.018), 0.8);
  if (id > 2.5) {
    vec3 q = tentLocal(p);
    float seam = smoothstep(0.035, 0.02, abs(abs(q.z) - 0.72)) + smoothstep(0.04, 0.02, abs(q.x));
    float inner = exp(-dot(q - vec3(0.0, 0.25, 0.2), q - vec3(0.0, 0.25, 0.2)) * 0.9);
    vec3 glow = vec3(1.25, 0.4, 0.07) * (0.22 + 1.5 * inner) * (1.0 - 0.55 * sat(seam)) * (0.85 + 0.15 * noise(q.yz * 9.0));
    bool door = q.z > 1.38 && q.y < 0.95 - abs(q.x) * 1.6;
    if (door) glow = vec3(2.0, 0.95, 0.28) * (0.6 + inner);
    return Mat(vec3(0.25, 0.08, 0.02), 0.7, 0.04, 0.0, glow, 0);
  }
  if (id > 1.5) return matte(vec3(0.008, 0.016, 0.014), 0.95);
  vec3 rock = mix(vec3(0.05, 0.048, 0.05), vec3(0.14, 0.13, 0.13), fbm(vec2(p.y * 0.1, (p.x + p.z) * 0.03) + p.xz * 0.4));
  vec3 a = rock;
  if (p.y < 0.75) a = mix(vec3(0.11, 0.095, 0.08), vec3(0.2, 0.17, 0.14), noise(p.xz * 8.0));
  if (p.y < 14.0 && p.y > 0.75) a = mix(a, vec3(0.022, 0.032, 0.02), smoothstep(0.6, 0.85, n.y));
  float snowline = 22.0 + 14.0 * (fbm(p.xz * 0.028) - 0.5);
  float steep = mix(0.62, 0.3, smoothstep(34.0, 70.0, p.y));
  float snow = smoothstep(snowline, snowline + 7.0, p.y) * smoothstep(steep - 0.1, steep + 0.12, n.y + 0.35 * (fbm(p.xz * 0.21) - 0.5));
  a = mix(a, vec3(0.8, 0.83, 0.9), snow);
  return matte(a, 0.9);
}

float waveH(vec2 p) { return (fbm(p * vec2(0.7, 1.3)) - 0.5) * 0.008 + (noise(p * 4.0) - 0.5) * 0.001; }
vec3 waterAbsorb() { return vec3(0.6, 0.3, 0.2); }
vec3 waterScatter() { return vec3(0.001, 0.004, 0.008); }

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = nightGradient(vec3(rd.x, 0.05, rd.z));
  vec3 T = exp(-max(t - 30.0, 0.0) * vec3(0.001, 0.0013, 0.0018));
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(1.0, 2.6, 21.0), vec3(0.0, 14.5, -80.0), 58.0, 0.0, 30.0); }
