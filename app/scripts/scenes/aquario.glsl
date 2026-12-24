// Aquario de recife: peixes-palhaco na anemona, cirurgiao-azul, acara-bandeira, cardume de neons, plantas,
// coral, pedras, areia com causticas, raios de luz e bolhas.
// exposure: 1.0
// samples: 128
// saturation: 1.12
// contrast: 1.06
// bloom: 0.09
#define STEPK 0.75
#define TMAX 80.0
#define STEPS 220

vec3 sunDir() { return normalize(vec3(-0.22, 1.0, 0.34)); }
vec3 sunColor() { return vec3(3.1, 3.7, 3.9); }
float sunSize() { return 0.03; }
vec3 water(vec3 rd) {
  float y = rd.y;
  vec3 col = mix(vec3(0.001, 0.009, 0.028), vec3(0.004, 0.065, 0.13), smoothstep(-0.25, 0.12, y));
  col = mix(col, vec3(0.05, 0.3, 0.42), smoothstep(0.1, 0.55, y));
  if (y > 0.2) {
    vec2 q = rd.xz / y * 3.0;
    col += vec3(0.35, 0.62, 0.68) * pow(noise(q * 2.0 + noise(q) * 2.0), 4.0) * smoothstep(0.2, 0.55, y);
  }
  return col;
}
vec3 skyLight(vec3 rd) { return water(rd) * 1.6 + vec3(0.03, 0.09, 0.13) * sat(rd.y + 0.6) + vec3(0.12, 0.09, 0.05) * sat(-rd.y); }

// raios de sol ondulando na agua e bolhas subindo
vec3 medium(vec3 col, vec3 ro, vec3 rd, float t) {
  float d = min(t, 40.0);
  float shaft = 0.0, step_ = d / 24.0, jitter = rnd();
  for (int i = 0; i < 24; i++) {
    vec3 p = ro + rd * (float(i) + jitter) * step_;
    float x = p.x + p.y * 0.22 + 0.15 * p.z;
    float beam = smoothstep(0.55, 0.95, noise(vec2(x * 0.75, p.z * 0.2))) * smoothstep(0.5, 0.85, noise(vec2(x * 2.1 + 3.0, 0.5)));
    shaft += beam * sat(p.y / 8.0) * step_;
  }
  col += vec3(0.16, 0.45, 0.55) * shaft * 0.042;
  for (int i = 0; i < 46; i++) {
    float fi = float(i);
    vec3 c = i < 30 ? vec3(-8.3 + sin(fi * 1.3) * 0.5, 1.6 + fi * 0.27, -0.2 + cos(fi) * 0.4)
                    : vec3(7.0 + sin(fi * 2.1) * 0.6, 3.0 + (fi - 30.0) * 0.36, 0.8 + cos(fi * 1.7) * 0.5);
    float r = 0.04 + 0.11 * hash11(fi);
    vec3 oc = ro - c;
    float b = dot(oc, rd), h = b * b - dot(oc, oc) + r * r;
    if (h > 0.0) {
      float th = -b - sqrt(h);
      if (th > 0.0 && th < t) {
        vec3 n = normalize(ro + rd * th - c);
        float rim = pow(1.0 - abs(dot(n, rd)), 2.0);
        col = mix(col, vec3(0.35, 0.62, 0.7), rim * 0.8);
        col += vec3(2.2) * pow(sat(dot(reflect(rd, n), sunDir())), 24.0);
      }
    }
  }
  return col;
}
vec3 skyView(vec3 ro, vec3 rd) { return medium(water(rd), ro, rd, 40.0); }

