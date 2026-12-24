// Machu Picchu de manha: terracos de pedra, casas incas sem telhado, o Huayna Picchu, nuvens subindo
// pelo vale e lhamas pastando.
// exposure: 0.82
// samples: 112
// saturation: 1.14
#define STEPK 0.55
#define TMAX 700.0
#define STEPS 320
#define MIE 0.9

vec3 sunDir() { return normalize(vec3(0.72, 0.42, 0.18)); }
vec3 sunColor() { return sunlight(sunDir()) * 4.6; }
float sunSize() { return 0.01; }
vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.55; }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) + vec3(0.05, 0.065, 0.09); }

float cloudDensity(vec3 p) {
  float base = smoothstep(-40.0, -30.0, p.y) * smoothstep(-6.0, -20.0, p.y);
  if (base <= 0.0) return 0.0;
  float d = fbm(p.xz * 0.018 + 4.0) + 0.45 * fbm3(p * 0.11) - 0.78;
  return sat(d * 1.8) * base * 0.34;
}
vec3 valleyClouds(vec3 col, vec3 ro, vec3 rd, float tmax) {
  if (rd.y >= -0.0005) return col;
  float t = max(0.0, (-6.0 - ro.y) / rd.y);
  float end = min(min(tmax, (-40.0 - ro.y) / rd.y), 520.0);
  if (t > end) return col;
  t += rnd() * 2.0;
  float tr = 1.0;
  vec3 acc = vec3(0.0);
  vec3 amb = skyBase(vec3(0.0, 1.0, 0.0), 5) * 1.1 + vec3(0.12, 0.14, 0.18);
  for (int i = 0; i < 56; i++) {
    vec3 p = ro + rd * t;
    float step_ = 1.1 + 0.014 * t;
    float dens = cloudDensity(p);
    if (dens > 0.001) {
      float shadow = cloudDensity(p + sunDir() * 5.0) * 9.0;
      vec3 light = sunColor() * exp(-shadow * 0.6) * 0.3 + amb;
      float a = 1.0 - exp(-dens * step_);
      acc += tr * a * light;
      tr *= 1.0 - a;
      if (tr < 0.02) break;
    }
    t += step_;
    if (t > end) break;
  }
  return col * tr + acc;
}
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 16);
  vec4 cu = cloudLayer(ro, rd, 460.0, 0.0028, 0.5, sunColor() * 0.34, skyBase(vec3(0, 1, 0), 6) * 1.4 + 0.14);
  col = mix(col, cu.rgb, cu.a);
  return valleyClouds(col, ro, rd, 700.0);
}

