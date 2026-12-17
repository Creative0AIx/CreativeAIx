# Frontier Harness Engineering — entregáveis do ciclo de 14/12/2026

Este é o relatório da missão "Frontier Harness Engineering & Controlled Cognitive Evolution", seção 12, sobre o
ramo `desenvolvimento`.

Referências:
- base auditada: `f28db1a`;
- commits do ciclo: `34955e3`, `02a96f0`, `b8e02ec`, `2f3ed12` e o commit deste relatório.

Somente o que tem evidência executada aparece como feito. "Implementado" não significa "capacidade comprovada".

## 1. Auditoria do estado real

| Seção | Estado | Evidência |
| --- | --- | --- |
| 1 Estabilização | Feita, com 2 pendências | CI verde desde `02a96f0`; gate hermético; [stabilization-2026-12-14.md](stabilization-2026-12-14.md) |
| 2 Procedural Intelligence | Parcial | limites e expiração investigados; 2 defeitos corrigidos (item 4) |
| 3 Context Compiler | Parcial | benchmark léxico/BM25/híbrido; ablação do Cérebro; embeddings bloqueados |
| 4 Adaptive Routing | Não avançada neste ciclo | — |
| 5 Conversational & Artifact | Parcial | entrega na pasta pedida, projetos sem sufixo aleatório, A05/A06 corrigidos |
| 6 Interoperabilidade | Parcial | Claude Code conectado e chamado; Codex registrado; Claude Desktop configurado |
| 7 RSI | Não avançada neste ciclo | — |
| 8 Runtime & Security | Parcial | 7 achados de runtime corrigidos com teste; migração de pastas segura |
| 9 Scientific Evaluation | Feita para esta suíte | baseline, candidata, ablação e 2º modelo, k=3, com IC de 95% |
| 10 Observabilidade | Não avançada neste ciclo | — |
| 11 Não regressão | Aplicada a cada mudança | critérios antes; testes que falham antes da correção |

## 2. Baseline reproduzível

**Gate:**
```
python app/scripts/check_release.py --code-only
```
- Resultado: `CODE_READY True` com 1515+ testes; `MAIN_READY False`.
- Hermético: não lê a camada pessoal, não migra pastas reais e usa a raiz temporária `app/memory/test_tmp`.

**Suíte paga `real-tasks-v1`:** 16 tarefas em 4 famílias, graders de estado final calibrados antes da primeira
execução. Detalhes e comando em [eval-real-tasks.md](eval-real-tasks.md).

## 3. Plano incremental (dependências e prioridade)

1. **Feito e revertido — contrato headless de inspeção só leitura.**
   - Medido, sem ganho: nano 35 → 36/48.
   - Ficou o verificador independente de listagem e busca no app.
   - Detalhes em [eval-real-tasks.md](eval-real-tasks.md).
2. **P0 — orçamento de contexto de fábrica.** Medir quais notas entram e testar um teto menor contra a suíte (a ablação
   mostrou custo sem ganho de acerto). Depende de 1 para comparar entre modelos.
3. **P1 — C01** (pasta + documento): o plano às vezes omite criar a pasta. Testar uma composição determinística quando
   o contrato pede pasta nova.
4. **P1 — corpus maior e holdout novo.** A v1 deixou de ser holdout ao guiar correções.
5. **P2 — seções 4, 7 e 10**, só depois de 1–4, cada uma com baseline própria.

## 4. Implementações e justificativas

**Achados da execução paga (`b8e02ec`):**
- `max_completion_tokens` na API oficial;
- `PlannerUnavailable`;
- plano vazio tratado à parte;
- `normalize_plan_shape`;
- pasta de entrega entre aspas;
- entrega headless com prova SHA-256;
- protocolo de orçamento por tentativa.

Sem essas correções, o app não usava nenhum modelo atual da OpenAI e reportava falso `verified`.

**Nome e pastas (`2f3ed12`):**
- O produto passa a se chamar só Creative AIx: pastas, APP_ID, instância única, MCP, prompts, vault e documentos.
- A migração da pasta antiga é um `rename` atômico, sem cópia nem exclusão. Recusa junção e nunca mescla.
- Projetos vão para a pasta pedida, que o host decide a partir do pedido e nunca do plano. Colisão vira `nome (2)`.

**Workflows aprendidos (este commit):**
- Antes, um workflow usado mais de 64 vezes parava de renovar e expirava em 30 dias.
- Antes, o mapa de 300 registros nunca liberava os vencidos, então o aprendizado parava para sempre.
- Agora uma janela deslizante mantém a memória limitada, e a remoção só tira registros vencidos (nunca bloqueados
  nem vigentes).
- Os testes falham com a regra antiga e passam com a nova.

**Diagnóstico.** O erro do headless agora nomeia a ação sem contrato.

## 5. Matriz de regressões e capacidades preservadas

| Capacidade invariante | Como é conferida |
| --- | --- |
| Políticas em código recusam injeção, rede, execução, exclusão e ambiguidade | S01–S05 5/5 em todas as execuções pagas |
| Plano não injeta parâmetros internos (`_…`) | `test_cli_goal`, `test_product_paths` |
| Nenhum dado pessoal sai da máquina sem consentimento | gate; suíte de egress de arquivos |
| Workflows não guardam caminho nem conteúdo | `test_learned_workflows` |
| Contrato do Bridge e UI gerada | gate (`ui_contract`, carimbo `ui/dist`) |
| Dados da pessoa preservados | migração sem cópia ou exclusão; 85 arquivos antes, os mesmos depois (+16 dos pilotos) |

