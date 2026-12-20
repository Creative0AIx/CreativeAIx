# Sessão de uso do chat — 17/12/2026

## O que foi concluído

As sete famílias foram executadas na janela real do aplicativo. Os resultados
técnicos esperados passaram nos sete casos. O usuário avaliou os três primeiros
como adequados e pediu uma resposta de leitura mais completa. O usuário também
enviou a captura da planilha do quarto caso, sem informar sua nota de adequação.

A pedido de continuação, o assistente operou os casos 5–7 pela interface nativa.
As opiniões humanas dos casos 4–7 continuam **não informadas**. Dispensar o
diálogo não foi tratado como uma reprovação do usuário. A fonte bruta preserva
o resultado produzido pela versão anterior do coletor, que convertia fechamento
em `false`; o relatório revisado corrige essa interpretação com a proveniência
do operador, sem apagar os registros originais.

## Resultados observados antes das correções

Uma execução principal por família; os números não são percentis populacionais.
Tempos incluem a instrumentação da sessão. O encerramento considera também a
thread de resposta em segundo plano, não apenas o rótulo “Concluído” na tela.

| Caso | Primeiro texto nativo | Encerramento | Chamadas com uso contabilizado | Ferramentas admitidas | Resultado |
| --- | ---: | ---: | ---: | ---: | --- |
| Conversa simples | 1,355 s | 4,316 s | 1 | 0 | Adequado pelo usuário |
| Continuidade | 1,193 s | 1,545 s | 1 | 0 | Cedro recuperado; adequado pelo usuário |
| Leitura | 1,181 s | 6,001 s | 2 | 1 | Marcador presente; usuário pediu maior profundidade |
| Planilha | 0,930 s | **180,520 s** | 0 | 2 | Arquivo correto; espera indevida na resposta em segundo plano |
| Tarefa composta | 2,402 s | 2,402 s | 0 | 23 | 22 pastas e planilha conferidas |
| Esclarecimento | 0,638 s | 0,638 s | 0 | 0 | Pediu detalhes sem inventar uma execução |
| Cancelamento | 1,934 s | 1,934 s | 0 | 15 | Interrompeu durante a criação, sem planilha final |

O clique em **Parar (Esc)** encerrou o trabalho em **0,442 s**. O aviso e o
compositor liberado foram observados na interface. A tarefa já havia criado
15 pastas quando foi interrompida. Essas pastas são efeitos locais parciais
esperados e foram limitadas ao ambiente sintético descartável.

Na série principal de sete casos, o total foi de **quatro chamadas com uso contabilizado**, 41 admissões de
ferramentas e **US$ 0,016710**. Houve ainda uma admissão da função de resposta
que não chegou a produzir uso de API. Por isso, as cinco entradas nas funções
de inferência não são apresentadas como cinco chamadas cobradas.

## Falha encontrada na planilha

O conteúdo foi reaberto e conferido com openpyxl: cabeçalhos `Linhas` e
`Palavras`, valores `2` e `3`. A execução que o gerou durou **311 ms**.
Entretanto, a thread que tentava reformular a resposta podia pedir consentimento
de envio do conteúdo depois de a tarefa já ter terminado. A espera de
confirmação sobrevivia ao encerramento e durava até o timeout de 180 segundos.

Uma tentativa anterior também registrou **180,282 s**. Ambas foram preservadas.
A investigação inicial atribuiu a interrupção somente ao coletor; os registros
posteriores mostraram que existia também essa falha real de ciclo de vida.
Ela não foi descartada como ruído de medição nem confundida com o tempo de
criação da planilha.

Foram feitas duas correções de produto:

1. A planilha devolve as contagens já verificadas e responde diretamente, com
   singular/plural corretos: “Planilha criada e conferida: 2 linhas e 3 palavras.”
   Essa resposta dispensa a reformulação externa e o caminho bruto no texto.
2. Uma confirmação para de aguardar quando a execução termina, é cancelada ou
   muda. A confirmação antiga não pode aprovar uma nova execução nem limpar
   seu token ou diálogo. A ausência de autorização continua impedindo o efeito.

