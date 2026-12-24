// Gatos no telhado ao luar: um rajado laranja de frente, um filhote, um preto contra a lua e um branco
// passeando, com a cidade acesa e desfocada ao fundo.
// exposure: 1.2
// samples: 176
// saturation: 1.14
// bloom: 0.11
#define STEPK 0.75
#define TMAX 140.0
#define STEPS 240
#define LIGHTS 1

const vec3 MOON = vec3(0.262, 0.028, -0.965);
vec3 sunDir() { return normalize(vec3(0.5, 0.4, -0.77)); }          // luar por tras: recorta os gatos
vec3 sunColor() { return vec3(0.6, 0.82, 1.45); }
float sunSize() { return 0.02; }

vec3 nightSky(vec3 rd) {
  float y = max(rd.y, 0.0);
  vec3 col = mix(vec3(0.045, 0.06, 0.15), vec3(0.004, 0.007, 0.032), smoothstep(0.0, 0.4, y));
  col += vec3(0.11, 0.045, 0.02) * exp(-y * 16.0);                  // clarao da cidade
  return col + vec3(0.2, 0.26, 0.45) * pow(sat(dot(rd, normalize(MOON))), 28.0) * 0.8;
}
vec3 skyLight(vec3 rd) { return nightSky(rd) * 1.5 + vec3(0.012, 0.016, 0.04) * sat(rd.y); }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = nightSky(rd);
  float m = dot(rd, normalize(MOON));
  float ang = acos(clamp(m, -1.0, 1.0)), R = 0.108;
  if (ang < R) {
    vec3 u = normalize(cross(normalize(MOON), vec3(0, 1, 0))), v = cross(u, normalize(MOON));
    vec2 q = vec2(dot(rd, u), dot(rd, v)) / R;
    float maria = smoothstep(0.42, 0.66, fbm7(q * 1.9 + 5.0));
    float craters = fbm7(q * 9.0 + 1.0);
    vec3 moon = vec3(1.5, 1.4, 1.15) * (1.0 - 0.42 * maria) * (0.78 + 0.44 * craters) * (0.62 + 0.38 * sqrt(max(1.0 - dot(q, q), 0.0)));
    col = mix(col, moon, smoothstep(R, R - 0.0015, ang));
  }
  vec2 sp = rd.xy / (abs(rd.z) + 0.35) * 90.0;
  vec2 id = floor(sp);
  if (hash12(id) > 0.987 && rd.y > 0.05 && ang > R * 1.5) {
    vec2 c = hash22(id) * 0.6 + 0.2;
    col += vec3(0.8, 0.9, 1.2) * smoothstep(0.1, 0.0, length(fract(sp) - c)) * hash12(id + 3.0);
  }
  float cl = fbm7(rd.xy * vec2(3.0, 11.0) + vec2(2.0, 1.0));
  float mask = smoothstep(0.5, 0.82, cl) * smoothstep(0.02, 0.12, rd.y) * (1.0 - smoothstep(0.22, 0.42, rd.y)) * smoothstep(R, R * 2.2, ang);
  return mix(col, vec3(0.035, 0.045, 0.095) + vec3(0.3, 0.36, 0.5) * pow(sat(m), 10.0), mask * 0.75);
}

void light(int i, out vec3 pos, out vec3 color, out float radius) {
  pos = vec3(-3.2, 4.4, 5.4);
  color = vec3(34.0, 21.0, 10.0);
  radius = 0.7;
}

float tail(vec3 p, vec3 a, vec3 b, vec3 c, vec3 d, float r) {
  float res = 1e3;
  vec3 prev = a;
  for (int i = 1; i <= 8; i++) {
    float t = float(i) / 8.0, u = 1.0 - t;
    vec3 cur = u * u * u * a + 3.0 * u * u * t * b + 3.0 * u * t * t * c + t * t * t * d;
    res = min(res, sdTaper(p, prev, cur, r * (1.0 - 0.3 * (t - 0.125)), r * (1.0 - 0.3 * t)));
    prev = cur;
  }
  return res;
}

