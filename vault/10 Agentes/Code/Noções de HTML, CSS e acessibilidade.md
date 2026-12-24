---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: html css acessibilidade contraste teclado responsivo layout grid flex formulario
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de HTML, CSS e acessibilidade

Agente: [[Code Agent]]

## Estrutura
- `header`, `nav`, `main`, `section`, `footer` e um `h1` por página.
- Botão é `button`; link é `a`. `div` clicável não funciona no teclado.
- Todo campo com `label`; imagem com `alt` (vazio se decorativa).

## Acessibilidade

| Item | Meta |
|---|---|
| contraste de texto normal | 4,5:1 ou mais |
| contraste de texto grande e de ícones de controle | 3:1 ou mais |
| alvo de toque | pelo menos 24 por 24 px (44 é confortável) |
| teclado | tudo alcançável com Tab, foco visível |
| movimento | respeitar `prefers-reduced-motion` |

## Layout
- Flex para uma direção, Grid para duas.
- `clamp()` para fontes e espaços que se adaptam.
- Larguras máximas em texto longo (60 a 75 caracteres).
- Teste em 375 px, 768 px e 1280 px.
