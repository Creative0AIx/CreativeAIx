// Araucarias acima de um mar de nuvens ao nascer do sol, com serras azuladas ao longe.
// exposure: 1.0
// samples: 144
// saturation: 1.16
#define STEPS 260
#define TMAX 900.0
#define MIE 1.3

vec3 sunDir() { return normalize(vec3(-0.34, 0.085, -0.93)); }
vec3 sunColor() { return sunlight(sunDir()) * 5.5; }
float sunSize() { return 0.012; }
vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.62 + vec3(0.02, 0.03, 0.075) * sat(0.4 + rd.y * 2.0); }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) * 1.1 + vec3(0.03, 0.035, 0.06); }

float cloudTop(vec2 xz) { return -13.0 + 9.0 * (fbm(xz * 0.018 + 3.0) - 0.45) + 3.2 * fbm(xz * 0.09); }
float cloudDensity(vec3 p) {
  float d = cloudTop(p.xz) - p.y + 2.6 * (fbm3(p * 0.22) - 0.5);
  return sat(d * 0.35) * 0.42;
}
vec3 cloudSea(vec3 col, vec3 ro, vec3 rd, float tmax) {
  if (rd.y >= -0.0005) return col;
  float t = max(0.0, (-4.0 - ro.y) / rd.y);
  if (t > tmax) return col;
  float end = min(tmax, 900.0);
  t += rnd() * 2.0;
  float tr = 1.0;
  vec3 acc = vec3(0.0);
  float mu = dot(rd, sunDir());
  float phase = 0.55 + 1.6 * pow(sat(mu), 8.0);
  vec3 amb = skyBase(vec3(0.0, 1.0, 0.0), 5) * 0.95 + vec3(0.05, 0.05, 0.09);
  for (int i = 0; i < 72; i++) {
    vec3 p = ro + rd * t;
    float step_ = 0.9 + 0.018 * t;
    float dens = cloudDensity(p);
    if (dens > 0.001) {
      float shadow = cloudDensity(p + sunDir() * 4.0) * 7.0 + cloudDensity(p + sunDir() * 14.0) * 14.0;
      vec3 light = sunColor() * exp(-shadow * 0.55) * phase * 0.42 + amb;
      float a = 1.0 - exp(-dens * step_);
      acc += tr * a * light;
      tr *= 1.0 - a;
      if (tr < 0.01) break;
    }
    t += step_;
    if (t > end) break;
  }
  vec3 haze = skyBase(vec3(rd.x, 0.01, rd.z), 5);
  float far_ = 1.0 - exp(-t * 0.0022);
  acc = mix(acc, haze * (1.0 - tr), far_);
  return col * tr + acc;
}

vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 16);
  vec4 hi = cloudLayer(ro, rd, 700.0, 0.0012, 0.56, sunColor() * 0.55, skyBase(vec3(0, 1, 0), 6));
  col = mix(col, hi.rgb, hi.a * 0.75);
  col += sunColor() * smoothstep(0.99990, 0.99995, dot(rd, sunDir())) * 8.0;
  return cloudSea(col, ro, rd, 1000.0);
}

float terrain(vec2 xz) {
  // crista de onde se olha, serras ao longe
  float ridge = smoothstep(-52.0, -6.0, xz.y);
  float near_ = -8.0 + 5.5 * fbm(xz * 0.05) - 7.0 * smoothstep(0.0, 34.0, abs(xz.x + 6.0 * noise(xz * 0.04))) * (1.0 - smoothstep(4.0, 20.0, xz.y));
  float h = mix(-40.0, near_, ridge);
  h = max(h, -10.5 + 7.0 * fbm(xz * 0.06) - 0.9 * length((xz - vec2(30.0, -34.0)) * vec2(0.5, 0.8)) * 0.7);
  if (xz.y > -30.0) h += 0.55 * pow(noise(xz * 2.3), 2.0) * noise(xz * 0.3) + 0.12 * noise(xz * 9.0);   // capim
  float far = smoothstep(120.0, 240.0, -xz.y);
  if (far > 0.0) h = max(h, -30.0 + far * (eroded(xz * 0.0085 + vec2(7.0, 2.0), 8) * 46.0 - 8.0));
  return h;
}

