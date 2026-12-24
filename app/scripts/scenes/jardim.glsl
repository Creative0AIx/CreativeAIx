// Jardim florido no fim da tarde: girassois, margaridas, tulipas e lavanda em volta de um caminho de pedras,
// cerca branca, arvores e borboletas, com a lente focada nas flores.
// exposure: 0.92
// samples: 112
// saturation: 1.16
// bloom: 0.07
#define STEPK 0.7
#define TMAX 140.0
#define STEPS 260
#define MIE 1.0

vec3 sunDir() { return normalize(vec3(-0.66, 0.46, 0.42)); }
vec3 sunColor() { return sunlight(sunDir()) * 5.0; }
float sunSize() { return 0.018; }
vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.6; }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) + vec3(0.07, 0.09, 0.12) + vec3(0.06, 0.09, 0.02) * sat(-rd.y); }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 14) + vec3(0.02, 0.05, 0.1);
  vec4 cu = cloudLayer(ro, rd, 500.0, 0.0034, 0.52, sunColor() * 0.34, skyBase(vec3(0, 1, 0), 6) * 1.4 + 0.16);
  return mix(col, cu.rgb, cu.a);
}

float pathX(float z) { return 0.6 + 1.7 * sin(z * 0.23); }

// tipo (0 girassol, 1 margarida, 2 tulipa, 3 lavanda), x, z, altura
#define NFLOW 34
const vec4 FLOW[NFLOW] = vec4[](
  vec4(0, -6.2, 0.2, 3.3), vec4(0, -7.6, -1.6, 3.8), vec4(0, -4.9, -2.2, 3.0), vec4(0, 6.6, -0.8, 3.6), vec4(0, 8.0, -2.6, 4.0), vec4(0, 5.3, -3.0, 2.9),
  vec4(1, -4.3, 2.8, 1.15), vec4(1, -3.2, 3.6, 0.9), vec4(1, -5.6, 3.2, 1.35), vec4(1, 3.9, 3.2, 1.1), vec4(1, 5.0, 2.4, 1.45), vec4(1, 3.0, 4.2, 0.75),
  vec4(2, -3.6, 1.4, 1.6), vec4(2, -2.8, 2.2, 1.35), vec4(2, -4.6, 1.1, 1.75), vec4(2, 4.2, 1.0, 1.6), vec4(2, 3.3, 1.8, 1.3), vec4(2, 5.6, 1.4, 1.8),
  vec4(2, -2.4, 0.3, 1.45), vec4(2, 3.6, -0.4, 1.5),
  vec4(3, -7.4, 2.4, 2.0), vec4(3, -6.6, 2.9, 1.8), vec4(3, -8.2, 3.1, 2.2), vec4(3, 7.0, 2.6, 2.1), vec4(3, 7.9, 1.8, 2.3), vec4(3, 6.3, 3.4, 1.7),
  vec4(1, -7.0, 4.6, 0.8), vec4(1, 6.6, 4.6, 0.9), vec4(2, -5.0, 4.5, 0.9), vec4(2, 5.2, 4.4, 0.85),
  vec4(3, -3.9, -1.0, 1.9), vec4(3, 4.6, -1.8, 2.0), vec4(1, -2.4, -1.8, 1.0), vec4(1, 2.9, -2.6, 1.1));

vec3 headPos(int i) {
  vec4 f = FLOW[i];
  return vec3(f.y + 0.12 * sin(float(i) * 2.3), f.w, f.z);
}

// cabeça voltada um pouco para cima e para a câmera
vec3 headLocal(vec3 p, int i) {
  vec3 q = p - headPos(i);
  q.xz = rot(0.35 * sin(float(i) * 1.7)) * q.xz;
  q.yz = rot(FLOW[i].x < 0.5 ? 0.28 : 0.95) * q.yz;
  return q;
}

