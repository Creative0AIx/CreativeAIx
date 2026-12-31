// Um único contexto WebGL para todos os mascotes: desenha num canvas fora da tela e copia para o de cada um.
import { around, compose, lookAtOrigin, multiply, ortho, perspective, transformPoint, type Mat4, type Vec3 } from "./math";
import type { Group, Material, Part, Scene, TextureName } from "./scene";
import type { Mesh } from "./geometry";
import { DEPTH_FRAGMENT, FRAGMENT, VERTEX } from "./shaders";

/** Onde os olhos, a cabeça e as pálpebras estão neste instante. */
export interface Pose {
  gazeX: number;        // -1..1
  gazeY: number;        // -1..1 (positivo = para cima)
  open: number;         // multiplica a abertura natural das pálpebras (0 = fechado)
  yaw: number;          // radianos
  pitch: number;
  smile: number;        // 0..1: pálpebra de baixo sobe (olhos sorrindo)
}

export const REST_POSE: Pose = { gazeX: 0, gazeY: 0, open: 1, yaw: 0, pitch: 0, smile: 0 };

/** Luz principal (a mesma do shader): dela sai a sombra que o chapéu e os óculos fazem no rosto. */
const LIGHT = multiply(ortho(2.3, 1, 12), lookAtOrigin([-0.48 * 6, 0.7 * 6, 0.53 * 6]));
/** Joga tudo para fora do mapa: ícone pequeno não precisa calcular sombra. */
const NO_SHADOW = compose({ at: [10, 10, 10], scale: 0 });
const SHADOW_SIZE = 1024;
const LARGEST = 1024;
const KINDS: Record<NonNullable<Material["kind"]>, number> = { skin: 1, lens: 2, felt: 3, shadow: 4, map: 5, hair: 6, screen: 7,
  acrylic: 8, glass: 9, knit: 10, water: 11 };
const FINISHES: Record<NonNullable<Material["finish"]>, number> = { holo: 1, galaxy: 2, vinyl: 3, stripes: 4, checker: 5, tiedye: 6 };
const linear = (c: Vec3): [number, number, number] => [c[0] ** 2.2, c[1] ** 2.2, c[2] ** 2.2];

interface Buffers {
  vao: WebGLVertexArrayObject;
  count: number;
  data: WebGLBuffer[];
}

export class MascotRenderer {
  private readonly canvas: HTMLCanvasElement;
  private readonly gl: WebGL2RenderingContext;
  private program!: WebGLProgram;
  private depthProgram!: WebGLProgram;
  private shadowTarget!: WebGLFramebuffer;
  private readonly uniforms = new Map<string, WebGLUniformLocation | null>();
  private depthModel: WebGLUniformLocation | null = null;
  /** De quem é a sombra que está no mapa: mexer só os olhos não muda a geometria. */
  private shadowKey: { scene: Scene; head: string } | null = null;
  private buffers = new WeakMap<Mesh, Buffers>();
  private textures = new Map<TextureName, WebGLTexture>();
  lost = false;
  onRestore: () => void = () => {};

  static create(): MascotRenderer | null {
    if (typeof document === "undefined") return null;
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 512;
    // sem MSAA: ele resolveria o canvas inteiro a cada ícone; a superamostragem abaixo já suaviza as bordas
    const gl = canvas.getContext("webgl2", { alpha: true, antialias: false, premultipliedAlpha: true });
    return gl ? new MascotRenderer(canvas, gl) : null;
  }

  private constructor(canvas: HTMLCanvasElement, gl: WebGL2RenderingContext) {
    this.canvas = canvas;
    this.gl = gl;
    canvas.addEventListener("webglcontextlost", (e) => {
      e.preventDefault();
      this.lost = true;
    });
    canvas.addEventListener("webglcontextrestored", () => {
      this.buffers = new WeakMap();
      this.textures = new Map();
      this.uniforms.clear();
      this.setup();
      this.lost = false;
      this.onRestore();
    });
    this.setup();
  }