// cabeça de gato em torno de h, olhando para +z. parte: 0 pelo, 1 olho, 2 nariz, 3 bigode
vec2 catHead(vec3 p, vec3 h) {
  vec3 q = p - h;
  vec3 m = vec3(abs(q.x), q.y, q.z);
  float d = sdEllipsoid(q, vec3(0.44, 0.37, 0.37));
  d = smin(d, sdSphere(m - vec3(0.17, -0.11, 0.2), 0.19), 0.09);
  d = smin(d, sdEllipsoid(q - vec3(0.0, -0.12, 0.33), vec3(0.15, 0.1, 0.12)), 0.06);
  vec3 e = m - vec3(0.27, 0.27, -0.02);
  e.xy = rot(-0.38) * e.xy;
  float ear = sdTaper(vec3(e.x, e.y, e.z * 2.1), vec3(0.0), vec3(0.0, 0.36, 0.0), 0.19, 0.012) * 0.55;
  float inner = sdTaper(vec3(e.x, e.y, (e.z - 0.09) * 2.4), vec3(0.0, 0.03, 0.0), vec3(0.0, 0.27, 0.0), 0.11, 0.008) * 0.5;
  ear = max(ear, -inner);
  d = smin(d, ear, 0.04);
  float eye = sdEllipsoid(m - vec3(0.165, 0.035, 0.325), vec3(0.108, 0.092, 0.06));
  float nose = sdEllipsoid(q - vec3(0.0, -0.075, 0.455), vec3(0.052, 0.035, 0.03));
  float wh = 1e3;
  for (int i = 0; i < 3; i++) {
    float f = float(i) - 1.0;
    wh = min(wh, sdCapsule(m, vec3(0.13, -0.13 + f * 0.015, 0.40), vec3(0.66, -0.11 + f * 0.1, 0.30), 0.0055));
  }
  vec2 res = vec2(d, 0.0);
  res = opU(res, vec2(eye, 1.0));
  res = opU(res, vec2(nose, 2.0));
  return opU(res, vec2(wh, 3.0));
}

vec2 sitting(vec3 p) {
  float body = sdEllipsoid(p - vec3(0.0, 0.46, -0.14), vec3(0.56, 0.50, 0.60));
  body = smin(body, sdEllipsoid(p - vec3(0.0, 0.92, 0.03), vec3(0.36, 0.60, 0.34)), 0.18);
  body = smin(body, sdTaper(p, vec3(0.0, 1.1, 0.05), vec3(0.0, 1.45, 0.14), 0.25, 0.22), 0.1);
  vec3 m = vec3(abs(p.x), p.y, p.z);
  body = smin(body, sdTaper(m, vec3(0.17, 0.85, 0.20), vec3(0.19, 0.10, 0.34), 0.14, 0.095), 0.06);
  body = smin(body, sdEllipsoid(m - vec3(0.20, 0.08, 0.42), vec3(0.14, 0.085, 0.19)), 0.04);
  body = smin(body, sdEllipsoid(m - vec3(0.47, 0.11, 0.14), vec3(0.19, 0.12, 0.33)), 0.05);
  float t = tail(p, vec3(0.1, 0.18, -0.66), vec3(0.95, 0.0, -0.75), vec3(1.05, 0.02, 0.45), vec3(0.34, 0.09, 0.62), 0.13);
  body = smin(body, t, 0.05);
  vec2 head = catHead(p, vec3(0.0, 1.66, 0.19));
  vec2 res = vec2(smin(body, head.y < 0.5 ? head.x : 1e3, 0.07), 0.0);
  if (head.y > 0.5) res = opU(res, head);
  return res;
}

vec2 walking(vec3 p) {
  float body = sdEllipsoid(p - vec3(0.0, 0.92, 0.0), vec3(0.82, 0.37, 0.34));
  body = smin(body, sdEllipsoid(p - vec3(0.55, 1.0, 0.0), vec3(0.36, 0.38, 0.3)), 0.12);
  body = smin(body, sdTaper(p, vec3(0.62, 1.1, 0.0), vec3(0.93, 1.33, 0.0), 0.24, 0.19), 0.1);
  for (int i = 0; i < 4; i++) {
    float x = i < 2 ? 0.55 : -0.5, z = (i == 0 || i == 2) ? 0.16 : -0.16;
    float swing = (i == 0 || i == 3) ? 0.2 : -0.14;
    vec3 knee = vec3(x + swing * 0.45, 0.48, z), foot = vec3(x + swing, 0.07, z);
    body = smin(body, min(sdTaper(p, vec3(x, 0.86, z), knee, 0.16, 0.09), sdTaper(p, knee, foot, 0.09, 0.07)), 0.07);
    body = min(body, sdEllipsoid(p - foot - vec3(0.05, 0.0, 0.0), vec3(0.12, 0.07, 0.09)));
  }
  body = smin(body, tail(p, vec3(-0.75, 1.02, 0.0), vec3(-1.35, 1.1, 0.0), vec3(-1.2, 1.95, 0.0), vec3(-0.85, 2.02, 0.0), 0.1), 0.06);
  vec3 q = p - vec3(1.02, 1.45, 0.0);
  q.xz = rot(-1.05) * q.xz;
  vec2 head = catHead(q + vec3(0.0), vec3(0.0));
  vec2 res = vec2(smin(body, head.y < 0.5 ? head.x : 1e3, 0.07), 0.0);
  if (head.y > 0.5) res = opU(res, head);
  return res;
}