vec2 flower(vec3 p, int i) {
  vec4 f = FLOW[i];
  int kind = int(f.x);
  vec3 h = headPos(i), root = vec3(f.y, 0.0, f.z - 0.15);
  float stem = sdTaper(p, root, mix(root, h, 0.55) + vec3(0.14 * sin(float(i)), 0.0, 0.0), 0.06, 0.05);
  stem = min(stem, sdTaper(p, mix(root, h, 0.55) + vec3(0.14 * sin(float(i)), 0.0, 0.0), h - vec3(0, 0.05, 0.08), 0.05, 0.045));
  vec3 l = p - mix(root, h, 0.38);
  l.xz = rot(float(i) * 2.1) * l.xz;
  vec3 m = vec3(abs(l.x) - 0.3, l.y - abs(l.x) * 0.35, l.z);
  stem = min(stem, sdEllipsoid(m, vec3(0.3, 0.035, 0.13)) * 0.8);
  vec2 res = vec2(stem, 2.0);
  vec3 q = headLocal(p, i);
  if (kind <= 1) {
    float R = kind == 0 ? 0.62 : 0.34;
    float n = kind == 0 ? 17.0 : 13.0;
    float a = atan(q.y, q.x), sector = TAU / n;
    a = mod(a, sector) - sector * 0.5;
    float r = length(q.xy);
    vec3 pq = vec3(r * cos(a) - R * 0.68, r * sin(a), q.z + 0.10 * r * r / R);
    pq.z -= 0.035 * sin(r * 9.0) * r;
    float petals = sdEllipsoid(pq, vec3(R * 0.55, R * (kind == 0 ? 0.115 : 0.135), 0.024));
    float a2 = mod(atan(q.y, q.x), sector) - sector * 0.5;           // segunda coroa, intercalada
    a2 = a2 - sign(a2) * sector * 0.5;
    vec3 back = vec3(r * cos(a2) - R * 0.63, r * sin(a2), q.z + 0.16 * r * r / R + 0.04);
    petals = min(petals, sdEllipsoid(back, vec3(R * 0.55, R * (kind == 0 ? 0.11 : 0.12), 0.022)));
    float center = sdEllipsoid(q - vec3(0, 0, 0.04), vec3(R * 0.45, R * 0.45, kind == 0 ? 0.11 : 0.09));
    res = opU(res, vec2(petals, kind == 0 ? 3.0 : 4.0));
    res = opU(res, vec2(center, kind == 0 ? 5.0 : 6.0));
  } else if (kind == 2) {
    q = p - h;
    float a = atan(q.z, q.x);
    float cup = sdEllipsoid(q, vec3(0.27, 0.36, 0.27)) - 0.02 * sin(a * 3.0);
    cup = max(cup, -(length(q - vec3(0.0, 0.42, 0.0)) - 0.27 + 0.085 * cos(a * 3.0)));
    res = opU(res, vec2(cup * 0.85, 7.0));
  } else {
    q = p - h;
    float d = 1e3;
    for (float k = 0.0; k < 9.0; k++) {
      float y = -0.05 - k * 0.11, a = k * 2.4 + float(i);
      d = min(d, sdEllipsoid(q - vec3(cos(a) * 0.075, y + 0.3, sin(a) * 0.075), vec3(0.085, 0.11, 0.085)));
    }
    res = opU(res, vec2(d, 8.0));
  }
  return res;
}

const vec4 BUTTER[4] = vec4[](vec4(-3.0, 3.9, 1.6, 0.0), vec4(2.6, 4.4, 0.4, 1.0), vec4(5.0, 3.0, 3.6, 0.0), vec4(-6.0, 4.8, -0.5, 1.0));

vec3 butterLocal(vec3 p, int i) {
  vec3 q = p - BUTTER[i].xyz;
  q.xz = rot(float(i) * 1.3 - 0.6) * q.xz;
  q.xy = rot(0.25 * sin(float(i) * 3.0)) * q.xy;
  return q;
}
vec2 butterfly(vec3 p, int i) {
  vec3 q = butterLocal(p, i);
  vec3 w = vec3(abs(q.x), q.y, q.z);
  w.xy = rot(-0.55) * w.xy;          // asas abertas em V
  float upper = sdEllipsoid(w - vec3(0.30, 0.0, -0.10), vec3(0.34, 0.022, 0.25));
  float lower = sdEllipsoid(w - vec3(0.22, 0.0, 0.18), vec3(0.23, 0.022, 0.17));
  float body = sdCapsule(q, vec3(0, 0, -0.2), vec3(0, 0, 0.24), 0.04);
  float ant = sdCapsule(w, vec3(0.02, 0.02, -0.2), vec3(0.14, 0.12, -0.45), 0.008);
  return opU(vec2(min(upper, lower) * 0.8, 20.0 + float(i)), vec2(min(body, ant), 12.0));
}

float grass(vec3 p) {
  if (p.y > 0.75 || p.z < -5.0) return max(p.y - 0.65, -4.0 - p.z);     // ao fundo basta o chao
  vec2 cell = vec2(0.24), id = floor(p.xz / cell);
  vec2 local = p.xz - (id + 0.5) * cell - (hash22(id) - 0.5) * 0.1;
  float h = 0.18 + 0.42 * hash12(id + 7.0);
  float onPath = step(abs(p.x - pathX(p.z)), 1.45);
  h *= 1.0 - 0.9 * onPath;
  float k = sat(p.y / h);
  local -= (hash22(id + 3.0) - 0.5) * 0.14 * k * k;
  float d = max(length(local * vec2(1.0, 2.2)) - 0.035 * (1.0 - k), p.y - h);
  return min(d * 0.6, 0.13);
}