// posição, escala; direção (giro em torno de y, inclinação) e espécie
#define NFISH 13
const vec4 FISH[NFISH] = vec4[](
  vec4(-5.6, 3.3, 1.4, 1.25), vec4(-4.2, 2.3, 0.2, 0.85), vec4(4.9, 5.7, 0.6, 1.5), vec4(6.4, 2.9, 2.6, 1.05),
  vec4(-7.2, 6.3, -1.0, 1.35), vec4(2.4, 2.2, -2.5, 0.95),
  vec4(-1.9, 6.4, -3.0, 0.42), vec4(-1.0, 6.0, -3.4, 0.40), vec4(-0.2, 6.6, -2.6, 0.38), vec4(0.6, 6.1, -3.2, 0.41),
  vec4(-2.6, 5.8, -3.6, 0.37), vec4(0.0, 5.5, -2.8, 0.36), vec4(1.4, 6.5, -3.8, 0.39));
const vec3 FDIR[NFISH] = vec3[](
  vec3(0.35, 0.08, 0.0), vec3(2.6, -0.1, 0.0), vec3(3.3, 0.05, 1.0), vec3(2.85, -0.05, 2.0),
  vec3(-0.25, 0.0, 3.0), vec3(0.5, 0.12, 4.0),
  vec3(0.1, 0.0, 5.0), vec3(0.2, 0.05, 5.0), vec3(0.0, -0.05, 5.0), vec3(0.15, 0.0, 5.0),
  vec3(0.05, 0.02, 5.0), vec3(0.25, -0.03, 5.0), vec3(0.1, 0.04, 5.0));

vec3 fishLocal(vec3 p, int i) {
  vec3 q = (p - FISH[i].xyz) / FISH[i].w;
  q.xz = rot(FDIR[i].x) * q.xz;
  q.xy = rot(-FDIR[i].y) * q.xy;
  q.z += 0.09 * sin(q.x * 2.4 + float(i)) * smoothstep(0.2, -1.2, q.x);   // o corpo curva nadando
  return q;
}

// triângulo/lâmina fina no plano xy
float blade(vec3 q, vec2 a, vec2 b, vec2 c, float th) {
  vec2 p = q.xy, e0 = b - a, e1 = c - b, e2 = a - c, v0 = p - a, v1 = p - b, v2 = p - c;
  vec2 pq0 = v0 - e0 * sat(dot(v0, e0) / dot(e0, e0)), pq1 = v1 - e1 * sat(dot(v1, e1) / dot(e1, e1)), pq2 = v2 - e2 * sat(dot(v2, e2) / dot(e2, e2));
  float s = sign(e0.x * e2.y - e0.y * e2.x);
  vec2 d = min(min(vec2(dot(pq0, pq0), s * (v0.x * e0.y - v0.y * e0.x)), vec2(dot(pq1, pq1), s * (v1.x * e1.y - v1.y * e1.x))), vec2(dot(pq2, pq2), s * (v2.x * e2.y - v2.y * e2.x)));
  float d2 = -sqrt(d.x) * sign(d.y);
  return max(d2 - 0.03, abs(q.z) - th);
}