// posição, giro, escala
const vec4 CATS[4] = vec4[](vec4(-3.25, 1.02, 0.15, 1.22), vec4(-1.55, 1.02, 0.75, 0.66), vec4(2.55, 1.02, -0.25, 1.18), vec4(0.35, 1.0, -0.75, 0.8));
const float YAW[4] = float[](0.30, -0.22, -1.42, 0.0);

vec3 catLocal(vec3 p, int i) {
  vec3 q = (p - CATS[i].xyz) / CATS[i].w;
  q.xz = rot(YAW[i]) * q.xz;
  return q;
}

float roofHeight(vec2 p) {
  float slope = p.y > 0.0 ? p.y * 0.55 : -p.y * 0.9;
  float row = fract(p.y / 0.55);
  float tile = 0.085 * sqrt(abs(sin(p.x * PI / 0.52 + step(0.5, fract(floor(p.y / 0.55) * 0.5)) * 1.5708)));
  return 1.0 - slope + tile - 0.07 * row;
}

vec2 town(vec3 p) {
  if (p.z > -11.0) return vec2(p.z + 11.0 + 0.3, 20.0);
  vec2 res = vec2(1e3, 20.0);
  // telhado vizinho do gato branco
  res = opU(res, vec2(sdBox(p - vec3(-7.0, 1.4, -16.0), vec3(3.4, 2.2, 1.6)), 21.0));
  res = opU(res, vec2(sdBox(p - vec3(9.5, 0.6, -19.0), vec3(3.2, 2.4, 2.0)), 21.0));
  float z = p.z + 42.0;
  float bound = abs(z) - 9.0;
  if (bound > 0.5) return opU(res, vec2(bound, 20.0));
  vec2 cell = vec2(3.1, 6.0), id = floor(vec2(p.x, z) / cell);
  float h = -0.5 + 6.5 * pow(hash12(id), 1.6) + step(0.86, hash12(id + 5.0)) * 3.0;
  vec2 local = mod(vec2(p.x, z), cell) - cell * 0.5;
  float d = sdBox(vec3(local.x, p.y - h * 0.5 + 2.0, local.y), vec3(1.2 + 0.25 * hash12(id + 1.0), h * 0.5 + 2.0, 1.6));
  return opU(res, vec2(max(bound, min(d, 0.7)), 20.0));
}

vec2 map(vec3 p) {
  vec2 res = vec2(1e3, 1.0);
  float roof = max((p.y - roofHeight(p.xz)) * 0.6, max(abs(p.x) - 9.5, max(p.z - 5.0, -p.z - 2.6)));
  res = opU(res, vec2(roof, 1.0));
  res = opU(res, vec2(sdCapsule(p, vec3(-9.5, 1.07, 0.0), vec3(9.5, 1.07, 0.0), 0.13), 2.0));
  res = opU(res, vec2(sdBox(p - vec3(0.0, -3.0, 0.0), vec3(9.0, 2.2, 2.2)), 3.0));
  // chaminé e antena
  float chim = min(sdBox(p - vec3(5.6, 1.6, -0.9), vec3(0.55, 1.3, 0.45)), sdBox(p - vec3(5.6, 2.95, -0.9), vec3(0.66, 0.1, 0.56)));
  res = opU(res, vec2(chim, 4.0));
  float ant = sdCapsule(p, vec3(-5.6, 0.6, -1.4), vec3(-5.6, 4.6, -1.4), 0.035);
  for (int i = 0; i < 4; i++) { float y = 4.5 - float(i) * 0.35, w = 0.45 + float(i) * 0.14; ant = min(ant, sdCapsule(p, vec3(-5.6 - w, y, -1.4), vec3(-5.6 + w, y, -1.4), 0.022)); }
  res = opU(res, vec2(ant, 5.0));
  res = opU(res, town(p));
  for (int i = 0; i < 4; i++) {
    float s = CATS[i].w;
    float bound = length(p - CATS[i].xyz - vec3(0.0, 1.0 * s, 0.0)) - 1.85 * s;
    if (bound > res.x) continue;
    if (bound > 0.25) { res = opU(res, vec2(bound, 30.0)); continue; }
    vec2 c = i == 3 ? walking(catLocal(p, i)) : sitting(catLocal(p, i));
    if (c.y < 0.5 && c.x < 0.12) c.x += (vnoise3(p * 46.0) - 0.5) * 0.05 + (vnoise3(p * 17.0) - 0.5) * 0.02;   // pelo
    res = opU(res, vec2(c.x * s * 0.75, 100.0 + float(i) * 8.0 + c.y));
  }
  return res;
}

