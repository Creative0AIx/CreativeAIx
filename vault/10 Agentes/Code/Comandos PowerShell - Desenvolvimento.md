---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: powershell terminal comando git npm python pytest porta processo log
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Comandos PowerShell - Desenvolvimento

Agente: [[Code Agent]]

Para orientar a pessoa: o agente não executa terminal; quem roda é ela (ou o Claude Code e o Codex, com aprovação).

## Navegar e procurar

- Ver a pasta atual do terminal: a pessoa roda `Get-Location`
- Entrar na pasta do projeto: a pessoa roda `Set-Location "C:\caminho\do projeto"`
- Listar arquivos do projeto, inclusive ocultos: a pessoa roda `Get-ChildItem -Force`
- Procurar um texto no código: a pessoa roda `Get-ChildItem -Recurse -Include *.py,*.ts | Select-String -Pattern "texto"`
- Acompanhar um log ao vivo: a pessoa roda `Get-Content .\app.log -Tail 50 -Wait`
- Abrir a pasta atual no VS Code: a pessoa roda `code .`

## Portas e processos

- Descobrir qual processo usa a porta 3000: a pessoa roda `Get-NetTCPConnection -LocalPort 3000 | Select-Object OwningProcess`
- Ver o nome do processo pelo número: a pessoa roda `Get-Process -Id 1234`
- Encerrar um servidor travado (conferir antes qual é): a pessoa roda `Stop-Process -Id 1234`

## Python

- Criar ambiente virtual: a pessoa roda `python -m venv .venv`
- Usar o Python do ambiente sem mudar a política de execução: a pessoa roda `.\.venv\Scripts\python.exe script.py`
- Instalar dependências do projeto: a pessoa roda `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`
- Rodar testes com pytest: a pessoa roda `.\.venv\Scripts\python.exe -m pytest -q`
- Rodar testes com unittest: a pessoa roda `.\.venv\Scripts\python.exe -m unittest discover -s tests`

## Node e front-end

- Instalar exatamente o que está no lockfile: a pessoa roda `npm ci`
- Subir o servidor de desenvolvimento: a pessoa roda `npm run dev`
- Rodar testes e build do front-end: a pessoa roda `npm test` e depois `npm run build`
- Conferir tipos do TypeScript sem gerar arquivos: a pessoa roda `npx tsc --noEmit`

## Git

- Ver o que mudou no repositório: a pessoa roda `git status` e `git diff`
- Ver o histórico curto de commits: a pessoa roda `git log --oneline -n 15`
- Criar e entrar em um branch novo: a pessoa roda `git switch -c ajuste/nome`
- Preparar só os arquivos certos: a pessoa roda `git add caminho/arquivo` (evitar `git add .` quando há segredos)
- Guardar mudanças sem commit e recuperar depois: a pessoa roda `git stash push -m "wip"` e `git stash pop`
- Descobrir quando um texto entrou no histórico: a pessoa roda `git log -S "texto" --oneline`
- Descartar mudança de um arquivo apaga o trabalho: confirmar antes de sugerir `git restore arquivo`

## Sintaxe do PowerShell que confunde

- Encadear só se o primeiro der certo (PowerShell 5.1 não tem &&): `cmd1; if ($?) { cmd2 }`
- Variável de ambiente só nesta janela: `$env:NOME = "valor"`
- Gravar saída em UTF-8: `comando | Out-File saida.txt -Encoding utf8`
- Chamar uma API local e ler o JSON: `Invoke-RestMethod http://localhost:8000/health`
- Medir quanto tempo um comando leva: `Measure-Command { comando }`
