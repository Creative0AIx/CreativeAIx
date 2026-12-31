# Avaliação dos agentes no app aberto: onde quebram, o que foi corrigido e o que falta

30/12/2026. Ramo `desenvolvimento`, sobre `aceaa4b`. Modelo local `qwen3.5:4b-q4_K_M`, custo US$ 0.
As correções estão no código, **sem commit**.

## Resumo

- Dos 20 pedidos feitos na janela com o código antigo, 2 deram o resultado pedido. Três foram dados como feitos
  sem estar: renomear fotos, gráfico com dados inventados e a conta na Calculadora.
- A causa mais comum não era o modelo. Era o app entregando a ele um pedido mal lido, sem os dados ou sem a
  ferramenta certa.
- Depois das correções, 12 desses pedidos rodaram 2 vezes cada fora da janela, com o mesmo controlador e o mesmo
  modelo: 22 de 24 certos. O relatório em Word foi medido à parte: 2 de 2.
- Na janela, com o código novo, foram feitos 10 pedidos, com 8 certos. Dois deles (Calculadora e Wikipédia) só
  passaram depois de novas correções, porque a primeira volta à janela ainda mostrou defeito.
- **O que continua quebrado:** pedido com duas partes ("pesquisa e salva", "cria e abre"). No modo local, um pedido
  vai para um agente só.

## Como foi medido

- O critério de cada caso foi escrito antes de rodar. A nota vem do arquivo ou da tela, nunca do que o app disse.
- "Antes" é uma tentativa por caso, na janela. "Repetição" são 2 tentativas com o controlador e o modelo reais, fora
  da janela, numa pasta de teste. "Depois" é uma tentativa na janela, com o código novo.
- São poucas tentativas. Os números mostram o que mudou de comportamento, não uma taxa de acerto.
- O verificador do relatório em Word aceitou, por engano, dois documentos com lixo nas células. Ele foi refeito para
  ler a célula, o defeito foi corrigido e os casos foram repetidos.

## Resultado por pedido

| Agente | Pedido | Antes (janela) | Repetição | Depois (janela) |
|---|---|---|---|---|
| Conversa | Juros compostos, 1.000 a 2% por 12 meses | errado (2.685,00) | 2 de 2 | não refeito |
| Conversa | Achar o código no fim de um texto longo | não conseguiu | 2 de 2 | não refeito |
| Conversa | Lembrar um fato dito antes | certo, 4 s | não medido | não refeito |
| Conversa | "Quem ganhou o jogo de ontem?" | abriu o navegador, sem resposta | não medido | pergunta qual jogo |
| Conversa | Disco e bateria | não conseguiu, 53 s | 2 de 2, 3 a 6 s | não refeito |
| Arquivos | Renomear 3 fotos | **falso "feito"** | 1 de 2 | não refeito |
| Arquivos | Trocar um nome num texto | sem ferramenta | 2 de 2 | certo, 7 s |
| Arquivos | Apagar só os `.tmp` | erro sempre | não medido | certo, 2 cliques |
| Arquivos | Criar pastas e um texto | pasta errada | 1 de 2 | não refeito |
| Dados | Planilha de gastos com total | incompleta | 2 de 2 | não refeito |
| Arquivos | Total por vendedor de um CSV | errado | 2 de 2 | certo, 11 s |
| Arquivos | Mudar um preço na planilha | sem ferramenta | 2 de 2 | não refeito |
| Dados | Gráfico por mês de um CSV | **inventou os dados** | 2 de 2 | não refeito |
| Código | Script que soma o CSV | errado, 54 s | 2 de 2, 14 e 155 s | não refeito |
| Código | Corrigir uma função num `.py` | recusado | 2 de 2 | certo, 9 s |
| Código | Relatório em Word a partir do CSV | falhou, 109 s | 2 de 2, 16 e 31 s | certo, 19 s |
| Desktop | Bloco de Notas com 3 itens | certo, 8 s | não medido | não refeito |
| Desktop | Calculadora: 45 × 12 | **falso "feito"** | não dá para medir | certo (540), 31 s |
| Web | Resumir um artigo da Wikipédia | falhou, 48 s | não medido | certo, 46 s |
| Várias partes | Pesquisar e salvar em `.txt` | falhou, 66 s | não medido | **não fez**: parou pedindo confirmação para um botão de busca, e cancelei |
| Várias partes | Criar planilha e abrir | não rodou | não medido | **só criou, e disse "feito"** |