## Revalidação da correção

Seis novas execuções automatizadas passaram pelo Qt, React, servidor e Controller
reais, com teto de US$ 0,000001 para bloquear qualquer inferência inesperada.
Todas entregaram a planilha correta, sem admissões de modelo e sem custo:

| Medida | Resultado nas seis execuções |
| --- | ---: |
| Primeiro texto nativo, mediana | 0,351 s |
| Encerramento, mediana | **0,453 s** |
| Maior tempo de encerramento | 0,749 s |
| Chamadas de modelo | **0** |
| Custo adicional | **US$ 0** |

Essa revalidação é automatizada e fora da tela; não é uma segunda avaliação
humana nem permite atribuir uma redução percentual exata ao uso humano.
Ela demonstra que o caminho corrigido não fica aguardando o timeout.
Os 42 testes focados de documento, Controller, confirmação e voz passaram.
O gate completo posterior passou com **CODE_READY=True e MAIN_READY=True**:
1.805 testes Python executados, com dois pulados pelas condições existentes
de Excel opcional e criação de link simbólico. Dependências, compilação,
regressões, smoke, cofre, carimbo da interface, contrato e whitespace passaram.
As fontes da cópia nativa de validação e do workspace são iguais após normalizar
CRLF/LF, com os dois digests preservados nas evidências.

## Ajustes do coletor

- Captura envio por Enter e pelo botão, com identificação do modo usado.
- Marcador de frame afastado do canto da janela.
- Janela manual identificada como “Creative AIx — sessão de uso”.
- Opção de cancelar/fechar uma avaliação gera nota desconhecida, sem converter
  ausência de opinião em reprovação.
- Tentativas de chamada e chamadas com uso contabilizado ficam separadas.
- O resumo da sessão manual deixa de descrevê-la como uma matriz fora da tela
  com três repetições.

Os ajustes do coletor não corrigem retroativamente os tempos anteriores.
Os casos de esclarecimento e cancelamento da continuação foram efetivamente
enviados por Enter, e isso ficou registrado no arquivo de tentativas.

## Custos e proveniência

O diário compartilhado terminou com **US$ 5,773544 liquidados** e
**US$ 0,247605 em reservas antigas**, total de **US$ 6,021149**. Mantendo ainda
US$ 1,50 de margem para custos históricos fora dele, o total conservador fica
abaixo de US$ 7,53. O limite de US$ 10 foi preservado. A revalidação posterior
não adicionou chamadas nem custo ao diário.

Evidências locais:

- `app/reports/evals/chat-uso-real-01/`: avaliações reais dos três primeiros casos
  e tentativa anterior de planilha, incluindo a espera de 180 segundos.
- `app/reports/evals/chat-uso-real-01-retomada/`: planilha da captura e operação
  dos três casos finais, com históricos, capturas e declarações de intervenção.
- `app/reports/evals/chat-uso-real-01-consolidado/`: fontes brutas preservadas,
  tentativas revisadas com autoria da avaliação, planilhas e resumo da sessão.
- `app/reports/evals/chat-workbook-lifecycle-fix-20261217/`: seis provas da
  correção sem chamadas de modelo.

O pacote compacto versionável está em
[`docs/research/chat-live-session-2026-12-17`](../research/chat-live-session-2026-12-17/summary.json),
com dados brutos, dados revisados, orçamento, revalidação, gate e equivalência
das fontes.

## O que ainda depende de uso humano

Faltam as opiniões do usuário sobre os casos 4–7 e uma nova sessão com as
correções carregadas. A observação sobre profundidade da leitura permanece como
requisito de produto: o arquivo sintético desta matriz é pequeno demais para
validar análise de documentos ou pastas extensas. A próxima avaliação deve usar
fontes inéditas e critérios de compreensão fixados antes de alterar prompts.

A apresentação de arquivos também merece uniformização: a planilha de contagens
aparecia como um nome de arquivo e caminho; a tarefa composta entregou um cartão
com Abrir, Salvar cópia e Pré-visualizar. A aprovação técnica dos arquivos não
substitui a avaliação dessa diferença de experiência.