  private link(fragment: string): WebGLProgram {
    const gl = this.gl;
    const program = gl.createProgram()!;
    for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, fragment]] as const) {
      const shader = gl.createShader(type)!;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader) ?? "shader");
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) ?? "link");
    return program;
  }

  private setup(): void {
    const gl = this.gl;
    this.shadowKey = null;
    this.program = this.link(FRAGMENT);
    this.depthProgram = this.link(DEPTH_FRAGMENT);
    this.depthModel = gl.getUniformLocation(this.depthProgram, "uModel");
    gl.useProgram(this.depthProgram);
    gl.uniformMatrix4fv(gl.getUniformLocation(this.depthProgram, "uViewProj"), false, LIGHT);
    gl.useProgram(this.program);
    gl.uniform1i(this.uniform("uMap"), 0);
    gl.uniform1i(this.uniform("uShadow"), 1);

    const depth = gl.createTexture()!;
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, depth);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, SHADOW_SIZE, SHADOW_SIZE, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
    for (const [name, value] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL]] as const) {
      gl.texParameteri(gl.TEXTURE_2D, name, value);
    }
    gl.activeTexture(gl.TEXTURE0);
    this.shadowTarget = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadowTarget);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, depth, 0);
    gl.drawBuffers([gl.NONE]);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.SCISSOR_TEST);
  }

  private uniform(name: string): WebGLUniformLocation | null {
    if (!this.uniforms.has(name)) this.uniforms.set(name, this.gl.getUniformLocation(this.program, name));
    return this.uniforms.get(name)!;
  }

  /** Primeira passada: a profundidade vista pela luz (só as peças opacas fazem sombra). */
  private castShadows(scene: Scene, groups: Record<Group, Mat4>): void {
    const gl = this.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadowTarget);
    gl.viewport(0, 0, SHADOW_SIZE, SHADOW_SIZE);
    gl.scissor(0, 0, SHADOW_SIZE, SHADOW_SIZE);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.useProgram(this.depthProgram);
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gl.polygonOffset(2, 4);
    for (const part of scene.parts) {
      if ((part.mat.opacity ?? 1) < 1 || part.group === "floor") continue;
      const { vao, count } = this.upload(part.mesh);
      gl.bindVertexArray(vao);
      gl.uniformMatrix4fv(this.depthModel, false, multiply(groups[part.group], part.matrix));
      gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0);
    }
    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  private upload(mesh: Mesh): Buffers {
    const found = this.buffers.get(mesh);
    if (found) return found;
    const gl = this.gl;
    const vao = gl.createVertexArray()!;
    gl.bindVertexArray(vao);
    const owned: WebGLBuffer[] = [];
    const buffer = () => {
      const made = gl.createBuffer()!;
      owned.push(made);
      return made;
    };
    [[mesh.positions, 3], [mesh.normals, 3], [mesh.uvs, 2]].forEach(([data, size], i) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer());
      gl.bufferData(gl.ARRAY_BUFFER, data as Float32Array, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, size as number, gl.FLOAT, false, 0, 0);
    });
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, mesh.indices, gl.STATIC_DRAW);
    const made = { vao, count: mesh.indices.length, data: owned };
    this.buffers.set(mesh, made);
    return made;
  }

  /** Devolve a memória da GPU de peças que saíram do cache. */
  release(parts: readonly Part[]): void {
    for (const part of parts) {
      const found = this.buffers.get(part.mesh);
      if (!found) continue;
      this.gl.deleteVertexArray(found.vao);
      for (const item of found.data) this.gl.deleteBuffer(item);
      this.buffers.delete(part.mesh);
    }
  }

  private texture(name: TextureName): WebGLTexture {
    const found = this.textures.get(name);
    if (found) return found;
    const gl = this.gl;
    const made = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, made);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, paintTexture(name));
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.textures.set(name, made);
    return made;
  }

  /** Desenha a cena na pose dada e copia para `target` (já no tamanho em pixels desejado). */
  draw(scene: Scene, pose: Pose, target: HTMLCanvasElement, focus?: Focus): boolean {
    const gl = this.gl;
    const out = target.width;
    const ctx = target.getContext("2d");
    if (this.lost || !ctx || out < 1) return false;
    // desenha maior e reduz (serrilhado some): ícone minúsculo pede mais, palco grande pede menos
    const size = Math.min(LARGEST, Math.round(out * (out <= 96 ? 3 : out <= 300 ? 2 : 1.6)));
    // copiar daqui custa o canvas inteiro, não só o pedaço usado: ele só cresce quando um palco grande pede
    if (size > this.canvas.width) this.canvas.width = this.canvas.height = LARGEST;
    const groups = poseMatrices(pose);
    const shadows = out > 64;
    const head = `${Math.round(pose.yaw * 240)},${Math.round(pose.pitch * 240)}`;
    if (shadows && (this.shadowKey?.scene !== scene || this.shadowKey.head !== head)) {
      this.castShadows(scene, groups);
      this.shadowKey = { scene, head };
    }

    gl.useProgram(this.program);
    gl.viewport(0, 0, size, size);
    gl.scissor(0, 0, size, size);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const { view, camera } = frame(scene, focus);
    const state = faceState(scene, pose);
    gl.uniformMatrix4fv(this.uniform("uViewProj"), false, view);
    gl.uniformMatrix4fv(this.uniform("uLight"), false, shadows ? LIGHT : NO_SHADOW);
    gl.uniform3fv(this.uniform("uCamera"), camera as unknown as number[]);
    gl.uniform3fv(this.uniform("uIris"), linear(scene.face.iris));
    gl.uniform1i(this.uniform("uMouth"), scene.face.mouth);
    gl.uniform1i(this.uniform("uTrait"), scene.face.trait);
    gl.uniform3f(this.uniform("uEye"), scene.face.eyeX, scene.face.eyeY, scene.face.eyeSize);
    gl.uniform1f(this.uniform("uOpen"), state.open);
    gl.uniform1f(this.uniform("uSmile"), state.smile);
    gl.uniform1f(this.uniform("uTilt"), scene.lidTilt);
    gl.uniform2f(this.uniform("uGaze"), state.gazeX, state.gazeY);
    const draw = (part: Part) => {
      const { vao, count } = this.upload(part.mesh);
      const m = part.mat;
      gl.bindVertexArray(vao);
      gl.uniformMatrix4fv(this.uniform("uModel"), false, multiply(groups[part.group], part.matrix));
      gl.uniform3fv(this.uniform("uColor"), m.color as unknown as number[]);
      gl.uniform1f(this.uniform("uMetal"), m.metal ?? 0);
      gl.uniform1f(this.uniform("uRough"), m.rough ?? 0.45);
      gl.uniform1f(this.uniform("uOpacity"), m.opacity ?? 1);
      gl.uniform1f(this.uniform("uGlow"), m.glow ?? 0);
      gl.uniform1i(this.uniform("uKind"), m.kind ? KINDS[m.kind] : 0);
      gl.uniform1i(this.uniform("uFinish"), m.finish ? FINISHES[m.finish] : 0);
      if (m.second) gl.uniform3fv(this.uniform("uSecond"), m.second as unknown as number[]);
      if (m.map) gl.bindTexture(gl.TEXTURE_2D, this.texture(m.map));
      gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0);
    };
    gl.disable(gl.BLEND);
    for (const part of scene.parts) if ((part.mat.opacity ?? 1) >= 1) draw(part);
    // transparentes por cima, sem escrever profundidade
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);
    for (const part of scene.parts) if ((part.mat.opacity ?? 1) < 1) draw(part);
    gl.depthMask(true);
    ctx.clearRect(0, 0, out, out);
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(this.canvas, 0, this.canvas.height - size, size, size, 0, 0, out, out);
    return true;
  }
}