float ridge(vec2 p) {
  float a = 0.5, s = 0.0;
  for (int i = 0; i < 4; i++) { s += a * (1.0 - abs(noise(p) * 2.0 - 1.0)); p = p * 2.1 + vec2(5.2, 1.3); a *= 0.5; }
  return s;
}
float peak(vec2 p, vec2 c, float height, float radius, float sharp) {
  float d = length((p - c) * vec2(1.0, 0.85));
  float k = sat(1.0 - d / radius);
  return height * pow(k, sharp);
}
// altura do sítio: platô da cidade, terraços nas bordas, vale e picos
float terrain(vec2 p) {
  // o platô segue até o pé do Huayna Picchu, como a crista que liga os dois
  vec2 q = abs(p - vec2(0.0, -48.0)) - vec2(30.0 + 22.0 * smoothstep(-72.0, -96.0, p.y), 62.0);
  float out_ = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) + (noise(p * 0.08) - 0.5) * 5.0;
  float base = -46.0 * smoothstep(0.0, 30.0, out_);
  // terraços: degraus planos com muro quase vertical (só na borda; o fundo do vale é liso)
  if (base < -0.5 && base > -18.0 && p.y > -82.0) {
    float s = base / 2.3;
    base = (floor(s) + smoothstep(0.72, 0.99, fract(s))) * 2.3;
  }
  // praça central um degrau abaixo
  base -= 1.1 * (1.0 - smoothstep(5.5, 7.2, abs(p.x - 2.0))) * (1.0 - smoothstep(13.5, 15.2, abs(p.y + 46.0)));
  // colina da esquerda com terraços
  float hill = peak(p, vec2(-52.0, -52.0), 20.0, 42.0, 1.1);
  if (hill > 0.5) {
    float s = hill / 2.3;
    base = max(base, (floor(s) + smoothstep(0.80, 0.98, fract(s))) * 2.3 - 1.0);
  }
  if (p.y < -80.0) {
    float huayna = peak(p, vec2(7.0, -152.0), 70.0, 52.0, 1.25);
    huayna = max(huayna, peak(p, vec2(34.0, -142.0), 34.0, 36.0, 1.1));
    huayna = max(huayna, peak(p, vec2(-18.0, -136.0), 26.0, 34.0, 1.2));
    // nasce do fundo do vale, sem parede onde o pico começa
    if (huayna > 0.0) base = max(base, mix(-46.0, huayna * (0.82 + 0.34 * ridge(p * 0.075)) - 6.0 + 4.0 * (eroded(p * 0.13, 6) - 0.9), sat(huayna / 9.0)));
  }
  if (abs(p.x) > 30.0 || p.y < -100.0) {   // fora disso todos os picos distantes valem zero
    float far = peak(p, vec2(-190.0, -270.0), 130.0, 150.0, 1.1);
    far = max(far, peak(p, vec2(175.0, -250.0), 120.0, 135.0, 1.15));
    far = max(far, peak(p, vec2(-60.0, -390.0), 110.0, 150.0, 1.0));
    far = max(far, peak(p, vec2(90.0, -420.0), 130.0, 160.0, 1.1));
    far = max(far, peak(p, vec2(-150.0, -80.0), 70.0, 90.0, 1.1));
    far = max(far, peak(p, vec2(160.0, -90.0), 82.0, 96.0, 1.15));
    if (far > 0.0) base = max(base, far * (0.72 + 0.5 * ridge(p * 0.028)) - 46.0 + 9.0 * (eroded(p * 0.05, 6) - 0.9) * sat(far / 20.0));
  }
  return base;
}

// casas de pedra: quatro paredes abertas e duas empenas em triângulo
float houses(vec3 p) {
  vec2 lo = vec2(-27.0, -78.0), hi = vec2(27.0, -24.0);
  vec2 out_ = max(max(lo - p.xz, p.xz - hi), 0.0);
  float region = max(length(out_), p.y - 5.5);
  if (region > 0.8) return region;
  vec2 cell = vec2(9.0, 9.0), id = floor((p.xz - lo) / cell);
  vec2 c = lo + (id + 0.5) * cell;
  if (abs(c.x - 2.0) < 7.0 && abs(c.y + 46.0) < 15.0) return 1.2;      // praça
  float h = hash12(id + 3.0);
  if (h < 0.12) return 1.2;
  vec2 nudge = (hash22(id + 5.0) - 0.5) * vec2(2.0, 2.4);
  vec3 q = vec3(p.x - c.x - nudge.x, p.y, p.z - c.y - nudge.y);
  if (hash12(id + 7.0) > 0.5) q.xz = q.zx;
  q.xz = rot((hash12(id + 9.0) - 0.5) * 0.34) * q.xz;
  float L = 2.4 + 0.9 * hash12(id + 1.0), W = 1.8 + 0.5 * hash12(id + 2.0);
  float H = (1.5 + 0.9 * h) * (hash12(id + 13.0) > 0.72 ? 0.55 : 1.0);      // muros caidos
  float outer = sdBox(q - vec3(0.0, H * 0.5, 0.0), vec3(L, H * 0.5 + 0.02, W));
  float inner = sdBox(q - vec3(0.0, H * 0.5 + 0.4, 0.0), vec3(L - 0.4, H * 0.5 + 0.5, W - 0.4));
  float walls = max(outer, -inner);
  float gy = q.y - H;
  float gable = max(max(abs(abs(q.x) - L + 0.2) - 0.2, -gy), (abs(q.z) + gy * 0.95 - W) * 0.7);
  float door = sdBox(q - vec3(0.0, 0.55, W), vec3(0.42, 0.75, 0.6));
  float window = sdBox(vec3(abs(q.x) - L * 0.55, q.y - H * 0.55, abs(q.z) - W), vec3(0.28, 0.32, 0.6));
  return min(max(walls, -min(door, window)), gable);
}