// nariz para +x; devolve (distância, parte): 0 corpo, 1 nadadeira, 2 olho
vec2 fishShape(vec3 q, int kind) {
  float body, fins;
  vec3 eyePos;
  float eyeR = 0.1;
  if (kind == 2) {          // cirurgião azul: alto e achatado
    body = sdEllipsoid(q, vec3(1.0, 0.66, 0.2));
    fins = blade(q, vec2(0.5, 0.45), vec2(-0.75, 0.82), vec2(-0.85, 0.2), 0.025);
    fins = min(fins, blade(q, vec2(0.4, -0.45), vec2(-0.75, -0.80), vec2(-0.85, -0.2), 0.025));
    fins = min(fins, blade(q, vec2(-0.82, 0.0), vec2(-1.55, 0.5), vec2(-1.5, -0.5), 0.03));
    eyePos = vec3(0.62, 0.12, 0.16);
  } else if (kind == 3) {   // acará-bandeira
    body = sdEllipsoid(q, vec3(0.78, 0.74, 0.15));
    fins = blade(q, vec2(0.25, 0.55), vec2(-0.75, 1.95), vec2(-0.6, 0.3), 0.02);
    fins = min(fins, blade(q, vec2(0.25, -0.55), vec2(-0.75, -1.95), vec2(-0.6, -0.3), 0.02));
    fins = min(fins, sdTaper(q, vec3(0.3, -0.6, 0.1), vec3(-0.35, -2.1, 0.12), 0.03, 0.008));
    fins = min(fins, blade(q, vec2(-0.66, 0.0), vec2(-1.3, 0.55), vec2(-1.28, -0.55), 0.025));
    eyePos = vec3(0.45, 0.16, 0.12);
    eyeR = 0.09;
  } else if (kind == 5) {   // neon
    body = sdEllipsoid(q, vec3(1.0, 0.3, 0.17));
    fins = blade(q, vec2(-0.85, 0.0), vec2(-1.45, 0.36), vec2(-1.45, -0.36), 0.025);
    fins = min(fins, blade(q, vec2(0.1, 0.24), vec2(-0.35, 0.55), vec2(-0.45, 0.2), 0.02));
    eyePos = vec3(0.66, 0.06, 0.13);
    eyeR = 0.11;
  } else {                  // palhaço (0,1) e amarelo (4)
    float tall = kind == 4 ? 0.62 : 0.5;
    float x = q.x;
    body = sdEllipsoid(q - vec3(0.05, 0.0, 0.0), vec3(1.0, tall * (1.0 - 0.18 * smoothstep(0.3, -0.9, x)), 0.27));
    body = smin(body, sdTaper(q, vec3(-0.6, 0.0, 0.0), vec3(-1.0, 0.0, 0.0), 0.2, 0.12), 0.15);
    fins = blade(q, vec2(-0.95, 0.0), vec2(-1.52, 0.46), vec2(-1.52, -0.46), 0.03);
    fins = min(fins, sdEllipsoid(q - vec3(-1.45, 0.0, 0.0), vec3(0.22, 0.45, 0.028)));
    fins = min(fins, sdEllipsoid(q - vec3(-0.05, tall * 0.92, 0.0), vec3(0.62, 0.24, 0.028)));
    fins = min(fins, sdEllipsoid(q - vec3(-0.45, -tall * 0.85, 0.0), vec3(0.34, 0.22, 0.028)));
    vec3 pq = q - vec3(0.15, -0.15, 0.0);
    pq.z = abs(pq.z) - 0.33;
    pq.xz = rot(-0.5) * pq.xz;
    fins = min(fins, sdEllipsoid(pq + vec3(0.12, 0.05, 0.0), vec3(0.27, 0.17, 0.025)));
    eyePos = vec3(0.64, 0.1, 0.2);
  }
  float eye = sdSphere(vec3(q.x - eyePos.x, q.y - eyePos.y, abs(q.z) - eyePos.z), eyeR);
  vec2 res = vec2(body, 0.0);
  res = opU(res, vec2(fins, 1.0));
  return opU(res, vec2(eye, 2.0));
}

float sandHeight(vec2 p) { return 0.35 * noise(p * 0.35) + 0.12 * noise(p * 1.2) + 0.018 * sin(p.x * 6.0 + 3.0 * noise(p)); }

float rocks(vec3 p) {
  float d = sdEllipsoid(p - vec3(-7.6, 0.2, -1.0), vec3(3.0, 2.2, 2.0));
  d = smin(d, sdEllipsoid(p - vec3(-5.2, 0.0, 0.0), vec3(1.6, 1.0, 1.4)), 0.3);
  d = min(d, sdEllipsoid(p - vec3(7.8, 0.1, -2.0), vec3(3.2, 2.8, 2.2)));
  d = smin(d, sdEllipsoid(p - vec3(5.6, 0.0, -0.6), vec3(1.4, 0.9, 1.1)), 0.3);
  d = min(d, sdEllipsoid(p - vec3(-2.6, -0.1, -5.0), vec3(2.6, 1.3, 1.6)));
  d = min(d, sdEllipsoid(p - vec3(3.4, -0.2, 3.2), vec3(0.8, 0.45, 0.7)));
  if (d < 1.0) d += (fbm3(p * 1.5) - 0.5) * 0.55;
  return d;
}

