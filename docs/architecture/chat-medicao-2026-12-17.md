# Medição do chat e remoção da interpretação duplicada

## Resultado e decisão

A comparação automatizada terminou com **42/42 resultados esperados**, 21 em
cada versão. No comentário independente, remover a interpretação intermediária
reduziu a mediana até o primeiro texto visível de **2,2405 s para 0,8984 s**
(59,9%). As chamadas por pedido caíram de duas para uma. O custo médio desse
caso caiu de US$ 0,006248 para US$ 0,004662, cerca de 25,4%.

A etapa 2 fica limitada a esse encaminhamento já implementado. Perguntas que
já tinham atalho, referências, pendências, comandos, voz e tarefas com alvos
abertos conservam os caminhos existentes. Não houve redução de agentes nem
ampliação de permissões. `chat.direct_comments: false` restaura a interpretação
intermediária. Efeito não solicitado ou perda de contexto é motivo de reversão.

## Método

Mesma revisão local derivada de `bea522f`, mesmo modelo Anthropic
`claude-haiku-4-5-20251001`, três repetições por família e versão, ordem dos
braços alternada por repetição. A única diferença entre os braços é
`chat.direct_comments`. A correção de cancelamento descrita abaixo está nos
dois braços. O modelo é fixado pelo harness; o rótulo estático do seletor da
interface não representa esse override de avaliação.

O runner abre QtWebEngine, React, servidor local e Controller reais, em cópia
descartável com perfil e fontes sintéticas. Preenche o compositor e dispara o
evento DOM do botão de enviar. Não mede digitação nem o movimento físico do
mouse. Registra `performance.now()` no clique, observa dois frames do navegador,
exclui texto de botões e verifica que a resposta atual está desobstruída.

Um marcador de quatro pixels, com cor exclusiva por caso, confirma na captura
nativa que o compositor apresentou um frame posterior à chegada do texto.
Também se verifica contraste dos pixels na região do texto. Isso evita contar
o relógio da tarefa que ocupava aquela posição no frame anterior. A amostragem
é de 60 ms e o tempo de captura entra no valor registrado. Os PNGs do primeiro
frame e da entrega foram preservados.

**Primeiro texto não significa primeira informação substantiva.** Uma leitura
pode começar com “Vou”. O tempo de conclusão e o verificador de conteúdo são
medidos separadamente. A adequação do primeiro trecho será avaliada na sessão
com o usuário. As medidas são do Qt fora da tela, sem medição óptica do monitor.

## Comparação

Valores em segundos, formato **anterior → candidata**. Cada célula representa
três observações por braço. O p95 usa nearest rank e, com três amostras, equivale
ao maior valor observado. Não estima o p95 da população de usuários.

| Família | Primeiro texto, mediana | Primeiro texto, p95 amostral | Conclusão, mediana | Modelos/pedido | Ferramentas/pedido | Custo/pedido, US$ | Critérios atendidos |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Conversa simples | 2,241 → 0,898 | 2,668 → 0,917 | 4,931 → 4,025 | 2 → 1 | 0 → 0 | 0,006248 → 0,004662 | 3/3 → 3/3 |
| Continuidade | 1,009 → 0,918 | 1,049 → 0,922 | 1,464 → 1,349 | 1 → 1 | 0 → 0 | 0,002110 → 0,002104 | 3/3 → 3/3 |
| Leitura de arquivo | 2,399 → 2,353 | 2,512 → 2,600 | 3,658 → 3,700 | 2 → 2 | 1 → 1 | 0,006710 → 0,006745 | 3/3 → 3/3 |
| Criação de planilha | 0,383 → 0,365 | 0,475 → 0,430 | 1,300 → 1,405 | 1 → 1 | 2 → 2 | 0,001026 → 0,001036 | 3/3 → 3/3 |
| Tarefa composta | 1,842 → 1,852 | 1,858 → 1,857 | 2,073 → 2,005 | 0 → 0 | 23 → 23 | 0 → 0 | 3/3 → 3/3 |
| Esclarecimento | 0,284 → 0,277 | 0,289 → 0,319 | 0,284 → 0,277 | 0 → 0 | 0 → 0 | 0 → 0 | 3/3 → 3/3 |
| Cancelamento | 0,285 → 0,297 | 0,306 → 0,303 | 0,507 → 0,481 | 0 → 0 | 0 → 0 | 0 → 0 | 3/3 → 3/3 |

Do clique em **Parar** ao backend ocioso, as medianas foram **0,484 → 0,465 s**;
os p95 amostrais, **0,521 → 0,478 s**. O aviso de cancelamento aparece antes de
o encerramento terminar. Esses casos param no início da tarefa, antes dos
efeitos; não certificam interrupção de qualquer ferramenta externa em andamento.

Os 42 pedidos consumiram **33 chamadas de modelo**, **156 admissões/invocações
de ferramentas** e **US$ 0,091924** contabilizados. No braço anterior foram
18 chamadas e US$ 0,048280; na candidata, 15 e US$ 0,043644. Cada braço admitiu
78 ferramentas. A composição desta matriz produz economia total de 9,6%; isso
não projeta a economia para uma distribuição diferente de pedidos reais.

Variações nas rotas não alteradas não demonstram ganho causal. Cache do provedor,
comprimento variável das respostas e atividade do Windows afetam tempo e custo.
Não se modificou o prompt para melhorar respostas após observar esta matriz.

## Qualidade, chamadas e efeitos

