// Bosque na nevoa ao amanhecer: troncos altos com musgo, raios de sol pela copa, trilha, samambaias,
// cogumelos e um cervo na clareira.
// exposure: 1.25
// samples: 96
// saturation: 1.12
// bloom: 0.1
#define STEPK 0.72
#define TMAX 160.0
#define STEPS 260
#define SHADOW_STEPS 70
#define VOLUME
#define VSAMPLES 3
#define VMAX 75.0

vec3 sunDir() { return normalize(vec3(-0.34, 0.44, -0.83)); }
vec3 sunColor() { return vec3(8.5, 6.2, 3.4); }
float sunSize() { return 0.012; }
vec3 skyBase(vec3 rd) {
  float y = max(rd.y, 0.0);
  vec3 col = mix(vec3(0.55, 0.62, 0.45), vec3(0.34, 0.5, 0.55), smoothstep(0.05, 0.7, y));
  return col + vec3(2.2, 1.55, 0.8) * pow(sat(dot(rd, sunDir())), 8.0);
}
vec3 skyLight(vec3 rd) { return skyBase(rd) * 1.15; }
vec3 skyView(vec3 ro, vec3 rd) {
  // mata ao fundo: massas de folhas em vez de horizonte vazio
  float wall = smoothstep(0.26, 0.1, rd.y - 0.12 * (fbm(vec2(atan(rd.x, -rd.z) * 9.0, rd.y * 6.0)) - 0.5));
  vec3 far_ = mix(vec3(0.1, 0.16, 0.09), vec3(0.32, 0.4, 0.26), fbm(vec2(atan(rd.x, -rd.z) * 30.0, rd.y * 40.0)));
  far_ += vec3(0.9, 0.62, 0.3) * pow(sat(dot(rd, sunDir())), 4.0);
  return mix(skyBase(rd), far_, wall);
}

float pathX(float z) { return 2.2 * sin(z * 0.075) - 0.4; }
float ground(vec2 p) {
  float side = smoothstep(2.0, 9.0, abs(p.x - pathX(p.y)));
  return side * (0.9 * noise(p * 0.16) + 0.35 * noise(p * 0.55)) + 0.06 * noise(p * 2.0);
}

float trunkAt(vec3 p, vec2 c, float r, float seed) {
  float a = atan(p.z - c.y, p.x - c.x);
  float lean = 0.02 * sin(seed * 9.0);
  vec2 axis = c + vec2(lean * p.y, 0.0);
  float bark = 0.05 * r * abs(sin(a * 11.0 + noise(vec2(a * 3.0, p.y * 1.4)) * 4.0));
  float flare = 0.55 * r * exp(-max(p.y - 0.4, 0.0) * 1.6) * (0.75 + 0.25 * sin(a * 5.0 + seed));
  return length(p.xz - axis) - r * (1.0 - 0.008 * p.y) - flare - bark;
}

float trunks(vec3 p) {
  vec2 cell = vec2(6.6, 7.4), base = floor(p.xz / cell);
  float d = 2.6;
  for (int x = -1; x <= 1; x++) for (int z = -1; z <= 1; z++) {
    vec2 id = base + vec2(x, z);
    vec2 c = (id + 0.5) * cell + (hash22(id) - 0.5) * 4.2;
    if (abs(c.x - pathX(c.y)) < 4.4 || c.y > -3.0) continue;
    if (length(c - vec2(3.2, -21.0)) < 6.0) continue;      // clareira do cervo
    if (hash12(id + 11.0) < 0.14) continue;
    float r = 0.34 + 0.55 * pow(hash12(id + 2.0), 2.0);
    d = min(d, trunkAt(p, c, r, hash12(id) * 6.0));
  }
  // dois troncos grandes emoldurando a cena
  d = min(d, trunkAt(p, vec2(-9.2, -5.0), 1.15, 1.0));
  d = min(d, trunkAt(p, vec2(10.4, -8.0), 1.0, 4.0));
  return d;
}

