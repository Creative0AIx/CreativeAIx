// Lago alpino na hora dourada: cordilheira nevada erodida, floresta de pinheiros na margem, canoa e reflexo.
// exposure: 1.2
// samples: 160
#define WATER_Y 0.0
#define STEPS 300
#define TMAX 700.0
#define SHADOW_STEPS 80

vec3 sunDir() { return normalize(vec3(-0.74, 0.135, 0.4)); }
vec3 sunColor() { return sunlight(sunDir()) * 5.0; }
float sunSize() { return 0.012; }

vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.55; }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) + vec3(0.02, 0.025, 0.035); }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 12);
  vec4 hi = cloudLayer(ro, rd, 900.0, 0.0009, 0.47, sunColor() * 0.42, skyBase(vec3(0, 1, 0), 6) * 0.9);
  col = mix(col, hi.rgb, hi.a * 0.85);
  return col;
}

float terrain(vec2 xz) {
  float d = length((xz - vec2(0.0, -28.0)) / vec2(48.0, 62.0)) + 0.2 * (fbm(xz * 0.045) - 0.5);
  float shore = smoothstep(0.82, 1.18, d);
  float h = mix(-7.0, 0.55, shore) + 0.25 * (noise(xz * 0.6) - 0.5) * shore;
  h += smoothstep(1.1, 2.6, d) * (eroded(xz * 0.018 + 4.0, 7) * 13.0 - 2.0);
  float far = smoothstep(95.0, 260.0, -xz.y);
  if (far > 0.0) {
    float m = eroded(xz * 0.0062 + vec2(2.3, 8.1), 10);
    float ridge = 1.0 - abs(noise(xz * 0.009 + 3.0) * 2.0 - 1.0);
    h += far * (pow(m, 1.7) * 78.0 + ridge * ridge * 34.0);
  }
  return h;
}

float pine(vec3 p, float base, float s) {
  float y = p.y - base;
  float trunk = max(length(p.xz) - 0.09 * s, abs(y - 0.6 * s) - 0.6 * s);
  float crown = 1e3;
  for (int i = 0; i < 4; i++) {
    float f = float(i);
    float cy = (0.9 + f * 0.62) * s, r = (0.86 - f * 0.18) * s, ch = 0.52 * s;
    crown = min(crown, sdCone(vec3(p.x, y - cy, p.z), ch, r, 0.02));
  }
  crown += (vnoise3(p * 7.0) - 0.5) * 0.22 * s;
  return min(trunk, crown);
}

float forest(vec3 p, float h) {
  if (p.y - h > 6.5) return max(p.y - h - 5.5, 0.6);
  const float C = 1.9;
  vec2 cell = floor(p.xz / C);
  vec2 r = hash22(cell + 17.0);
  vec2 center = (cell + 0.5 + (r - 0.5) * 0.45) * C;
  float grove = noise(center * 0.06 + 2.0);
  float d = length((center - vec2(0.0, -28.0)) / vec2(48.0, 62.0));
  if (d < 1.02 || d > 2.9 || h < 0.25 || h > 17.0 || grove < 0.34) return 0.7;
  if (center.y > 4.0 && abs(center.x) < 24.0) return 0.7;       // margem de onde se olha fica aberta
  float s = 0.55 + 0.6 * r.x + 0.25 * grove;
  vec3 q = p - vec3(center.x, 0.0, center.y);
  return max(pine(q, h - 0.3, s), -0.0) * 0.75;
}

float rocks(vec3 p) {
  float d = 1e3;
  d = min(d, sdEllipsoid(p - vec3(-9.5, 0.0, 9.0), vec3(2.6, 1.1, 1.8)));
  d = min(d, sdEllipsoid(p - vec3(-7.0, -0.1, 11.5), vec3(1.2, 0.7, 1.0)));
  d = min(d, sdEllipsoid(p - vec3(10.5, -0.1, 7.0), vec3(1.9, 0.8, 1.4)));
  d = min(d, sdEllipsoid(p - vec3(8.2, -0.15, 12.5), vec3(0.8, 0.4, 0.7)));
  if (d < 1.0) d += (fbm3(p * 1.7) - 0.5) * 0.55 + (vnoise3(p * 9.0) - 0.5) * 0.05;
  return d;
}

float canoe(vec3 p) {
  vec3 q = p - vec3(3.6, 0.12, 5.5);
  q.xz = rot(0.38) * q.xz;
  float bound = length(q) - 2.4;
  if (bound > 0.4) return bound;
  float taper = 1.0 - 0.55 * pow(sat(abs(q.x) / 2.0), 3.0);
  vec3 s = vec3(q.x, q.y - 0.08 * q.x * q.x * 0.5, q.z / taper);
  float outer = sdEllipsoid(s, vec3(2.0, 0.42, 0.52));
  float inner = sdEllipsoid(s - vec3(0.0, 0.08, 0.0), vec3(1.9, 0.36, 0.45));
  float hull = max(max(outer, -inner), s.y - 0.16);
  float rim = sdTorus(vec3(s.x * 0.262, s.y - 0.16, s.z), vec2(0.49, 0.025));
  float seats = sdBox(vec3(abs(s.x) - 0.75, s.y - 0.02, s.z), vec3(0.11, 0.022, 0.42));
  return min(hull, min(rim / 1.2, seats));
}

