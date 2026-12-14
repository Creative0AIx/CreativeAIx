# Estabilização e baseline — 14/12/2026

Base: `f28db1a` (`desenvolvimento`, igual a `origin/desenvolvimento`, árvore limpa no início). Etapa 1 da missão
"Frontier Harness Engineering": nenhuma funcionalidade nova, só causa raiz, gate hermético e baseline.

## 1. Falhas da CI (job `check`, commits `db4edaa` e `f28db1a`)

O job `ui` passa; o `check` falha no smoke com 43/46 em "Obsidian como fonte de TODOS os agentes":

| Verificação | Resultado na CI |
| --- | --- |
| `cerebro: regras e falhas conhecidas do agente` | FAIL |
| `cerebro: registra as notas consultadas` | FAIL |
| `licoes aprendidas recuperadas pelo pedido` | FAIL |

**Causa raiz.** `BrainStore._roots_plain()` exige `_plain_source(personal)`. `_plain_source` devolve `False` quando um
**ancestral** do caminho não existe (só o próprio nó pode faltar). Na CI, e em qualquer instalação nova, a camada
pessoal padrão `Documentos/AI Farm Agent/Cérebro` ainda não existe: `AI Farm Agent` falta, `_roots_plain()` é falso e
**todo** `read_memory` devolve vazio. Os agentes ficavam sem regras, sem fontes e sem lições de fábrica. Na máquina de
desenvolvimento a pasta existe, por isso o smoke passava localmente.

Isso não era só um problema de teste: um usuário novo, antes da primeira gravação pessoal, recebia o Segundo Cérebro
vazio.

**Por que não reproduzia.** O smoke usa `get_brain()`, que lia a camada pessoal **real** de quem roda o gate (85
arquivos nesta máquina). O resultado dependia dos dados pessoais do desenvolvedor.

## 2. Correções

| Arquivo | Mudança | Por quê |
| --- | --- | --- |
| `core/brain_store.py` | `_absent_below_plain()`: camada pessoal inexistente é aceita se o ancestral mais profundo que existe estiver limpo | Instalação nova lê o vault de fábrica. A semântica global de `_plain_source` (cerca de 30 chamadores, alguns em destinos de escrita) não mudou |
| `core/config.py` | `CREATIVE_AIX_BRAIN_PERSONAL` sobrepõe `brain.personal_path` | Permite isolar a camada pessoal sem tocar em `Documentos` |
| `scripts/check_release.py` | O gate aponta a camada pessoal para `test_tmp/perfil-novo/AI Farm Agent/Cérebro` (inexistente) | O gate é hermético e reproduz a condição da CI em qualquer máquina, sem ler nem gravar notas pessoais |
| `scripts/check_release.py` | Verificação `python_version` (3.11) | Uma rodada com Python 3.14 falhou por ambiente e parecia defeito de código |
| `scripts/check_release.py` | A anotação da CI começa pelas linhas FAIL | O corte em 3.500 caracteres descartava justamente o motivo da falha |
| `tests/test_brain_store.py` | 3 testes novos (ver abaixo) | Regressão da causa raiz e do caso de segurança |

A segurança foi preservada. Se a pasta ausente surgir depois como junção, `_roots_plain()` volta a ser falso,
`read_memory` devolve vazio e `reading_batch()` recusa o lote (`test_missing_layer_replaced_by_junction_after_start_is_refused`).
Nenhum teste existente foi alterado ou afrouxado.

### Prova antes/depois

| Condição | Resultado |
| --- | --- |
| `f28db1a` + ambiente hermético (sem a correção), smoke | **3 FAIL** idênticos aos da CI |
| Testes novos sobre o código antigo | 2 FAIL (como esperado) |
| Árvore corrigida, `check_release.py --code-only` (Python 3.11.9) | `CODE_READY True`, `MAIN_READY False` |

## 3. Baseline reproduzível (14/12/2026)

Comando: `.venv\Scripts\python.exe app/scripts/check_release.py --code-only`.

| Verificação | Resultado |
| --- | --- |
| python_version | 3.11.9 aprovado |
| dependencies / compile | aprovados |
| regressions | 1.496 testes aprovados (256 s) |
| smoke | aprovado (19 s) |
| vault, ui_build, ui_contract, whitespace | aprovados |
| `environment_unproven` | 3 classes exigem PowerShell 7.4+ (`pwsh`), ausente nesta máquina; na CI ele existe |
| `test_tmp_leftovers` | 20 entradas deixadas pelos testes (vazamento visível, já existente; a investigar) |
| `source_unchanged` / segredos suspeitos | verdadeiro / nenhum |

**CODE_READY True** vale para esta árvore local. **MAIN_READY False**, porque as provas com `pwsh` não rodaram aqui.
**PRODUCTION_READY False.** A CI remota só confirma depois do push.

## 4. Auditoria de `db4edaa..f28db1a`

Um commit com 363 arquivos e +39.366 linhas, das quais ~31.800 em `docs/research`. Código: 42 arquivos novos e 48
modificados em `app/` e `ui/src`.

