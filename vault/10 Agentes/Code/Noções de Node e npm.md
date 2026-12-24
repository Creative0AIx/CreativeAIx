---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: node npm javascript pacote dependencia build script vite erro modulo
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de Node e npm

Agente: [[Code Agent]]

## Projeto

| Comando | Para |
|---|---|
| `npm install` | instalar e atualizar o lock |
| `npm ci` | instalar exatamente o que o lock diz |
| `npm run dev` / `npm run build` | servidor de desenvolvimento / versão final |
| `npm outdated` | ver o que há de novo |
| `npm audit` | vulnerabilidades conhecidas |

## Versões
- `^1.4.0` aceita 1.x novo; `~1.4.0` só correções de 1.4.
- O `package-lock.json` vai para o repositório.

## Erros comuns

| Mensagem | Causa provável |
|---|---|
| Cannot find module | dependência não instalada ou caminho de import errado |
| EADDRINUSE | porta ocupada por outro servidor |
| ERR_REQUIRE_ESM / Cannot use import | mistura de ESM e CommonJS (`"type"` no package.json) |
| EPERM no Windows | arquivo em uso: feche o servidor que o segura |

- Criar o projeto não instala pacotes: instalar é outra etapa, pedida pela pessoa.
