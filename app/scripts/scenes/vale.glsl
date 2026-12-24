// Vale dos monumentos na hora dourada: mesas e torres de arenito em camadas, estrada ate o horizonte, cactos.
// exposure: 1.05
// samples: 160
#define STEPS 300
#define TMAX 900.0
#define MIE 1.6

vec3 sunDir() { return normalize(vec3(-0.86, 0.155, 0.14)); }
vec3 sunColor() { return sunlight(sunDir()) * 5.2; }
float sunSize() { return 0.01; }
vec3 skyBase(vec3 rd, int steps) { return atmosphereSky(rd, sunDir(), steps) * 0.62 + vec3(0.035, 0.012, 0.06) * sat(rd.y * 3.0); }
vec3 skyLight(vec3 rd) { return skyBase(rd, 6) + vec3(0.03, 0.02, 0.02); }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = skyBase(rd, 14);
  vec4 hi = cloudLayer(ro, rd, 1400.0, 0.0007, 0.56, sunColor() * vec3(0.5, 0.4, 0.42), skyBase(vec3(0, 1, 0), 6));
  col = mix(col, hi.rgb, hi.a * 0.8);
  return col;
}

// mesa de arenito: paredes verticais erodidas sobre um talude
float mesa(vec3 p, vec2 c, vec2 half_, float height, float seed) {
  vec3 q = vec3(p.x - c.x, p.y, p.z - c.y);
  float bound = max(length(max(abs(q.xz) - half_ - height * 0.75, 0.0)), q.y - height - 6.0);
  if (bound > 3.0) return bound;
  float a = atan(q.z / half_.y, q.x / half_.x);
  float flutes = 1.1 * noise(vec2(a * 6.0 + seed, 1.0)) + 0.55 * noise(vec2(a * 15.0, q.y * 0.08 + seed)) + 0.30 * noise(vec2(a * 34.0, q.y * 0.5));
  float ledge = 0.5 * step(0.5, fract(q.y * 0.21 + 0.3 * noise(vec2(a * 2.0, seed))));
  vec2 d = abs(q.xz) - half_ + 2.0;
  float wall = length(max(d, 0.0)) + min(max(d.x, d.y), 0.0) - 2.0 + flutes * 1.5 + ledge * 0.45 + 0.05 * q.y - 1.6;
  float top = height + 1.6 * (noise(q.xz * 0.35 + seed) - 0.5) + 1.4 * step(0.55, noise(q.xz * 0.16 + seed * 3.0));
  float body = max(wall, q.y - top);
  float talusH = height * 0.36;
  float spread = sat(1.0 - q.y / talusH);
  float talus = max(wall - spread * talusH * 1.25 - 0.9 * noise(q.xz * 0.5), q.y - talusH);
  float solid = min(body, talus * 0.7);
  if (solid < 1.2) solid += (fbm3(p * vec3(0.55, 0.22, 0.55)) - 0.5) * 0.9 + (vnoise3(p * 2.3) - 0.5) * 0.18;
  return solid * 0.85;
}

float roadX(float z) { return 3.5 * sin(z * 0.018) * smoothstep(0.0, -60.0, z); }

float cactus(vec3 p, vec3 b, float H, float seed) {
  vec3 q = p - b;
  if (length(q - vec3(0.0, H * 0.5, 0.0)) > H * 0.8 + 1.0) return length(q - vec3(0.0, H * 0.5, 0.0)) - H * 0.75;
  float a = atan(q.z, q.x);
  float r = 0.11 * H * 0.5;
  float d = sdCapsule(q, vec3(0.0), vec3(0.0, H, 0.0), r);
  float y1 = H * (0.42 + 0.1 * sin(seed)), y2 = H * (0.58 + 0.08 * cos(seed));
  float arm1 = min(sdCapsule(q, vec3(0.0, y1, 0.0), vec3(-H * 0.2, y1 + 0.1, 0.0), r * 0.7), sdCapsule(q, vec3(-H * 0.2, y1 + 0.1, 0.0), vec3(-H * 0.2, y1 + H * 0.26, 0.0), r * 0.7));
  float arm2 = min(sdCapsule(q, vec3(0.0, y2, 0.0), vec3(H * 0.18, y2 + 0.1, 0.0), r * 0.7), sdCapsule(q, vec3(H * 0.18, y2 + 0.1, 0.0), vec3(H * 0.18, y2 + H * 0.22, 0.0), r * 0.7));
  d = min(d, min(arm1, arm2));
  return d - 0.025 * abs(sin(a * 9.0));
}

