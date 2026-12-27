# Evolução dos agentes: diagnóstico e o que foi feito

26/12/2026. Trabalho feito em duas frentes paralelas, por duas sessões. A primeira (geração local, publicação e
instalação) já estava na `main` (`3b91218`). A segunda, descrita aqui, foi feita por cima dela e já inclui a `main`
atual (`02cdec4`).

## Resumo

- O Agente de Arquivos ganhou seis ferramentas: acrescentar texto, acrescentar linhas em planilha, compactar,
  extrair, achar repetidos e organizar por tipo. Todas têm conferência no disco; as que mudam algo têm desfazer.
- A memória deixou de aprender com "sucesso" que ninguém conferiu.
- Uma falha agora gera lição com rascunho pronto; antes o campo vinha vazio.
- O procedimento aprovado no RSI chega a mais agentes; antes só a geração de arquivos o lia.
- O Desktop não fecha mais janelas às cegas, não confunde "excelente" com Excel e ganhou teclas de música.
- A conversa responde sobre disco, memória e bateria.
- O app passou a contar em quantos pedidos com falha cada agente participou.
- **Testado com o modelo local.** O teste achou defeitos que os testes sem modelo não viam, e eles foram corrigidos.

## Medições

Modelo local `qwen3.5:4b`, o mesmo da plataforma. Nenhuma chamada paga.

| Teste | `main` | Ramo antes dos testes | Agora |
|---|---|---|---|
| 22 pedidos em linguagem natural, repetidos | 14 de 44 | 29 de 44 | 59 de 66 |
| Neles, disse que fez sem fazer certo | 10 | 2 | 0 a 2, conforme a execução |
| 34 casos do projeto (`eval_local_brain`) | 33 de 34 | não medido | 32 de 34 |
| Lab do Agente de Arquivos (12 casos, 3 tentativas) | 18 de 36 | 21 de 36 | 25 de 36 |
| Código, Dados e Web: conteúdo do que sai (9 casos, 2 tentativas) | não medido | não medido | 18 de 18 |

Como ler:

- Nos 22 pedidos, só as ações de arquivo são executadas de verdade, em pasta temporária. No Desktop e na Web o que
  se confere é o plano.
- Nos 34 casos, um falha também na `main` (listar Documentos) e o outro (criar um jogo) passou 3 de 3 na repetição.
- Tempo nos 22 pedidos: mediana de 4 s, máximo de 13 s. Criar um projeto leva de 30 s a 4,5 min e varia muito de uma
  tentativa para outra; o que é enviado ao modelo tem o mesmo tamanho na `main` e neste ramo.
- Os números do Lab oscilam entre uma execução e outra (os casos reservados foram de 4 em 6, com uma tentativa, a
  7 em 18, com três). Diferenças de dois ou três pontos não querem dizer nada.
- O 25 de 36 é otimista: ajustei a redação olhando as falhas desses casos, inclusive dos reservados, que por isso
  deixaram de ser neutros.
- A janela do app não foi usada: o app aberto no computador ainda roda o código antigo.

## O que o teste com o modelo achou

| Defeito | Causa | Correção |
|---|---|---|
| Compactar, extrair e organizar eram recusados | O Cérebro ainda dizia que essas ferramentas não existiam | Notas e exemplos atualizados |
| "Fez" o zip criando um `.txt` que o descrevia | A segunda rodada pedia "criar ou gravar" | A rodada pede a ferramenta feita para isso |
| Zip e extração sem destino falhavam | O modelo omite o destino | O app usa o lugar da origem |
| Música e volume viravam clique na tela | O Desktop não conhecia as teclas de mídia | Teclas descritas no prompt |
| Pedir mais uma linha foi parar no agente de Dados, que escreveu linhas de exemplo sem fim | O roteador não tinha esse caso | Exemplo no roteador |
| Linha nova gravada toda numa coluna | Nada conferia o número de colunas | Recusa e devolve o motivo ao modelo |
| Caminho sem aspas seguido de "separando..." era lido errado | O leitor de caminhos não parava no gerúndio | Corrigido em `paths.py` |
| "Mova só os `.csv`" organizava a pasta inteira | `organize_folder` servia para qualquer mover | Só vale para a pasta inteira |
| `*.json` usado como nome de arquivo; pasta movida para dentro dela | Só falhava na execução | O validador recusa e devolve o motivo ao modelo |
| Lab caiu de 21 para 16 em 36 (regressão desta rodada) | Uma frase reescrita perdeu o "liste e pare" | Regra restaurada |
| Listava e, no mesmo plano, movia nomes inventados (`{nome_arquivo}`) | O plano era aceito por já ter um mover | O app planeja de novo com os nomes reais |
| "Só os da raiz" levava também os das subpastas | A listagem prévia usava a busca, que entra nelas | A listagem prévia é o `list_files` |
| Abrir o Gerenciador de Tarefas falhava, também na `main` | O modelo usava um atalho que o app bloqueia, sem saber | O prompt avisa e a recusa volta uma vez |
| RSI recusava o modelo local antes da primeira chamada | `ollama_context_tokens` era 0 | Passa a ser 16.384, a janela já pedida |