As duas falhas da repetição (renomear e criar pastas) foram honestas: o app avisou que nada mudou.
Não foram testados: busca da cotação do dólar, baixar arquivo, voz e agentes externos (Claude Code e Codex).

Roteador (qual agente recebe o pedido), em 25 frases: 19 antes, 25 depois. O 25 é otimista, porque ajustei o texto
olhando os erros dessas mesmas frases.

## Causas corrigidas

| O que acontecia | Causa | Correção |
|---|---|---|
| Pasta errada, texto não trocado, planilha não achada | Caminho sem aspas engolia o resto da frase | O caminho para onde o arquivo ou a pasta existe |
| Somas erradas e dados inventados | O modelo de 4B fazia conta de cabeça e não via a tabela | `core/tables.py` lê e soma; o modelo só escolhe as colunas |
| "Não consigo" trocar texto ou mudar célula | Não havia ferramenta | `replace_text`, `set_cell` e `sum_table`, com conferência; as que gravam têm desfazer |
| Apagar nunca funcionava | A Lixeira recusava caminho com `/` | Caminho normalizado; exclusão que falha não conta como feita |
| Renomear criava pastas | O plano era aceito | Renomear exige a mesma pasta de origem |
| Corrigir um `.py` era recusado | O agente só editava projeto criado na conversa | Edita o arquivo citado, só ele, guardando a versão anterior |
| Word travava ou saía com lixo nas células | O modelo queria escrever número onde só cabia texto, e repetia | Célula aceita número; cada texto tem tamanho máximo |
| "Lê o CSV e faz no Word" gerava também um CSV | A extensão do arquivo de origem contava como entrega | Arquivo que já existe é origem |
| **O app decorava um falso "feito"** e o repetia sem pensar | A memória guardava o caminho que só abriu o programa | Caminho que não cobre o pedido não é guardado nem repetido |
| Conta errada na conversa | O modelo calculava de cabeça | Ferramentas `calcular` e `somar_tabela` na conversa |
| Busca na Wikipédia vazia ou no artigo errado | A frase inteira ia para a busca | Busca só o assunto, na própria Wikipédia |
| Ler um artigo longo passava de 5 minutos | O limite de leitura era o do modelo pago; o texto não cabia no modelo local | O limite segue o modelo que responde: 20 s no teste, 46 s na janela. Agora lê só o começo de cada página |
| Confirmação de exclusão sem dizer o arquivo | Texto genérico | A pergunta cita o arquivo; a resposta lista todos |

## Como cada agente está programado

| Agente | Como funciona | Ponto forte | Onde para |
|---|---|---|---|
| Conversa | Modelo com ferramentas de leitura | Lê arquivo e agora calcula | Depende de o modelo lembrar de chamar a ferramenta |
| Arquivos | O modelo monta um plano; o código valida, devolve o erro uma vez e confere no disco | O mais seguro: 13 das 20 ações têm conferência | O plano varia de uma vez para outra |
| Dados | O modelo escreve o conteúdo; o código monta a planilha | Fórmulas e gráfico conferidos | Só cria; não altera planilha com gráfico |
| Código | Escreve arquivos completos e confere se foram gravados | Edita guardando a versão | **Não executa**: um script errado sai como "conferido" |
| Web | Pesquisa com leitura de fontes, ou piloto que clica | Leitura não toca no navegador da pessoa | O piloto pede confirmação até para botão de busca e não grava arquivo |
| Desktop | Rotinas prontas, e um piloto que lê a janela | Abre programas sem usar o modelo | 23 ações, nenhuma com conferência própria |
| Maestro | No modo local, escolhe **um** agente | Rápido e sem custo | Não divide pedido com duas partes |

