// Horizonte neon: sol listrado, grade luminosa, montanhas de arame, coqueiros em silhueta e um carro esportivo
// no asfalto molhado, com os reflexos de verdade.
// exposure: 1.0
// samples: 128
// saturation: 1.12
// bloom: 0.2
#define STEPK 0.6
#define TMAX 420.0
#define STEPS 300

vec3 sunDir() { return normalize(vec3(0.0, 0.3, -0.954)); }
vec3 sunColor() { return vec3(1.5, 0.3, 0.75); }
float sunSize() { return 0.09; }

vec3 dusk(vec3 rd) {
  float y = max(rd.y, 0.0);
  vec3 col = mix(vec3(0.55, 0.035, 0.2), vec3(0.11, 0.008, 0.2), smoothstep(0.0, 0.17, y));
  return mix(col, vec3(0.004, 0.002, 0.026), smoothstep(0.12, 0.45, y));
}
vec3 skyLight(vec3 rd) { return dusk(rd) * 1.3; }
vec3 skyView(vec3 ro, vec3 rd) {
  vec3 col = dusk(rd);
  vec2 sp = rd.xy / (abs(rd.z) + 0.4) * 130.0;
  vec2 id = floor(sp);
  if (hash12(id) > 0.955 && rd.y > 0.14) col += vec3(1.1, 1.2, 1.7) * smoothstep(0.18, 0.0, length(fract(sp) - hash22(id) * 0.5 - 0.25)) * hash12(id + 5.0);
  if (rd.z < 0.0) {
    vec2 s = rd.xy / -rd.z - vec2(0.0, 0.15);
    float r = length(s) / 0.2;
    col += vec3(0.85, 0.1, 0.3) * exp(-max(r - 1.0, 0.0) * 2.8) * 0.4;
    if (r < 1.0) {
      float h = s.y / 0.2;
      float gap = h < 0.25 ? step(fract(h * 6.5), 0.10 + (0.25 - h) * 0.30) : 0.0;
      vec3 sun = mix(vec3(1.5, 0.045, 0.3), vec3(2.6, 1.35, 0.055), smoothstep(-0.8, 0.85, h));
      col = mix(col, sun, (1.0 - gap) * smoothstep(1.0, 0.985, r));
    }
    // nuvens finas cortando o por do sol
    float cl = fbm7(rd.xy * vec2(2.4, 15.0) + 4.0);
    col = mix(col, vec3(0.07, 0.008, 0.11), smoothstep(0.55, 0.78, cl) * smoothstep(0.03, 0.1, rd.y) * (1.0 - smoothstep(0.2, 0.34, rd.y)) * 0.75);
  }
  return col;
}