// fitas (vallisnéria) que ondulam
float ribbons(vec3 p, vec3 root, float n, float height, float seed) {
  if (length(p.xz - root.xz) > 2.4 || p.y > root.y + height + 0.6) return max(length(p.xz - root.xz) - 2.0, p.y - root.y - height) + 0.2;
  float d = 1e3;
  for (float i = 0.0; i < 9.0; i++) {
    if (i >= n) break;
    float h = height * (0.55 + 0.45 * hash11(seed + i));
    vec2 base = root.xz + (hash22(vec2(seed, i)) - 0.5) * 1.9;
    float y = clamp(p.y - root.y, 0.0, h), k = y / h;
    vec2 c = base + vec2(sin(y * 0.9 + seed + i) * 0.45 * k, cos(y * 0.7 + i * 2.0) * 0.25 * k);
    vec2 r = rot(hash11(i + seed * 3.0) * 3.1 + y * 0.6) * (p.xz - c);
    float leaf = max(abs(r.y) - 0.018, abs(r.x) - 0.17 * (1.0 - k * k * k));
    d = min(d, max(leaf, max(root.y - p.y, p.y - root.y - h)));
  }
  return d * 0.7;
}

// folhas largas (espada-amazônica)
float broadLeaves(vec3 p, vec3 root, float s, float seed) {
  vec3 q = (p - root) / s;
  if (length(q - vec3(0.0, 1.3, 0.0)) > 2.6) return (length(q - vec3(0.0, 1.3, 0.0)) - 2.4) * s;
  float d = 1e3;
  for (float i = 0.0; i < 9.0; i++) {
    float a = i * 2.39996 + seed, lean = 0.25 + 0.75 * fract(i * 0.37 + seed);
    vec3 r = q;
    r.xz = rot(a) * r.xz;
    r.xy = rot(lean * 0.75) * r.xy;
    float len = 1.6 + 0.9 * fract(i * 0.61);
    vec3 l = r - vec3(0.0, len * 0.72, 0.0);
    l.x += 0.12 * l.y * l.y;
    float leaf = sdEllipsoid(l, vec3(0.045, len * 0.42, 0.34));
    float stem = sdTaper(r, vec3(0.0), vec3(0.0, len * 0.4, 0.0), 0.05, 0.03);
    d = min(d, min(leaf, stem));
  }
  return d * s * 0.8;
}

float coral(vec3 p, vec3 root, float s) {
  vec3 q = (p - root) / s;
  if (length(q - vec3(0.0, 1.2, 0.0)) > 2.3) return (length(q - vec3(0.0, 1.2, 0.0)) - 2.1) * s;
  float d = sdTaper(q, vec3(0.0), vec3(0.0, 0.8, 0.0), 0.3, 0.22);
  for (float i = 0.0; i < 7.0; i++) {
    float a = i * 0.9 - 2.7, z = 0.5 * sin(i * 2.3);
    vec3 mid = vec3(sin(a) * 0.75, 1.0 + cos(a) * 0.55, z * 0.6);
    vec3 end = vec3(sin(a) * 1.15, 1.6 + cos(a) * 0.8 + 0.2 * sin(i), z);
    d = smin(d, sdTaper(q, vec3(0.0, 0.6, 0.0), mid, 0.2, 0.14), 0.1);
    d = smin(d, sdTaper(q, mid, end, 0.14, 0.09), 0.08);
  }
  return d * s;
}

