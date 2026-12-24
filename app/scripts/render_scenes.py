"""
Renderiza os papeis de parede 3D do app com um path tracer proprio em GLSL (sem foto, textura ou modelo de
terceiros). Cada cena fica em app/scripts/scenes/<id>.glsl sobre a base common.glsl; a luz do sol, o ceu, a
agua, a neblina e a profundidade de campo sao calculados fisicamente, com muitas amostras por ponto.

Para cada cena saem app/desktop/assets/wallpapers/<nome>.webp e <nome>-thumb.webp (galeria "Foto").

Uso (na pasta do repositorio):
    .venv/Scripts/python.exe app/scripts/render_scenes.py [cena ...] [--previa PASTA] [--amostras N]
--previa renderiza em 960x540 na pasta indicada, para revisar antes de gravar no app.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SCENES = Path(__file__).resolve().parent / "scenes"
CATALOG = ROOT / "app" / "desktop" / "assets" / "wallpapers"

# cena -> nome do arquivo na galeria (a ficha de cada um esta em CREDITS.md)
GALLERY = {
    "lago": "lago-das-montanhas",
    "vale": "vale-dos-monumentos",
    "lagoas": "lagoas-depois-da-chuva",
    "araucarias": "araucarias-nas-nuvens",
    "noite": "noite-na-montanha",
    "enseada": "enseada-amanhecer",
    "praia": "praia-dos-coqueiros",
    "rio": "rio-de-janeiro",
    "bosque": "bosque-na-nevoa",
    "machu": "machu-picchu",
    "aquario": "aquario-de-recife",
    "frutas": "mesa-de-frutas",
    "gatinhos": "gatos-no-telhado",
    "jardim": "jardim-florido",
    "neon": "horizonte-neon",
}
FINAL_SIZE = (2560, 1440)
PREVIEW_SIZE = (960, 540)
TILE = 320          # em blocos: nenhum desenho passa do limite de tempo da placa


def use_fast_gpu() -> None:
    """Em notebooks com duas placas o Windows entrega a integrada; a variavel so vale para um processo novo."""
    if sys.platform == "win32" and "SHIM_MCCOMPAT" not in os.environ:
        env = {**os.environ, "SHIM_MCCOMPAT": "0x800000001"}
        raise SystemExit(subprocess.call([sys.executable, *sys.argv], env=env))


class Renderer:
    def __init__(self) -> None:
        from PySide6.QtGui import QGuiApplication, QOffscreenSurface, QOpenGLContext, QSurfaceFormat
        from PySide6.QtOpenGL import QOpenGLVertexArrayObject

        self.app = QGuiApplication.instance() or QGuiApplication([])
        fmt = QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(QSurfaceFormat.CoreProfile)
        self.surface = QOffscreenSurface()
        self.surface.setFormat(fmt)
        self.surface.create()
        self.ctx = QOpenGLContext()
        self.ctx.setFormat(fmt)
        if not (self.ctx.create() and self.ctx.makeCurrent(self.surface)):
            raise SystemExit("Sem OpenGL 3.3 para renderizar as cenas.")
        self.gl = self.ctx.functions()
        self.vao = QOpenGLVertexArrayObject()
        self.vao.create()
        self.vao.bind()
        print("placa:", self.gl.glGetString(0x1F01), flush=True)

    def program(self, scene: str):
        from PySide6.QtOpenGL import QOpenGLShader, QOpenGLShaderProgram

        source = (SCENES / f"{scene}.glsl").read_text(encoding="utf-8")
        common = (SCENES / "common.glsl").read_text(encoding="utf-8")
        # as definições da cena (#define) valem para a base; o resto vem depois dela
        lines = source.splitlines()
        defines = "\n".join(line for line in lines if line.startswith("#define "))
        body = "\n".join(line for line in lines if not line.startswith("#define "))
        fragment = f"#version 330 core\n{defines}\n{common}\n#line 1\n{body}\n"
        program = QOpenGLShaderProgram()
        vertex = ("#version 330 core\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2, gl_VertexID&2);"
                  "gl_Position=vec4(p*2.0-1.0,0,1);}")
        ok = (program.addShaderFromSourceCode(QOpenGLShader.Vertex, vertex)
              and program.addShaderFromSourceCode(QOpenGLShader.Fragment, fragment) and program.link())
        if not ok:
            raise SystemExit(f"{scene}: erro de shader\n{program.log()}")
        return program

    def accumulate(self, program, width: int, height: int, samples: int) -> np.ndarray:
        """Soma `samples` passadas num buffer de ponto flutuante e devolve a media (linear, HDR)."""
        from PySide6.QtOpenGL import QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat

        fmt = QOpenGLFramebufferObjectFormat()
        fmt.setInternalTextureFormat(0x8814)          # RGBA32F
        fbo = QOpenGLFramebufferObject(width, height, fmt)
        fbo.bind()
        gl = self.gl
        gl.glViewport(0, 0, width, height)
        gl.glClearColor(0.0, 0.0, 0.0, 0.0)
        gl.glClear(0x4000)
        program.bind()
        program.setUniformValue("u_res", float(width), float(height))
        location = program.uniformLocation("u_sample")
        gl.glEnable(0x0BE2)                           # soma as passadas
        gl.glBlendFunc(1, 1)
        gl.glEnable(0x0C11)
        for sample in range(samples):
            program.setUniformValue1f(location, float(sample))
            for y in range(0, height, TILE):
                for x in range(0, width, TILE):
                    gl.glScissor(x, y, TILE, TILE)
                    gl.glDrawArrays(4, 0, 3)
                gl.glFinish()
        gl.glDisable(0x0C11)
        gl.glDisable(0x0BE2)
        image = fbo.toImage()
        fbo.release()
        data = np.frombuffer(bytes(image.constBits()), np.float32)
        data = data.reshape(image.height(), image.bytesPerLine() // 4)[:, :width * 4].reshape(height, width, 4)
        return data[..., :3] / np.maximum(data[..., 3:4], 1.0)


def _resize(plane: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    return np.asarray(Image.fromarray(plane.astype(np.float32), "F").resize(size, Image.BILINEAR), np.float32)


def _soften(plane: np.ndarray) -> np.ndarray:
    p = np.pad(plane, 1, mode="edge")
    p = (p[:-2, :] + 2 * p[1:-1, :] + p[2:, :]) / 4
    return (p[:, :-2] + 2 * p[:, 1:-1] + p[:, 2:]) / 4


def bloom(hdr: np.ndarray, strength: float) -> np.ndarray:
    """Brilho de lente: piramide de borroes somados (as luzes fortes vazam de forma natural)."""
    height, width = hdr.shape[:2]
    total = np.zeros_like(hdr)
    levels = [hdr[..., c] for c in range(3)]
    for _ in range(6):
        size = (max(1, levels[0].shape[1] // 2), max(1, levels[0].shape[0] // 2))
        levels = [_soften(_resize(plane, size)) for plane in levels]
        for c in range(3):
            total[..., c] += _resize(levels[c], (width, height))
    return hdr * (1.0 - strength) + total / 6.0 * strength


_AGX_IN = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643],
                    [0.0423282422610123, 0.878468636469772, 0.0791661274605434],
                    [0.0423756549057051, 0.0784336, 0.879142973793104]], np.float32)
_AGX_OUT = np.array([[1.19687900512017, -0.0980208811401368, -0.0990297440797205],
                     [-0.0528968517574562, 1.15190312990417, -0.0989611768448433],
                     [-0.0529716355144438, -0.0980434501171241, 1.15107367264116]], np.float32)


def tonemap(hdr: np.ndarray, saturation: float, contrast: float) -> np.ndarray:
    """Curva filmica AgX (altas luzes sem estourar nem mudar de cor), com um toque de contraste e cor."""
    x = np.maximum(hdr @ _AGX_IN.T, 1e-10)
    x = np.clip((np.log2(x) + 12.47393) / (12.47393 + 4.026069), 0.0, 1.0)
    x2 = x * x
    x4 = x2 * x2
    y = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232
    luma = (y @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    y = luma + (y - luma) * saturation
    y = np.clip((y - 0.45) * contrast + 0.45, 0.0, 1.0)
    return np.clip(y @ _AGX_OUT.T, 0.0, 1.0)


def _setting(source: str, name: str, default: float) -> float:
    found = re.search(rf"^// {name}: ([0-9.]+)", source, re.M)
    return float(found.group(1)) if found else default


def develop(hdr: np.ndarray, source: str) -> Image.Image:
    """Da luz acumulada para a imagem final: exposicao, brilho, curva, vinheta e um grao fino."""
    hdr = np.nan_to_num(hdr, nan=0.0, posinf=60.0, neginf=0.0).astype(np.float32)
    hdr = bloom(hdr * _setting(source, "exposure", 1.0), _setting(source, "bloom", 0.05))
    ldr = tonemap(hdr, _setting(source, "saturation", 1.15), _setting(source, "contrast", 1.1))
    height, width = ldr.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    r2 = ((xx / width - 0.5) * 2) ** 2 + ((yy / height - 0.5) * 2) ** 2
    ldr = ldr * (1.0 - _setting(source, "vignette", 0.18) * np.clip(r2 / 2.0, 0, 1))[..., None]
    grain = np.random.default_rng(7).standard_normal((height, width)).astype(np.float32)
    ldr = ldr + grain[..., None] * (1.1 / 255.0)
    return Image.fromarray((np.clip(ldr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


def render(renderer: Renderer, scene: str, preview: Path | None, samples: int) -> None:
    started = time.time()
    source = (SCENES / f"{scene}.glsl").read_text(encoding="utf-8")
    program = renderer.program(scene)
    if preview:
        develop(renderer.accumulate(program, *PREVIEW_SIZE, samples or 24), source).save(preview / f"{scene}.png")
    else:
        count = samples or int(_setting(source, "samples", 192))
        color = develop(renderer.accumulate(program, *FINAL_SIZE, count), source)
        name = GALLERY[scene]
        color.save(CATALOG / f"{name}.webp", "WEBP", quality=90, method=6)
        color.resize((320, 180), Image.LANCZOS).save(CATALOG / f"{name}-thumb.webp", "WEBP", quality=84)
        (CATALOG / f"{name}.json").unlink(missing_ok=True)      # a paleta e medida de novo da imagem nova
    print(f"{scene}: {time.time() - started:.1f}s", flush=True)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("scenes", nargs="*")
    parser.add_argument("--previa", type=Path)
    parser.add_argument("--amostras", type=int, default=0)
    args = parser.parse_args(argv)
    wanted = args.scenes or [s for s in GALLERY if (SCENES / f"{s}.glsl").is_file()]
    if args.previa:
        args.previa.mkdir(parents=True, exist_ok=True)
    renderer = Renderer()
    for scene in wanted:
        render(renderer, scene, args.previa, args.amostras)
    return 0


if __name__ == "__main__":
    use_fast_gpu()
    sys.exit(main(sys.argv[1:]))
