# Primeiro ciclo de responsividade do chat

O primeiro incremento encaminha comentários independentes à conversa e mede
o tempo entre a admissão da tarefa e o primeiro texto enviado à interface.
O responsável pela implementação e validação deste incremento é o Codex.

## Comportamento entregue

Com a conversa habilitada, um comentário sem alvo aberto, referência contextual
ou pergunta pendente segue diretamente ao chat. A conversa recebe autorização
somente para responder. Comandos, retomadas, confirmações e referências seguem
os caminhos existentes. Voz e simulação conservam o resolvedor existente.

`chat.direct_comments: false` restaura o caminho de interpretação anterior.
Esse é o mecanismo de reversão caso o piloto registre encaminhamento incorreto.

O histórico e o ledger recebem `phases_ms.first_answer_ms`. O valor inclui a fila
e mede o primeiro evento de resposta emitido pelo backend. Ausência de resposta
fica como `null`. Trechos vazios, eventos de progresso e execuções antigas não
marcam essa medida. O campo não mede o desenho do texto no navegador.

O relatório `app/scripts/latency_report.py` apresenta p50 e p95 desse campo
quando há amostras. Históricos antigos continuam aceitos.

## Comparação determinística inicial

Cliente do resolvedor simulado, mesma resposta e sessão nova em ambos os braços.

| Entrada | Chamadas ao resolvedor anteriores | Chamadas com a candidata |
| --- | ---: | ---: |
| estou cansado hoje | 1 | 0 |
| meu dia foi corrido | 1 | 0 |
| tenho interesse em fotografia | 1 | 0 |
| gosto de música instrumental | 1 | 0 |

Nos dois braços, as quatro entradas resultaram em conversa sem alvo de execução.
A chamada que produz a resposta do chat continua necessária. O teste de entrada
do Controller confirma que o comentário chega à conversa sem chamar o resolvedor,
o Maestro ou o executor. O ganho demonstrado por esse ensaio é a remoção de uma
chamada intermediária nos comentários elegíveis. A comparação posterior com
modelo real e captura da interface está em
[Medição do chat](chat-medicao-2026-12-17.md).

## Validação do incremento

O gate completo passou na cópia fora do OneDrive, com `CODE_READY=True`
e `MAIN_READY=True`. Executou 1.791 testes Python, com dois pulados pelas
condições já existentes de Excel opcional e privilégio de link simbólico.
Após acrescentar os dois últimos cenários de regressão, os 37 testes focados
de chat, encaminhamento, relatório e relógio passaram na versão final.
Smoke, cofre, contrato da interface e carimbo do build também passaram.

## Sequência de desenvolvimento

| Marco | Dependência | Responsável | Evidência de encerramento |
| --- | --- | --- | --- |
| Primeiro incremento | Contratos atuais do chat e do resolvedor | Codex | Testes de encaminhamento e de telemetria, comparação local e gate do código |
| Piloto de responsividade | Primeiro incremento e orçamento reconciliado | Execução técnica pelo Codex, sessão de uso com o usuário | Mediana e p95 por família, chamadas por pedido, qualidade e intervenções nos dois braços |
| Encaminhamento direto a capacidades | Resultado do piloto e contratos de ferramentas | A definir | Comparação de tarefa concluída, custo e tempo, com as mesmas permissões e verificadores |
| Consolidação dos papéis | Encaminhamento direto qualificado | A definir | Ganho repetido em tarefas novas, recuperação e cancelamento preservados |

A candidata deve ser revertida se comentários gerarem efeitos não pedidos ou
se referências e esclarecimentos perderem contexto. A consolidação depende de
evidência de qualidade e custo por tarefa concluída. A matriz automatizada já
mediu o texto desenhado e o encerramento após cancelamento. O piloto acompanhado
ainda precisa validar a utilidade do primeiro trecho e a experiência percebida.