vec2 anemone(vec3 p) {
  vec3 c = vec3(-5.2, 0.9, 0.3);
  vec3 q = p - c;
  if (length(q) > 2.6) return vec2(length(q) - 2.4, 6.0);
  float base = sdEllipsoid(q, vec3(1.15, 0.5, 1.0));
  float d = 1e3, tip = 1e3;
  for (float i = 0.0; i < 34.0; i++) {
    float r = sqrt(i / 34.0) * 1.15, a = i * 2.39996;
    vec3 a0 = vec3(cos(a) * r, 0.25, sin(a) * r * 0.85);
    vec3 a1 = a0 + vec3(cos(a) * r * 0.45 + 0.12 * sin(i), 0.75 + 0.25 * sin(i * 1.7), sin(a) * r * 0.4);
    d = min(d, sdTaper(q, a0, a1, 0.1, 0.06));
    tip = min(tip, sdSphere(q - a1, 0.09));
  }
  return opU(vec2(min(d, base), 6.0), vec2(tip, 7.0));
}

// coral-cerebro, leques-do-mar e esponjas em tubo: o que enche um recife de verdade
float brain(vec3 p, vec3 c, float r) {
  float d = sdEllipsoid(p - c, vec3(r, r * 0.72, r));
  if (d > 0.3) return d - 0.1;
  float groove = abs(vnoise3((p - c) * 5.5 / r + 3.0 * vnoise3((p - c) * 2.0 / r)) - 0.5);
  return (d + 0.07 * r * (1.0 - smoothstep(0.0, 0.09, groove))) * 0.7;
}
float fan(vec3 p, vec3 root, float s, float turn) {
  vec3 q = (p - root) / s;
  q.xz = rot(turn) * q.xz;
  if (length(q - vec3(0.0, 1.3, 0.0)) > 2.2) return (length(q - vec3(0.0, 1.3, 0.0)) - 2.0) * s;
  float a = atan(q.x, q.y + 0.15), len = length(q.xy);
  float outline = length(vec2(q.x, (q.y - 1.3) * 1.05)) - 1.35 - 0.18 * noise(vec2(a * 9.0, 1.0));
  float ribs = abs(fract(a * 13.0 + 1.6 * noise(vec2(len * 3.0, a * 4.0))) - 0.5) - 0.25;
  float rings = abs(fract(len * 7.0 + 1.4 * noise(q.xy * 5.0)) - 0.5) - 0.42;
  float mesh = min(-ribs, -rings) * 0.06;                    // vaos entre nervuras
  float plate = max(max(abs(q.z + 0.08 * q.x * q.x) - 0.035, outline), mesh);
  return min(plate, sdTaper(q, vec3(0.0, -0.2, 0.0), vec3(0.0, 0.6, 0.0), 0.12, 0.06)) * s * 0.7;
}
float sponges(vec3 p, vec3 root, float s) {
  vec3 q = (p - root) / s;
  if (length(q - vec3(0.0, 1.0, 0.0)) > 2.0) return (length(q - vec3(0.0, 1.0, 0.0)) - 1.8) * s;
  float d = 1e3;
  for (float i = 0.0; i < 6.0; i++) {
    float a = i * 2.39996, h = 0.8 + 1.0 * fract(i * 0.618);
    vec3 base = vec3(cos(a) * 0.45, 0.0, sin(a) * 0.35), top = base * 1.7 + vec3(0.0, h, 0.0);
    float tube = sdTaper(q, base, top, 0.19, 0.25) - 0.02 * vnoise3(q * 9.0);
    d = min(d, max(tube, -sdCapsule(q, top - vec3(0.0, 0.5, 0.0), top + vec3(0.0, 0.3, 0.0), 0.17)));
  }
  return d * s * 0.8;
}