// samambaia: folhas arqueadas saindo do mesmo ponto
float fern(vec3 p, vec3 c, float s, float seed) {
  vec3 q = (p - c) / s;
  if (length(q - vec3(0.0, 0.7, 0.0)) > 2.6) return (length(q - vec3(0.0, 0.7, 0.0)) - 2.3) * s;
  float d = 1e3;
  for (int i = 0; i < 9; i++) {
    float a = seed + float(i) * 0.70 + 0.3 * sin(float(i) * 3.0);
    vec2 dir = vec2(cos(a), sin(a)), side = vec2(-dir.y, dir.x);
    float u = dot(q.xz, dir), v = dot(q.xz, side), len = 1.7 + 0.4 * sin(float(i) * 2.0 + seed);
    float t = sat(u / len);
    float curve = u * 1.5 - u * u * 1.35 / len;
    float leaf = 0.34 * sin(PI * pow(t, 0.7)) * (0.35 + 0.65 * pow(abs(sin(u * 15.0 - abs(v) * 8.0)), 0.5));
    float blade = max(abs(q.y - curve + abs(v) * 0.3) - 0.025, abs(v) - leaf);
    d = min(d, max(blade, max(-u, u - len)));
  }
  return d * 0.55 * s;
}

vec2 mushroom(vec3 p, vec3 c, float s) {
  vec3 q = (p - c) / s;
  if (length(q - vec3(0.0, 0.6, 0.0)) > 1.6) return vec2((length(q - vec3(0.0, 0.6, 0.0)) - 1.3) * s, 4.0);
  float stem = sdTaper(q, vec3(0.0), vec3(0.04, 0.8, 0.0), 0.22, 0.15);
  float cap = max(sdEllipsoid(q - vec3(0.04, 0.72, 0.0), vec3(0.72, 0.55, 0.72)), 0.72 - q.y);
  cap -= 0.03;
  return opU(vec2(cap * s * 0.8, 4.0), vec2(stem * s, 5.0));
}

const vec3 DEER = vec3(3.2, 0.3, -21.0);
vec3 deerLocal(vec3 p) { vec3 q = (p - DEER) / 1.25; q.xz = rot(0.25) * q.xz; return q; }
vec2 deer(vec3 p) {
  vec3 q = deerLocal(p);
  float body = sdEllipsoid(q - vec3(0.0, 2.0, 0.0), vec3(1.25, 0.66, 0.54));
  body = smin(body, sdSphere(q - vec3(-0.78, 2.1, 0.0), 0.6), 0.25);
  body = smin(body, sdSphere(q - vec3(0.8, 2.1, 0.0), 0.55), 0.25);
  body = smin(body, sdTaper(q, vec3(-1.0, 2.25, 0.0), vec3(-1.55, 3.35, 0.0), 0.34, 0.18), 0.18);
  vec3 h = q - vec3(-1.72, 3.5, 0.0);
  h.xy = rot(0.3) * h.xy;
  body = smin(body, sdEllipsoid(h, vec3(0.46, 0.25, 0.23)), 0.1);
  vec3 m = vec3(q.x, q.y, abs(q.z) - 0.3);
  float legs = min(sdTaper(m, vec3(-0.85, 1.8, 0.0), vec3(-0.98, 0.95, 0.0), 0.19, 0.09), sdTaper(m, vec3(-0.98, 0.95, 0.0), vec3(-0.92, 0.0, 0.0), 0.09, 0.065));
  legs = min(legs, min(sdTaper(m, vec3(0.9, 1.9, 0.0), vec3(1.16, 1.0, 0.0), 0.25, 0.09), sdTaper(m, vec3(1.16, 1.0, 0.0), vec3(0.98, 0.0, 0.0), 0.09, 0.065)));
  body = smin(body, legs, 0.12);
  body = min(body, sdEllipsoid(q - vec3(1.32, 2.3, 0.0), vec3(0.2, 0.26, 0.16)));
  vec3 e = vec3(h.x - 0.2, h.y - 0.22, abs(h.z) - 0.24);
  body = min(body, sdTaper(e, vec3(0.0), vec3(0.14, 0.2, 0.22), 0.09, 0.02));
  // galhada
  vec3 a = vec3(q.x, q.y, abs(q.z));
  float ant = sdTaper(a, vec3(-1.6, 3.68, 0.14), vec3(-1.45, 4.25, 0.5), 0.07, 0.05);
  ant = min(ant, sdTaper(a, vec3(-1.45, 4.25, 0.5), vec3(-1.6, 4.9, 0.72), 0.05, 0.02));
  ant = min(ant, sdTaper(a, vec3(-1.5, 4.0, 0.36), vec3(-2.0, 4.4, 0.42), 0.045, 0.018));
  ant = min(ant, sdTaper(a, vec3(-1.45, 4.3, 0.52), vec3(-1.0, 4.72, 0.62), 0.045, 0.018));
  return opU(vec2(body * 1.25, 7.0), vec2(ant * 1.25, 8.0));
}