// araucaria: fuste reto e galhos em candelabro no alto, com tufos nas pontas
float araucaria(vec3 p, vec3 base, float H, float seed) {
  vec3 q = p - base;
  float bound = sdCapsule(q, vec3(0.0), vec3(0.0, H, 0.0), H * 0.42);
  if (bound > 0.8) return bound;
  float d = sdTaper(q, vec3(0.0), vec3(0.0, H * 0.98, 0.0), H * 0.028, H * 0.012);
  for (int i = 0; i < 4; i++) {
    float fi = float(i);
    float y = H * (0.66 + 0.105 * fi);
    float len = H * (0.34 - 0.055 * fi) * (0.9 + 0.2 * hash11(seed + fi));
    float spread = TAU / (6.0 - step(2.5, fi));
    float turn = seed + fi * 0.9;
    float a = atan(q.z, q.x) - turn;
    float k = floor(a / spread + 0.5);
    float ang = k * spread + turn;
    vec3 b = vec3(q.x * cos(ang) + q.z * sin(ang), q.y - y, -q.x * sin(ang) + q.z * cos(ang));
    float wob = hash11(seed + fi * 7.0 + k);
    vec3 mid = vec3(len * 0.65, -H * 0.012 + H * 0.02 * wob, 0.0);
    vec3 tip = vec3(len, H * (0.05 + 0.02 * wob), 0.0);
    float limb = min(sdCapsule(b, vec3(0.0), mid, H * 0.008), sdCapsule(b, mid, tip, H * 0.007));
    // tufo em taca: achatado, virado para cima, com agulhas irregulares
    vec3 c = b - tip - vec3(-H * 0.015, H * 0.014, 0.0);
    float tuft = sdEllipsoid(vec3(c.x, c.y - (c.x * c.x + c.z * c.z) * 2.2 / H, c.z), vec3(H * 0.082, H * 0.022, H * 0.085));
    tuft = min(tuft, sdEllipsoid(b - mid - vec3(H * 0.03, H * 0.022, 0.0), vec3(H * 0.045, H * 0.018, H * 0.045)));
    if (tuft < 0.6) tuft += (vnoise3(p * 7.5) - 0.5) * H * 0.045 + (vnoise3(p * 17.0) - 0.5) * H * 0.012;
    d = min(d, min(limb, tuft));
  }
  return d;
}

float trees(vec3 p) {
  float d = araucaria(p, vec3(-13.0, terrain(vec2(-13.0, -8.0)) - 0.4, -8.0), 15.5, 1.3);
  d = min(d, araucaria(p, vec3(-19.5, terrain(vec2(-19.5, -18.0)) - 0.4, -18.0), 12.0, 4.1));
  d = min(d, araucaria(p, vec3(-8.0, terrain(vec2(-8.0, -26.0)) - 0.4, -26.0), 8.5, 2.2));
  d = min(d, araucaria(p, vec3(15.0, terrain(vec2(15.0, -12.0)) - 0.4, -12.0), 13.0, 5.7));
  d = min(d, araucaria(p, vec3(23.0, terrain(vec2(23.0, -28.0)) - 0.4, -28.0), 11.0, 0.6));
  d = min(d, araucaria(p, vec3(31.0, terrain(vec2(31.0, -36.0)) - 0.4, -36.0), 9.0, 3.3));
  d = min(d, araucaria(p, vec3(-31.0, terrain(vec2(-31.0, -40.0)) - 0.4, -40.0), 9.0, 6.0));
  d = min(d, araucaria(p, vec3(19.5, terrain(vec2(19.5, -2.0)) - 0.3, -2.0), 6.5, 7.7));
  return d;
}

vec2 map(vec3 p) {
  float h = terrain(p.xz);
  vec2 res = vec2((p.y - h) * 0.5, 1.0);
  if (p.z > -55.0 && p.y < 14.0) res = opU(res, vec2(trees(p) * 0.85, 2.0));
  else res.x = min(res.x, max(p.z < -55.0 ? -55.0 - p.z : p.y - 14.0, 0.6));
  return res;
}

Mat material(float id, vec3 p, inout vec3 n) {
  if (id > 1.5) return matte(mix(vec3(0.012, 0.022, 0.012), vec3(0.04, 0.05, 0.02), vnoise3(p * 3.0)), 0.85);
  vec3 forest = mix(vec3(0.014, 0.028, 0.012), vec3(0.075, 0.075, 0.022), fbm(p.xz * 0.22));
  n = normalize(n + 0.55 * (vec3(vnoise3(p * 2.2), vnoise3(p * 2.2 + 5.0), vnoise3(p * 2.2 + 9.0)) - 0.5));
  if (p.z < -110.0) forest = vec3(0.025, 0.04, 0.035);
  if (p.z > -30.0) forest = mix(forest, vec3(0.16, 0.115, 0.035), smoothstep(0.5, 0.75, noise(p.xz * 1.7)));
  return matte(forest, 0.95);
}

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  col = cloudSea(col, ro, rd, t);
  vec3 haze = skyBase(vec3(rd.x, 0.02, rd.z), 5);
  vec3 T = exp(-max(t - 30.0, 0.0) * vec3(0.0016, 0.0022, 0.003));
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 4.5, 30.0), vec3(0.0, 2.2, -40.0), 50.0, 0.0, 40.0); }
