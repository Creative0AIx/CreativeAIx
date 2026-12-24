// Rio de Janeiro ao entardecer: Corcovado com o Cristo Redentor, Urca, Pao de Acucar com o bondinho, a Baia de
// Guanabara com veleiros, a cidade acesa e o calcadao de Copacabana com coqueiros.
// exposure: 1.0
// samples: 128
// saturation: 1.2
// bloom: 0.09
#define WATER_Y 0.0
#define STEPS 300
#define TMAX 700.0
#define MIE 1.5

const vec3 CORCOVADO = vec3(-37.0, 31.0, -108.0);
const vec3 ACUCAR = vec3(33.0, 0.0, -96.0);
const vec3 URCA = vec3(17.0, 0.0, -86.0);

vec3 sunDir() { return normalize(vec3(-0.16, 0.07, -1.0)); }
vec3 sunColor() { return sunlight(sunDir()) * 3.6; }
float sunSize() { return 0.012; }
vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.55 + vec3(0.03, 0.022, 0.085) * sat(0.25 + rd.y * 2.5); }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) + vec3(0.035, 0.028, 0.055); }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 16);
  vec4 a = cloudLayer(ro, rd, 620.0, 0.0017, 0.5, sunColor() * vec3(0.85, 0.55, 0.55), skyBase(vec3(0, 1, 0), 6) * 0.9);
  col = mix(col, a.rgb, a.a * 0.9);
  vec4 h = cloudLayer(ro, rd, 2400.0, 0.00045, 0.55, sunColor() * vec3(0.6, 0.35, 0.45), skyBase(vec3(0, 1, 0), 6));
  col = mix(col, h.rgb, h.a * 0.55);
  col += sunColor() * smoothstep(0.99987, 0.99993, dot(rd, sunDir())) * 6.0;
  return col;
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
  if (bound > 0.8) return vec2(bound, 6.0);
  float h = sat((p.y - root.y) / H);
  vec3 axis = root + vec3(lean * h * h, p.y - root.y, 0.0);
  float ring = 0.018 * smoothstep(0.6, 1.0, fract((p.y - root.y) * 3.4));
  float trunk = max(length(p.xz - axis.xz) - (0.27 - 0.11 * h) - ring, max(root.y - p.y, p.y - top.y));
  vec2 res = vec2(trunk * 0.8, 6.0);
  vec3 q = p - top;
  float a = atan(q.z, q.x);
  for (int k = -1; k <= 1; k++) {
    float spread = TAU / 9.0;
    float idx = floor((a - seed) / spread + 0.5) + float(k);
    float ang = idx * spread + seed;
    float w = hash11(mod(idx, 9.0) + seed * 7.0);
    vec3 l = vec3(q.x * cos(ang) + q.z * sin(ang), q.y - 0.35 * (w - 0.3), -q.x * sin(ang) + q.z * cos(ang));
    l.xy = rot((w - 0.55) * 0.75) * l.xy;
    res = opU(res, vec2(frond(l, H * (0.38 + 0.08 * w)) * 0.55, 7.0));
  }
  float nuts = min(sdSphere(q - vec3(0.2, -0.22, 0.12), 0.2), sdSphere(q - vec3(-0.18, -0.26, -0.1), 0.2));
  return opU(res, vec2(nuts, 6.0));
}
float mountains(vec3 p) {
  if (p.z > -66.0) return p.z + 66.0 + 0.5;
  float bump = fbm3(p * 0.16) * 3.2 - 1.6;
  // Corcovado: agulha de granito com o paredão voltado para a baía
  vec3 q = p - vec3(CORCOVADO.x, 0.0, CORCOVADO.z);
  float peak = sdCone(q - vec3(0.0, 15.0, 0.0), 15.6, 19.0, 2.0);
  float ridge = sdEllipsoid(p - vec3(-62.0, 1.0, -112.0), vec3(26.0, 18.0, 14.0));
  float ridge2 = sdEllipsoid(p - vec3(-16.0, -3.0, -118.0), vec3(24.0, 15.0, 12.0));
  float corc = smin(smin(peak, ridge, 6.0), ridge2, 5.0) + bump * 0.9;
  // Pão de Açúcar: domo de granito alto e arredondado, com ombro
  vec3 a = p - ACUCAR;
  float dome = sdEllipsoid(a - vec3(0.4, 4.0, 0.0), vec3(8.0, 23.5, 9.0));
  float shoulder = sdEllipsoid(a - vec3(-2.6, 1.0, 1.0), vec3(10.4, 13.5, 9.0));
  float sugar = smin(dome, shoulder, 2.5) + (fbm3(p * vec3(0.9, 0.25, 0.9)) - 0.5) * 0.9;
  float urca = sdEllipsoid(p - URCA, vec3(9.5, 11.0, 8.0)) + bump * 0.8 + (fbm3(p * 0.7) - 0.5) * 0.8;
  float neck = sdEllipsoid(p - vec3(25.0, -1.0, -91.0), vec3(12.0, 5.0, 8.0)) + bump * 0.4;
  // serra distante
  float far = max(p.y - (7.0 + 17.0 * fbm(vec2(p.x * 0.021 + 4.0, 0.5))), abs(p.z + 215.0) - 8.0) * 0.6;
  return min(min(corc, sugar), min(min(urca, neck), far));
}