A resposta de "acrescentar linha" passou a mostrar os valores gravados, para um engano aparecer na hora.

## Onde cada agente falha mais

Contagem local do histórico do app (21/11 a 26/12): 374 pedidos, 51 falhos e 24 sem confirmação. O período mistura
testes e versões antigas, então serve para priorizar, não como linha de base.

| Agente | Pedidos | Com falha | Taxa |
|---|---:|---:|---:|
| Código | 35 | 8 | 23% |
| Dados | 7 | 1 | 14% |
| Arquivos | 38 | 5 | 13% |
| Desktop | 88 | 8 | 9% |
| Conversa | 87 | 7 | 8% |
| Web | 40 | 3 | 8% |

EXTCODE tem um pedido só, que falhou: amostra insuficiente. Em 27 das 51 falhas não há registro de onde começou;
essa é a maior lacuna para corrigir pela causa.

## Agente por agente

| Agente | Melhorou? | Medido agora | O que falta |
|---|---|---|---|
| Maestro (roteador) | Sim, para os pedidos novos | Acerta o destino; em "fecha tudo", pergunta o que fazer | Um agente só por pedido no modo local |
| Arquivos | Sim, o que mais mudou | 38 de 42 | A frase "uma linha água 80" falha |
| Desktop | Sim | 15 de 18 (planos, sem execução) | 22 de 23 ações sem conferência |
| Conversa | Pouco | 6 de 6 sobre o computador | Memória antiga não chega ao prompt local |
| Código | Quase não mudou | 8 de 8 compilam; 3 de 4 do projeto | Não testa o que gera; lento |
| Dados | Sim, só acrescentar linhas | 6 de 6, e 6 de 6 do projeto | Editar célula, fórmula e gráfico |
| Web | Quase não mudou | 4 de 4 no termo pesquisado | Baixar e salvar página; 11 de 13 sem conferência |
| Memória | Sim | Só testes sem modelo | Cresce mais devagar |
| EXTCODE | Não mudou | Não testado | Análise |

### Arquivos

Ganhou as seis ferramentas, em `app/core/file_tools.py`, com estas proteções:

- nada é sobrescrito: planilha com linhas novas, `.zip` e pasta extraída são sempre arquivos novos;
- um `.zip` com nome que sairia da pasta, senha ou atalho não extrai nada;
- a marca "baixado da internet" acompanha o que sai do `.zip`;
- a soma da linha "Total" passa a incluir as linhas novas, e texto que começa com `=` não vira fórmula;
- organizar recusa raiz de disco, pasta de usuário, pastas do sistema e pastas de projeto;
- limites de 5.000 arquivos e 1 GB.

A falha que sobrou: em "adiciona uma linha água 80", o modelo entende "linha" como parte do valor. Numas execuções
o app recusa e explica que não montou o pedido; noutras grava `linha água 80 | 80`, e a resposta mostra o que entrou,
com desfazer. As outras redações testadas ("pão 12", "telefone 95", "gasolina 210") funcionaram.

### Desktop

"Feche tudo" agora pergunta o que você quer em vez de mandar três Alt+F4; "excelente" não abre o Excel; há teclas de
tocar, pausar, próxima, anterior e volume. A rotina do Outlook pode pôr a mensagem no campo de assunto (hipótese não
verificada). Não há encaixe de janelas.

### Conversa

Ganhou a leitura de disco, memória, bateria e tempo ligado, sem nome de usuário, rede ou lista de programas.

Achado não corrigido: a busca em conversas antigas e no Cérebro (`chat.context_hybrid` e `chat.vault_context`) vem
desligada. Se for ligada no modo local, continua sem efeito: o app reserva 32.000 tokens de resposta e supõe uma
janela pequena, então calcula espaço zero. O Ollama recebe 16.384 de janela e responde no máximo 8.000. Só corrigir
os dois números não basta, porque o app conta um token por byte (cerca de 19 mil só de instruções e ferramentas).

## Memória, lições e RSI

O ciclo é: a execução é conferida, o sucesso comprovado vira experiência, a falha vira um rascunho de lição e **a
pessoa aprova** antes de qualquer lição ou procedimento guiar um agente.

A aprovação humana foi mantida. Automatizar a promoção faria um erro do modelo virar regra.

**O RSI rodou pela primeira vez com o modelo local:** 43 chamadas, US$ 0. Ele propôs uma variante do agente de
arquivos, a variante não foi melhor nos casos reservados e foi recusada. A promoção automática ainda exige, além de
ganho, um atestado assinado por uma autoridade externa (`evaluation.independent_authority`), que não está
configurada: por construção, o app não se promove sozinho. A promoção manual no Lab continua disponível.

O Lab do agente de Código ainda não roda com modelo local (pelo código: ele reserva 16.000 tokens de resposta, o que
não cabe na janela).