vec2 map(vec3 p) {
  vec2 res = vec2(p.y, 1.0);
  res = opU(res, vec2(grass(p), 13.0));
  // pedras do caminho
  float zi = floor(p.z / 1.15);
  vec3 s = p - vec3(pathX((zi + 0.5) * 1.15) + (hash11(zi) - 0.5) * 0.5, 0.02, (zi + 0.5) * 1.15);
  // acima das pedras, a altura ja basta: limitar o passo aqui impedia o raio de chegar ao ceu
  res = opU(res, vec2(p.y > 0.4 ? p.y - 0.14 : min(sdEllipsoid(s, vec3(1.05 + 0.2 * hash11(zi + 2.0), 0.11, 0.48)), 0.3), 9.0));
  float beds = sdBox(p - vec3(0.0, 2.4, 1.0), vec3(9.4, 2.8, 4.6));
  if (beds > 0.3) res = opU(res, vec2(beds, 1.0));
  else for (int i = 0; i < NFLOW; i++) {
    if (abs(p.x - FLOW[i].y) - 1.0 > res.x) continue;
    float H = FLOW[i].w;
    float bound = sdCapsule(p, vec3(FLOW[i].y, 0.0, FLOW[i].z), vec3(FLOW[i].y, H, FLOW[i].z), 0.85);
    if (bound > res.x) continue;
    if (bound > 0.2) { res = opU(res, vec2(bound, 1.0)); continue; }
    vec2 f = flower(p, i);
    res = opU(res, vec2(f.x, f.y + float(i) * 0.001));
  }
  for (int i = 0; i < 4; i++) {
    float bound = length(p - BUTTER[i].xyz) - 0.75;
    if (bound > res.x) continue;
    if (bound > 0.15) { res = opU(res, vec2(bound, 1.0)); continue; }
    res = opU(res, butterfly(p, i));
  }
  // cerca branca
  float fz = p.z + 8.5;
  float x = mod(p.x, 0.85) - 0.425;
  float picket = sdBox(vec3(x, p.y - 1.05, fz), vec3(0.15, 1.05, 0.05));
  picket = max(picket, (p.y - 2.1) * 0.7 + abs(x) - 0.05);
  float rail = min(sdBox(vec3(0.0, p.y - 0.6, fz + 0.08), vec3(1.0, 0.09, 0.04)), sdBox(vec3(0.0, p.y - 1.55, fz + 0.08), vec3(1.0, 0.09, 0.04)));
  res = opU(res, vec2(min(picket, rail), 10.0));
  // árvores e arbustos ao fundo
  if (p.z < -10.0) {
    float tree = 1e3;
    for (int i = 0; i < 6; i++) {
      float fi = float(i);
      vec3 c = vec3(-24.0 + fi * 9.6 + 2.0 * sin(fi * 5.0), 4.0 + 2.0 * hash11(fi), -19.0 - 6.0 * hash11(fi + 4.0));
      float crown = sdEllipsoid(p - c, vec3(3.3, 3.0, 2.8));
      crown = smin(crown, sdSphere(p - c - vec3(-2.3, -1.0, 0.4), 2.1), 0.8);
      crown = smin(crown, sdSphere(p - c - vec3(2.2, -0.6, 0.6), 2.3), 0.8);
      crown = smin(crown, sdSphere(p - c - vec3(0.6, 2.4, 0.2), 2.0), 0.8);
      if (crown < 1.6) crown += (fbm3(p * 1.1) - 0.5) * 1.5 + (fbm3(p * 3.3) - 0.5) * 0.55;
      tree = min(tree, min(crown * 0.65, sdCapsule(p, vec3(c.x, 0.0, c.z), c, 0.45)));
    }
    res = opU(res, vec2(tree, 11.0));
  } else res.x = min(res.x, p.z + 10.0 + 0.4);
  return res;
}

vec3 bump3(vec3 p, float f) { return vec3(vnoise3(p * f), vnoise3(p * f + 5.0), vnoise3(p * f + 9.0)) - 0.5; }
Mat petal(vec3 a, float rough, float through) { return Mat(a, rough, 0.035, 0.0, a * through, 0); }     // um pouco de luz atravessa