/** Parte do corpo que a miniatura mostra de perto: altura do centro e meia altura do quadro. */
const CLOSE = { rosto: [0.07, 0.86], roupa: [-0.36, 0.92] } as const;
export type Focus = keyof typeof CLOSE;

/** Câmera levemente acima, enquadrando a caixa da cena com folga (ou só a parte pedida). */
export function frame(scene: Scene, focus?: Focus): { view: Mat4; camera: Vec3 } {
  const fov = 0.42;
  const cx = focus ? 0 : (scene.min[0] + scene.max[0]) / 2;
  const low = Math.min(scene.min[1], -1.14);
  const cy = focus ? CLOSE[focus][0] : (low + scene.max[1]) / 2;
  // o corpo não encolhe demais por causa de uma peça longe: meia altura mínima e máxima
  const half = focus ? CLOSE[focus][1] : Math.min(1.85, Math.max(1.22, (scene.max[0] - scene.min[0]) / 2 + 0.07, (scene.max[1] - low) / 2 + 0.05));
  const distance = half / Math.tan(fov / 2) + 0.75;
  const tilt = scene.tilt;
  const camera: Vec3 = [cx, cy + Math.sin(tilt) * distance, Math.cos(tilt) * distance];
  const look = multiply(compose({ rot: [tilt, 0, 0] }), compose({ at: [-camera[0], -camera[1], -camera[2]] }));
  return { view: multiply(perspective(fov, 1, 0.5, 40), look), camera };
}