float llama(vec3 p) {
  float body = sdEllipsoid(p - vec3(0.0, 2.0, 0.0), vec3(1.35, 0.85, 0.72));
  body = smin(body, sdSphere(p - vec3(-0.85, 2.15, 0.0), 0.68), 0.25);
  body = smin(body, sdTaper(p, vec3(0.95, 2.15, 0.0), vec3(1.5, 4.05, 0.0), 0.44, 0.25), 0.2);
  vec3 h = p - vec3(1.72, 4.25, 0.0);
  body = smin(body, sdEllipsoid(h, vec3(0.52, 0.33, 0.28)), 0.12);
  vec3 e = vec3(h.x + 0.14, h.y - 0.2, abs(h.z) - 0.15);
  body = min(body, sdTaper(e, vec3(0.0), vec3(-0.08, 0.6, 0.05), 0.12, 0.02));
  vec3 m = vec3(p.x, p.y, abs(p.z) - 0.36);
  body = smin(body, sdTaper(m, vec3(0.8, 1.7, 0.0), vec3(0.92, 0.05, 0.0), 0.24, 0.13), 0.14);
  body = smin(body, sdTaper(m, vec3(-0.85, 1.75, 0.0), vec3(-0.98, 0.05, 0.0), 0.27, 0.13), 0.14);
  body = smin(body, sdTaper(p, vec3(-1.4, 2.45, 0.0), vec3(-1.75, 1.95, 0.0), 0.24, 0.12), 0.1);
  return body;
}

const vec4 LLAMA[3] = vec4[](vec4(-9.5, 0.0, -17.0, 1.35), vec4(12.0, 0.0, -20.0, 1.2), vec4(8.0, 0.0, -17.5, 0.72));
const float LYAW[3] = float[](-0.35, 2.7, 3.5);

vec3 llamaLocal(vec3 p, int i) {
  vec3 q = (p - LLAMA[i].xyz) / LLAMA[i].w;
  q.xz = rot(LYAW[i]) * q.xz;
  return q;
}

vec2 map(vec3 p) {
  float h = terrain(p.xz);
  vec2 res = vec2((p.y - h) * 0.6, 1.0);
  res = opU(res, vec2(houses(p), 2.0));
  for (int i = 0; i < 3; i++) {
    float s = LLAMA[i].w;
    float bound = length(p - LLAMA[i].xyz - vec3(0.0, 2.4 * s, 0.0)) - 3.0 * s;
    if (bound > res.x) continue;
    if (bound > 0.3) { res = opU(res, vec2(bound, 3.0)); continue; }
    res = opU(res, vec2(llama(llamaLocal(p, i)) * s, 3.0 + float(i) * 0.1));
  }
  return res;
}

vec3 stoneColor(vec3 p, vec3 n) {
  vec2 uv = abs(n.x) > abs(n.z) ? p.zy : p.xy;
  float row = floor(uv.y / 0.48);
  vec2 g = vec2(uv.x / (0.75 + 0.3 * hash11(row)) + hash11(row + 4.0), uv.y / 0.48);
  float joint = max(smoothstep(0.43, 0.5, abs(fract(g.x) - 0.5)), smoothstep(0.38, 0.5, abs(fract(g.y) - 0.5)));
  vec3 col = mix(vec3(0.34, 0.31, 0.27), vec3(0.56, 0.52, 0.44), hash12(floor(g))) * (0.8 + 0.4 * noise(uv * 6.0));
  return col * (1.0 - 0.55 * joint);
}