Mat material(float m, vec3 p, inout vec3 n) {
  int fi = int(fract(m) * 1000.0 + 0.5);
  float id = floor(m + 0.0005);
  if (id < 1.5) return matte(mix(vec3(0.018, 0.06, 0.008), vec3(0.075, 0.14, 0.018), fbm(p.xz * 0.8)) , 0.95);
  if (id < 2.5) { n = normalize(n + bump3(p, 26.0) * 0.35); return petal(mix(vec3(0.015, 0.08, 0.008), vec3(0.085, 0.21, 0.022), noise(p.xy * 6.0)), 0.5, 0.05); }
  if (id < 3.5) {
    vec3 q = headLocal(p, fi);
    float r = length(q.xy);
    vec3 col = mix(vec3(0.6, 0.16, 0.0), vec3(0.82, 0.5, 0.004), sat(r * 2.2 - 0.6));
    col *= 0.82 + 0.36 * noise(vec2(atan(q.y, q.x) * 90.0, r * 3.0));                               // nervuras
    return petal(col, 0.5, 0.1);
  }
  if (id < 4.5) {
    vec3 col = mix(vec3(0.72, 0.7, 0.66), vec3(0.75, 0.2, 0.36), step(0.5, hash11(float(fi))));
    vec3 q = headLocal(p, fi);
    return petal(col * (0.85 + 0.3 * noise(vec2(atan(q.y, q.x) * 70.0, length(q.xy) * 4.0))), 0.5, 0.07);
  }
  if (id < 5.5) {
    vec3 q = headLocal(p, fi);
    float seeds = smoothstep(0.5, 0.2, length(fract(vec2(atan(q.y, q.x) * 7.0, length(q.xy) * 22.0)) - 0.5));
    n = normalize(n + bump3(p, 30.0) * 0.9);
    return matte(mix(vec3(0.022, 0.008, 0.002), vec3(0.2, 0.08, 0.008), seeds), 0.7);
  }
  if (id < 6.5) { n = normalize(n + bump3(p, 34.0) * 1.1); return petal(vec3(0.8, 0.4, 0.005), 0.7, 0.05); }
  if (id < 7.5) {
    float k = fract(float(fi) * 0.381);
    vec3 c = k < 0.34 ? vec3(0.55, 0.008, 0.012) : k < 0.67 ? vec3(0.82, 0.34, 0.004) : vec3(0.7, 0.045, 0.22);
    vec3 q = p - headPos(fi);
    c *= (0.55 + 0.45 * sat((q.y + 0.3) * 2.0)) * (0.85 + 0.3 * noise(vec2(atan(q.z, q.x) * 30.0, q.y * 4.0)));
    return petal(c, 0.34, 0.09);
  }
  if (id < 8.5) { n = normalize(n + bump3(p, 30.0) * 0.8); return petal(mix(vec3(0.09, 0.015, 0.32), vec3(0.3, 0.12, 0.62), hash13(floor(p * 18.0))), 0.6, 0.08); }
  if (id < 9.5) {
    n = normalize(n + bump3(p, 7.0) * 0.6 + bump3(p, 23.0) * 0.3);
    return matte(mix(vec3(0.13, 0.11, 0.09), vec3(0.34, 0.28, 0.21), fbm(p.xz * 3.0)) * (0.8 + 0.4 * noise(p.xz * 30.0)), 0.85);
  }
  if (id < 10.5) { n = normalize(n + bump3(p, 9.0) * 0.2); return matte(vec3(0.6, 0.58, 0.52) * (0.82 + 0.3 * noise(p.xy * vec2(40.0, 3.0))), 0.6); }
  if (id < 11.5) { n = normalize(n + bump3(p, 2.6) * 1.2); return petal(mix(vec3(0.008, 0.038, 0.006), vec3(0.075, 0.17, 0.022), fbm3(p * 1.6)), 0.6, 0.04); }
  if (id < 12.5) return matte(vec3(0.012, 0.008, 0.008), 0.6);
  if (id < 13.5) return petal(mix(vec3(0.016, 0.065, 0.005), vec3(0.16, 0.32, 0.028), sat(p.y * 2.0)), 0.5, 0.07);
  int i = int(id) - 20;
  vec3 q = butterLocal(p, i);
  vec3 w = vec3(abs(q.x), q.y, q.z);
  w.xy = rot(-0.55) * w.xy;
  float edge = length((w.xz - vec2(0.30, -0.10)) / vec2(0.34, 0.25));
  edge = min(edge, length((w.xz - vec2(0.22, 0.18)) / vec2(0.23, 0.17)));
  float veins = smoothstep(0.06, 0.02, abs(sin(atan(w.z, w.x) * 7.0))) * step(0.2, w.x);
  vec3 wing = BUTTER[i].w < 0.5 ? vec3(0.75, 0.2, 0.003) : vec3(0.008, 0.13, 0.7);
  wing = mix(wing, vec3(0.008), max(smoothstep(0.68, 0.80, edge), veins * 0.8));
  wing = mix(wing, vec3(0.8), step(0.82, edge) * step(0.6, noise(w.xz * 34.0)));
  return petal(wing, 0.45, 0.12);
}

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = skyBase(vec3(rd.x, 0.06, rd.z), 6) * 0.9 + vec3(0.05, 0.08, 0.1);
  float T = exp(-max(t - 16.0, 0.0) * 0.009);
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 3.6, 10.0), vec3(0.0, 2.3, 0.0), 42.0, 0.16, 9.4); }