Mat fur(vec3 col, vec3 p, inout vec3 n, float edge) {
  vec3 q = p * 62.0;
  n = normalize(n + 0.85 * (vec3(vnoise3(q), vnoise3(q + 5.0), vnoise3(q + 9.0)) - 0.5));
  float strand = 0.7 + 0.6 * vnoise3(p * vec3(70.0, 26.0, 70.0));
  return Mat(col * strand, 0.82, 0.025, 0.0, col * vec3(0.1, 0.15, 0.3) * edge * strand, 0);
}

Mat catMaterial(int i, float part, vec3 q, vec3 p, inout vec3 n) {
  vec3 view = normalize(camera().ro - p);
  float edge = pow(1.0 - sat(dot(n, view)), 3.0);
  if (i == 3) q -= vec3(1.02, 1.45, 0.0);
  vec3 h = i == 3 ? q : q - vec3(0.0, 1.66, 0.19);
  if (i == 3) h.xz = rot(-1.05) * h.xz;
  if (part > 2.5) return Mat(vec3(0.7), 0.3, 0.05, 0.0, i == 2 ? vec3(0.05, 0.07, 0.13) : vec3(0.16, 0.13, 0.1), 0);
  if (part > 1.5) return Mat(i == 2 ? vec3(0.025, 0.012, 0.014) : vec3(0.5, 0.13, 0.15), 0.3, 0.05, 0.0, vec3(0), 0);
  if (part > 0.5) {
    vec3 iris = i == 2 ? vec3(0.9, 0.55, 0.02) : i == 0 ? vec3(0.3, 0.72, 0.06) : vec3(0.1, 0.48, 0.85);
    float ex = abs(h.x) - 0.165, ey = h.y - 0.035;
    float pupil = smoothstep(0.072, 0.06, length(vec2(ex * (i == 1 ? 1.5 : 2.6), ey)));
    float spokes = 0.75 + 0.5 * noise(vec2(atan(ey, ex) * 11.0, length(vec2(ex, ey)) * 30.0));
    float shine = smoothstep(0.024, 0.016, length(vec2(ex - 0.03, ey - 0.032)));
    vec3 base = mix(iris * spokes * (0.45 + 0.55 * smoothstep(0.1, 0.02, length(vec2(ex, ey)))), vec3(0.002), pupil);
    return Mat(base, 0.04, 0.06, 0.0, base * (i == 2 ? 0.55 : 0.3) + vec3(1.4) * shine, 0);
  }
  vec3 col;
  if (i == 0 || i == 1) {
    vec3 base = i == 0 ? vec3(0.55, 0.17, 0.02) : vec3(0.15, 0.13, 0.115);
    vec3 dark = i == 0 ? vec3(0.17, 0.035, 0.004) : vec3(0.025, 0.02, 0.018);
    float stripes = smoothstep(0.35, 0.65, sin(q.y * 17.0 + q.z * 9.0 + 3.4 * vnoise3(q * 5.0)) * 0.5 + 0.5) * (1.0 - smoothstep(0.25, 0.5, q.z));
    if (h.y > 0.08 && h.y < 0.5) stripes = max(stripes, smoothstep(0.55, 0.8, cos(h.x * 30.0)) * step(abs(h.x), 0.2) * step(0.12, h.y));
    col = mix(base, dark, stripes);
    float white = smoothstep(0.30, 0.14, length((q - vec3(0.0, 0.95, 0.36)) / vec3(1.0, 1.9, 1.0)) + 0.06 * (vnoise3(q * 14.0) - 0.5));
    white = max(white, smoothstep(0.24, 0.17, length(h - vec3(0.0, -0.14, 0.34))));
    white = max(white, smoothstep(0.19, 0.13, q.y) * step(0.3, q.z));
    col = mix(col, vec3(0.7, 0.62, 0.5), white);
  } else if (i == 2) col = vec3(0.008, 0.008, 0.011);
  else col = vec3(0.6, 0.6, 0.62);
  return fur(col, p, n, i == 3 ? edge * 1.6 : edge);
}