vec3 bump3(vec3 p, float f) { return vec3(vnoise3(p * f), vnoise3(p * f + 5.0), vnoise3(p * f + 9.0)) - 0.5; }

Mat material(float id, vec3 p, inout vec3 n) {
  if (id < 1.5) {
    float flatness = n.y + (noise(p.xz * 0.9) - 0.5) * 0.25;
    bool wild = p.z < -96.0 || abs(p.x) > 62.0;
    if (wild) {
      vec3 green = mix(vec3(0.012, 0.045, 0.01), vec3(0.075, 0.13, 0.022), fbm3(p * 0.16));
      green *= 0.55 + 0.9 * fbm3(p * 0.9);
      vec3 rock = mix(vec3(0.075, 0.062, 0.052), vec3(0.24, 0.2, 0.16), fbm(vec2(p.x * 0.35 + p.z * 0.2, p.y * 0.08)));
      rock *= 0.7 + 0.6 * noise(vec2(p.x * 1.4 + p.z, p.y * 0.25));
      float g = smoothstep(0.26, 0.6, flatness + (fbm3(p * 0.35) - 0.5) * 0.7);
      n = normalize(n + bump3(p, 0.55) * 0.9 + bump3(p, 1.7) * 0.5);
      return matte(mix(rock, green, g), 0.95);
    }
    vec3 grass = mix(vec3(0.045, 0.125, 0.012), vec3(0.19, 0.29, 0.03), fbm(p.xz * 0.45));
    grass = mix(grass, vec3(0.27, 0.22, 0.05), smoothstep(0.55, 0.8, noise(p.xz * 1.3)) * 0.6);
    grass *= 0.75 + 0.5 * noise(p.xz * 7.0);
    float path = smoothstep(1.6, 1.1, abs(p.x + 6.0 + 2.0 * sin(p.z * 0.09)));
    grass = mix(grass, vec3(0.34, 0.25, 0.14) * (0.8 + 0.4 * noise(p.xz * 5.0)), path);
    float top = smoothstep(0.55, 0.78, n.y);
    n = normalize(n + bump3(p, 4.0) * 0.55);
    return matte(mix(stoneColor(p, n) * 0.62, grass, top), 0.95);
  }
  if (id < 2.5) {
    vec3 col = stoneColor(p, n) * 0.75;
    if (n.y > 0.8) col = vec3(0.24, 0.21, 0.16) * (0.8 + 0.4 * noise(p.xz * 4.0));
    n = normalize(n + bump3(p, 3.0) * 0.45);
    return matte(col, 0.9);
  }
  int i = int((id - 3.0) * 10.0 + 0.5);
  vec3 q = llamaLocal(p, i);
  vec3 col = i == 1 ? vec3(0.22, 0.11, 0.045) : vec3(0.68, 0.6, 0.48);
  if (i == 0) col = mix(col, vec3(0.27, 0.13, 0.045), smoothstep(0.45, 0.62, noise(q.xy * 1.6 + 3.0)) * step(q.x, 0.6));
  col *= 0.7 + 0.6 * vnoise3(q * 13.0);
  vec3 h = q - vec3(1.72, 4.25, 0.0);
  if (length(vec2(h.x - 0.1, h.y - 0.08)) < 0.085 && abs(h.z) > 0.15) col = vec3(0.006);
  if (h.x > 0.36 && h.y < 0.05) col *= 0.3;
  if (q.y < 0.3) col = vec3(0.04, 0.025, 0.015);
  n = normalize(n + bump3(q, 16.0) * 0.9);
  return matte(col, 0.95);
}

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  col = valleyClouds(col, ro, rd, t);
  vec3 haze = skyBase(vec3(rd.x, 0.05, rd.z), 6) * 0.75 + vec3(0.02, 0.05, 0.1);
  vec3 T = exp(-max(t - 55.0, 0.0) * vec3(0.0012, 0.0019, 0.0032));
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(-2.0, 17.0, 14.0), vec3(1.0, 7.0, -60.0), 46.0, 0.0, 60.0); }
