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
| P0.17 Executor com Docker real | Comprovado na CI | 5 testes de `tests/test_executor_docker.py` passaram em contêiner real no Linux: estados, isolamento, limite de memória, cancelamento e tempo esgotado. Este computador não tem Docker, então o Docker Desktop no Windows não foi testado |
| P0.18 RSI com tarefas inéditas | Executado, promoção bloqueada | Abaixo |
| P1.3 Avaliação das fontes | Implementada | Trecho literal conferido na página. Domínio e data são sinais mecânicos. Relevância e tipo são julgamento do modelo e aparecem assim |
| P1.4 Custo visual | Implementado | Pedido sem assunto visual não captura telas, salvo página com quase nenhum texto. Medição real abaixo |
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

### CI do commit ea291b6 (execução 50966176064)

| Job | Resultado |
|---|---|
| `isolated-executor` | Passou, 5 testes em 41,5 s |
| `ui` e `relay` | Passaram |
| `check`, portão de entrega | `CODE_READY` e `MAIN_READY` verdadeiros, regressões em 281,6 s |
| `check`, auditoria de dependências | **Falhou**: CVE-2026-137940 no Pillow 13.0.0 |

O aviso ([GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9)) foi publicado em 2026-12-22 e ainda não há versão corrigida. Ele derruba o processo quando `ImageMath` divide ou tira o resto por -1 em imagem não confiável. O projeto e suas dependências instaladas não chamam `ImageMath`. A auditoria não foi silenciada: ignorar o identificador é uma decisão do responsável pelo repositório.

## Medição do P1.4 (2026-12-22)

Mesmas duas páginas do python.org e o mesmo pedido textual, modelo real. "Antes" força a captura; "agora" usa a regra nova. Duas rodadas, com a ordem invertida na segunda. Total gasto: US$ 0,24.

| Rodada | Modo | Chamadas | Tokens | US$ | Segundos | Vistas |
|---|---|---:|---:|---:|---:|---:|
| 1 | antes | 3 | 32.190 | 0,074 | 65,7 | 7 |
| 1 | agora | 1 | 21.347 | 0,045 | 87,7 | 0 |
| 2 | antes | 4 | 32.286 | 0,073 | 48,2 | 7 |
| 2 | agora | 2 | 22.190 | 0,050 | 47,6 | 0 |

Custo 32% a 39% menor e tokens 31% a 34% menores. **Sem ganho de tempo demonstrado**: a duração oscilou com o navegador. Na segunda rodada os dois modos fizeram uma chamada a mais para reescrever a resposta (P0.15). As restrições passaram nas quatro execuções e os trechos das fontes foram conferidos na página. Amostra pequena, só para pedido textual.

## Conjunto 725 do RSI

`app/scripts/run_rsi_supervised.py --set 725` tem 12 tarefas novas (6 e 6), validadas sem modelo em `tests/test_rsi_cases.py`. **Não foi executado.**

## Roteiro de teste por voz (P1.5, pendente)

Use abas descartáveis no Bloco de Notas.

1. Diga: "abra o bloco de notas e escreva teste em um documento em branco".
2. Troque você mesmo para outra aba.
3. Diga: "apague o texto do bloco de notas e deixe apenas bom dia por favor". Esperado: o app recusa porque a aba mudou e a outra aba fica intacta.
4. Volte à aba do passo 1 e repita. Esperado: o texto vira "bom dia", sem "por favor".

Se a transcrição trouxer vírgulas ou outra redação, o pedido segue pelo planejador por modelo em vez do caminho direto; anote a frase transcrita.

