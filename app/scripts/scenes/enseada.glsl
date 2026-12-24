// Enseada entre falesias ao amanhecer: rochedos no mar, ondas douradas e areia molhada refletindo o ceu.
// exposure: 0.95
// samples: 192
// saturation: 1.18
// bloom: 0.08
#define WATER_Y 0.0
#define STEPS 300
#define TMAX 800.0
#define MIE 1.5

vec3 sunDir() { return normalize(vec3(0.16, 0.085, -0.98)); }
vec3 sunColor() { return sunlight(sunDir()) * 5.0; }
float sunSize() { return 0.012; }
vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.6 + vec3(0.025, 0.02, 0.06) * sat(rd.y * 2.5); }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) + vec3(0.03, 0.025, 0.04); }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 16);
  vec4 a = cloudLayer(ro, rd, 800.0, 0.0013, 0.5, sunColor() * vec3(0.75, 0.55, 0.5), skyBase(vec3(0, 1, 0), 6) * 0.9);
  col = mix(col, a.rgb, a.a * 0.85);
  vec4 b = cloudLayer(ro, rd, 2600.0, 0.0004, 0.54, sunColor() * vec3(0.55, 0.35, 0.4), skyBase(vec3(0, 1, 0), 6));
  col = mix(col, b.rgb, b.a * 0.55);
  col += sunColor() * smoothstep(0.999875, 0.99993, dot(rd, sunDir())) * 6.0;
  return col;
}

float cliffs(vec2 xz) {
  float side = abs(xz.x + 4.0) - 34.0 - 0.22 * max(0.0, -xz.y) + 22.0 * (fbm(vec2(xz.y * 0.045, sign(xz.x) * 3.0)) - 0.5)
             + 6.0 * (fbm(xz * 0.16) - 0.5) + 2.0 * (noise(xz * 0.55) - 0.5);
  float wall = smoothstep(-1.0, 4.5, side) * 0.82 + 0.18 * smoothstep(-7.0, 9.0, side);
  float fade = smoothstep(-260.0, -60.0, xz.y);
  float top = 8.0 + 22.0 * noise(xz * 0.034) + 7.0 * eroded(xz * 0.11, 6);
  return wall * top * fade - 3.0;
}
float terrain(vec2 xz) {
  float beach = 0.2 * (xz.y - 7.0 + 4.5 * (fbm(vec2(xz.x * 0.11, 2.0)) - 0.5) - 0.9 * sin(xz.x * 0.33)) * smoothstep(-8.0, 6.0, xz.y) - 0.15 + 0.12 * (fbm(xz * 0.25) - 0.5) + 0.05 * sin(xz.x * 0.5 + 2.0 * noise(xz * 0.2));
  float bed = -3.5 + 1.2 * noise(xz * 0.07);
  return max(max(bed, beach), cliffs(xz));
}
float stack_(vec3 p, vec2 c, float r, float h) {
  vec3 q = p - vec3(c.x, 0.0, c.y);
  float b = length(q.xz) - r * 2.0;
  if (b > 2.0) return max(b, q.y - h - 2.0);
  float taper = r * (1.25 - 0.62 * sat(q.y / h));
  float a = atan(q.z, q.x);
  float rough_ = 0.9 * fbm3(p * 0.45) + 0.3 * vnoise3(p * 1.6) + 0.25 * step(0.5, fract(q.y * 0.34 + noise(vec2(a * 2.0, c.x))));
  return max(length(q.xz) - taper - rough_ + 0.8, q.y - h + 1.5 * noise(q.xz * 1.2)) * 0.75;
}
float stacks(vec3 p) {
  float d = stack_(p, vec2(-11.0, -66.0), 3.6, 15.0);
  d = min(d, stack_(p, vec2(-5.0, -74.0), 1.5, 6.0));
  d = min(d, stack_(p, vec2(17.0, -96.0), 3.0, 17.0));
  d = min(d, stack_(p, vec2(27.0, -52.0), 2.2, 4.5));
  return d;
}
float boulders(vec3 p) {
  float d = sdEllipsoid(p - vec3(-7.5, -0.15, 6.5), vec3(1.8, 0.95, 1.3));
  d = min(d, sdEllipsoid(p - vec3(-5.8, -0.35, 8.6), vec3(0.8, 0.55, 0.7)));
  d = min(d, sdEllipsoid(p - vec3(9.5, -0.2, 2.5), vec3(1.4, 0.75, 1.1)));
  d = min(d, sdEllipsoid(p - vec3(11.6, -0.4, 4.5), vec3(0.7, 0.5, 0.6)));
  if (d < 0.8) d += (fbm3(p * 2.0) - 0.5) * 0.45 + (vnoise3(p * 11.0) - 0.5) * 0.04;
  return d;
}
vec2 map(vec3 p) {
  float h = terrain(p.xz);
  vec2 res = vec2((p.y - h) * 0.45, 1.0);
  res = opU(res, vec2(stacks(p), 2.0));
  return opU(res, vec2(boulders(p), 3.0));
}

