// Mesa de frutas na luz da janela: fruteira de louca, macas, laranjas, bananas, uvas, abacaxi, melancia,
// morangos, limao e um copo de suco, com o fundo desfocado pela lente.
// exposure: 0.95
// samples: 176
// saturation: 1.12
// bloom: 0.05
#define STEPK 0.8
#define TMAX 60.0
#define STEPS 220
#define BACKFACE_GLASS
#define BOUNCES 4

vec3 sunDir() { return normalize(vec3(-0.66, 0.6, 0.44)); }
vec3 sunColor() { return vec3(3.3, 2.75, 2.0); }
float sunSize() { return 0.07; }
vec3 skyLight(vec3 rd) {
  float window = smoothstep(0.55, 0.92, dot(rd, normalize(vec3(-0.8, 0.45, 0.35))));
  float strip = smoothstep(0.93, 0.99, dot(rd, normalize(vec3(0.85, 0.3, 0.35))));
  vec3 room = mix(vec3(0.16, 0.11, 0.075), vec3(0.34, 0.36, 0.4), smoothstep(-0.3, 0.8, rd.y));
  return room + vec3(2.3, 2.15, 1.9) * window + vec3(0.9, 1.0, 1.2) * strip;
}
vec3 skyView(vec3 ro, vec3 rd) { return skyLight(rd); }

float cyl(vec3 p, float r, float h) { vec2 d = vec2(length(p.xz) - r, abs(p.y) - h); return min(max(d.x, d.y), 0.0) + length(max(d, 0.0)); }

float apple(vec3 p, float r) {
  float d = length(p * vec3(1.0, 1.06, 1.0)) - r;
  d += r * 0.22 * smoothstep(r * 0.55, 0.0, length(p.xz)) * step(0.0, p.y);
  d += r * 0.10 * smoothstep(r * 0.4, 0.0, length(p.xz)) * step(p.y, 0.0);
  return d * 0.85;
}

float banana(vec3 p, float len) {
  // arco no plano xy, afinando nas pontas
  float a = clamp(atan(p.x, -p.y), -len, len);
  float R = 2.0;
  vec3 c = vec3(sin(a) * R, -cos(a) * R, 0.0);
  float k = abs(a) / len;
  return length(p - c) - 0.30 * (1.0 - 0.55 * k * k * k);
}

vec2 grapes(vec3 p, vec3 c) {
  vec3 q = p - c;
  if (length(q) > 1.7) return vec2(length(q) - 1.5, 6.0);
  float d = 1e3;
  for (float i = 0.0; i < 34.0; i++) {
    float k = i / 34.0;
    float a = i * 2.39996, r = (1.0 - k) * 0.72 * sqrt(fract(i * 0.381 + 0.2));
    d = min(d, length(q - vec3(cos(a) * r, 0.45 - k * 1.35 + 0.1 * sin(i), sin(a) * r)) - 0.21);
  }
  return vec2(d, 6.0);
}

float strawberry(vec3 p, float s) {
  p /= s;
  float d = sdTaper(p, vec3(0.0, 0.1, 0.0), vec3(0.0, -0.5, 0.0), 0.45, 0.14);
  return d * s;
}

float leafStar(vec3 p, float s) {
  float a = atan(p.z, p.x), r = length(p.xz);
  return max(r - s * (0.3 + 0.7 * pow(abs(cos(a * 3.0)), 3.0)), abs(p.y - 0.1 * r) - 0.025) * 0.6;
}

// fatia triangular (melancia), de pé
vec2 melon(vec3 p, vec3 c, float yaw) {
  vec3 q = p - c;
  if (length(q) > 3.0) return vec2(length(q) - 2.8, 8.0);
  q.xz = rot(yaw) * q.xz;
  float R = 2.0;
  vec2 v = q.xy - vec2(0.0, 1.75);
  float disc = length(v) - R;
  float wedge = max(dot(v, vec2(0.80, 0.60)), dot(v, vec2(-0.80, 0.60)));
  float d = max(max(disc, wedge), abs(q.z) - 0.24) - 0.02;
  return vec2(d, 8.0);
}

