// Path tracer dos papeis de parede (app/scripts/render_scenes.py). Uma passada = uma amostra por ponto; o script
// soma centenas delas. Aqui ficam: ruido, formas (SDF), ceu fisico (Rayleigh + Mie), nuvens, marcha de raios,
// materiais (difuso, brilho GGX, metal, vidro), agua com reflexo e refracao, neblina com raios de sol,
// profundidade de campo. Cada cena define:
//   Cam camera();
//   vec3 sunDir();  vec3 sunColor();  float sunSize();
//   vec3 skyLight(vec3 rd);              // ceu que ilumina (sem o disco do sol)
//   vec3 skyView(vec3 ro, vec3 rd);      // o que a camera ve (nuvens, estrelas, disco)
//   vec2 map(vec3 p);                    // (distancia, material)
//   Mat material(float id, vec3 p, inout vec3 n);
//   vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t);
// Opcionais: #define WATER_Y (e waveH, waterAbsorb, waterScatter) · #define VOLUME (e fogDensity, fogAmbient)
//            #define LIGHTS n (e light(i, pos, color, radius))

out vec4 fragColor;
uniform vec2 u_res;
uniform float u_sample;

#define PI 3.14159265
#define TAU 6.2831853

// ---------------------------------------------------------------- aleatorio e ruido
uint g_seed;
void seedRng(vec2 px) {
  uvec2 q = uvec2(px);
  g_seed = (q.x * 1973u) ^ (q.y * 9277u) ^ (uint(u_sample) * 26699u) ^ 0x5bd1e995u;
}
float rnd() {
  g_seed = g_seed * 747796405u + 2891336453u;
  uint w = ((g_seed >> ((g_seed >> 28u) + 4u)) ^ g_seed) * 277803737u;
  return float((w >> 22u) ^ w) / 4294967296.0;
}