// coqueiro: tronco curvo anelado e folhas arqueadas com foliolos
float frond(vec3 q, float len) {
  float s = q.x / len;
  if (s < -0.05 || s > 1.02) return length(q - vec3(clamp(q.x, 0.0, len), 0.0, 0.0)) * 0.8 + 0.05;
  float y = q.y - (q.x * 0.55 - q.x * q.x * 1.1 / len);
  float w = len * 0.16 * sin(PI * pow(sat(s), 0.75)) + 0.02;
  float leaf = fract((q.x - abs(q.z) * 0.85) * 3.1);
  float gap = smoothstep(0.0, 0.5, abs(q.z) / w) * step(0.62, leaf);
  float blade = max(abs(y + abs(q.z) * 0.45) - 0.018, abs(q.z) - w + gap * w * 0.85);
  float rib = max(length(vec2(y, q.z)) - 0.05 * (1.0 - s), 0.0);
  return min(blade, rib);
}
vec2 palm(vec3 p, vec3 root, float H, float lean, float seed) {
  vec3 top = root + vec3(lean, H, 0.0);
  float bound = sdCapsule(p, root, top, H * 0.5);
  if (bound > 0.8) return vec2(bound, 3.0);
  float h = sat((p.y - root.y) / H);
  vec3 axis = root + vec3(lean * h * h, p.y - root.y, 0.0);
  float ring = 0.018 * smoothstep(0.6, 1.0, fract((p.y - root.y) * 3.4));
  float trunk = max(length(p.xz - axis.xz) - (0.27 - 0.11 * h) - ring, max(root.y - p.y, p.y - top.y));
  vec2 res = vec2(trunk * 0.8, 3.0);
  vec3 q = p - top;
  float a = atan(q.z, q.x);
  for (int k = -1; k <= 1; k++) {
    float spread = TAU / 9.0;
    float idx = floor((a - seed) / spread + 0.5) + float(k);
    float ang = idx * spread + seed;
    float w = hash11(mod(idx, 9.0) + seed * 7.0);
    vec3 l = vec3(q.x * cos(ang) + q.z * sin(ang), q.y - 0.35 * (w - 0.3), -q.x * sin(ang) + q.z * cos(ang));
    l.xy = rot((w - 0.55) * 0.75) * l.xy;
    res = opU(res, vec2(frond(l, H * (0.38 + 0.08 * w)) * 0.55, 3.0));
  }
  float nuts = min(sdSphere(q - vec3(0.2, -0.22, 0.12), 0.2), sdSphere(q - vec3(-0.18, -0.26, -0.1), 0.2));
  return opU(res, vec2(nuts, 3.0));
}
float roadHalf() { return 7.0; }
float terrain(vec2 p) {
  float side = smoothstep(16.0, 60.0, abs(p.x));
  if (side <= 0.0) return 0.0;
  vec2 g = p / 9.0, i = floor(g), f = fract(g);
  // facetas retas: interpolação linear entre os vértices
  float a = hash12(i), b = hash12(i + vec2(1, 0)), c = hash12(i + vec2(0, 1)), d = hash12(i + vec2(1, 1));
  float h = f.x + f.y < 1.0 ? a + (b - a) * f.x + (c - a) * f.y : d + (c - d) * (1.0 - f.x) + (b - d) * (1.0 - f.y);
  return side * h * 30.0 * smoothstep(-20.0, -90.0, p.y);
}

vec2 car(vec3 p) {
  vec3 q = p - vec3(0.0, 0.62, -5.0);
  if (length(q) > 4.2) return vec2(length(q) - 3.8, 4.0);
  float body = sdRBox(q - vec3(0.0, 0.18, 0.0), vec3(1.65, 0.34, 2.6), 0.28);
  float cab = sdRBox(q - vec3(0.0, 0.66, -0.25), vec3(1.15 - 0.18 * sat(q.y - 0.6), 0.30, 1.05 - 0.55 * sat((q.y - 0.55) * 1.4)), 0.2);
  body = smin(body, cab, 0.18);
  float spoiler = min(sdRBox(q - vec3(0.0, 0.80, 2.35), vec3(1.55, 0.05, 0.22), 0.03), sdBox(vec3(abs(q.x) - 1.05, q.y - 0.60, q.z - 2.4), vec3(0.06, 0.2, 0.08)));
  body = min(body, spoiler);
  vec3 w = vec3(abs(q.x) - 1.55, q.y + 0.16, abs(q.z) - 1.6);
  float wheel = sdCyl(w.yxz, 0.48, 0.24) - 0.05;
  body = max(body, -(length(w.yz) - 0.60));
  return opU(vec2(body, 4.0), vec2(wheel, 5.0));
}

vec2 map(vec3 p) {
  vec2 res = vec2((p.y - terrain(p.xz)) * 0.55, 1.0);
  res = opU(res, car(p));
  float z = mod(p.z + 6.0, 24.0) - 12.0;
  if (p.z > -130.0 && p.z < 6.0) {
    vec3 q = vec3(abs(p.x) - 12.5, p.y, z);
    res = opU(res, palm(q, vec3(0.0, 0.0, 0.0), 10.5, -1.4, 0.8));
  } else res.x = min(res.x, max(p.z - 5.0, -p.z - 129.0) + 1.0);
  return res;
}