float shrubs(vec3 p) {
  if (p.y > 2.0) return p.y - 1.6;
  vec2 cell = vec2(4.6), id = floor(p.xz / cell);
  vec2 c = (id + 0.5) * cell + (hash22(id) - 0.5) * 2.4;
  if (hash12(id + 4.0) < 0.45 || abs(c.x - roadX(c.y)) < 6.0 || c.y < -160.0) return 1.2;
  float r = 0.35 + 0.55 * hash12(id);
  float d = sdEllipsoid(p - vec3(c.x, r * 0.35, c.y), vec3(r, r * 0.75, r));
  if (d < 0.6) d += (vnoise3(p * 6.0) - 0.5) * 0.35 + (vnoise3(p * 13.0) - 0.5) * 0.18;
  return min(d * 0.7, 1.2);
}

vec2 map(vec3 p) {
  float off = abs(p.x - roadX(p.z));
  float open_ = smoothstep(5.0, 9.0, off);
  float dunes = 0.55 * noise(p.xz * 0.045) * smoothstep(5.0, 16.0, off);
  float warp = 11.0 * noise(p.xz * 0.33) + 4.0 * noise(p.xz * 1.1);
  float patchy = smoothstep(0.45, 0.75, noise(p.xz * 0.12 + 7.0));
  float ripple = 0.009 * sin(p.x * 6.0 + p.z * 2.6 + warp) * patchy * open_ * step(-60.0, p.z);
  float ground = dunes + ripple + 0.03 * (noise(p.xz * 2.4) - 0.5) * open_;
  vec2 res = vec2((p.y - ground) * 0.7, 1.0);
  float m = mesa(p, vec2(-56.0, -150.0), vec2(16.0, 13.0), 44.0, 1.0);
  m = min(m, mesa(p, vec2(-27.0, -175.0), vec2(3.6, 3.6), 36.0, 2.0));
  m = min(m, mesa(p, vec2(55.0, -170.0), vec2(11.0, 10.0), 50.0, 3.0));
  m = min(m, mesa(p, vec2(86.0, -185.0), vec2(5.0, 5.0), 38.0, 4.0));
  m = min(m, mesa(p, vec2(33.0, -235.0), vec2(2.6, 2.6), 33.0, 5.0));
  m = min(m, mesa(p, vec2(-135.0, -300.0), vec2(34.0, 22.0), 38.0, 6.0));
  m = min(m, mesa(p, vec2(150.0, -320.0), vec2(40.0, 24.0), 34.0, 7.0));
  m = min(m, mesa(p, vec2(5.0, -520.0), vec2(72.0, 20.0), 22.0, 8.0));
  res = opU(res, vec2(m * 0.8, 2.0));
  float c = cactus(p, vec3(-10.5, 0.0, -14.0), 7.0, 1.0);
  c = min(c, cactus(p, vec3(13.0, 0.0, -22.0), 6.0, 2.6));
  c = min(c, cactus(p, vec3(-19.0, 0.0, -36.0), 6.5, 4.0));
  c = min(c, cactus(p, vec3(22.0, 0.0, -48.0), 5.5, 0.3));
  res = opU(res, vec2(c, 3.0));
  res = opU(res, vec2(shrubs(p), 4.0));
  float rocks = sdEllipsoid(p - vec3(9.0, 0.3, -7.0), vec3(1.5, 1.0, 1.2));
  rocks = min(rocks, sdEllipsoid(p - vec3(10.8, 0.1, -5.5), vec3(0.8, 0.55, 0.7)));
  rocks = min(rocks, sdEllipsoid(p - vec3(-12.5, 0.2, -8.0), vec3(1.7, 0.9, 1.3)));
  if (rocks < 0.7) rocks += (fbm3(p * 1.8) - 0.5) * 0.55 + (vnoise3(p * 7.0) - 0.5) * 0.08;
  return opU(res, vec2(rocks, 5.0));
}