// copa: folhagem com vaos por onde o sol passa em feixes
float canopy(vec3 p) {
  float slab = abs(p.y - 22.0) - 3.0;
  if (slab > 1.5) return slab;
  float holes = noise(p.xz * 0.16 + 3.0) * 0.65 + vnoise3(p * 0.75) * 0.25 + vnoise3(p * 2.6) * 0.1;
  return max(slab, (0.52 - holes) * 3.2);
}
float boughs(vec3 p) {
  float d = sdEllipsoid(p - vec3(-10.5, 11.6, -6.0), vec3(4.5, 2.0, 3.0));
  d = min(d, sdEllipsoid(p - vec3(11.5, 12.2, -9.0), vec3(5.0, 2.2, 3.4)));
  d = min(d, sdEllipsoid(p - vec3(-6.0, 13.8, -13.0), vec3(3.4, 1.5, 2.4)));
  if (d > 2.2) return d - 1.0;
  d += (vnoise3(p * 0.9) - 0.5) * 2.4;                       // contorno irregular
  float leaves = vnoise3(p * 3.4) * 0.6 + vnoise3(p * 9.0) * 0.4;
  return max(d, (0.6 - leaves) * 0.3);
}

vec2 map(vec3 p) {
  vec2 res = vec2((p.y - ground(p.xz)) * 0.8, 1.0);
  res = opU(res, vec2(trunks(p) * 0.85, 2.0));
  res = opU(res, vec2(canopy(p) * 0.7, 9.0));
  res = opU(res, vec2(boughs(p) * 0.8, 9.0));
  if (p.y < 4.0) {
    res = opU(res, vec2(fern(p, vec3(-6.0, 0.3, -1.5), 1.35, 1.0), 3.0));
    res = opU(res, vec2(fern(p, vec3(6.6, 0.3, -2.5), 1.45, 2.6), 3.0));
    res = opU(res, vec2(fern(p, vec3(-8.6, 0.6, -10.0), 1.5, 4.0), 3.0));
    res = opU(res, vec2(fern(p, vec3(8.5, 0.5, -14.0), 1.4, 0.4), 3.0));
    res = opU(res, vec2(fern(p, vec3(-5.6, 0.3, -17.0), 1.2, 3.1), 3.0));
    res = opU(res, vec2(fern(p, vec3(4.0, 0.1, 1.0), 0.8, 5.0), 3.0));
    res = opU(res, vec2(fern(p, vec3(-4.6, 0.2, -30.0), 1.3, 2.0), 3.0));
    res = opU(res, vec2(fern(p, vec3(7.4, 0.4, -27.0), 1.5, 4.4), 3.0));
    res = opU(res, mushroom(p, vec3(-3.4, 0.05, 0.6), 0.55));
    res = opU(res, mushroom(p, vec3(-4.1, 0.1, -0.2), 0.36));
    res = opU(res, mushroom(p, vec3(-3.0, 0.0, -0.5), 0.25));
  } else res.x = min(res.x, p.y - 3.4);
  float bound = length(p - DEER - vec3(-0.6, 3.0, 0.0)) - 4.6;
  if (bound < res.x) res = bound > 0.3 ? opU(res, vec2(bound, 7.0)) : opU(res, deer(p));
  // tronco caido com musgo
  vec3 l = p - vec3(-8.0, 0.55, -5.5);
  float log_ = sdCapsule(l, vec3(-3.0, 0.0, -1.0), vec3(3.4, 0.35, 0.8), 0.62);
  if (log_ < 0.4) log_ += (vnoise3(p * 4.0) - 0.5) * 0.12;
  res = opU(res, vec2(log_, 6.0));
  return res;
}

vec3 bump3(vec3 p, float f) { return vec3(vnoise3(p * f), vnoise3(p * f + 5.0), vnoise3(p * f + 9.0)) - 0.5; }