/** Para onde a cabeça, os objetos e o chão vão nesta pose. Os objetos acompanham a cabeça só em parte. */
export function poseMatrices(pose: Pose): Record<Group, Mat4> {
  const head = around([0, -0.2, 0], [-pose.pitch, pose.yaw, 0]);
  return {
    head, floor: compose(),
    prop: multiply(compose({ at: [pose.yaw * 0.12, -pose.pitch * 0.1, 0] }), around([0, -0.2, 0], [-pose.pitch * 0.6, pose.yaw * 0.6, 0])),
  };
}

/** Olhar e pálpebras que o shader vai desenhar nesta pose. */
export function faceState(scene: Scene, pose: Pose): { gazeX: number; gazeY: number; open: number; smile: number } {
  const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
  return {
    gazeX: clamp(pose.gazeX + scene.restGaze[0], -1, 1),
    gazeY: clamp(pose.gazeY + scene.restGaze[1], -1, 1),
    open: clamp(scene.restOpen * pose.open, 0, 1.15),
    smile: clamp(pose.smile + scene.restSmile, 0, 1),
  };
}

/** Só para os testes: onde um ponto da cena cai na imagem (-1..1). */
export function project(scene: Scene, point: Vec3): [number, number] {
  const { view } = frame(scene);
  const p = transformPoint(view, point);
  const w = view[3]! * point[0] + view[7]! * point[1] + view[11]! * point[2] + view[15]!;
  return [p[0] / w, p[1] / w];
}