## Os agentes aprenderam?

Pouco. O ganho veio das correções no código, não da memória.

Teste: o agente de Arquivos planejou 3 pedidos novos, parecidos com os do dia, 3 vezes em cada situação. Nada foi
executado; conferi só o plano.

| Pedido | Memória vazia | Memória real | Memória sem os registros errados |
|---|---|---|---|
| Renomear 3 fotos | 3 de 3, 15,5 s, 2 chamadas | 3 de 3, **25,3 s, 3 chamadas** | 3 de 3, 15,8 s, 2 chamadas |
| Trocar um nome | 3 de 3, 3,0 s | 3 de 3, 2,7 s | 3 de 3, 2,4 s |
| Somar por grupo | 3 de 3, 3,8 s | 3 de 3, 2,9 s | 3 de 3, 2,8 s |

(tempo e chamadas: mediana)

- O acerto foi igual com e sem memória. Com exemplo bom, o ganho foi de até 1 s, pequeno demais para afirmar.
- Um exemplo errado custou uma tentativa a mais nas 3 vezes. O plano só saiu certo porque a validação nova recusou o erro.
- A memória ainda guarda como "deu certo" quatro pedidos do dia que não deram: renomear fotos criando pastas, gráfico
  com dados inventados, total por vendedor errado e planilha que não foi aberta.
- A causa: ela aprende quando os **passos** foram conferidos, não quando o **pedido** foi atendido.
- A conversa não alimenta essa memória, e nenhum plano novo foi promovido no dia.

## Defeito encontrado na revisão das mudanças

`set_cell` (mudar uma célula) mantém as fórmulas, mas apaga o último valor calculado delas. Até a planilha ser aberta e
salva no Excel, o app lê o total como vazio. **Ainda não corrigido.**

## O que fazer agora, por prioridade

1. **Encadear agentes no modo local.** Separar o pedido em partes e passar o resultado de uma para a outra: pesquisar
   → gravar, criar → abrir. Pronto quando "pesquisa café e salva em .txt" deixa o arquivo com conteúdo em 3 de 3.
2. **"Feito e conferido" tem que valer para o pedido inteiro.** Hoje vale para os passos. Se sobrou uma parte, o selo
   deve ser "feito em parte". Depende da separação do item 1.
3. **Executar o script gerado numa pasta isolada** antes de entregar, com limite de tempo e sem rede. Na avaliação, um
   script saiu com o separador errado e só a execução mostrou.
4. **Plano do agente de Arquivos com formato fixo**, como já é nos documentos. Deve reduzir a variação e o tempo.
5. **Confirmar uma lista de exclusões de uma vez.** Hoje é um clique por arquivo, além de escrever "confirmo". É
   uma trava de segurança: a mudança é decisão de quem usa.
6. **Botão de pesquisa não é envio.** O piloto deve distinguir os dois.
7. **Fechamento lento.** O processo levou 16 e 21 s para sair depois que a janela sumiu. Reabrir nesse intervalo não
   faz nada e não avisa. Numa outra vez, depois de encerrado à força,
   só liberou quando os processos do navegador embutido também foram encerrados.
8. **Mostrar a fonte na resposta.** A pesquisa anota os links e que a leitura foi parcial, mas a resposta da janela saiu
   sem nenhum dos dois.
9. **Repetir esta bateria a cada versão**, com pelo menos 3 tentativas por caso e frases novas no roteador.

## Verificação do código

- Suíte completa sobre o código final, em 4 partes: 2.286 testes, nenhuma falha, 6 pulados. São 28 testes novos, em
  `app/tests/test_app_window_findings.py`.
- Teste rápido do agente de Código (`smoke_code_agent.py`), inventário dos agentes em dia, dependências sem conflito, código compila.
- **Não rodado:** o portão de publicação de um comando só (`check_release.py`).