Mat material(float m, vec3 p, inout vec3 n) {
  if (m < 1.5) {
    float dist = length(p.xz - vec2(0.0, 9.0));
    float w = 0.045 + dist * 0.0009;
    if (p.y < 0.08) {
      vec2 d = abs(fract(p.xz / 4.0 - 0.5) - 0.5) * 4.0;
      float line = max(smoothstep(w * 1.8, 0.0, d.x), smoothstep(w * 1.8, 0.0, d.y));
      float puddle = smoothstep(0.42, 0.62, fbm(p.xz * vec2(0.22, 0.09) + 3.0));
      vec3 grain = vec3(vnoise3(p * 9.0), 0.0, vnoise3(p * 9.0 + 7.0)) - vec3(0.5, 0.0, 0.5);
      n = normalize(n + grain * mix(0.12, 0.008, puddle));
      vec3 emit;
      if (abs(p.x) <= roadHalf()) {
        float edge = smoothstep(w * 2.0, 0.0, abs(abs(p.x) - roadHalf() + 0.25));
        float dash = smoothstep(w * 2.0, 0.0, abs(p.x)) * step(fract(p.z / 6.0), 0.55);
        emit = vec3(0.04, 1.6, 2.3) * edge + vec3(2.4, 1.3, 0.05) * dash;
        return Mat(vec3(0.01, 0.008, 0.016), mix(0.26, 0.035, puddle), mix(0.05, 0.1, puddle), 0.0, emit, 0);
      }
      emit = vec3(2.2, 0.035, 1.1) * line;
      return Mat(vec3(0.006, 0.002, 0.018), 0.07, 0.07, 0.0, emit, 0);
    }
    vec2 g = p.xz / 9.0, f = fract(g);
    float e = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
    e = min(e, abs(f.x + f.y - 1.0) * 0.72) * 9.0;
    float line = smoothstep(w * 3.0, 0.0, e);
    vec3 glow = mix(vec3(0.45, 0.015, 1.1), vec3(0.02, 0.9, 1.9), sat(p.y / 22.0)) * line * 1.3;
    return Mat(vec3(0.012, 0.002, 0.035), 0.6, 0.04, 0.0, glow, 0);
  }
  if (m < 3.5) return matte(vec3(0.004, 0.002, 0.01), 0.8);
  vec3 q = p - vec3(0.0, 0.62, -5.0);
  if (m < 4.5) {
    bool glass = q.y > 0.56 && q.y < 0.95 && abs(q.z + 0.25) < 1.0;
    if (glass) return Mat(vec3(0.004, 0.004, 0.014), 0.015, 0.12, 0.0, vec3(0), 0);
    if (q.z > 2.45 && abs(q.y - 0.22) < 0.1 && abs(q.x) < 1.45)
      return Mat(vec3(0.05, 0.0, 0.0), 0.2, 0.05, 0.0, vec3(4.5, 0.09, 0.05) * (0.55 + 0.45 * step(0.3, fract(q.x * 3.0))), 0);
    if (q.z > 2.45 && abs(q.y + 0.04) < 0.07 && abs(q.x) < 0.42) return Mat(vec3(0.5), 0.4, 0.04, 0.0, vec3(0.16), 0);
    return Mat(vec3(0.34, 0.006, 0.05), 0.13, 0.04, 0.75, vec3(0), 0);          // pintura metalica
  }
  vec3 w = vec3(abs(q.x) - 1.55, q.y + 0.16, abs(q.z) - 1.6);
  if (length(w.yz) < 0.24) return Mat(vec3(0.6, 0.6, 0.68), 0.22, 0.04, 1.0, vec3(0), 0);
  return matte(vec3(0.008), 0.7);
}

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) {
  float T = exp(-max(t - 55.0, 0.0) * 0.0038);
  return col * T + dusk(vec3(rd.x, 0.02, rd.z)) * 0.8 * (1.0 - T);
}

Cam camera() { return Cam(vec3(0.0, 3.5, 9.0), vec3(0.0, 5.3, -60.0), 46.0, 0.0, 14.0); }