Mat material(float id, vec3 p, inout vec3 n) {
  if (id < 1.5) {
    float off = abs(p.x - roadX(p.z));
    vec3 sand = mix(vec3(0.34, 0.105, 0.035), vec3(0.55, 0.22, 0.075), fbm(p.xz * 0.12));
    sand *= 0.8 + 0.4 * noise(p.xz * 6.0);
    sand *= 1.0 - 0.45 * step(0.82, noise(p.xz * 11.0));          // pedriscos
    if (off < 4.6) {
      float grit = noise(p.xz * 31.0);
      vec3 road = vec3(0.032, 0.029, 0.03) * (0.85 + 0.3 * grit) * (0.8 + 0.4 * noise(vec2(off * 3.0, p.z * 0.2)));
      float center = step(abs(off - 0.17), 0.075);
      float edge = step(abs(off - 3.9), 0.085);
      float wear = 0.55 + 0.45 * noise(p.xz * 3.0);
      road = mix(road, vec3(0.62, 0.36, 0.015), center * wear);
      road = mix(road, vec3(0.5, 0.48, 0.44), edge * wear);
      road = mix(road, sand * 0.8, smoothstep(4.2, 4.6, off + 0.5 * noise(p.xz * 2.0) - 0.25));
      return Mat(road, 0.45, 0.04, 0.0, vec3(0), 0);
    }
    return matte(sand, 0.95);
  }
  if (id < 2.5) {
    float y = p.y + 1.2 * noise(p.xz * 0.12);
    float band = noise(vec2(y * 0.62, 3.0)) * 0.6 + noise(vec2(y * 2.1, 9.0)) * 0.3 + noise(vec2(y * 6.0, 1.0)) * 0.1;
    vec3 col = mix(vec3(0.19, 0.04, 0.018), vec3(0.6, 0.21, 0.065), smoothstep(0.25, 0.75, band));
    col *= 0.7 + 0.5 * noise(vec2((p.x + p.z) * 0.9, p.y * 0.12));
    col *= 1.0 - 0.35 * smoothstep(0.62, 0.8, fbm(vec2((p.x - p.z) * 0.35, p.y * 0.05)));   // verniz escuro nas paredes
    if (n.y > 0.7) col = mix(col, vec3(0.36, 0.13, 0.05), 0.6);
    n = normalize(n + 0.35 * (vec3(vnoise3(p * 1.7), vnoise3(p * 1.7 + 3.0), vnoise3(p * 1.7 + 9.0)) - 0.5));
    return matte(col, 0.9);
  }
  if (id < 3.5) return Mat(vec3(0.035, 0.09, 0.025) * (0.7 + 0.6 * noise(p.xz * 9.0)), 0.55, 0.04, 0.0, vec3(0), 0);
  if (id < 4.5) return matte(mix(vec3(0.07, 0.06, 0.02), vec3(0.24, 0.19, 0.075), noise(p.xz * 5.0 + p.y * 9.0)), 0.9);
  n = normalize(n + 0.5 * (vec3(vnoise3(p * 9.0), vnoise3(p * 9.0 + 3.0), vnoise3(p * 9.0 + 9.0)) - 0.5));
  return matte(mix(vec3(0.13, 0.045, 0.022), vec3(0.34, 0.13, 0.055), fbm3(p * 2.2)), 0.85);
}

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  vec3 haze = skyBase(vec3(rd.x, 0.03, rd.z), 6);
  vec3 T = exp(-max(t - 40.0, 0.0) * vec3(0.0007, 0.001, 0.0016));
  return col * T + haze * (1.0 - T);
}

Cam camera() { return Cam(vec3(1.2, 5.2, 9.0), vec3(0.0, 11.0, -100.0), 46.0, 0.0, 30.0); }