vec2 map(vec3 p) {
  vec2 res = vec2((p.y - sandHeight(p.xz)) * 0.85, 1.0);
  if (p.z < -7.0) {                                                   // recife ao fundo, sumindo no azul
    float ridge_ = (fbm(p.xz * 0.16 + 2.0) - 0.42) * 12.0 * smoothstep(-7.0, -17.0, p.z);
    res.x = min(res.x, (p.y - ridge_ - (fbm3(p * 0.9) - 0.5) * 1.4) * 0.45);
  }
  res = opU(res, vec2(rocks(p), 2.0));
  res = opU(res, vec2(ribbons(p, vec3(-9.0, 0.2, -3.6), 9.0, 7.2, 3.0), 3.0));
  res = opU(res, vec2(ribbons(p, vec3(9.6, 0.2, -3.0), 9.0, 7.8, 11.0), 3.0));
  res = opU(res, vec2(ribbons(p, vec3(6.0, 0.2, -5.6), 7.0, 5.0, 23.0), 3.0));
  res = opU(res, vec2(broadLeaves(p, vec3(-8.6, 1.6, 0.4), 1.05, 1.0), 4.0));
  res = opU(res, vec2(broadLeaves(p, vec3(4.0, 0.2, -3.4), 0.9, 4.0), 4.0));
  res = opU(res, vec2(broadLeaves(p, vec3(8.6, 0.4, 2.2), 0.75, 2.0), 8.0));
  res = opU(res, vec2(coral(p, vec3(6.7, 1.6, -1.2), 1.25), 5.0));
  res = opU(res, vec2(coral(p, vec3(-2.8, 0.7, -4.6), 0.95), 9.0));
  res = opU(res, anemone(p));
  res = opU(res, vec2(brain(p, vec3(7.7, 2.6, -0.4), 1.15), 10.0));
  res = opU(res, vec2(brain(p, vec3(-2.3, 0.9, -4.3), 0.9), 11.0));
  res = opU(res, vec2(brain(p, vec3(3.5, 0.45, 2.9), 0.55), 10.0));
  res = opU(res, vec2(fan(p, vec3(-7.3, 1.9, -2.2), 1.55, 0.25), 12.0));
  res = opU(res, vec2(fan(p, vec3(4.9, 0.7, -4.2), 1.7, -0.3), 13.0));
  res = opU(res, vec2(fan(p, vec3(-4.4, 0.6, -6.5), 1.4, 0.1), 12.0));
  res = opU(res, vec2(sponges(p, vec3(2.0, 0.1, -5.2), 1.2), 14.0));
  res = opU(res, vec2(sponges(p, vec3(-6.6, 1.5, -0.2), 0.62), 15.0));
  for (int i = 0; i < NFISH; i++) {
    float scale = FISH[i].w;
    float bound = length(p - FISH[i].xyz) - 2.3 * scale;
    if (bound > res.x) continue;
    if (bound > 0.3) { res = opU(res, vec2(bound, 1.0)); continue; }
    vec2 f = fishShape(fishLocal(p, i), int(FDIR[i].z));
    res = opU(res, vec2(f.x * scale * 0.85, 100.0 + float(i) * 4.0 + f.y));
  }
  return res;
}

float caustic(vec2 p) {
  float a = noise(p * 1.3 + 2.0 * noise(p * 0.7));
  float b = noise(p * 1.9 - 1.7 * noise(p * 0.9 + 4.0));
  return pow(1.0 - abs(a - b), 9.0);
}