Mat material(float id, vec3 p, inout vec3 n) {
  bool cliff = id > 1.5 || cliffs(p.xz) > terrain(p.xz) - 0.05;
  if (cliff) {
    float band = noise(vec2(p.y * 0.8 + 2.0 * noise(p.xz * 0.1), 1.0)) * 0.7 + 0.3 * noise(vec2(p.y * 3.1, 4.0));
    vec3 rock = mix(vec3(0.045, 0.03, 0.025), vec3(0.17, 0.11, 0.075), band);
    rock *= 0.75 + 0.5 * fbm3(p * 1.3);
    if (p.y < 0.5) rock *= 0.4;
    if (id < 1.5 && n.y > 0.8 && p.y > 8.0) rock = mix(rock, vec3(0.035, 0.06, 0.015), smoothstep(0.4, 0.6, noise(p.xz * 0.5)));
    n = normalize(n + 0.45 * (vec3(vnoise3(p * 3.0), vnoise3(p * 3.0 + 5.0), vnoise3(p * 3.0 + 9.0)) - 0.5));
    return matte(rock, p.y < 0.5 ? 0.72 : 0.88);
  }
  float wet = 1.0 - smoothstep(0.02, 0.28, p.y - 0.06 * noise(p.xz * 0.8));
  vec3 sand = mix(vec3(0.46, 0.32, 0.18), vec3(0.56, 0.41, 0.25), fbm(p.xz * 0.4)) * (0.88 + 0.24 * noise(p.xz * 20.0));
  float foam = smoothstep(0.09, 0.0, abs(p.y - 0.035 - 0.05 * (fbm(p.xz * 0.9) - 0.5))) * smoothstep(0.42, 0.7, fbm(p.xz * vec2(1.6, 4.0)));
  if (wet > 0.5) {
    Mat m = Mat(mix(sand * 0.45, vec3(0.75), foam), mix(0.08, 0.6, foam), 0.04, 0.0, vec3(0), 0);
    return m;
  }
  float warp = 9.0 * noise(p.xz * 0.55) + 4.0 * noise(p.xz * 1.7);
  float patchy = smoothstep(0.3, 0.7, noise(p.xz * 0.35 + 4.0));
  n = normalize(n + vec3(0.35, 0.0, 1.0) * cos(dot(p.xz, vec2(3.0, 9.0)) + warp) * 0.1 * patchy
                + 0.22 * (vec3(vnoise3(p * 9.0), 0.0, vnoise3(p * 9.0 + 7.0)) - vec3(0.5, 0.0, 0.5)));
  return matte(mix(sand, vec3(0.8), foam), 0.95);
}

float waveH(vec2 p) {
  float swell = 0.11 * sin(p.y * 0.42 + 2.6 * noise(p * 0.06)) * smoothstep(-2.0, -30.0, p.y);
  float chop = (fbm(p * vec2(0.35, 0.7)) - 0.5) * 0.14 + (fbm(p * 1.9) - 0.5) * 0.028;
  return swell + chop * smoothstep(10.0, -12.0, p.y) + (noise(p * 7.0) - 0.5) * 0.002;
}
vec3 waterAbsorb() { return vec3(0.5, 0.16, 0.14); }
vec3 waterScatter() { return vec3(0.008, 0.028, 0.032); }

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = skyBase(vec3(rd.x, 0.03, rd.z), 6);
  vec3 T = exp(-max(t - 20.0, 0.0) * vec3(0.0016, 0.0022, 0.0032));
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 4.0, 21.0), vec3(0.0, 4.6, -40.0), 50.0, 0.0, 30.0); }