float sat(float x) { return clamp(x, 0.0, 1.0); }
vec3 sat(vec3 x) { return clamp(x, 0.0, 1.0); }
float hash11(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
vec2 hash22(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
float hash13(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
// valor + derivada: a base das montanhas erodidas
vec3 noised(vec2 x) {
  vec2 i = floor(x), f = fract(x);
  vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  float a = hash12(i), b = hash12(i + vec2(1, 0)), c = hash12(i + vec2(0, 1)), d = hash12(i + vec2(1, 1));
  float k = a - b - c + d;
  return vec3(a + (b - a) * u.x + (c - a) * u.y + k * u.x * u.y, du * (vec2(b - a, c - a) + k * u.yx));
}
float vnoise3(vec3 p) {
  vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash13(i), hash13(i + vec3(1, 0, 0)), f.x), mix(hash13(i + vec3(0, 1, 0)), hash13(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(hash13(i + vec3(0, 0, 1)), hash13(i + vec3(1, 0, 1)), f.x), mix(hash13(i + vec3(0, 1, 1)), hash13(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
const mat2 M2 = mat2(1.6, 1.2, -1.2, 1.6);
float fbm(vec2 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a * noise(p); p = M2 * p; a *= 0.5; } return s; }
float fbm7(vec2 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 7; i++) { s += a * noise(p); p = M2 * p; a *= 0.5; } return s; }
float fbm3(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * vnoise3(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }
// ruido com erosao: declives fortes recebem menos detalhe (vales lisos, cristas vivas)
float eroded(vec2 p, int octaves) {
  float a = 0.0, b = 1.0; vec2 d = vec2(0.0);
  for (int i = 0; i < octaves; i++) {
    vec3 n = noised(p); d += n.yz; a += b * n.x / (1.0 + dot(d, d)); b *= 0.5; p = M2 * p;
  }
  return a;
}

// ---------------------------------------------------------------- formas
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float smin(float a, float b, float k) { float h = sat(0.5 + 0.5 * (b - a) / k); return mix(b, a, h) - k * h * (1.0 - h); }
float smax(float a, float b, float k) { return -smin(-a, -b, k); }
vec2 opU(vec2 a, vec2 b) { return a.x < b.x ? a : b; }
float sdSphere(vec3 p, float r) { return length(p) - r; }
float sdEllipsoid(vec3 p, vec3 r) { float k0 = length(p / r), k1 = length(p / (r * r)); return k0 * (k0 - 1.0) / max(k1, 1e-5); }
float sdBox(vec3 p, vec3 b) { vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float sdRBox(vec3 p, vec3 b, float r) { return sdBox(p, b - r) - r; }
float sdCapsule(vec3 p, vec3 a, vec3 b, float r) { vec3 pa = p - a, ba = b - a; float h = sat(dot(pa, ba) / dot(ba, ba)); return length(pa - ba * h) - r; }
float sdTaper(vec3 p, vec3 a, vec3 b, float ra, float rb) { vec3 pa = p - a, ba = b - a; float h = sat(dot(pa, ba) / dot(ba, ba)); return length(pa - ba * h) - mix(ra, rb, h); }
float sdCyl(vec3 p, float r, float h) { vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h); return min(max(d.x, d.y), 0.0) + length(max(d, 0.0)); }
float sdCone(vec3 p, float h, float r1, float r2) {
  vec2 q = vec2(length(p.xz), p.y), k1 = vec2(r2, h), k2 = vec2(r2 - r1, 2.0 * h);
  vec2 ca = vec2(q.x - min(q.x, (q.y < 0.0) ? r1 : r2), abs(q.y) - h);
  vec2 cb = q - k1 + k2 * sat(dot(k1 - q, k2) / dot(k2, k2));
  float s = (cb.x < 0.0 && ca.y < 0.0) ? -1.0 : 1.0;
  return s * sqrt(min(dot(ca, ca), dot(cb, cb)));
}
float sdTorus(vec3 p, vec2 t) { vec2 q = vec2(length(p.xz) - t.x, p.y); return length(q) - t.y; }

// ---------------------------------------------------------------- tipos
struct Cam { vec3 ro; vec3 ta; float fov; float aperture; float focus; };
struct Mat { vec3 albedo; float rough; float f0; float metal; vec3 emit; int kind; };   // kind 1 = vidro
Mat matte(vec3 a, float rough) { return Mat(a, rough, 0.04, 0.0, vec3(0.0), 0); }

Cam camera();
vec3 sunDir();
vec3 sunColor();
float sunSize();
vec3 skyLight(vec3 rd);
vec3 skyView(vec3 ro, vec3 rd);
vec2 map(vec3 p);
Mat material(float id, vec3 p, inout vec3 n);
vec3 aerial(vec3 col, vec3 ro, vec3 rd, float t);

// ---------------------------------------------------------------- ceu fisico
const float R_GROUND = 6360.0, R_TOP = 6460.0;
const vec3 BETA_R = vec3(5.8e-3, 13.5e-3, 33.1e-3);
const vec3 BETA_O = vec3(0.65e-3, 1.88e-3, 0.085e-3);
#ifndef MIE
#define MIE 1.0
#endif

float sphereExit(vec3 o, vec3 d, float r) { float b = dot(o, d), c = dot(o, o) - r * r; return -b + sqrt(max(b * b - c, 0.0)); }

vec3 opticalDepth(vec3 o, vec3 d, int steps) {
  float ds = sphereExit(o, d, R_TOP) / float(steps);
  vec3 sum = vec3(0.0);
  for (int i = 0; i < steps; i++) {
    float h = length(o + d * ds * (float(i) + 0.5)) - R_GROUND;
    sum += vec3(exp(-h / 8.0), exp(-h / 1.2), max(0.0, 1.0 - abs(h - 25.0) / 15.0)) * ds;
  }
  return sum;
}
vec3 transmit(vec3 od) { return exp(-(BETA_R * od.x + 21e-3 * MIE * 1.1 * od.y + BETA_O * od.z)); }

// cor do sol ja atenuada pela atmosfera (dourada no fim do dia, branca no alto)
vec3 sunlight(vec3 sd) {
  if (sd.y < -0.05) return vec3(0.0);
  return transmit(opticalDepth(vec3(0.0, R_GROUND + 0.3, 0.0), vec3(sd.x, max(sd.y, 0.0), sd.z), 24));
}

vec3 atmosphereSky(vec3 rd, vec3 sd, int steps) {
  vec3 o = vec3(0.0, R_GROUND + 0.3, 0.0);
  vec3 d = normalize(vec3(rd.x, max(rd.y, 0.004), rd.z));
  float total = sphereExit(o, d, R_TOP);
  vec3 od = vec3(0.0), sumR = vec3(0.0), sumM = vec3(0.0);
  float prev = 0.0;
  for (int i = 0; i < steps; i++) {
    // passos mais curtos perto do chao, onde o ar e denso
    float f = float(i + 1) / float(steps), next = total * f * f;
    float ds = next - prev, s = prev + ds * 0.5;
    prev = next;
    vec3 p = o + d * s;
    float h = length(p) - R_GROUND;
    vec3 local = vec3(exp(-h / 8.0), exp(-h / 1.2), max(0.0, 1.0 - abs(h - 25.0) / 15.0)) * ds;
    od += local;
    float b = dot(p, sd), c = dot(p, p) - R_GROUND * R_GROUND;
    if (b < 0.0 && b * b - c > 0.0) continue;             // o planeta tapa o sol
    vec3 att = transmit(od + opticalDepth(p, sd, 6));
    sumR += att * local.x;
    sumM += att * local.y;
  }
  float mu = dot(d, sd), g = 0.76;
  float pr = 3.0 / (16.0 * PI) * (1.0 + mu * mu);
  float pm = 3.0 / (8.0 * PI) * ((1.0 - g * g) * (1.0 + mu * mu)) / ((2.0 + g * g) * pow(1.0 + g * g - 2.0 * g * mu, 1.5));
  return 22.0 * (sumR * BETA_R * pr + sumM * 21e-3 * MIE * pm);
}

// camada de nuvens iluminada: densidade em uma altura, sombra propria na direcao do sol
vec4 cloudLayer(vec3 ro, vec3 rd, float height, float scale, float cover, vec3 lit, vec3 amb) {
  if (rd.y < 0.012) return vec4(0.0);
  float t = (height - ro.y) / rd.y;
  if (t < 0.0) return vec4(0.0);
  vec2 uv = (ro.xz + rd.xz * t) * scale;
  float n = fbm7(uv + 0.35 * vec2(fbm(uv * 2.1), fbm(uv * 2.1 + 5.2)));
  float d = smoothstep(cover, cover + 0.28, n);
  if (d <= 0.0) return vec4(0.0);
  vec2 toward = normalize(sunDir().xz + 1e-4) * 0.09;
  float n2 = fbm7(uv + toward + 0.35 * vec2(fbm((uv + toward) * 2.1), fbm((uv + toward) * 2.1 + 5.2)));
  float shade = exp(-max(0.0, n2 - n) * 14.0 - d * 0.7);
  float mu = sat(dot(rd, sunDir()));
  vec3 col = amb + lit * shade * (0.55 + 1.9 * pow(mu, 6.0) * (1.0 - d * 0.6));
  float fade = sat(rd.y * 9.0);
  return vec4(col, d * fade * 0.96);
}

// ---------------------------------------------------------------- marcha de raios
#ifndef STEPS
#define STEPS 260
#endif
#ifndef STEPK
#define STEPK 0.75
#endif
#ifndef TMAX
#define TMAX 400.0
#endif
#ifndef SHADOW_STEPS
#define SHADOW_STEPS 90
#endif
#ifndef BOUNCES
#define BOUNCES 3
#endif
#ifndef EPS
#define EPS 0.0006
#endif

vec2 march(vec3 ro, vec3 rd, float tmax, float side) {
  float t = 0.0, last = 0.0;
  for (int i = 0; i < STEPS; i++) {
    vec2 h = map(ro + rd * t);
    float d = h.x * side;
    if (d < EPS * max(t, 1.0)) {
      if (d < 0.0 && t > last) {                  // passou da superficie: acha o ponto certo por bisseccao
        float a = last, b = t;
        for (int k = 0; k < 6; k++) {
          float m = 0.5 * (a + b);
          if (map(ro + rd * m).x * side < 0.0) b = m; else a = m;
        }
        t = a;
      }
      return vec2(t, h.y);
    }
    last = t;
    t += d * STEPK;
    if (t > tmax) return vec2(-1.0);
  }
  return t < tmax * 0.6 ? vec2(t, map(ro + rd * t).y) : vec2(-1.0);
}

vec3 normalAt(vec3 p, float t) {
  vec2 e = vec2(1.0, -1.0) * max(EPS * t * 0.8, 0.0008);
  return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x);
}

float visible(vec3 ro, vec3 rd, float tmax) {
  float t = 0.01;
  float res = 1.0;
  for (int i = 0; i < SHADOW_STEPS; i++) {
    float h = map(ro + rd * t).x;
    if (h < EPS * 0.5 * max(t, 1.0)) return 0.0;
    t += max(h * STEPK, 0.004 + 0.002 * t);
    if (t > tmax) break;
  }
  return res;
}

vec3 coneDir(vec3 d, float angle) {
  vec3 u = normalize(abs(d.y) < 0.99 ? cross(d, vec3(0, 1, 0)) : cross(d, vec3(1, 0, 0))), v = cross(d, u);
  float r = sqrt(rnd()) * angle, a = rnd() * TAU;
  return normalize(d + u * cos(a) * r + v * sin(a) * r);
}
vec3 cosineDir(vec3 n) {
  vec3 u = normalize(abs(n.y) < 0.99 ? cross(n, vec3(0, 1, 0)) : cross(n, vec3(1, 0, 0))), v = cross(n, u);
  float r1 = rnd(), a = rnd() * TAU, r = sqrt(r1);
  return normalize(u * r * cos(a) + v * r * sin(a) + n * sqrt(1.0 - r1));
}
vec3 ggxHalf(vec3 n, float rough) {
  vec3 u = normalize(abs(n.y) < 0.99 ? cross(n, vec3(0, 1, 0)) : cross(n, vec3(1, 0, 0))), v = cross(n, u);
  float a = rough * rough, r1 = rnd(), phi = rnd() * TAU;
  float ct = sqrt((1.0 - r1) / (1.0 + (a * a - 1.0) * r1)), st = sqrt(1.0 - ct * ct);
  return normalize(u * st * cos(phi) + v * st * sin(phi) + n * ct);
}
vec3 schlick(vec3 f0, float c) { return f0 + (1.0 - f0) * pow(1.0 - sat(c), 5.0); }

vec3 direct(Mat m, vec3 n, vec3 v, vec3 l, vec3 light) {
  float nl = dot(n, l);
  if (nl <= 0.0) return vec3(0.0);
  vec3 h = normalize(l + v);
  float nv = max(dot(n, v), 1e-3), nh = sat(dot(n, h)), vh = sat(dot(v, h));
  float a = max(m.rough * m.rough, 0.02), a2 = a * a;
  float dd = nh * nh * (a2 - 1.0) + 1.0;
  float D = a2 / (PI * dd * dd);
  float k = a * 0.5, G = (nl / (nl * (1.0 - k) + k)) * (nv / (nv * (1.0 - k) + k));
  vec3 F = schlick(mix(vec3(m.f0), m.albedo, m.metal), vh);
  vec3 spec = D * G * F / (4.0 * nl * nv) * PI;
  vec3 diff = m.albedo * (1.0 - m.metal) * (1.0 - F);
  return (diff + spec) * light * nl;
}

#ifdef WATER_Y
float waveH(vec2 p);
vec3 waterAbsorb();
vec3 waterScatter();
vec3 waterNormal(vec2 p, float t) {
  float e = 0.004 + t * 0.0009, h = waveH(p);
  vec3 n = normalize(vec3(h - waveH(p + vec2(e, 0.0)), e, h - waveH(p + vec2(0.0, e))));
  return normalize(mix(n, vec3(0, 1, 0), sat(t / 900.0)));
}
#endif

#ifdef LIGHTS
void light(int i, out vec3 pos, out vec3 color, out float radius);
#endif

#ifdef VOLUME
float fogDensity(vec3 p);
vec3 fogAmbient();
#ifndef VSAMPLES
#define VSAMPLES 3
#endif
#ifndef VMAX
#define VMAX 80.0
#endif
vec3 volume(vec3 col, vec3 ro, vec3 rd, float t) {
  float len = t > 0.0 ? min(t, VMAX) : VMAX;
  float ds = len / float(VSAMPLES), s = ds * rnd();
  float tr = 1.0;
  vec3 acc = vec3(0.0);
  float mu = dot(rd, sunDir()), g = 0.55;
  float phase = (1.0 - g * g) / (4.0 * PI * pow(1.0 + g * g - 2.0 * g * mu, 1.5)) * 4.0;
  for (int i = 0; i < VSAMPLES; i++) {
    vec3 p = ro + rd * s;
    float dens = fogDensity(p);
    if (dens > 0.0005) {
      float vis = visible(p, sunDir(), VMAX);
      float step = 1.0 - exp(-dens * ds);
      acc += tr * step * (sunColor() * vis * phase + fogAmbient());
      tr *= 1.0 - step;
    }
    s += ds;
  }
  return col * tr + acc;
}
#endif

// ---------------------------------------------------------------- caminho
vec3 trace(vec3 ro, vec3 rd) {
  vec3 T = vec3(1.0), L = vec3(0.0);
  vec3 ro0 = ro, rd0 = rd;
  float t0 = -1.0;
  bool sharp = true;          // o raio veio da camera ou de um reflexo nitido: ve nuvens e o disco do sol
  bool under = false;
  for (int bounce = 0; bounce < BOUNCES + 2; bounce++) {
#ifdef BACKFACE_GLASS
    float side = under ? 1.0 : (map(ro).x < 0.0 ? -1.0 : 1.0);
#else
    float side = 1.0;
#endif
    vec2 hit = march(ro, rd, TMAX, side);
    float t = hit.x;
#ifdef WATER_Y
    float tw = -1.0;
    if ((!under && rd.y < -1e-5 && ro.y > WATER_Y) || (under && rd.y > 1e-5)) tw = (WATER_Y - ro.y) / rd.y;
    if (tw > 0.0 && (t < 0.0 || tw < t) && tw < TMAX * 4.0) {
      vec3 p = ro + rd * tw;
      if (under) {
        vec3 tr = exp(-waterAbsorb() * tw);
        L += T * waterScatter() * (1.0 - tr);
        T *= tr;
      }
      if (t0 < 0.0 && bounce == 0) t0 = tw;
      vec3 n = waterNormal(p.xz, distance(p, ro0));
      if (under) n = -n;
      float eta = under ? 1.333 : 1.0 / 1.333;
      vec3 refr = refract(rd, n, eta);
      float F = length(refr) < 0.5 ? 1.0 : schlick(vec3(0.02), under ? dot(refr, -n) : dot(-rd, n)).x;
      if (rnd() < F) {
        rd = reflect(rd, n);
        if (!under) rd.y = abs(rd.y);
      } else {
        rd = normalize(refr);
        under = !under;
      }
      ro = p + rd * 0.002;
      sharp = true;
      continue;
    }
    if (under) {
      float len = t > 0.0 ? t : 60.0;
      vec3 tr = exp(-waterAbsorb() * len);
      L += T * waterScatter() * (1.0 - tr);
      T *= tr;
    }
#endif
    if (t < 0.0) {
      vec3 sky = sharp ? skyView(ro, rd) : skyLight(rd);
      vec3 add = T * sky;
      L += bounce > 0 ? min(add, vec3(12.0)) : add;
      break;
    }
    if (bounce == 0) t0 = t;
    vec3 p = ro + rd * t;
    vec3 n = normalAt(p, max(t, 1.0)) * side;
    Mat m = material(hit.y, p, n);
    L += T * m.emit;
    vec3 v = -rd;
    float push = EPS * max(t, 1.0) * 3.0;

    if (m.kind == 1) {                         // vidro: reflete ou atravessa
      bool inside = side < 0.0;
      vec3 nn = dot(n, rd) > 0.0 ? -n : n;
      float eta = inside ? 1.5 : 1.0 / 1.5;
      vec3 refr = refract(rd, nn, eta);
      float F = length(refr) < 0.5 ? 1.0 : schlick(vec3(0.04), dot(-rd, nn)).x;
      if (rnd() < F) rd = reflect(rd, nn);
      else { rd = normalize(refr); T *= m.albedo; }
      ro = p + rd * push * 2.0;
      sharp = true;
      continue;
    }

    // luz do sol direta, com penumbra pelo tamanho do disco
    vec3 sl = coneDir(sunDir(), sunSize());
    if (dot(n, sl) > 0.0) {
      vec3 sun = sunColor();
#ifdef WATER_Y
      if (under) sun *= exp(-waterAbsorb() * max(0.0, WATER_Y - p.y) / max(sl.y, 0.15));
#endif
      float vis = visible(p + n * push, sl, TMAX);
      vec3 add = T * direct(m, n, v, sl, sun) * vis;
      L += bounce > 0 ? min(add, vec3(8.0)) : add;
    }
#ifdef LIGHTS
    {
      int i = min(int(rnd() * float(LIGHTS)), LIGHTS - 1);
      vec3 lp, lc; float lr;
      light(i, lp, lc, lr);
      vec3 to = lp + (vec3(rnd(), rnd(), rnd()) - 0.5) * lr * 2.0 - p;
      float dist = length(to);
      vec3 l = to / dist;
      if (dot(n, l) > 0.0) {
        float vis = visible(p + n * push, l, dist - lr * 1.5);
        L += min(T * direct(m, n, v, l, lc / (1.0 + dist * dist)) * vis * float(LIGHTS), vec3(8.0));
      }
    }
#endif
    if (bounce >= BOUNCES - 1) break;

    // proxima direcao: brilho (GGX) ou difuso
    vec3 F0 = mix(vec3(m.f0), m.albedo, m.metal);
    float nv = max(dot(n, v), 1e-3);
    vec3 Fn = schlick(F0, nv);
    float pSpec = clamp(max(Fn.x, max(Fn.y, Fn.z)) * (1.0 - m.rough * 0.7) + m.metal, 0.04, 0.95);
    if (rnd() < pSpec) {
      vec3 h = ggxHalf(n, max(m.rough, 0.02));
      vec3 l = reflect(-v, h);
      float nl = dot(n, l);
      if (nl <= 0.0) break;
      float a = max(m.rough * m.rough, 0.02), k = a * 0.5;
      float G = (nl / (nl * (1.0 - k) + k)) * (nv / (nv * (1.0 - k) + k));
      T *= schlick(F0, dot(v, h)) * G * sat(dot(v, h)) / max(nv * sat(dot(n, h)), 1e-3) / pSpec;
      rd = l;
      sharp = m.rough < 0.25;
    } else {
      T *= m.albedo * (1.0 - m.metal) * (1.0 - Fn) / (1.0 - pSpec);
      rd = cosineDir(n);
      sharp = false;
    }
    ro = p + n * push;
    if (bounce > 1) {
      float q = clamp(max(T.x, max(T.y, T.z)), 0.05, 1.0);
      if (rnd() > q) break;
      T /= q;
    }
  }
#ifdef VOLUME
  L = volume(L, ro0, rd0, t0);
#endif
  if (t0 > 0.0) L = aerial(L, ro0, rd0, t0);
  return L;
}

void main() {
  seedRng(gl_FragCoord.xy);
  for (int i = 0; i < 3; i++) rnd();
  Cam c = camera();
  vec3 f = normalize(c.ta - c.ro), r = normalize(cross(f, vec3(0, 1, 0))), u = cross(r, f);
  vec2 px = gl_FragCoord.xy + vec2(rnd(), rnd()) - 0.5;
  vec2 q = (2.0 * px - u_res) / u_res.y;
  float focal = 1.0 / tan(radians(c.fov) * 0.5);
  vec3 rd = normalize(q.x * r + q.y * u + focal * f);
  vec3 ro = c.ro;
  if (c.aperture > 0.0) {                     // lente fina: fora do foco vira bokeh
    vec3 target = ro + rd * (c.focus / dot(rd, f));
    float a = rnd() * TAU, s = sqrt(rnd()) * c.aperture;
    ro += r * cos(a) * s + u * sin(a) * s;
    rd = normalize(target - ro);
  }
  vec3 col = trace(ro, rd);
  if (any(isnan(col)) || any(isinf(col))) col = vec3(0.0);
  fragColor = vec4(col, 1.0);
}