// fatia redonda de laranja deitada
float slice(vec3 p, vec3 c, float tilt) {
  vec3 q = p - c;
  q.xy = rot(tilt) * q.xy;
  return cyl(q, 0.72, 0.09) - 0.02;
}

vec2 map(vec3 p) {
  // tampo de madeira
  vec2 res = vec2(max(p.y, p.z - 7.0), 1.0);
  res = opU(res, vec2(p.z + 7.2, 16.0));
  // fruteira: taça com pé
  vec3 b = p - vec3(-0.5, 0.0, -1.2);
  float foot = sdTaper(b, vec3(0.0, 0.1, 0.0), vec3(0.0, 0.95, 0.0), 0.95, 0.32);
  foot = max(foot, -p.y);
  float shell = abs(length(b - vec3(0.0, 4.2, 0.0)) - 3.25) - 0.07;
  shell = max(shell, b.y - 2.05);
  float rim = length(vec2(length(b.xz) - 2.447, b.y - 2.05)) - 0.11;
  res = opU(res, vec2(min(min(foot, shell), rim), 2.0));
  // frutas dentro da fruteira
  res = opU(res, vec2(apple(p - vec3(-2.0, 2.15, -0.9), 0.78), 3.0));
  res = opU(res, vec2(apple(p - vec3(-0.6, 2.35, -0.2), 0.80), 3.2));
  res = opU(res, vec2(length(p - vec3(0.9, 2.15, -0.9)) - 0.76, 4.0));
  res = opU(res, vec2(length(p - vec3(0.1, 2.05, -2.1)) - 0.78, 4.0));
  res = opU(res, vec2(length(p - vec3(-1.3, 1.85, -2.0)) - 0.74, 3.4));
  // cacho de bananas na frente da fruteira
  for (int i = 0; i < 3; i++) {
    vec3 q = p - vec3(-0.35 + float(i) * 0.12, 4.35 + float(i) * 0.06, -0.2 + float(i) * 0.42);
    q.xy = rot(0.16 - float(i) * 0.09) * q.xy;
    res = opU(res, vec2(banana(q - vec3(0.0, 0.0, 0.0), 0.72), 5.0));
  }
  // abacaxi atrás
  vec3 a = p - vec3(3.6, 2.0, -2.4);
  float body = sdEllipsoid(a, vec3(1.15, 1.65, 1.15));
  if (body < 0.3) body += 0.055 * (abs(sin(atan(a.z, a.x) * 8.0 + a.y * 5.0)) + abs(sin(atan(a.z, a.x) * 8.0 - a.y * 5.0)) - 1.2);
  res = opU(res, vec2(body * 0.75, 7.0));
  if (length(a - vec3(0.0, 2.4, 0.0)) < 2.2) {
    float crown = 1e3;
    for (float i = 0.0; i < 14.0; i++) {
      float ang = i * 2.39996, lean = 0.15 + 0.55 * fract(i * 0.37);
      vec3 base = vec3(0.0, 1.45, 0.0);
      vec3 tip = base + vec3(cos(ang) * lean * 1.5, 1.7 - lean, sin(ang) * lean * 1.5);
      crown = min(crown, sdTaper(a, base, tip, 0.2, 0.015));
    }
    res = opU(res, vec2(crown, 9.0));
  } else res = opU(res, vec2(length(a - vec3(0.0, 2.4, 0.0)) - 2.0, 9.0));
  res = opU(res, grapes(p, vec3(2.2, 2.0, -0.2)));
  res = opU(res, melon(p, vec3(-4.4, 0.0, 0.4), 0.25));
  res = opU(res, melon(p, vec3(-5.4, -0.05, -1.1), -0.15));
  res = opU(res, vec2(slice(p, vec3(1.0, 0.12, 2.6), 0.0), 10.0));
  res = opU(res, vec2(slice(p, vec3(2.0, 0.24, 2.2), 0.22), 10.0));
  // morangos
  for (int i = 0; i < 4; i++) {
    vec4 s = i == 0 ? vec4(-2.6, 0.45, 2.7, 0.3) : i == 1 ? vec4(-1.7, 0.42, 3.3, -0.5) : i == 2 ? vec4(-3.4, 0.45, 2.2, 1.2) : vec4(-0.9, 0.42, 2.4, 0.9);
    vec3 q = p - s.xyz;
    q.xy = rot(s.w * 0.5) * q.xy;
    res = opU(res, vec2(strawberry(q, 0.95), 11.0));
    res = opU(res, vec2(min(leafStar(q - vec3(0.0, 0.46, 0.0), 0.34), sdCapsule(q, vec3(0, 0.46, 0), vec3(0.04, 0.68, 0.0), 0.035)), 9.0));
  }
  res = opU(res, vec2(sdEllipsoid(p - vec3(4.3, 0.55, 1.5), vec3(0.78, 0.55, 0.55)), 12.0));
  res = opU(res, vec2(apple(p - vec3(3.5, 0.72, 2.8), 0.72), 3.2));
  // copo de suco
  vec3 g = p - vec3(5.4, 1.25, -0.4);
  if (length(g) < 2.2) {
    float r = 0.72 + g.y * 0.10;
    float shell = max(cyl(g, r, 1.25), -cyl(g - vec3(0.0, 0.3, 0.0), r - 0.07, 1.4));
    res = opU(res, vec2(shell, 13.0));
    res = opU(res, vec2(max(cyl(g, r - 0.1, 1.05), max(g.y - 0.55, -g.y - 1.08)), 17.0));
  } else res = opU(res, vec2(length(g) - 2.0, 17.0));
  res = opU(res, vec2(sdCapsule(p, vec3(5.2, 0.6, -0.4), vec3(6.1, 3.7, -0.7), 0.065), 14.0));
  // talos
  res = opU(res, vec2(sdCapsule(p, vec3(-2.0, 2.8, -0.9), vec3(-1.95, 3.15, -0.9), 0.04), 15.0));
  res = opU(res, vec2(sdCapsule(p, vec3(-0.6, 3.0, -0.2), vec3(-0.52, 3.38, -0.2), 0.04), 15.0));
  res = opU(res, vec2(sdCapsule(p, vec3(2.2, 2.55, -0.2), vec3(2.0, 3.0, -0.3), 0.045), 15.0));
  return res;
}