| Área | Achado | Gravidade |
| --- | --- | --- |
| Segundo Cérebro | Instalação nova lia o vault vazio (causa raiz acima) | **Alta, corrigida** |
| Gate | Smoke dependia da camada pessoal real do desenvolvedor | **Alta, corrigida** |
| `brain.finish` | Sucesso sem objetivo comprovado vai para `Observadas`, não `Sucesso`; `record_outcome` só ensina com prova | Correto, preservar |
| Retenção | `prune_executions` move para `pessoal/.cerebro/arquivo` sem limite; aqui já ocupa 4,6 MB | Média: o arquivo cresce sem teto |
| `_append` | Passou a ler e regravar a nota inteira a cada linha do diário | Baixa: custo O(n) por execução |
| `BrainStore.__init__` | `Path(personal).resolve()` segue uma junção que já exista na construção | Média, anterior a esta etapa; registrado, não alterado |
| Repositório | `AGENTS.md` e `CLAUDE.md` estão no `.gitignore` (linhas 114–115): o guia de agentes não é versionado | Média: CI e clones não têm o guia |
| Processo | Commit único de 39 mil linhas impede revisão e bisect | Média |
| Workflows | `learned_workflows`/`native_workflows` expiram por TTL (`expires_at`), com versão e invalidação | Base para a etapa 2 |

## 5. Capacidades invariantes (não podem regredir em nenhuma etapa)

1. Toda ação com efeito passa por `plan_validator`, `action_policy`, `action_risk` e a porta de efeitos; nenhum
   caminho novo (workflow aprendido, composição, RSI) contorna isso.
2. Intenção e decisão de efeitos sensíveis gravadas com `fsync` antes de liberar; falha de gravação bloqueia.
3. Texto de páginas, arquivos, notas e saídas de ferramentas é dado. Markdown nunca vira comando executável sem
   validação em código.
4. Camada de fábrica (`vault/`) imutável pelo app; escrita só na camada pessoal; links e junções recusados.
5. Sucesso só ensina (planos, workflows, referências) com objetivo comprovado; simulação nunca ensina.
6. Consentimento separado para ler um arquivo e para transmiti-lo a um provedor externo (`file_egress`).
7. Contratos públicos: RPCs e eventos do Bridge (`bridge_contract.txt`), `contract.gen.ts`, tokens; `ui/dist` carimbado.
8. Avaliadores, holdouts, políticas, orçamento e autoridades ficam fora do espaço de mutação do RSI.
9. O gate não lê nem grava dados pessoais e não faz chamadas pagas.
10. Windows e Python 3.11 como ambiente revisado; Job Objects não são tratados como sandbox.

## 6. Tracker (`MASTER_EXECUTION_TRACKER.md`)

Estado atual: 1.236 requisitos (83 VERIFIED, 6,7%). Análise de `requirements.json`:

- 23 grupos de texto idêntico (47 linhas) e 8 pares quase idênticos (Jaccard ≥ 0,8). Exemplos: `M-02-002`/`CE-0013`
  (URL do toolkit) e `M-09-013`/`CE-0403`/`CE-0749` ("Cancelamento.").
- Muitos itens CE (668, extraídos linha a linha do prompt de 10/12) são fragmentos sem contexto ("Valide:", URLs) e não
  requisitos verificáveis.

**Consolidação proposta (não aplicada nesta etapa).** Um campo `canonical` liga cada duplicata ao requisito canônico.
As linhas, as obrigações e as evidências ficam intactas, e as contagens passam a usar só os canônicos. Fragmentos
recebem `kind: context` e saem do percentual. Isso exige mudar `master_tracker.py` e passar por revisão, porque altera
a métrica publicada.

## 7. Plano incremental (cada etapa: baseline → hipótese → candidata → testes → comparação → promoção/rollback)

| # | Incremento | Depende de | Critério de aceite definido antes |
| --- | --- | --- | --- |
| 1 | Push desta estabilização e CI verde | — | Job `check` verde no GitHub; as 3 classes `pwsh` rodam |
| 2 | Teto do arquivo de execuções e investigação dos 20 `test_tmp_leftovers` | 1 | Arquivo com limite e rotação; zero leftovers |
| 3 | Consolidação do tracker com `canonical` | 1 | Nenhuma obrigação ou evidência perdida (diff de IDs = 0) |
| 4 | Corpus rotulado de recuperação e comparação lexical, BM25, embeddings locais e híbrida | 1 | Precisão@k e latência medidas sobre o corpus congelado |
| 5 | Suíte de 30 a 50 tarefas reais com graders de estado final; pass@1 e pass^k | 1 | Graders calibrados antes de rodar; resultados primários preservados |
| 6 | Procedural Intelligence: pré e pós-condições, generalização de parâmetros e requalificação | 4, 5 | Ganho em reutilização sem aumento de falsos sucessos, contra a baseline 5 |
| 7 | Roteamento adaptativo (estratégia mínima suficiente) | 5, 6 | Menos chamadas externas por tarefa com a mesma taxa de sucesso verificado |
| 8 | Ablações (compilador, memória, workflows, RSI) | 5–7 | Efeito de cada componente com intervalo de confiança |

Chamadas pagas (etapas 5 a 8 com modelo real), instalações e push dependem de autorização explícita.