> **Atenção.** O RSI invalida componentes aprovados quando o código que ele vigia muda. Esta entrega altera
> `controller.py`, `maestro.py`, `file_contracts.py` e `file_agent.py`, entre outros. Componentes aprovados antes
> precisam ser reavaliados no Lab para voltar a valer.

## Placar por agente

Perguntar na conversa "quantos erros teve?" agora mostra também, por agente, em quantos pedidos com falha ele
participou. É só contagem: o texto dos pedidos não aparece.

## Já na `main` (outra frente)

- Geração local: a resposta que entra em repetição é cortada, a saída tem teto de 8.000 tokens e um projeto cortado
  mantém os arquivos inteiros e pede só o que falta. Erro de sintaxe conserta só o arquivo, e import de módulo
  padrão esquecido é acrescentado sem chamar o modelo.
- Instalação: `iniciar.cmd` instala na primeira vez e abre o app; README reorganizado.
- Repositório: a evidência bruta de pesquisa saiu (cerca de 72 MB), chaves são opcionais e a CI recusa arquivo com
  chave no nome.

As medidas de tempo dessa frente estão nos documentos que ela publicou, não neste.

## Frases para experimentar

- "compacte a pasta `<caminho>` em um zip"
- "extraia o arquivo `<caminho do zip>`"
- "tem arquivo repetido na pasta `<caminho>`?"
- "organize por tipo a pasta `<caminho>`" e, depois, "desfaz"
- "acrescente a linha Internet; 99,90 na planilha `<caminho>`"
- "próxima música", "pausa a música"
- "quanto espaço tenho no computador?"

## Referências usadas

Da lista [Awesome Agentic Engineering Resources](https://github.com/EthicalML/awesome-agentic-engineering-resources),
o que se aplica a um modelo pequeno e local:

| Prática | Referência | No app |
|---|---|---|
| Ferramentas difíceis de usar errado | [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) | Destino padrão, recusa de curinga, de pasta nela mesma e de coluna a menos |
| Devolver o erro ao modelo, com limite | O mesmo | Uma nova tentativa, também na segunda rodada de Arquivos |
| Só o contexto necessário e atualizado | [Context engineering for agents](https://blog.langchain.com/context-engineering-for-agents/) | O defeito principal era nota velha no Cérebro |
| Avaliar contra uma base, olhando as falhas | [Your AI product needs evals](https://hamel.dev/blog/posts/evals/) | Comparação com a `main` e leitura dos planos |
| Começar simples antes de vários agentes | [Guia da OpenAI](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf), [Don't build multi-agents](https://cognition.ai/blog/dont-build-multi-agents) | Nenhum agente novo |

A lista é um índice amplo. Sobre modelo pequeno, orçamento e recuperação de erro há pouco material nela.

## Verificações

- Portão de release numa cópia limpa do commit `784ffa8`: 2.258 testes passam (6 pulados), assim como compilação,
  smoke, cofre de notas e interface (`CODE_READY` verdadeiro). A primeira execução reprovou por duas falhas desta
  rodada (recusas novas sem categoria e dois playbooks sem caminho), corrigidas antes do envio.
- `MAIN_READY` fica falso neste computador porque três conjuntos de teste de distribuição exigem PowerShell 7.4.
- Os testes novos estão em `app/tests/test_agent_evolution.py`. Nenhum chama modelo, e os de arquivo só usam pastas
  temporárias.

## O que não foi verificado

- A janela do app, com a voz, o navegador e os cliques de verdade.
- Ações de Desktop e Web executadas de verdade.
- EXTCODE, Visão e pedidos que juntam dois agentes.

## Pendências

- Testar na janela do app.
- Ensinar o modelo a separar "linha" dos valores, ou trocar o `content` de `append_rows` por uma lista de valores.
- Memória antiga e Cérebro no prompt do modelo local (conta de contexto).
- Código: não executa nem testa o que gera; criar projeto é lento.
- 27 das 51 falhas do histórico não registram onde começaram.
- Conferência independente para Desktop e Web.
- No modo local o Maestro usa um agente só por pedido (efeito não medido).
- `read_file` corta em 5.000 caracteres; Dados não edita células; Web não baixa nem salva página.
- As ferramentas novas não entram no modo de linha de comando (`core/headless.py`).
- Sobrou código sem uso nos agentes de Código e Dados (`_call_and_validate`).
- Os textos de erro de cada agente não foram listados.
- Atalhos novos: só os de música e volume.

## Como experimentar

O trabalho está em `desenvolvimento` e em `desenvolvimento-Agents`. Feche o app, atualize o ramo e abra de novo:

```powershell
git switch desenvolvimento
```

```powershell
git pull
```

Para levar à `main`, abra um pull request:
<https://github.com/Creative0AIx/CreativeAIx/compare/main...desenvolvimento>. Ao chegar à `main`, os itens novos do
CHANGELOG são publicados automaticamente no Discord da comunidade.