function paintTexture(name: TextureName): HTMLCanvasElement {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 512;
  const g = canvas.getContext("2d")!;
  if (name === "code") {
    g.fillStyle = "#ffffff";
    g.fillRect(0, 0, 512, 512);
    g.strokeStyle = "#353b47";
    g.lineWidth = 27;
    g.lineCap = "round";
    g.lineJoin = "round";
    const stroke = (points: [number, number][]) => {
      g.beginPath();
      points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
      g.stroke();
    };
    stroke([[176, 70], [104, 138], [176, 206]]);
    stroke([[292, 56], [224, 220]]);
    stroke([[340, 70], [412, 138], [340, 206]]);
    g.strokeStyle = "#6b7280";
    g.lineWidth = 22;
    [300, 372, 444].forEach((y, i) => stroke([[92, y], [[412, 372, 300][i]!, y]]));
  } else if (name === "surf") {
    g.fillStyle = "#ffffff";
    g.fillRect(0, 0, 512, 512);
    // ondas que se enrolam, do escuro para o claro
    const curl = (x: number, y: number, s: number, color: string) => {
      g.fillStyle = color;
      g.beginPath();
      g.moveTo(x - 1.5 * s, y + 1.05 * s);
      g.bezierCurveTo(x - 1.1 * s, y - 0.35 * s, x - 0.1 * s, y - 1.15 * s, x + 0.8 * s, y - 0.75 * s);
      g.bezierCurveTo(x + 1.45 * s, y - 0.42 * s, x + 1.25 * s, y + 0.45 * s, x + 0.62 * s, y + 0.38 * s);
      g.bezierCurveTo(x + 0.95 * s, y - 0.1 * s, x + 0.55 * s, y - 0.5 * s, x + 0.05 * s, y - 0.32 * s);
      g.bezierCurveTo(x - 0.6 * s, y - 0.08 * s, x - 0.55 * s, y + 0.75 * s, x + 0.3 * s, y + 1.15 * s);
      g.closePath();
      g.fill();
    };
    curl(270, 210, 92, "#1668c4");
    curl(230, 330, 118, "#0d4ea6");
    curl(330, 400, 84, "#2f8be0");
    curl(170, 470, 110, "#0a3d86");
    g.fillStyle = "#1668c4";
    for (const [x, y, r] of [[120, 250, 13], [150, 214, 8], [392, 300, 10], [96, 320, 7], [330, 120, 9]] as const) {
      g.beginPath();
      g.arc(x, y, r, 0, Math.PI * 2);
      g.fill();
    }
  } else if (name === "draw") {                        // a pincelada de cores na mesa de desenho
    g.fillStyle = "#eadfcb";
    g.fillRect(0, 0, 512, 512);
    g.strokeStyle = "#6f675b";
    g.lineWidth = 5;
    g.strokeRect(5, 5, 502, 502);
    const colors = g.createLinearGradient(70, 0, 460, 0);
    ["#3fa9f0", "#4a5bf0", "#8a4df0", "#e0489c", "#f79a35"].forEach((color, i) => colors.addColorStop(i / 4, color));
    g.strokeStyle = colors;
    g.lineCap = "round";
    for (let i = 0; i < 26; i++) {                     // cerdas: cada fio com a sua largura e começo
      const k = (i - 13) * 4.6;
      g.globalAlpha = 0.86;
      g.lineWidth = 6 + (i * 7) % 5;
      g.beginPath();
      g.moveTo(74 + ((i * 37) % 34), 398 + k * 0.55);
      g.bezierCurveTo(150, 236 + k, 236, 104 + k, 268, 186 + k);
      g.bezierCurveTo(292, 262 + k, 250, 372 + k * 0.9, 440 + ((i * 23) % 26), 176 + k * 0.5);
      g.stroke();
    }
    g.globalAlpha = 1;
  } else {                                             // código na tela, nas cores da marca
    g.fillStyle = "#10141f";
    g.fillRect(0, 0, 512, 512);
    const colors = ["#a8e01e", "#5cb8f2", "#a8e01e", "#4aa0e6", "#cfeaf8"];
    for (let row = 0; row < 11; row++) {
      let x = 40 + [0, 36, 36, 0, 40, 40, 0, 36, 72, 36, 0][row]!;
      const y = 34 + row * 42;
      if (row % 3 === 0) {
        g.fillStyle = "#dcefff";
        g.beginPath();
        g.arc(x - 12, y + 8, 7, 0, Math.PI * 2);
        g.fill();
        x += 14;
      }
      for (let i = 0; i < 2 + (row % 3 === 1 ? 1 : 0); i++) {
        const width = 62 + ((row * 53 + i * 71) % 118);
        g.fillStyle = colors[(row + i * 2) % colors.length]!;
        g.beginPath();
        g.roundRect(x, y, Math.min(width, 480 - x), 17, 8);
        g.fill();
        x += width + 20;
        if (x > 440) break;
      }
    }
  }
  return canvas;
}
