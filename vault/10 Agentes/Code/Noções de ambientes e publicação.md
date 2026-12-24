---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: ambiente virtual venv requirements variavel configuracao publicar deploy build versao
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de ambientes e publicação

Agente: [[Code Agent]]

## Python no Windows

| Passo | Comando que a pessoa roda |
|---|---|
| criar ambiente | `python -m venv .venv` |
| ativar no PowerShell | `.venv\Scripts\Activate.ps1` |
| instalar | `pip install -r requirements.txt` |
| registrar versões | `pip freeze > requirements.txt` |

## Configuração
- Segredos e endereços por variável de ambiente; um `.env.exemplo` sem valores.
- Nunca caminho absoluto da máquina no código.

## Antes de publicar
1. Testes passando.
2. Build de produção, sem modo debug.
3. Cópia de segurança dos dados e plano de volta.
4. Registro de versão e do que mudou.

- Publicar, subir para servidor e instalar são efeitos externos: só quando a pessoa pede.