Mat material(float m, vec3 p, inout vec3 n) {
  if (m >= 100.0) {
    int i = int((m - 100.0) / 8.0 + 0.01);
    return catMaterial(i, m - 100.0 - float(i) * 8.0, catLocal(p, i), p, n);
  }
  vec3 bumps = vec3(vnoise3(p * 14.0), vnoise3(p * 14.0 + 5.0), vnoise3(p * 14.0 + 9.0)) - 0.5;
  if (m < 1.5) {
    vec2 id = vec2(floor(p.x / 0.52 + step(0.5, fract(floor(p.z / 0.55) * 0.5)) * 0.5), floor(p.z / 0.55));
    vec3 col = mix(vec3(0.085, 0.022, 0.012), vec3(0.24, 0.07, 0.028), hash12(id)) * (0.55 + 0.9 * noise(p.xz * 11.0));
    col = mix(col, vec3(0.025, 0.035, 0.012), smoothstep(0.6, 0.82, fbm(p.xz * 1.3)));           // limo
    n = normalize(n + bumps * 0.5);
    return Mat(col, 0.55, 0.04, 0.0, vec3(0), 0);
  }
  if (m < 2.5) { n = normalize(n + bumps * 0.6); return Mat(vec3(0.13, 0.04, 0.022) * (0.6 + 0.8 * noise(p.xy * 9.0)), 0.6, 0.04, 0.0, vec3(0), 0); }
  if (m < 3.5) {
    vec2 w = vec2(p.x / 2.6 + 0.5, (p.y + 2.3) / 2.0);
    float win = step(abs(fract(w.x) - 0.5), 0.16) * step(abs(fract(w.y) - 0.5), 0.26) * step(0.45, hash12(floor(w) + 9.0)) * step(2.1, p.z);
    float frame = max(step(abs(fract(w.x) - 0.5), 0.012), step(abs(fract(w.y) - 0.52), 0.018));
    n = normalize(n + bumps * 0.35);
    return Mat(vec3(0.11, 0.085, 0.09) * (0.75 + 0.5 * noise(p.xy * 3.0)), 0.9, 0.04, 0.0, vec3(1.5, 0.82, 0.22) * win * (1.0 - frame), 0);
  }
  if (m < 4.5) {
    vec2 b = vec2(p.x * 4.0 + step(0.5, fract(p.y * 3.0)) * 0.5, p.y * 6.0);
    float mortar = max(step(0.9, fract(b.x)), step(0.86, fract(b.y)));
    n = normalize(n + bumps * 0.6);
    return matte(mix(vec3(0.14, 0.035, 0.02) * (0.6 + 0.8 * hash12(floor(b))), vec3(0.09, 0.075, 0.065), mortar), 0.9);
  }
  if (m < 5.5) return Mat(vec3(0.05), 0.35, 0.05, 0.6, vec3(0), 0);
  bool near = m > 20.5;
  vec3 wall = near ? vec3(0.05, 0.04, 0.06) : vec3(0.022, 0.022, 0.04);
  float side = abs(n.y) < 0.5 ? 1.0 : 0.0;
  vec2 w = vec2((p.x + p.z) * (near ? 1.1 : 2.0), p.y * (near ? 1.3 : 2.2));
  float lit = side * step(near ? 0.74 : 0.8, hash12(floor(w))) * step(0.28, fract(w.x)) * step(fract(w.x), 0.76) * step(0.3, fract(w.y)) * step(fract(w.y), 0.8);
  vec3 glow = mix(vec3(2.4, 1.3, 0.35), vec3(0.6, 1.1, 1.9), step(0.85, hash12(floor(w) + 2.0))) * lit * (0.5 + hash12(floor(w) + 4.0));
  if (near && p.y > 2.9 && abs(n.y) > 0.5) wall = vec3(0.07, 0.03, 0.022);
  return Mat(wall, 0.85, 0.04, 0.0, glow, 0);
}

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = nightSky(vec3(rd.x, 0.03, rd.z));
  float T = exp(-max(t - 18.0, 0.0) * 0.02);
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 3.0, 10.0), vec3(0.0, 2.75, 0.0), 38.0, 0.11, 10.0); }