Mat material(float id, vec3 p, inout vec3 n) {
  if (id > 8.5) return Mat(mix(vec3(0.02, 0.05, 0.012), vec3(0.1, 0.16, 0.025), vnoise3(p * 3.0)), 0.55, 0.04, 0.0, vec3(0.006, 0.014, 0.002), 0);
  if (id < 1.5) {
    float path = smoothstep(2.3, 1.2, abs(p.x - pathX(p.z)) + noise(p.xz * 1.6) * 0.8);
    vec3 moss = mix(vec3(0.012, 0.04, 0.006), vec3(0.085, 0.15, 0.018), fbm(p.xz * 0.7));
    moss = mix(moss, vec3(0.17, 0.07, 0.015), step(0.78, noise(p.xz * 9.0)) * 0.85);          // folhas secas
    vec3 earth = mix(vec3(0.07, 0.042, 0.022), vec3(0.19, 0.13, 0.065), noise(p.xz * 3.0));
    earth *= 0.8 + 0.4 * step(0.55, noise(p.xz * 14.0));
    n = normalize(n + bump3(p, 6.0) * mix(0.9, 0.45, path));
    return matte(mix(moss, earth, path), 0.95);
  }
  if (id < 2.5) {
    float a = atan(n.z, n.x);
    vec3 bark = mix(vec3(0.022, 0.014, 0.009), vec3(0.11, 0.072, 0.045), noise(vec2(a * 9.0, p.y * 1.7)));
    bark *= 0.6 + 0.8 * noise(vec2(a * 28.0, p.y * 3.5));
    float moss = smoothstep(0.45, 0.75, noise(vec2(a * 2.0, p.y * 0.8)) + sat(-n.x) * 0.35 - p.y * 0.04);
    n = normalize(n + bump3(p, 5.0) * 0.6);
    return matte(mix(bark, vec3(0.035, 0.08, 0.008), moss), 0.9);
  }
  if (id < 3.5) return Mat(mix(vec3(0.014, 0.075, 0.012), vec3(0.11, 0.23, 0.025), sat(p.y * 0.45)), 0.45, 0.04, 0.0, vec3(0.004, 0.012, 0.001), 0);
  if (id < 4.5) {
    vec2 g = p.xz * 6.5 + p.y * 3.0;
    float dots = step(length(fract(g) - 0.5 - (hash22(floor(g)) - 0.5) * 0.4), 0.17);
    return Mat(mix(vec3(0.42, 0.012, 0.006), vec3(0.75, 0.7, 0.58), dots), 0.28, 0.04, 0.0, vec3(0), 0);
  }
  if (id < 5.5) return matte(vec3(0.6, 0.55, 0.42), 0.7);
  if (id < 6.5) {
    float moss = smoothstep(0.35, 0.75, n.y + 0.3 * noise(p.xz * 3.0));
    n = normalize(n + bump3(p, 7.0) * 0.7);
    return matte(mix(vec3(0.06, 0.037, 0.022), vec3(0.055, 0.12, 0.012), moss), 0.95);
  }
  if (id < 7.5) {
    vec3 q = deerLocal(p);
    vec3 col = vec3(0.14, 0.048, 0.012) * (0.8 + 0.4 * vnoise3(q * 14.0));
    col = mix(col, vec3(0.5, 0.42, 0.3), max(smoothstep(1.75, 1.45, q.y) * step(1.0, q.y) * step(abs(q.x), 0.9), step(1.28, q.x) * step(2.0, q.y)));
    if (q.y < 0.22) col = vec3(0.025, 0.015, 0.01);
    if (length(q.xy - vec2(-1.78, 3.57)) < 0.065 && abs(q.z) > 0.14) col = vec3(0.006);
    if (q.x < -2.02 && q.y < 3.45) col = vec3(0.015, 0.01, 0.01);
    n = normalize(n + bump3(q, 22.0) * 0.5);
    return matte(col, 0.8);
  }
  return matte(vec3(0.17, 0.11, 0.05), 0.6);
}

float fogDensity(vec3 p) {
  if (p.y > 19.0) return 0.0;
  float low = 0.06 * exp(-max(p.y, 0.0) * 0.9) * (0.4 + 1.2 * noise(p.xz * 0.14 + 7.0));
  float depth = smoothstep(2.0, 26.0, -p.z);
  return 0.0022 + 0.009 * depth + low * smoothstep(0.0, 16.0, -p.z);
}
vec3 fogAmbient() { return vec3(0.2, 0.3, 0.24); }

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = mix(vec3(0.2, 0.3, 0.22), vec3(0.9, 0.68, 0.36), pow(sat(dot(rd, sunDir())), 3.0));
  float T = exp(-max(t - 24.0, 0.0) * 0.012);
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 3.5, 9.0), vec3(0.0, 4.5, -30.0), 48.0, 0.035, 29.0); }