float statue(vec3 p) {
  vec3 q = (p - CORCOVADO) / 1.25;
  if (length(q - vec3(0.0, 3.8, 0.0)) > 6.5) return (length(q - vec3(0.0, 3.8, 0.0)) - 6.0) * 1.25;
  float base = sdBox(q - vec3(0.0, 0.35, 0.0), vec3(0.95, 0.55, 0.8));
  float robe = sdCone(q - vec3(0.0, 3.0, 0.0), 2.15, 0.86, 0.46);
  float chest = sdEllipsoid(q - vec3(0.0, 4.9, 0.0), vec3(0.62, 0.55, 0.38));
  float armL = sdTaper(q, vec3(-0.3, 5.05, 0.0), vec3(-3.45, 5.0, 0.0), 0.44, 0.2);
  float armR = sdTaper(q, vec3(0.3, 5.05, 0.0), vec3(3.45, 5.0, 0.0), 0.44, 0.2);
  float sleeves = min(sdTaper(q, vec3(-1.4, 5.0, 0.0), vec3(-2.6, 4.55, 0.0), 0.22, 0.2),
                      sdTaper(q, vec3(1.4, 5.0, 0.0), vec3(2.6, 4.55, 0.0), 0.22, 0.2));
  float head = sdEllipsoid(q - vec3(0.0, 5.98, 0.05), vec3(0.34, 0.45, 0.34));
  float d = smin(smin(robe, chest, 0.3), min(armL, armR), 0.25);
  d = min(smin(d, sleeves, 0.25), head);
  return min(d, base) * 1.25;
}

float cableWay(vec3 p) {
  vec3 a = vec3(17.0, 11.2, -86.0), b = vec3(32.6, 27.3, -96.0);
  vec3 bound = p - (a + b) * 0.5;
  if (length(bound) > 14.0) return length(bound) - 13.0;
  float wire = min(sdCapsule(p, a, b, 0.045), sdCapsule(p, a + vec3(0.0, 0.45, 0.0), b + vec3(0.0, 0.45, 0.0), 0.035));
  vec3 c = mix(a, b, 0.52) - vec3(0.0, 0.85, 0.0);
  float cabin = sdRBox(p - c, vec3(0.9, 0.55, 0.6), 0.22);
  float hanger = sdCapsule(p, c + vec3(0.0, 0.5, 0.0), c + vec3(0.0, 1.0, 0.0), 0.07);
  float stations = min(sdRBox(p - a + vec3(0.0, 0.3, 0.0), vec3(1.2, 0.6, 0.9), 0.1), sdRBox(p - b + vec3(0.0, 0.2, 0.0), vec3(1.0, 0.5, 0.8), 0.1));
  return min(min(wire, hanger), min(cabin, stations));
}

