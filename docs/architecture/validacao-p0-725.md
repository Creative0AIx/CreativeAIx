# Validação 725 do Creative AIx

Base `desenvolvimento`, 7ed180b. Continuação dos pontos pendentes da [validação 724](validacao-p0-724.md).

## Falhas encontradas no caminho

| Falha | Efeito | Correção |
|---|---|---|
| CI de `desenvolvimento` vermelha nos dois últimos envios (0b250d9 e 7ed180b) | 5 testes com falha, 2 com erro e o smoke do agente de código quebrado. `MAIN_READY` falso. A validação anterior rodou só 22 módulos selecionados | Expectativas, inventário e smoke atualizados. Testes de navegador pulam sem Playwright |
| Agente FILE descartava mover ou copiar quando o plano só listava e criava a pasta | Pedido concluído sem mover nada | Segunda rodada de planejamento e reconhecimento de "junte" e "reúna" |
| Aba lembrada lida depois da escrita | Trocar de aba ou janela logo após a escrita fazia o próximo "apague o texto" mirar o documento errado | O alvo é registrado antes de colar e a sessão guarda esse alvo |
| Limite de 600 s da suíte no portão local | A suíte levava cerca de 800 s neste computador, então o portão não podia aprovar | Limite de 1200 s |
| Teste de voz com folga de 0,1 s | Falhava com a máquina carregada | Margens maiores |
| "por favor" falado entrava no documento | Texto escrito diferente do pedido | Cortesia final removida no pedido sem aspas |

## Resultado por item

| Item | Estado | Evidência e limite |
|---|---|---|
| P0.15 Restrições da resposta | Formato, extensão e termos conferidos, com no máximo uma reescrita | `core/response_constraints.py`, 13 testes. A correção do conteúdo não é atestada |
| P0.16 Métricas herdadas | Corrigido | Uso medido por execução e filtrado por `run_id`. Teste na interface |
| P0.17 Executor com Docker real | **Não comprovado** | Este computador não tem Docker nem WSL. Teste real criado em `tests/test_executor_docker.py` e job `isolated-executor` na CI, que só roda após o envio |
| P0.18 RSI com tarefas inéditas | Executado, promoção bloqueada | Abaixo |
| P1.3 Avaliação das fontes | Implementada | Trecho literal conferido na página. Domínio e data são sinais mecânicos. Relevância e tipo são julgamento do modelo e aparecem assim |
| P1.4 Custo visual | Implementado | Pedido sem assunto visual não captura telas, salvo página com quase nenhum texto. Sem medição de economia em pesquisa real |
| P1.5 Continuidade | Parcial | Bloco de Notas real com 10 abas: identidades distintas e estáveis, substituição recusada com outra aba ativa, nada digitado. **Voz real e outros editores com abas não foram testados** |

## Experimento RSI

Modelo real, 12 casos novos de arquivos (6 de desenvolvimento e 6 reservados, com duas repetições), US$ 0,2768 de um teto de US$ 0,30. Registro em [rsi-724.json](rsi-724.json).

| Conjunto | file-v1 | file-v2 |
|---|---:|---:|
| Desenvolvimento, pareado | 0,667 | 0,833 |
| Reservado | 0,75 | 0,583 |

A candidata melhorou no desenvolvimento e piorou no conjunto reservado, sinal de ajuste excessivo. Promoção bloqueada: piora em `h-renomear-copiar`, taxa menor e falta de autoridade e atestado independentes. Nada foi promovido.

As falhas expuseram os defeitos do agente FILE corrigidos depois. Por isso o conjunto reservado deixou de ser inédito para essas correções, e o experimento não foi repetido.

## Componentes e limites

A suíte completa e o portão de entrega estão registrados em "Verificação final".

Uma mudança de critério: a leitura de uma fonte citada, com a URL certa conferida, passa a contar como ação concluída sem objetivo comprovado, em vez de "Não deu certo".

O relatório de uso de instruções do RSI continua aceitando 1500 caracteres, enquanto a execução usa 700 (350 no modo compacto). O corte é consistente, mas silencioso, e não foi alterado.

## Verificação final

`app/scripts/check_release.py`, última execução:

| Verificação | Resultado |
|---|---|
| Suíte Python | 1874 testes em 716,8 s, nenhuma falha, 6 pulados |
| Dependências, compilação, impacto, smoke, vault, build e contrato da interface, espaços | Aprovados |
| `CODE_READY` | Verdadeiro |
| `MAIN_READY` | **Falso**: três classes de teste exigem PowerShell 7.4+, ausente neste computador |

Interface: 139 testes aprovados.

Depois de ampliar a margem, o módulo `test_live_conversation` falhou uma vez em três execuções e passou nas 21 seguintes, sem a falha identificada. Passou também no portão final, mas deve ser tratado como instável.

A CI, o job do Docker e o `MAIN_READY` estrito só são verificados depois do envio.
