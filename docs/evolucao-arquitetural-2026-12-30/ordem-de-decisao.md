# Ordem de decisão de um pedido

Quem decide, e em que ordem, para onde vai uma fala. Descreve o código de 02/01/2027 no modo local; a fonte é o próprio
código (`desktop/controller.py::_run_inner`). A primeira camada que responde vence.

## 1. Respostas do próprio app, sem modelo

1. Recusa de projeto incompleto (`core/goal.py::project_preflight`).
2. Retomada de tarefa interrompida e comandos `/claude`, `/codex`, `/planilha-documento`.
3. Contagem de tarefas (`core/task_stats.py`) e consultas ao diário (`core/journal.py`).

## 2. O que a fala já diz sozinha

4. Plano pronto (`core/quick_routes.py::direct_plan`): trocar texto no Bloco de Notas, abrir a fonte citada, abrir
   programa, site ou leitura literal.
5. Alvo nativo já aberto (`core/chat_targets.py::resolve_native`).

## 3. A fala dentro da conversa (`core/followup.py::resolve`)

6. Cancelar, papo curto, desfazer, confirmação velha, resposta a uma pergunta pendente.
7. Referente, revisão ou caminho que o código resolve sem modelo.
8. Complemento que só diz onde ("na pasta X", "Este Computador") depois de resposta em texto: conversa.
9. Com algo aberto, o modelo diz se a fala continua nele. Saída inválida nunca vira ação nova.

## 4. Planos que não pedem escolha de agente

10. Plano externo, `/ide`, plano direto, alvo nativo, retomada, desfazer, inventário, leitura retomável, documento,
    fluxo aprovado no Lab, cofre, alvo existente, continuação no alvo, fluxo aprendido, repetição lembrada.
11. Atalho sem modelo (abrir, pesquisar) e perfil aplicado no Lab.
12. Com API ou MCP marcados, um pedido de ação recebe um plano deles.

## 5. Quem atende (`core/local_helper.py::route`)

13. Complemento sem verbo: conversa.
14. O agente: pedidos parecidos que deram certo (`core/recall.py`); quando são quase iguais e concordam, sem modelo.
15. "É ordem?": pergunta não muda nada no computador.
16. Pergunta sobre fato público que muda (preço, cargo, placar): Web, só lendo. Nunca quando a pergunta aponta para algo
    dito antes ("qual é o maior deles?") e nenhum pedido recente foi à Web.
17. Pedido com mais de uma tarefa: dividido, e cada parte tem de ser copiada da fala.

## 6. Depois da escolha

18. Política e risco em código (`core/action_policy.py::authorize`), em toda ação, qualquer que seja a camada que planejou.
19. Prova do efeito (`core/verification.py::classify`): conferido, incerto ou falhou.

## Reaproveitamento de caminhos aprendidos

- Só pedidos que deram certo servem de norte; o que falhou não ensina rota.
- Repetir sem modelo exige o mesmo pedido, nunca falhado, e ações seguras (`core/recall.py`, `core/learned_plans.py`).
- Conteúdo gerado só é repetido quando veio de um modelo escolhido pela pessoa.

## Ordens que valem entre conversas

Falas com "nunca", "jamais", "a partir de agora", "de agora em diante" ou "daqui pra frente" que citam um arquivo ou
pasta são relidas antes de mover, apagar ou escrever (`core/session.py::lasting_orders`,
`core/automation.py`). Outras formas de dizer o mesmo não são reconhecidas.

## O que continua imperfeito

- "Tem como você organizar…?" e "Dá pra criar…?" são lidos como ordem pelo 4B (2 das 47 rotas medidas). Outras redações
  do classificador mediram pior; a confirmação antes de apagar continua valendo.
