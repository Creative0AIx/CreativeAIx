# Papéis de parede

Estado em 2026-12-23. O fundo tem dois modos em **Aparência**:

- **Foto:** imagem de fundo (do catálogo do app ou importada pela pessoa).
- **Luz:** luzes em movimento desenhadas em CSS com as cores da paleta, com combinações prontas e controle de
  intensidade.

O modo Arte (dithering e halftone desenhados em canvas) foi removido. Preferências antigas `gen:dither`,
`gen:halftone` e `gen:ascii` abrem a foto da mesma paisagem (`core/harness.py`, `RETIRED_ART`).

## Imagens do catálogo

Ficam em `app/desktop/assets/wallpapers/` como `<id>.webp` (2560×1440) e `<id>-thumb.webp` (320×180). Só aparece a
imagem que tem ficha completa em `CREDITS.md` (título, autor, ano, origem e licença).

As quinze paisagens atuais são autorais, calculadas na placa de vídeo pelo traçador de caminhos do projeto:

| Peça | Arquivo | Faz |
| --- | --- | --- |
| Renderizador | `app/scripts/render_scenes.py` | acumula amostras em ponto flutuante, aplica brilho de lente, curva AgX, vinheta e grão e grava o WebP |
| Base | `app/scripts/scenes/common.glsl` | céu físico, nuvens, sol, materiais, água, neblina e profundidade de campo |
| Cenas | `app/scripts/scenes/<cena>.glsl` | geometria, materiais, câmera e ajustes (`// exposure:`, `// samples:`, ...) |

Requer placa com OpenGL 3.3; em notebooks com duas placas o script pede a dedicada.

```powershell
.venv/Scripts/python.exe app/scripts/render_scenes.py lago --previa previa
```

```powershell
.venv/Scripts/python.exe app/scripts/render_scenes.py lago
```

A primeira forma renderiza em 960×540 para revisar; a segunda grava a imagem final no catálogo (vários minutos por
cena). Uma cena nova precisa de um `.glsl`, da entrada em `GALLERY` e da ficha em `CREDITS.md`.

## Fotos importadas

Ficam na camada pessoal (`<Cérebro>/.cerebro/papeis`), fora do Git. São conferidas (formato, tamanho e rotação do
EXIF) antes de qualquer cópia.

## Paleta e leitura

De cada imagem `core/wallpapers.py` mede uma paleta determinística (base, luzes, destaque, texto) e o escurecimento
mínimo para o texto solto manter contraste. O resultado fica num `<id>.json` ao lado da imagem, que é cache e não vai
para o Git.
