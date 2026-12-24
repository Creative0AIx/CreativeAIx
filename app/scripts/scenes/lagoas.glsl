// Dunas dos Lencois depois da chuva: areia branca com marcas do vento e lagoas turquesa, sob nuvens de tempo bom.
// exposure: 0.82
// samples: 160
// saturation: 1.18
#define WATER_Y 0.0
#define STEPS 260
#define TMAX 900.0
#define MIE 0.7

vec3 sunDir() { return normalize(vec3(-0.62, 0.42, 0.28)); }
vec3 sunColor() { return sunlight(sunDir()) * 4.4; }
float sunSize() { return 0.009; }
vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.55; }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) + vec3(0.04, 0.05, 0.07); }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 14);
  vec4 cu = cloudLayer(ro, rd, 420.0, 0.0034, 0.53, sunColor() * 0.34, skyBase(vec3(0, 1, 0), 6) * 1.5 + 0.12);
  col = mix(col, cu.rgb, cu.a);
  vec4 hi = cloudLayer(ro, rd, 2200.0, 0.00035, 0.55, sunColor() * 0.2, skyBase(vec3(0, 1, 0), 6) * 1.2);
  return mix(col, hi.rgb, hi.a * 0.45);
}

// duna em crescente: barlavento longo e suave, face de sotavento curta, crista arredondada
float crest(float f) { return f < 0.66 ? smoothstep(0.0, 1.0, f / 0.66) : 1.0 - smoothstep(0.0, 1.0, (f - 0.66) / 0.34); }
float dune(vec2 xz) {
  vec2 q = xz * 0.0125;
  vec2 w = vec2(fbm(q * 1.3 + 2.0), fbm(q * 1.3 + 9.0));
  float f = fract(dot(q + w * 2.2, vec2(0.33, 1.0)));
  float amp = 1.6 + 6.0 * noise(q * 1.4 + 4.0);
  float g = fract(dot(q * 1.9 + w * 2.6, vec2(-0.55, 0.85)) + 0.37);
  return crest(f) * amp + crest(g) * 1.3 - 1.9 + 1.6 * (fbm(q * 2.0) - 0.5);
}

float terrain(vec2 xz) {
  float h = dune(xz);
  // margem proxima: a duna de onde se olha
  float near_ = smoothstep(16.0, 50.0, xz.y) * 6.5 * smoothstep(-30.0, 20.0, -xz.x + 9.0 * noise(xz * 0.06));
  return max(h, near_ - 1.0);
}

vec2 map(vec3 p) {
  float h = terrain(p.xz);
  return vec2((p.y - h) * 0.6, 1.0);
}

Mat material(float id, vec3 p, inout vec3 n) {
  float d = distance(p.xz, vec2(0.0, 40.0));
  // marcas do vento: ondulacao fina que some com a distancia
  float fade = 1.0 - smoothstep(30.0, 110.0, d);
  vec2 dir = normalize(vec2(0.33, 1.0));
  float warp = 3.2 * noise(p.xz * 0.35) + 1.3 * noise(p.xz * 1.4);
  float phase = dot(p.xz, dir) * 9.0 + warp;
  float ripple = cos(phase) * 0.24 * fade * smoothstep(0.2, 0.9, n.y);
  n = normalize(n + vec3(dir.x, 0.0, dir.y) * ripple);
  vec3 sand = mix(vec3(0.64, 0.555, 0.43), vec3(0.76, 0.69, 0.56), fbm(p.xz * 0.05));
  sand *= 0.93 + 0.14 * noise(p.xz * 14.0);
  if (p.y < 0.12) sand *= mix(0.62, 1.0, smoothstep(0.0, 0.12, p.y));     // areia molhada na beira
  if (p.y < -0.35) sand = mix(sand, vec3(0.28, 0.33, 0.18), smoothstep(0.55, 0.75, fbm(p.xz * 0.3)));
  return matte(sand, 0.97);
}

float waveH(vec2 p) { return (fbm(p * vec2(0.6, 1.1)) - 0.5) * 0.02 + (noise(p * 3.0) - 0.5) * 0.004; }
vec3 waterAbsorb() { return vec3(0.78, 0.13, 0.11); }
vec3 waterScatter() { return vec3(0.004, 0.075, 0.085); }

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = skyBase(vec3(rd.x, 0.02, rd.z), 6);
  vec3 T = exp(-t * vec3(0.0006, 0.0008, 0.0012));
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 15.0, 46.0), vec3(0.0, 4.8, -30.0), 54.0, 0.0, 40.0); }