float city(vec3 p) {
  vec3 region = p - vec3(-20.0, 3.0, -80.0);
  float bound = sdBox(region, vec3(26.0, 5.0, 6.0));
  if (bound > 1.0) return bound;
  vec2 cell = vec2(2.3, 2.8), id = floor(p.xz / cell);
  float h = 1.2 + 4.6 * pow(hash12(id), 2.2) + 1.2 * step(0.9, hash12(id + 7.0));
  vec2 local = mod(p.xz, cell) - cell * 0.5;
  float d = sdBox(vec3(local.x, p.y - h * 0.5, local.y), vec3(0.72 + 0.2 * hash12(id + 3.0), h * 0.5, 0.8));
  return max(bound, min(d, 0.45));
}

vec2 boat(vec3 p, vec3 c, float s) {
  vec3 q = (p - c) / s;
  if (length(q - vec3(0.0, 1.2, 0.0)) > 3.0) return vec2((length(q - vec3(0.0, 1.2, 0.0)) - 2.8) * s, 9.0);
  float hull = max(sdEllipsoid(q, vec3(1.5, 0.45, 0.48)), q.y - 0.18);
  float mast = sdCapsule(q, vec3(0.0, 0.1, 0.0), vec3(0.0, 2.9, 0.0), 0.04);
  float main = max(abs(q.z) - 0.025, max(dot(q.xy - vec2(0.06, 2.85), normalize(vec2(1.0, 0.45))), max(0.06 - q.x, 0.42 - q.y)));
  float jib = max(abs(q.z) - 0.025, max(dot(q.xy - vec2(-0.08, 2.4), normalize(vec2(-1.0, 0.55))), max(q.x + 0.1, 0.42 - q.y)));
  vec2 res = vec2(min(hull, mast) * s, 9.0);
  return opU(res, vec2(min(main, jib) * s * 0.9, 10.0));
}

vec2 map(vec3 p) {
  vec2 res = vec2(mountains(p), 1.0);
  res = opU(res, vec2(statue(p), 3.0));
  res = opU(res, vec2(cableWay(p), 11.0));
  res = opU(res, vec2(city(p), 8.0));
  res = opU(res, vec2(sdBox(p - vec3(-20.0, -0.6, -79.0), vec3(29.0, 1.0, 8.0)), 2.0));
  // calçadão e areia
  res = opU(res, vec2(sdBox(p - vec3(0.0, -1.4, -12.0), vec3(90.0, 2.0, 26.0)), 4.0));
  res = opU(res, vec2(sdRBox(p - vec3(0.0, -1.62, -41.5), vec3(90.0, 2.0, 4.0), 0.6), 5.0));
  res = opU(res, vec2(sdRBox(p - vec3(0.0, 0.6, -38.4), vec3(90.0, 0.16, 0.26), 0.08), 12.0));
  res = opU(res, palm(p, vec3(19.5, 0.4, -36.0), 14.5, -2.4, 0.4));
  res = opU(res, palm(p, vec3(24.0, 0.4, -41.0), 11.0, 1.4, 2.1));
  res = opU(res, palm(p, vec3(-23.0, 0.4, -37.0), 12.5, 2.2, 4.0));
  res = opU(res, boat(p, vec3(-7.0, 0.05, -56.0), 1.35));
  res = opU(res, boat(p, vec3(9.0, 0.05, -66.0), 1.15));
  res = opU(res, boat(p, vec3(-27.0, 0.05, -66.0), 0.95));
  res = opU(res, boat(p, vec3(29.0, 0.05, -60.0), 0.85));
  return res;
}