vec3 fishColor(vec3 q, int kind, float part, out float glow) {
  glow = 0.0;
  if (part > 1.5) {
    float pupil = length(vec2(q.x - (kind == 2 ? 0.66 : kind == 3 ? 0.49 : kind == 5 ? 0.70 : 0.68), q.y - (kind == 2 ? 0.12 : kind == 3 ? 0.16 : kind == 5 ? 0.06 : 0.1)));
    return pupil < 0.062 ? vec3(0.004) : vec3(0.92, 0.9, 0.8);
  }
  if (kind <= 1) {
    vec3 orange = vec3(1.0, 0.27, 0.01);
    float s1 = abs(q.x - 0.34 - 0.10 * sin(q.y * 2.4)), s2 = abs(q.x + 0.34 - 0.12 * cos(q.y * 3.0)), s3 = abs(q.x + 0.98);
    float w = min(min(s1 - 0.11, s2 - 0.13), s3 - 0.09);
    vec3 col = mix(vec3(0.94), orange, smoothstep(-0.005, 0.005, w));
    col = mix(vec3(0.015), col, smoothstep(0.0, 0.01, abs(w - 0.022) - 0.022));
    if (part > 0.5) col = mix(col, vec3(0.02), smoothstep(0.36, 0.5, abs(q.y)) * 0.8);
    return col;
  }
  if (kind == 2) {
    vec3 col = vec3(0.01, 0.10, 0.75);
    float mark = length((q.xy - vec2(-0.1, 0.12)) / vec2(0.62, 0.3));
    if (mark < 1.0 && !(length((q.xy - vec2(-0.3, 0.05)) / vec2(0.3, 0.13)) < 1.0)) col = vec3(0.005, 0.01, 0.06);
    if (q.x < -0.86) col = abs(q.y) > 0.3 ? vec3(0.02, 0.03, 0.12) : vec3(1.0, 0.75, 0.02);
    return col;
  }
  if (kind == 3) {
    float stripes = max(smoothstep(0.11, 0.08, abs(q.x - 0.45)), max(smoothstep(0.13, 0.10, abs(q.x + 0.02)), smoothstep(0.14, 0.11, abs(q.x + 0.55))));
    vec3 col = mix(vec3(0.80, 0.82, 0.78), vec3(0.95, 0.75, 0.3), smoothstep(0.3, 0.7, q.y));
    return mix(col, vec3(0.02), stripes);
  }
  if (kind == 4) return mix(vec3(1.0, 0.78, 0.02), vec3(1.0, 0.95, 0.5), smoothstep(-0.2, -0.45, q.y));
  if (q.y > 0.0 && q.y < 0.13 && q.x > -0.7 && q.x < 0.75) { glow = 0.9; return vec3(0.0, 0.85, 1.0); }
  if (q.y <= -0.02 && q.x < 0.05) return vec3(0.95, 0.04, 0.03);
  return q.y > 0.13 ? vec3(0.08, 0.16, 0.12) : vec3(0.6, 0.65, 0.7);
}