// dois pinheiros grandes emolduram a vista, como numa foto tirada da margem
float tree(vec3 p, vec2 at, float base, float s) {
  float bound = length(p.xz - at) - 1.2 * s;
  if (bound > 1.0) return bound;
  return pine(p - vec3(at.x, 0.0, at.y), base, s);
}
float framing(vec3 p) {
  float d = tree(p, vec2(-19.0, -1.0), -0.6, 3.4);
  d = min(d, tree(p, vec2(-23.0, -9.0), -0.4, 2.7));
  return min(d, tree(p, vec2(20.5, -4.0), -0.6, 3.0));
}

vec2 map(vec3 p) {
  float h = terrain(p.xz);
  vec2 res = vec2((p.y - h) * (p.z < -90.0 ? 0.42 : 0.55), 1.0);
  if (p.z > -110.0) res = opU(res, vec2(forest(p, h), 2.0));
  res = opU(res, vec2(rocks(p), 3.0));
  res = opU(res, vec2(framing(p) * 0.7, 2.0));
  return opU(res, vec2(canoe(p), 4.0));
}

Mat material(float id, vec3 p, inout vec3 n) {
  if (id > 3.5) {
    float grain = fbm(vec2(p.x * 1.5, p.z * 22.0));
    vec3 a = mix(vec3(0.24, 0.028, 0.018), vec3(0.34, 0.05, 0.03), grain);
    if (p.y > 0.24) a = vec3(0.3, 0.17, 0.08) * (0.7 + 0.5 * grain);
    return Mat(a, 0.32, 0.04, 0.0, vec3(0), 0);
  }
  if (id > 2.5) {
    float g = fbm3(p * 3.0);
    vec3 a = mix(vec3(0.085, 0.078, 0.07), vec3(0.2, 0.18, 0.16), g);
    if (p.y < 0.12) a *= 0.45;
    if (n.y > 0.7) a = mix(a, vec3(0.06, 0.085, 0.02), smoothstep(0.45, 0.65, vnoise3(p * 2.0)));
    n = normalize(n + 0.25 * (vec3(vnoise3(p * 14.0), vnoise3(p * 14.0 + 7.0), vnoise3(p * 14.0 + 13.0)) - 0.5));
    return matte(a, p.y < 0.12 ? 0.25 : 0.8);
  }
  if (id > 1.5) {
    float v = vnoise3(p * 3.0);
    return matte(mix(vec3(0.012, 0.028, 0.012), vec3(0.05, 0.08, 0.022), v), 0.9);
  }
  float slope = n.y;
  float strata = fbm(vec2(p.y * 0.09 + 2.0 * fbm(p.xz * 0.03), (p.x + p.z) * 0.02));
  vec3 rock = mix(vec3(0.075, 0.062, 0.055), vec3(0.19, 0.155, 0.13), strata);
  rock *= 0.8 + 0.45 * fbm(p.xz * 0.7);
  vec3 a = rock;
  if (p.y < 22.0) a = mix(a, mix(vec3(0.028, 0.045, 0.014), vec3(0.085, 0.095, 0.03), fbm(p.xz * 0.25)),
                          smoothstep(0.62, 0.82, slope) * smoothstep(22.0, 12.0, p.y));
  if (p.y < 0.45) a = mix(vec3(0.13, 0.11, 0.085), vec3(0.28, 0.24, 0.19), noise(p.xz * 6.0)) * (p.y < 0.08 ? 0.5 : 1.0);
  float snowline = 25.0 + 16.0 * (fbm(p.xz * 0.028) - 0.5);
  float steep = mix(0.62, 0.3, smoothstep(40.0, 80.0, p.y));
  float snow = smoothstep(snowline, snowline + 7.0, p.y) * smoothstep(steep - 0.1, steep + 0.12, slope + 0.35 * (fbm(p.xz * 0.21) - 0.5) + 0.12 * (noise(p.xz * 1.3) - 0.5));
  a = mix(a, vec3(0.82, 0.84, 0.88), snow);
  return matte(a, snow > 0.5 ? 0.55 : 0.92);
}

float waveH(vec2 p) {
  float calm = smoothstep(0.3, 0.75, fbm(p * 0.045 + 11.0));       // faixas de vento na agua
  return (fbm(p * vec2(0.9, 1.6)) - 0.5) * (0.006 + 0.028 * calm) + (noise(p * 5.0) - 0.5) * 0.0012;
}
vec3 waterAbsorb() { return vec3(0.42, 0.13, 0.085); }
vec3 waterScatter() { return vec3(0.006, 0.022, 0.026); }

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = skyBase(vec3(rd.x, 0.05, rd.z), 6);
  vec3 T = exp(-t * vec3(0.00062, 0.00092, 0.0015));
  col = col * T + haze * (1.0 - T);
  // nevoa baixa sobre o lago, na outra margem
  float band = smoothstep(55.0, 110.0, t) * exp(-max(ro.y + rd.y * t, 0.0) / 2.6);
  return mix(col, haze * 1.15 + 0.03, band * 0.42);
}

Cam camera() {
  return Cam(vec3(0.0, 2.7, 22.0), vec3(0.0, 13.0, -90.0), 52.0, 0.0, 30.0);
}