Mat material(float id, vec3 p, inout vec3 n) {
  if (id < 1.5) {
    float steep = 1.0 - n.y;
    float granite = smoothstep(0.30, 0.62, steep + (fbm3(p * 0.35) - 0.5) * 0.8 + (p.y - 13.0) * 0.012);
    if (length(p.xz - ACUCAR.xz) < 13.0) granite = max(granite, smoothstep(6.0, 10.0, p.y + 3.0 * fbm3(p * 0.4)));
    vec3 rock = mix(vec3(0.19, 0.14, 0.12), vec3(0.075, 0.062, 0.065), smoothstep(0.35, 0.75, fbm3(p * vec3(1.6, 0.16, 1.6))));
    vec3 leaf = mix(vec3(0.008, 0.026, 0.012), vec3(0.035, 0.065, 0.018), fbm3(p * 1.5));
    float bumpy = 1.0 - granite;
    n = normalize(n + (0.25 + 0.7 * bumpy) * (vec3(vnoise3(p * 1.9), vnoise3(p * 1.9 + 4.0), vnoise3(p * 1.9 + 8.0)) - 0.5));
    return matte(mix(leaf, rock, granite), 0.9);
  }
  if (id < 2.5) return matte(vec3(0.02, 0.03, 0.022), 0.9);
  if (id < 3.5) return Mat(vec3(0.7, 0.66, 0.6), 0.6, 0.04, 0.0, vec3(0.34, 0.24, 0.14), 0);
  if (id < 4.5) {
    // pedra portuguesa: ondas pretas e brancas
    float wave = sin((p.z + 1.1 * sin(p.x * 0.75)) * 2.7);
    float k = smoothstep(-0.12, 0.12, wave);
    vec3 stone = mix(vec3(0.02, 0.019, 0.019), vec3(0.45, 0.41, 0.36), k);
    stone *= 0.75 + 0.5 * noise(p.xz * 11.0);
    float grout = smoothstep(0.04, 0.0, abs(fract(p.x * 4.0 + 0.3 * noise(p.xz * 3.0)) - 0.5) - 0.46);
    stone *= 1.0 - 0.3 * grout;
    float lamp = exp(-pow((abs(p.x) - 15.0) / 7.0, 2.0) - pow((p.z + 26.0) / 9.0, 2.0));
    return Mat(stone, 0.42, 0.04, 0.0, stone * vec3(0.5, 0.3, 0.14) * lamp, 0);
  }
  if (id < 5.5) {
    vec3 sand = vec3(0.52, 0.38, 0.23) * (0.8 + 0.4 * noise(p.xz * 14.0));
    return matte(sand, 0.95);
  }
  if (id < 6.5) return matte(vec3(0.085, 0.052, 0.03) * (0.6 + 0.8 * noise(vec2(p.y * 4.0, p.x * 7.0))), 0.85);
  if (id < 7.5) return Mat(mix(vec3(0.008, 0.035, 0.012), vec3(0.04, 0.075, 0.012), noise(p.xz * 3.0)), 0.4, 0.04, 0.0, vec3(0), 0);
  if (id < 8.5) {
    vec3 wall = mix(vec3(0.12, 0.09, 0.085), vec3(0.3, 0.24, 0.2), hash12(floor(p.xz / vec2(2.3, 2.8))));
    float side = abs(n.y) < 0.5 ? 1.0 : 0.0;
    vec2 w = vec2((p.x + p.z) * 3.4, p.y * 3.0);
    vec2 cell = floor(w);
    float lit = side * step(0.6, hash12(cell)) * step(0.2, fract(w.x)) * step(0.3, fract(w.y)) * step(fract(w.y), 0.82);
    vec3 warm = mix(vec3(1.9, 0.85, 0.24), vec3(0.9, 1.05, 1.25), step(0.92, hash12(cell + 9.0))) * (0.35 + 0.9 * hash12(cell + 4.0));
    return Mat(wall, 0.7, 0.04, 0.0, warm * lit, 0);
  }
  if (id < 9.5) return matte(vec3(0.2, 0.035, 0.02), 0.4);
  if (id < 10.5) return Mat(vec3(0.75, 0.72, 0.66), 0.6, 0.04, 0.0, vec3(0.05, 0.035, 0.02), 0);
  if (id < 11.5) return matte(vec3(0.03, 0.02, 0.02), 0.5);
  return matte(vec3(0.3, 0.25, 0.2), 0.8);
}

float waveH(vec2 p) {
  return 0.035 * noise(p * vec2(0.55, 1.3)) + 0.015 * noise(p * vec2(1.7, 3.1) + 11.0) + 0.006 * noise(p * 6.0 + 3.0);
}
vec3 waterAbsorb() { return vec3(0.6, 0.3, 0.22); }
vec3 waterScatter() { return vec3(0.006, 0.018, 0.028); }

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = skyBase(vec3(rd.x, 0.04, rd.z), 6);
  vec3 T = exp(-max(t - 55.0, 0.0) * vec3(0.0011, 0.0017, 0.0026));
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 9.2, 1.0), vec3(0.0, 11.6, -100.0), 42.0, 0.0, 60.0); }