Mat material(float id, vec3 p, inout vec3 n) {
  vec3 albedo, glowing = vec3(0.0);
  float rough = 0.8;
  if (id >= 100.0) {
    int i = int((id - 100.0) / 4.0 + 0.01);
    float part = id - 100.0 - float(i) * 4.0;
    float glow;
    vec3 q = fishLocal(p, i);
    albedo = fishColor(q, int(FDIR[i].z), part, glow) * 0.78;
    rough = part > 1.5 ? 0.04 : 0.34;
    if (part < 1.5) {                                                // escamas
      vec2 g = vec2(q.x * 15.0 + 0.5 * step(0.5, fract(q.y * 9.0)), q.y * 18.0);
      albedo *= 0.86 + 0.28 * smoothstep(0.7, 0.1, length(fract(g) - 0.5));
      n = normalize(n + 0.12 * (vec3(vnoise3(q * 17.0), vnoise3(q * 17.0 + 4.0), vnoise3(q * 17.0 + 8.0)) - 0.5));
    }
    glowing = albedo * (0.04 + glow);
  } else if (id < 1.5) {
    albedo = mix(vec3(0.24, 0.17, 0.095), vec3(0.46, 0.37, 0.23), noise(p.xz * 9.0)) * (0.8 + 0.4 * noise(p.xz * 31.0));
    n = normalize(n + 0.35 * vec3(0.3 * cos(p.x * 6.0 + 3.0 * noise(p.xz)), 0.0, cos(p.z * 8.0 + 4.0 * noise(p.xz * 0.6))));
    rough = 0.95;
  } else if (id < 2.5) {
    float moss = smoothstep(0.55, 0.9, n.y + noise(p.xz * 2.0) * 0.4);
    albedo = mix(vec3(0.085, 0.06, 0.07) * (0.4 + 1.2 * fbm3(p * 3.0)), vec3(0.04, 0.14, 0.035), moss);
    albedo = mix(albedo, vec3(0.3, 0.06, 0.16), smoothstep(0.62, 0.72, fbm3(p * 1.7 + 6.0)));      // algas calcarias
    n = normalize(n + 0.9 * (vec3(vnoise3(p * 6.0), vnoise3(p * 6.0 + 4.0), vnoise3(p * 6.0 + 8.0)) - 0.5));
  } else if (id < 3.5) {
    albedo = mix(vec3(0.012, 0.1, 0.012), vec3(0.14, 0.33, 0.025), sat(p.y / 7.0)); rough = 0.45; glowing = albedo * 0.07;
  } else if (id < 4.5) {
    albedo = mix(vec3(0.006, 0.08, 0.022), vec3(0.04, 0.2, 0.035), vnoise3(p * 4.0)); rough = 0.35; glowing = albedo * 0.05;
  } else if (id < 5.5) {
    albedo = mix(vec3(0.4, 0.03, 0.1), vec3(0.75, 0.2, 0.12), sat((p.y - 2.5) / 2.5)); glowing = albedo * 0.06;
  } else if (id < 6.5) {
    albedo = vec3(0.09, 0.28, 0.18); rough = 0.5; glowing = vec3(0.01, 0.035, 0.022);
  } else if (id < 7.5) {
    albedo = vec3(0.72, 0.18, 0.4); rough = 0.4; glowing = vec3(0.2, 0.035, 0.1);
  } else if (id < 8.5) {
    albedo = mix(vec3(0.18, 0.008, 0.012), vec3(0.55, 0.075, 0.025), vnoise3(p * 3.0)); rough = 0.4; glowing = albedo * 0.05;
  } else if (id > 9.5 && id < 99.0) {
    int k = int(id + 0.5);
    albedo = k == 10 ? vec3(0.42, 0.27, 0.07) : k == 11 ? vec3(0.09, 0.26, 0.12) : k == 12 ? vec3(0.5, 0.035, 0.11)
           : k == 13 ? vec3(0.32, 0.06, 0.45) : k == 14 ? vec3(0.62, 0.2, 0.015) : vec3(0.05, 0.22, 0.5);
    albedo *= 0.65 + 0.7 * vnoise3(p * 7.0);
    glowing = albedo * 0.05;
    n = normalize(n + 0.5 * (vec3(vnoise3(p * 14.0), vnoise3(p * 14.0 + 4.0), vnoise3(p * 14.0 + 8.0)) - 0.5));
  } else {
    albedo = vec3(0.6, 0.34, 0.015); glowing = albedo * 0.06;
    n = normalize(n + 0.8 * (vec3(vnoise3(p * 11.0), vnoise3(p * 11.0 + 4.0), vnoise3(p * 11.0 + 8.0)) - 0.5));
  }
  // causticas: a luz ondulada da superficie
  float c = caustic(p.xz * 0.9 + p.y * 0.25);
  glowing += albedo * vec3(0.5, 0.82, 0.88) * c * 1.5 * sat(n.y * 0.8 + 0.2);
  return Mat(albedo, rough, 0.04, 0.0, glowing, 0);
}

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  float depth = max(min(t, 45.0) - 11.0, 0.0);              // a agua absorve primeiro o vermelho
  vec3 absorb = exp(-depth * vec3(0.12, 0.062, 0.045));
  col = col * absorb + water(vec3(rd.x, rd.y * 0.6, rd.z)) * (1.0 - absorb);
  return medium(col, ro, rd, t);
}

Cam camera() { return Cam(vec3(0.0, 4.3, 15.0), vec3(0.0, 4.0, 0.0), 40.0, 0.09, 14.3); }
