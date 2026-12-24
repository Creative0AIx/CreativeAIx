---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: html css javascript site acessibilidade responsivo formulario
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de web no navegador

Agente: [[Code Agent]]

## HTML que funciona para todos

| Regra | Detalhe |
|---|---|
| um h1 por página | títulos em ordem h2, h3 |
| rótulo em todo campo | label ligado pelo for ou envolvendo o campo |
| botão é button, link é a | teclado e leitor de tela dependem disso |
| imagem com alt | vazio quando só decora |
| idioma da página | html lang="pt-BR" |

## CSS

| Precisa | Use |
|---|---|
| layout em duas dimensões | grid |
| alinhar em uma linha | flex com gap |
| adaptar ao tamanho | max-width, unidades relativas e media query |
| tema claro e escuro | variáveis CSS e prefers-color-scheme |
| respeitar quem não quer movimento | prefers-reduced-motion |
| foco visível no teclado | :focus-visible |

## JavaScript

| Regra | Motivo |
|---|---|
| textContent para dado externo | innerHTML executa código injetado |
| addEventListener em vez de onclick no HTML | separa comportamento |
| estado num lugar só e render a partir dele | evita tela divergente |
| tratar erro de fetch e status diferente de 2xx | a tela não pode ficar muda |
| preventDefault no envio de formulário | evita recarregar a página |

## Antes de entregar

- Sem erro no console.
- Funciona só com o teclado.
- Tela estreita (360 px) sem rolagem horizontal.
- Estados vazio, carregando e erro existem.
