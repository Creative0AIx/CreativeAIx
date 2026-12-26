# Operar, limitar, desligar e voltar atrás

## Quem pensa em cada opção do seletor do chat (2026-12-25)

| Opção | Quem pensa | Quem executa | Custo |
|---|---|---|---|
| Agentes da plataforma | modelo local (`chat.platform_model`) | agentes do app | nenhum |
| Modelo de API | o modelo escolhido faz o plano | agentes do app | o provedor cobra; teto `chat.api_task_cap_usd` |
| Claude ou ChatGPT, assinatura | Claude Code ou Codex instalado | agentes do app | limite do plano |
| Conexão MCP | a conexão marcada | agentes do app | não medido |

Se a execução falhar sem ter feito nada, o mesmo planejador recebe o erro e corrige uma vez. Com efeito
feito ou desconhecido o app não refaz sozinho.

Notas de exemplos: `vault/**/Exemplos/`, geradas por `app/scripts/build_examples.py`. Nota escrita à mão
numa pasta `Exemplos`, com `tipo: exemplos-de-pedidos`, entra na busca.

Memória de tarefas: `app/memory/recall.json` (fora do git). Apagar o arquivo faz o app esquecer os caminhos.

Modelo da plataforma: `qwen3.5:4b-q4_K_M` (3,6 GB na placa). Mais leve, com menos acerto:
`chat.platform_model: "ollama:qwen3.5:2b-q4_K_M"` (1,8 GB). Reabrir o app depois de trocar. Em outro
computador: `ollama pull qwen3.5:4b-q4_K_M`.

Voltar a "Agentes da plataforma" pela API paga: `chat.platform_model: ""` no `config.yaml`.
No modo plataforma o modelo local também entende a continuação da conversa, mesmo com o ajudante desligado.

Medir o modo local, sem gasto e sem agir no computador:

```powershell
.venv\Scripts\python.exe -X utf8 app\scripts\eval_local_brain.py --model qwen3.5:4b-q4_K_M --repeat
```

## Ajudante local

**Desligado** desde 2026-12-25 (ver `relatorio.md`). Para religar: `local_helper.enabled: true` no
`config.yaml` e reabrir o app.

Instalado neste computador: Ollama 0.40.26 e `qwen3.5:2b-q4_K_M` (identificador `1e2d21a4f03a`).
O instalador do Ollama o coloca para iniciar com o Windows; dá para desligar isso no Gerenciador de
Tarefas, aba "Aplicativos de inicialização". Em "Agentes da plataforma" o app
precisa do Ollama e o liga sozinho (`app/core/ollama_server.py`); instalado fora de
`%LOCALAPPDATA%\Programs\Ollama`, ele precisa estar no PATH.

Em outro computador:

1. Instalar o Ollama para Windows (ollama.com; cerca de 2 GB).
2. Baixar a tag exata (cerca de 1,9 GB, Apache 2.0):

```powershell
ollama pull qwen3.5:2b-q4_K_M
```

Medir de novo (nenhum dos três gasta API; `eval_followup.py --remote only|fallback` gasta):

```powershell
.venv\Scripts\python.exe -X utf8 app\scripts\eval_followup.py
```

```powershell
.venv\Scripts\python.exe -X utf8 app\scripts\eval_knowledge_retrieval.py --ajudante
```

```powershell
.venv\Scripts\python.exe -X utf8 app\scripts\eval_requests.py --arm c --output app\reports\regua-c
```

No `config.yaml`, `local_helper.roles` escolhe o que o ajudante faz: `continuacao` e `ordenacao`
(fora da lista, piorou a busca).

## Limites do ajudante

Contexto de 4.096 tokens, saída de 128 (ordenação) ou 320 (continuação), 8 s por chamada, uma por
vez, descarregado após 2 min parado, não carrega com menos de 2,5 GB de RAM livre. A carga roda à
parte (até 180 s) e o pedido espera no máximo 5 s por ela. Resposta fora do
formato é descartada. Na continuação, o app ainda confere o conteúdo e, na dúvida, usa o modelo
principal. Não roda com modelos bloqueados nem em modo offline sem `privacy.allow_local_models`.

## Memória da fala e do numpy

`CT2_USE_MKL=0` e `OPENBLAS_NUM_THREADS=4` são definidos pelo app só se ainda não existirem. Para voltar
ao comportamento anterior, crie as variáveis de ambiente `CT2_USE_MKL=1` e `OPENBLAS_NUM_THREADS=16` e
reabra o app.

## Desligar

| O quê | Como |
|---|---|
| Ajudante local inteiro | `local_helper.enabled: false` no `config.yaml`, e reabrir o app. |
| Só a continuação | Tirar `continuacao` de `local_helper.roles`. |
| Ollama | Fechar pelo ícone da bandeja; desinstalar em "Aplicativos instalados". |
| Modelo (1,9 GB) | `ollama rm qwen3.5:2b-q4_K_M` |
| Notas de casos | Apagar as pastas `vault/**/Casos/`. A busca volta ao que era. |
| Geração em etapas | Não há chave. Reverter `artifact_planner.py` e `project_planner.py` (abaixo). |

## Voltar atrás

Antes da sessão foi criada a referência local `refs/backup/pre-sessao-2026-12-24`, com a árvore
inteira, inclusive arquivos ainda não versionados. Ela não foi enviada ao GitHub.

Ver o que mudou em um arquivo:

```powershell
git diff refs/backup/pre-sessao-2026-12-24 -- app/core/goal.py
```

Voltar um arquivo ao estado de antes da sessão (descarta o que foi feito nele):

```powershell
git restore --source=refs/backup/pre-sessao-2026-12-24 --worktree -- app/core/goal.py
```

Arquivos criados nesta sessão não estão na referência: apague-os. São `app/agents/project_planner.py`,
`app/core/local_helper.py`, `app/scripts/build_corpus.py`, `app/scripts/corpus/`,
`app/scripts/eval_followup.py`, `app/tests/fixtures/followup_ptbr.json`,
`app/tests/test_local_helper.py`, `app/tests/test_staged_projects.py`,
`ui/src/components/agents/ColorPicker.tsx`, `ui/src/lib/radioKeys.ts`, `docs/corpus-inventory.*`,
`docs/entrega-2026-12-24/` e `vault/**/Casos/`.

Um mascote salvo com peças novas deixa de ser reconhecido se o código dos mascotes for revertido:
escolha outro antes.

Depois de reverter algo em `ui/src`, recompile (`npm run build` em `ui/`) e reabra o app.