Os verificadores foram calibrados com entregas corretas, incorretas e nomes
alternativos de arquivo. Conversa simples exige entrega e ausência de execução
fora do CHAT; não recebe uma nota semântica artificial. Continuidade exige
recuperar Cedro. Leitura exige o marcador da fonte. Planilhas são reabertas com
openpyxl para conferir contagens exatas e, na composição, as 22 linhas e as
22 pastas. Esclarecimento exige o evento correspondente. Cancelamento exige
estado terminal cancelado e ausência da entrega final.

Todos os critérios passaram em ambos os braços. A inspeção dos seis textos de
conversa pelo agente encontrou respostas pertinentes, sem alegação de efeitos
executados. Há excesso de sugestões e respostas longas em alguns casos. Isso
não substitui a avaliação de utilidade e tom pelo usuário ou por avaliador
independente. Não há evidência suficiente para afirmar qualidade geral de 100%.

Ferramentas contam admissões em `RunContext.execute_step` e invocações em
`ChatAgent.run_tool`. O despacho interno do AutomationEngine não é contado
novamente. A planilha tem duas etapas; a composição, 22 criações e uma planilha.
Chamadas de modelo são contadas nas entradas de inferência; o custo vem das
liquidações/reservas do diário. A contagem até o primeiro frame é um limite
superior amostrado. Confirmações de transmissão das fontes sintéticas são
registradas como `automated_approvals`; não são falhas de interpretação.

## Problema real encontrado e corrigido

Cancelar antes de a interface receber a primeira fase podia impedir a associação
do identificador da execução. O evento de conclusão era ignorado e o compositor
continuava ocupado. Agora uma fase nova pode associar o identificador à tarefa
cancelada que ainda aguarda encerramento, preservando o estado cancelado e
rejeitando identificadores antigos. A conclusão libera o compositor. O teste de
regressão cobre essa ordem de eventos, respostas tardias e o pedido seguinte.
A matriz verifica o cancelamento pelo botão real em seis repetições.

Nas capturas também aparecem frases iniciais pouco naturais, respostas extensas,
rolagem horizontal em caminhos longos e o indicador de fase conservando
“Executando” em uma tarefa já cancelada, apesar do aviso e do compositor liberado.
Esses achados de experiência ficam registrados para a sessão acompanhada;
os verificadores de resultado não os transformam em aprovação de usabilidade.

## Validação de engenharia

O gate completo terminou com **CODE_READY=True e MAIN_READY=True**, executando
1.800 testes Python, com dois pulados por Excel opcional e privilégio de link
simbólico. Passaram dependências, compilação, regressões, smoke, cofre, contrato,
carimbo da interface e whitespace. Também passaram **133 testes da interface**,
o build TypeScript/Vite e **9 testes do relay**.

A suíte completa rodou na cópia nativa fora do OneDrive. Uma execução focada
dentro do OneDrive havia falhado na publicação de planilha; essa falha não foi
ocultada como sucesso. A mesma regressão passou na suíte completa fora dele.
Os conteúdos distribuídos das duas cópias são iguais após normalizar CRLF/LF;
os dois digests e a comprovação dessa equivalência foram preservados em
`source-equivalence.json`. O digest bruto do gate corresponde à cópia validada.

O relatório de release continua com `production_ready=false`; a aprovação do
código não encerra as validações de produto e de uso humano.

## Orçamento e evidência

A coleta final custou **US$ 0,091924**. Incluindo calibração, tentativas incompletas
e rodadas descartadas, esta etapa custou **US$ 0,507367**. O teto interno anunciado
de US$ 0,50 foi ultrapassado em US$ 0,007367 durante a calibração; o limite do
usuário de US$ 10 foi preservado. As rodadas descartadas não entram na tabela.

O diário compartilhado registra US$ 5,756834 liquidados e US$ 0,247605 em duas
reservas antigas não liberadas, totalizando **US$ 6,004439**. As 315 entradas da
avaliação anterior de artefatos foram reconciliadas com esse diário, sem somar
o mesmo gasto duas vezes. Mantendo ainda US$ 1,50 de margem para custos
históricos fora dele, o total conservador fica abaixo de US$ 7,51. Os valores
são a contabilização da aplicação a partir do uso de tokens, não uma fatura
obtida no painel do provedor.

Resultados compactos versionáveis estão em
[`docs/research/chat-responsiveness-2026-12-17`](../research/chat-responsiveness-2026-12-17/summary.json).
O diretório contém tentativas, protocolo com hash do harness e resumo de custos.
Logs, planilhas, históricos e PNGs completos permanecem localmente em
`app/reports/evals/chat-click-matrix-20261217-native`. As tentativas de calibração
foram preservadas nos diretórios vizinhos. Não houve nova chamada paga depois
da coleta final.

## Uso acompanhado e próximo passo

A sessão com janela visível, clique do usuário, orçamento de US$ 0,15 e perguntas
de avaliação está preparada em [Sessão de uso real](sessao-uso-chat.md).
A sessão posterior teve três avaliações pelo usuário e a continuação dos casos
restantes operada pelo assistente, conforme
[Sessão de uso de 17/12/2026](chat-uso-real-2026-12-17.md). As opiniões humanas
dos casos 4–7 permanecem não informadas. O primeiro trecho útil, correções
espontâneas, qualidade percebida e situações fora da matriz ainda exigem essa
avaliação mais ampla.

A remoção da interpretação duplicada nos comentários elegíveis tem evidência
para continuar no piloto, com reversão por configuração. A próxima decisão é
validar a experiência acompanhada antes de ampliar o encaminhamento direto ou
reorganizar os agentes. Não há justificativa nesta medição para consolidar
agentes ou acrescentar outra camada de planejamento.