float dimples(vec3 p) { return noise(p.xy * 26.0 + p.z * 13.0); }

vec3 bump3(vec3 p, float f) { return vec3(vnoise3(p * f), vnoise3(p * f + 5.0), vnoise3(p * f + 9.0)) - 0.5; }

Mat shiny(vec3 a, float rough, float glow) { return Mat(a, rough, 0.045, 0.0, a * glow, 0); }

Mat material(float m, vec3 p, inout vec3 n) {
  if (m < 1.5) {
    float plank = floor(p.z / 1.6);
    float grain = fbm(vec2(p.x * 0.55 + plank * 7.0 + 0.6 * noise(p.xz * 0.8), p.z * 9.0));
    vec3 col = mix(vec3(0.085, 0.032, 0.011), vec3(0.3, 0.14, 0.048), grain + 0.3 * hash11(plank) - 0.12);
    col *= 0.85 + 0.3 * noise(vec2(p.x * 3.0, p.z * 60.0));
    float gap = smoothstep(0.482, 0.5, abs(fract(p.z / 1.6) - 0.5));
    n = normalize(n + bump3(p, 9.0) * 0.06 + vec3(0.0, -0.3 * gap, 0.0));
    return Mat(col * (1.0 - 0.7 * gap), 0.24 + 0.2 * noise(p.xz * 2.0), 0.05, 0.0, vec3(0), 0);
  }
  if (m < 2.5) {
    vec3 b = p - vec3(-0.5, 0.0, -1.2);
    float band = max(step(abs(b.y - 1.62), 0.1), step(abs(b.y - 1.38), 0.03));
    return shiny(mix(vec3(0.7, 0.68, 0.62), vec3(0.012, 0.045, 0.22), band), 0.1, 0.0);
  }
  if (m < 3.9) {
    vec3 base = m < 3.1 ? vec3(0.32, 0.006, 0.01) : m < 3.3 ? vec3(0.48, 0.035, 0.012) : vec3(0.19, 0.34, 0.018);
    float streak = noise(vec2(atan(p.z, p.x) * 17.0, p.y * 2.4)) + 0.6 * noise(vec2(atan(p.z, p.x) * 41.0, p.y * 6.0)) - 0.3;
    vec3 col = mix(base, m < 3.3 ? vec3(0.62, 0.3, 0.02) : vec3(0.45, 0.46, 0.04), 0.65 * smoothstep(0.55, 0.95, streak + noise(p.xy * 2.0) - 0.5));
    col = mix(col, vec3(0.62, 0.45, 0.14), step(0.86, noise(p.xy * 34.0 + p.z * 17.0)) * 0.55);
    return shiny(col, 0.2, 0.012);
  }
  if (m < 4.5) {
    n = normalize(n + bump3(p, 15.0) * 0.34);
    return shiny(vec3(0.75, 0.21, 0.002) * (0.88 + 0.24 * dimples(p)), 0.3, 0.015);
  }
  if (m < 5.5) {
    float spots = smoothstep(0.7, 0.86, noise(p.xy * 11.0 + p.z * 5.0));
    n = normalize(n + bump3(p, 20.0) * 0.12);
    return shiny(mix(vec3(0.72, 0.45, 0.012), vec3(0.11, 0.055, 0.008), spots * 0.8), 0.38, 0.015);
  }
  if (m < 6.5) {
    float bloom_ = smoothstep(0.45, 0.85, vnoise3(p * 5.0));
    return Mat(mix(vec3(0.045, 0.004, 0.07), vec3(0.13, 0.08, 0.2), bloom_ * 0.6), mix(0.12, 0.6, bloom_), 0.05, 0.0, vec3(0.012, 0.0, 0.018), 0);
  }
  if (m < 7.5) {
    vec3 a = p - vec3(3.6, 2.0, -2.4);
    float u = atan(a.z, a.x) * 8.0;
    float g = abs(sin(u + a.y * 5.0)) * abs(sin(u - a.y * 5.0));
    n = normalize(n + bump3(p, 8.0) * 0.55);
    return shiny(mix(vec3(0.055, 0.028, 0.004), vec3(0.55, 0.27, 0.012), smoothstep(0.0, 0.55, g)), 0.42, 0.008);
  }
  if (m < 8.5) {
    vec3 q = p - (p.x < -4.9 ? vec3(-5.4, -0.05, -1.1) : vec3(-4.4, 0.0, 0.4));
    q.xz = rot(p.x < -4.9 ? -0.15 : 0.25) * q.xz;
    float r = length(q.xy - vec2(0.0, 1.75));
    vec3 col = r > 1.90 ? mix(vec3(0.006, 0.05, 0.006), vec3(0.05, 0.19, 0.03), step(0.5, noise(vec2(atan(q.x, 1.75 - q.y) * 26.0, r))))
             : r > 1.72 ? vec3(0.55, 0.62, 0.3) : mix(vec3(0.6, 0.012, 0.018), vec3(0.75, 0.2, 0.18), smoothstep(1.45, 1.74, r));
    vec2 sg = vec2(atan(q.x, 1.75 - q.y) * 5.5, r * 2.4);
    bool seed = r < 1.5 && r > 0.55 && length((fract(sg) - 0.5) * vec2(1.6, 1.0)) < 0.19;
    if (seed) col = vec3(0.012, 0.004, 0.003);
    if (r < 1.74) n = normalize(n + bump3(p, 12.0) * 0.45);
    return shiny(col, seed ? 0.1 : 0.26, r < 1.72 ? 0.025 : 0.005);
  }
  if (m < 9.5) {
    n = normalize(n + bump3(p, 10.0) * 0.3);
    return shiny(mix(vec3(0.012, 0.07, 0.008), vec3(0.07, 0.17, 0.018), noise(p.xy * 3.0)), 0.42, 0.02);
  }
  if (m < 10.5) {
    vec3 c = p.x < 1.55 ? vec3(1.0, 0.12, 2.6) : vec3(2.0, 0.24, 2.2);
    vec3 q = p - c;
    if (p.x >= 1.55) q.xy = rot(0.22) * q.xy;
    float r = length(q.xz), a = atan(q.z, q.x);
    vec3 col = vec3(0.8, 0.27, 0.003) * (0.7 + 0.6 * noise(q.xz * 26.0));
    col = mix(col, vec3(0.82, 0.62, 0.34), max(step(0.60, r), max(smoothstep(0.08, 0.03, abs(sin(a * 4.5)) * r), step(r, 0.08))));
    col = mix(col, vec3(0.75, 0.16, 0.0), step(0.69, r));
    n = normalize(n + bump3(p, 17.0) * 0.4);
    return shiny(col, 0.13, 0.035);
  }
  if (m < 11.5) {
    vec2 g = vec2(atan(n.z, n.x) * 5.5, p.y * 8.5);
    g.x += 0.5 * step(0.5, fract(g.y * 0.5));
    float d = length(fract(g) - 0.5);
    float seed = smoothstep(0.15, 0.1, d);
    n = normalize(n + vec3(0.0, 0.12, 0.0) * smoothstep(0.24, 0.15, d) * (1.0 - seed) + bump3(p, 22.0) * 0.22);
    return shiny(mix(vec3(0.45, 0.004, 0.008), vec3(0.62, 0.38, 0.04), seed), 0.2, 0.02);
  }
  if (m < 12.5) {
    n = normalize(n + bump3(p, 15.0) * 0.4);
    return shiny(vec3(0.2, 0.4, 0.004) * (0.88 + 0.24 * dimples(p)), 0.26, 0.012);
  }
  if (m < 13.5) return Mat(vec3(0.95, 0.98, 0.98), 0.02, 0.04, 0.0, vec3(0), 1);
  if (m < 14.5) return shiny(mix(vec3(0.6, 0.012, 0.03), vec3(0.75), step(0.0, sin(p.y * 14.0 + p.x * 3.0))), 0.3, 0.0);
  if (m < 15.5) return matte(vec3(0.07, 0.035, 0.008), 0.8);
  if (m < 16.5) {                                             // parede de azulejo com a luz da janela
    vec2 g = p.xy / 1.7, id = floor(g), f = abs(fract(g) - 0.5);
    float grout = smoothstep(0.47, 0.49, max(f.x, f.y));
    vec3 col = mix(vec3(0.035, 0.15, 0.17), vec3(0.08, 0.24, 0.27), hash12(id));
    col = mix(col, vec3(0.55, 0.55, 0.5), grout);
    n = normalize(n + vec3((fract(g.x) - 0.5) * f.x, (fract(g.y) - 0.5) * f.y, 0.0) * 0.5 + bump3(p, 1.3) * 0.08);
    float x = p.x + p.y * 0.9;
    float light = smoothstep(-8.0, -7.4, x) * smoothstep(-1.0, -1.7, x) * (1.0 - 0.9 * smoothstep(0.14, 0.05, abs(x + 4.4)));
    return Mat(col, mix(0.12, 0.8, grout), 0.04, 0.0, col * light * vec3(1.5, 1.2, 0.8), 0);
  }
  return Mat(vec3(0.82, 0.3, 0.004), 0.14, 0.04, 0.0, vec3(0.16, 0.055, 0.0), 0);       // suco
}

vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t) { return col; }

Cam camera() { return Cam(vec3(0.0, 5.6, 13.2), vec3(0.0, 1.85, 0.0), 37.0, 0.3, 13.0); }