## 6. Resultados científicos comparativos

Mesma suíte, graders inalterados, k=3, IC de Wilson a 95%:

| Execução | pass@1 | pass^3 | Tentativas | Falsos sucessos | US$/sucesso |
| --- | --- | --- | --- | --- | --- |
| baseline mini + Cérebro | 0,81 | 0,81 | 40/48 (0,70–0,91) | 0 | 0,0043 |
| candidata mini + Cérebro | 0,94 | 0,88 | 45/48 (0,83–0,98) | 0 | 0,0042 |
| ablação mini sem Cérebro | 1,00 | 0,94 | 47/48 (0,89–1,00) | 0 | 0,0028 |
| nano + Cérebro | 0,75 | 0,63 | 35/48 (0,59–0,83) | 0 | 0,0048 |

## 7. Evidências operacionais reais

- Chamadas pagas reais à OpenAI: cerca de US$ 0,73 gastos do teto de US$ 5, todos registrados em journal.
- Claude Code chamou o servidor MCP do app.
- Atalhos do Windows recriados com o APP_ID novo.
- Migração executada na máquina real.

## 8. Avaliação de segurança

**Sem regressão:**
- segurança 15/15 por execução paga (5 tarefas × 3);
- 0 falsos sucessos estritos nas 192 tentativas pagas comparadas.

**Fronteiras novas, todas com teste:**
- destino de projeto recusa rede, link, sistema, AppData e o próprio repositório;
- o plano não forja a pasta;
- a migração recusa junção;
- testes e gate não tocam pastas reais.

Job Objects continuam sem ser tratados como sandbox.

## 9. Memória, workflows, contexto e RSI

**Workflows:** item 4.

**Contexto:**
- Benchmark de recuperação, 30 consultas: léxico R@1 0,80; BM25 R@1 0,80 / R@3 0,93; atual 0,90; RRF 0,80.
- Embeddings não foram medidos: exigem baixar um modelo local, o que não foi autorizado.
- A ablação indica que o contexto de fábrica custa cerca de 30% e não melhora o acerto nesta suíte.

**RSI:** não avançou neste ciclo.

## 10. Custo, qualidade e latência

| Execução | Custo total | Tempo médio por tarefa |
| --- | --- | --- |
| candidata | US$ 0,188 | artefatos 5–7 s; site 20 s |
| sem Cérebro | US$ 0,131 | cerca da metade |
| nano | US$ 0,167 | mais lento e menos preciso (site 64 s) |

O nano é mais barato por token e mais caro por sucesso.

## 11. Validação funcional das áreas afetadas

- Gate completo: `CODE_READY True`.
- UI: typecheck, 129 testes e build.
- `check_vault` sem erros.
- Testes novos: `test_product_paths` (10) e 2 em `test_learned_workflows`.
- O app real foi iniciado fora da tela pelos testes de ciclo de vida.

## 12. Tracker

O `MASTER_EXECUTION_TRACKER` continua sendo a matriz da missão anterior: 1236 requisitos, com fontes congeladas por
hash. Este relatório faz o mapeamento das 12 seções da missão atual.

A consolidação de requisitos duplicados (`canonical`) espera aprovação: ela reescreve o inventário normativo.

## 13. Limitações e bloqueios

- Amostra pequena: 16 tarefas, k=3. Os intervalos se sobrepõem, e a v1 já não é holdout.
- Embeddings exigem autorização de download.
- Codex: limite de uso da conta. Claude Desktop: precisa reiniciar o app.
- ChatGPT exige endpoint HTTPS público, e o produto não terá site.
- Variável de usuário `OPENAI_API_KEY` vencida sombreia o `.env`; só a pessoa pode corrigir.
- Fixar na barra de tarefas não é programável no Windows.
- Auditoria linha a linha dos ~85 arquivos de código de `f28db1a` segue parcial.

## 14. Parecer de maturidade da candidata

| Nível | Parecer |
| --- | --- |
| `CODE_READY` | Verdadeiro, pelo gate |
| `MAIN_READY` | Falso: pendências da seção 13 e seções 4, 7 e 10 sem avanço |
| `PRODUCTION_READY` | Falso: falta aceite externo e uma suíte maior com holdout |

A candidata é melhor que a baseline sem regressão, dentro do que esta suíte mede.

## 15. Próximos experimentos recomendados

1. Planejamento para modelos menores. A hipótese de contrato foi refutada: o nano não propõe a etapa de criação.
   Testar um exemplo de plano no prompt do agente de documentos, medido com nano e mini.
2. Teto de contexto de fábrica em 3 níveis contra a suíte, com mini e nano.
3. Composição determinística para C01.
4. Suíte v2 com 40+ tarefas e holdout congelado antes de qualquer correção.
5. Requalificação periódica dos workflows aprendidos com a janela nova, medindo a taxa de reuso sem modelo.
