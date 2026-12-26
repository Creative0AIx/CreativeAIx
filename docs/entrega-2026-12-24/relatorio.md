# Relatório da entrega — 2026-12-24

Selos: **AUTOMATIZADO** (teste), **MODELO LOCAL** (Qwen real neste computador), **APP** (app real
no Windows), **DEMO** (interface com dados simulados), **NÃO EXECUTADO**. Custo de API: US$ 0,06, todo
na comparação de 2026-12-25.

## Situação por item

| Item | Situação | Evidência |
|---|---|---|
| Incidente do estacionamento | Corrigido no código | AUTOMATIZADO (`test_staged_projects.py`, `test_session_fixes.py`). Com modelo real: NÃO EXECUTADO. |
| Título sem sombra, fonte, painel, 30 cores + cor própria, só esfera | Feito | APP |
| Árvore do Cérebro | Voltou ao desenho anterior, a pedido. A versão em curvas saiu; o pontilhado continua como era | APP |
| Barra lateral recolhida | Corrigida: a dica subia para o topo ao tirar o mouse | APP, DEMO |
| Card Memória do AI Research Lab | Corrigido: a arte estava deslocada, com faixa vazia à direita | APP |
| Mascotes | Acabamentos, traços, companhias, óculos, chapéus, roupas, acessórios e modelos novos | DEMO (renders), APP (editor), AUTOMATIZADO |
| Fundos | Só a praia com coqueiros ganhou vegetação; os outros não mudaram | `praia-antes-depois.jpg`, APP |
| Tema claro e escuro | Conferidos no Cérebro e nas Configurações | APP |
| Resolução de notebook | Painel de personalização em 1280×720 | DEMO |
| Escalas do Windows | NÃO EXECUTADO | — |
| Cérebro ampliado | 7.849 entradas em 91 notas | AUTOMATIZADO (`build_corpus.py --check`, 0 problemas) |
| Qwen local | Instalado e medido. **Desligado**: não acertou mais nem foi mais rápido que o modelo pago | MODELO LOCAL, MODELO REMOTO |
| Continuação de conversa | Três causas de erro corrigidas (abaixo) | AUTOMATIZADO, MODELO LOCAL |
| Memória do app | Cerca de 2,4 GB a menos esperados, medidos em processo separado | NÃO CONFIRMADO no app |
| Continuidade e persistência | Conversas reais de ponta a ponta | NÃO EXECUTADAS: o pedido enviado ao app não foi aprovado na tela |
| Bancada A/B/C | Rodada sem custo: os três iguais (30/30 e 7/7 falas julgadas). Falas com modelo remoto: NÃO EXECUTADAS | `regua-sem-custo.csv` / `.json` |

## Continuação de conversa (2026-12-25)

Causas encontradas e corrigidas:

| Falha | Causa | Correção |
|---|---|---|
| "na loja B, quanto era?" virava pedido novo | O dicionário tratava "loja" como Microsoft Store (e "banco" como site de banco, "zoom" como o app Zoom) | Só os nomes completos citam o app (`vault/70 Dicionario/Apps e sites.md`) |
| "o do piano" abria outro vídeo | O ajudante reescrevia o item | Palavra citada de um item visível tem de continuar no pedido |
| "quanto era?" virava clique | Pergunta aceita como ação | Pergunta sem verbo de pedido fica com o modelo principal |
| "deixa, depois eu vejo" executava algo | Dispensa não era reconhecida | É conversa, e derruba a pergunta pendente |
| "liga o trânsito" virava "abrir o app de navegação" | O ajudante inventava o pedido novo | Pedido novo segue com as palavras da pessoa |
| Depois de religar o PC, o ajudante nunca respondia | O Ollama aborta a carga quando quem pediu desiste (registro: "aborting load") | A carga vai à parte; o pedido espera no máximo 5 s |

A rodada anterior atribuiu às regras 4 erros em 9. Eram 2: nos outros 2, quem responde é o agente de
conversa, e o medidor cobrava a resposta da regra. O medidor foi corrigido.

Conjuntos congelados antes de cada execução (assinatura SHA-256, 8 primeiros):

| Conjunto | Quando foi rodado | Regras certas | Ajudante certas |
|---|---|---|---|
| `blind` (32, `beadf5b2`) | Código do começo do dia | 6 de 10 | 13 de 14 |
| `blind` | Depois do dicionário | 6 de 8 | 16 de 18 |
| `blind2` (24, `81617979`) | Depois das travas | 5 de 5 | 10 de 11 |
| `blind3` (32, `27286fcb`) | Código final | 5 de 5 | 15 de 16 |

Quem escreveu as falas fui eu, que conheço as regras: não é uma avaliação independente.

## Ajudante local contra o modelo pago

`blind3`, mesmas 32 falas, fictícias (`qwen-comparacao-paga.json`):

| | Só o modelo pago | Ajudante, com o pago de reserva |
|---|---|---|
| Certas | 30 | 30 |
| Chamadas pagas | 27 | 11 |
| Custo | US$ 0,042 | US$ 0,015 |
| Tempo médio nas 27 falas que passam por modelo | 0,95 s | 1,81 s |
| Tempo mediano quando o ajudante decide | 0,94 s | 1,29 s |
| Tempo mediano quando ele se abstém | 0,89 s | 2,23 s |

A regra combinada era adotar só com acerto igual **e** mais velocidade. Não passou: `local_helper.enabled`
está em `false`. A economia é de cerca de US$ 0,0008 por fala. Na conversa real ele seria ainda mais
lento, porque sai da memória após 2 min parado e precisa carregar de novo (cerca de 3 s).

| Dado do modelo | Valor |
|---|---|
| Tag | `qwen3.5:2b-q4_K_M`, identificador `1e2d21a4f03a` |
| Família | qwen35, 1,9 B, GGUF Q4_K_M, 1,9 GB em disco, Apache 2.0 |
| Runtime | Ollama 0.40.25, RTX 3050 6 GB, contexto 4.096, saída até 320 |
| Memória de vídeo | 206 → 2.488 MiB carregado |

Ordenação de notas, medida na rodada anterior: o 1º resultado caiu de 0,706 para 0,647. Desligada.
Preparar consultas, condensar evidência e planejar não foram implementados.

## Memória do app

O app aberto às 03:10 usava 3,2 GB privados no processo principal (pico residente 1,5 GB). Medido em
processo separado, com o mesmo código de fala:

| O quê | Antes | Depois |
|---|---|---|
| Carregar o reconhecimento de fala (Whisper small) | 2.318 MB | 319 a 386 MB |
| Importar o numpy (16 linhas de execução do processador) | 514 MB | 109 MB |
| Transcrição de 8 falas sintéticas (voz do Windows) | mediana 1,9 s | mediana 1,7 s, **texto idêntico** |

Ajustes: `CT2_USE_MKL=0` (`core/voice/stt.py`) e `OPENBLAS_NUM_THREADS=4` (`main.py`); uma variável
já definida por você prevalece. **Falta** reabrir o app para confirmar o número nele, e testar com a sua
voz real. O Cérebro ocupa cerca de 33 MB.

Ollama parado: 136 MB privados (83 MB residentes), sem modelo carregado. O modo plataforma precisa dele:
o app o liga sozinho se estiver fechado (ver "Gasto e demora"). Não há preferência na interface para isso.

## Mascotes

- Corpo: ouro, fosco, holográfico e galáxia.
- Traço do rosto: bochechas, sardas, cílios e bigode.
- Companhia: drone, gatinho, passarinho e órbita.
- Cabeça: astronauta, antena, boina, formatura e flores; gorro com tricô e mago com estrelas de
  cinco pontas.
- Óculos estrela e coração; roupas capa e medalha; acessórios tablet, paleta, ideia e violão.
- Modelos prontos: Astronauta, Holo, Estelar, Artista, Jardim e Formando.

Os mascotes continuam esféricos, 3D e animados, e os personagens do app não mudaram de
composição. Mascote salvo antes continua abrindo (as peças novas entram no fim do texto salvo).
Desenho a 320 px: os modelos novos custam o mesmo ou menos que o personagem Programador, medidos
do mesmo jeito. Sem WebGL2, a imagem reserva em SVG não mostra as peças novas.

## Cérebro: o que as 7.849 entradas entregam

| Pergunta | Resposta |
|---|---|
| Como se formam | 222 operações escritas à mão, cada uma combinada com as situações que se aplicam (393 no total, divididas entre os agentes) |
| Quantas são de teste, que os agentes nunca leem | 4.652 |
| Quantos trechos diferentes podem chegar a um agente | **168**: o trecho leva pedido, ferramenta, plano e conferência da operação, e descarta a situação |
| Com que frequência entram | Em 87 pedidos da bancada × 6 agentes: **0 vezes** (312 cobertos por nota comum, 210 sem nada). Entrou na frase do incidente do estacionamento |
| Que tarefa melhorou por causa delas | **Nenhuma demonstrada** |

Não gerar mais. Manter como material de consulta, ou reduzir às 168 operações, é decisão sua: o pedido
original era de 500 por agente. Não foram redigidas uma a uma nem executadas (`exemplo-sintetico`,
`verificado: nao`).

Dois ajustes da árvore vetorial (já desfeita) ficaram, por não serem de desenho: o Mapa lista os casos
por último e `Voltar` limpa a nota centralizada.

## Antes e depois

Os números estão em `medidas-antes-depois.csv`.

- Busca no Cérebro sem ajudante: mesmos resultados de antes do corpus (top1 0,706; recall@3
  0,941; abstenção 1,0; 0 vazamentos).
- 112 falas da bancada precisam de modelo remoto, então **ela ainda não compara qualidade**.
- Papel de parede da praia: 331.400 → 438.594 bytes.

## Processador (2026-12-24, amostra curta, com o app em uso)

Minimizado: 0–0,5% de um núcleo. Na tela inicial: cerca de 23% (principal) e 10% (renderização). CPU com
voz e navegador juntos, e a memória ao longo de uma sessão longa: NÃO MEDIDAS.

## Gasto e demora no pedido do estacionamento (2026-12-25)

**O que aconteceu** (APP WINDOWS, chamada remota real): "crie para mim um sistema profisisonal de python de
estacionamento" rodou 25,5 min, foi cancelado e custou **US$ 4,66** (22 chamadas a `claude-opus-5-5`), sem gravar
nada. O limite de US$ 1 que eu tinha declarado foi estourado mais de quatro vezes.

**Causa.** As preferências tinham `models.strong = claude-opus-5-5` por cima do `config.yaml`, e "Agentes da
plataforma" no seletor chamava a API paga com os modelos dos agentes. Pesaram também: projeto em 30 arquivos,
lotes em sequência, repetições por corte, nenhum teto por tarefa e nada salvo antes do fim.

**Correção em vigor** (substitui a primeira, que usava o Claude Code da assinatura):

| Opção no seletor | Quem pensa | Quem executa |
| --- | --- | --- |
| Agentes da plataforma | modelo local, sem API e sem Claude | agentes do app |
| Modelo de API | o modelo escolhido faz o plano, com teto de US$ 1 por pedido | agentes do app |
| Claude ou ChatGPT, assinatura | Claude Code ou Codex instalado | agentes do app |
| Conexão MCP | a conexão marcada | agentes do app |

O app como cliente MCP não consegue chamar o Claude Desktop nem o ChatGPT; por isso há a opção "assinatura".
No modo MCP e API a edição de um projeto que já existe continua com os agentes da plataforma, e a busca na web
continua com o agente de web.

## Modelo local: 2B contra 4B

Controlador real e modelo local real, executor simulado, nenhuma chamada paga, uma execução por caso.

| | 2B | 4B (padrão) |
| --- | --- | --- |
| 34 pedidos, primeira vez | 31 | 33 |
| Os mesmos 34, repetidos com memória | 32 | 34 |
| Chamadas ao modelo, 1ª e 2ª vez | 74 e 23 | 66 e 18 |
| Tempo total, 1ª e 2ª vez | 295 s e 545 s | 397 s e 258 s |
| Tempo mediano por pedido | 3,2 s | 3,3 s |
| Pior pedido (código) | 367 s | 85 s |
| 16 pedidos sem verbo de comando ou só conversa | 13 | 15 |
| Agiu quando era só conversa | sim, em frases das duas baterias | não nesta rodada |
| Memória da placa (6 GB) | 1,8 GB | 3,6 GB |

O 4B virou o padrão. Para o software mais leve: `chat.platform_model: "ollama:qwen3.5:2b-q4_K_M"`.
Gerar código local leva de 8 a 90 s; o 2B passa de 5 minutos quando o texto não termina.

**Aprendizado.** Um pedido idêntico que já deu certo é repetido sem modelo quando as ações são inofensivas; um
pedido parecido recebe o caminho anterior como referência. O que falhou não vai ao modelo e só impede a repetição.
Medido apenas com pedidos repetidos: o ganho em pedidos apenas parecidos não foi medido. As 23 notas de exemplos
(6.336 frases) não mudaram o acerto de forma clara (um caso para mais ou para menos).

**Limites da medição.** A segunda bateria não é inédita: seus resultados foram vistos antes de algumas correções.
O executor é simulado; nada foi aberto, digitado ou gravado no computador.

**Defeitos corrigidos no caminho.** "a reunião mudou para sexta" tirava o som do computador (casava "mudo" em
"mudou", defeito anterior); o Bloco de Notas abria sem o texto ditado; pedido sem verbo de comando virava só
conversa; o app exigia chave da Anthropic mesmo no modo local.

**Visto no app reaberto.** O Ollama estava fechado e o app respondia "Não entendi o que executar" a tudo que
não fosse atalho. Agora o app liga o serviço ao abrir e, se preciso, no pedido; sem o programa ou o modelo,
a mensagem diz o que instalar. Medido: depois de horas parado, a primeira subida passou de 50 s; as
seguintes, 7 s; pedido com o serviço fechado respondido em 30 s, contando a carga do 4B.

## Tarefas variadas no app (2026-12-25)

App aberto, "Agentes da plataforma", pedidos fictícios, sem chamada paga. A tabela é a primeira rodada; a
repetição no app reaberto está logo abaixo.

| Pedido | No app | Agora |
| --- | --- | --- |
| Pergunta de conhecimento | passou (20 s a frio) | |
| Continuação sem verbo ("e a da Nova Zelândia?") | falhou: foi para o navegador | corrigido, visto com o modelo local |
| Conta de porcentagem | passou (1 s) | |
| Abrir a calculadora | passou (1,4 s, sem modelo) | |
| Anotar no Bloco de Notas | passou; o painel dizia "4 de 1 passos" | contagem corrigida |
| Criar pasta | passou, conferida | |
| Criar arquivo de texto (duas formas) | falhou: disse feito sem criar o arquivo | ação nova, que não sobrescreve |
| Ler arquivo que não existe | falhou: disse conferido | diz que não encontrou |
| Planilha de gastos | passou | |
| "muda o aluguel para 1300" | falhou: só listou e disse feito | plano com 1300 e soma por fórmula (modelo local) |
| Documento Word | passou, com um "[2]" solto e palavras estranhas | em aberto |
| Apresentação de 3 slides | falhou: saiu em HTML | o formato pedido agora é PowerPoint |
| Programa em Python | passou; entra em laço no fim da entrada | em aberto (qualidade do modelo) |
| Pesquisa na web | falhou | corrigida, achou a página oficial |
| Abrir um site | falhou: "o navegador foi fechado" | busca do navegador corrigida; a janela "Abrir com" do Windows ficou em aberto |
| Frase de conversa com palavra de app | passou: não agiu | |
| Apagar pasta | nada apagado, mas disse feito | recusa clara |

Captura de tela e listagem de pasta passaram com o roteador e o executor reais, fora da janela do app.

**Outros defeitos corrigidos.** A linha "Total" escrita como número vira fórmula (o modelo somou errado). A
memória de caminhos tinha guardado como certos os pedidos que falharam calados e os repetiria sem modelo: seis
registros dos testes foram removidos. A suíte apagava o arquivo de conexão do app aberto
(`test_app_lifecycle.py`), e o conector MCP passava a não responder; provado com um arquivo-sentinela.

**Não testado:** voz, `/claude` e `/codex`, envio de mensagem, diário, conector MCP de ponta a ponta.

### Repetição no app reaberto (2026-12-26)

Passaram na janela: continuação de pergunta, criar pasta, criar um arquivo "dentro dessa pasta" com o texto exato,
ler o arquivo, arquivo que não existe, recusa de apagar a pasta (nada apagado), planilha, "muda o aluguel para
1300" (1300 e total por fórmula, 7 s), apresentação em PowerPoint com 3 slides (23 s), pesquisa na web com a
página oficial (1 min 27 s) e abrir o site (8 s). O conector MCP respondeu.

A repetição achou defeitos que a primeira rodada e os testes não viam, todos corrigidos:

| Defeito | Causa | Como foi conferido |
| --- | --- | --- |
| O app nunca ligava o Ollama no Windows | esperava 1 s pela porta; a recusa leva ~2 s e era lida como "já subindo" | teste com porta de verdade; o app ligou um Ollama parado em 8 s, em porta separada |
| "muda o aluguel" respondia lendo a planilha antiga | o pedido reescrito perdia o verbo e virava pergunta | controlador real e depois na janela |
| Apresentação falhava | o modelo dava nome de arquivo com espaço ou acento | modelo local e janela |
| 9 slides quando o pedido eram 3, com referências inventadas | a contagem ficava com o modelo | modelo local e janela |
| Capa repetia o pedido ("Apresentação em 5 slides") | eco da instrução de tamanho | teste; **não repetido na janela** |
| Abrir site mostrava "Abrir com" e o navegador não abria | o app mandava o Windows abrir `about:blank` | controlador real e janela |
| Recusa clara vinha com "escolha um modelo de API" | toda falha do agente era tratada como limite do modelo | janela |

O conteúdo escrito pelo modelo local precisa ser conferido: em amostras saíram afirmações falsas.

### O que faltava testar (2026-12-26, segunda abertura)

| Item | Resultado | Onde |
| --- | --- | --- |
| Listar pasta | passou (7 s) | janela |
| Voz | 5 de 5 frases transcritas, 1,5 a 2 s | Whisper local, voz sintetizada (não o microfone) |
| Diário: anotar e consultar | passou | controlador real, diário de teste |
| Memória das tarefas | guardou o que deu certo, ignorou o que falhou | controlador real |
| Claude Code / Codex | 4 s (US$ 0,04) / 13 s, nenhum arquivo alterado | função que o app chama, pasta descartável |
| Conector MCP, pedido novo | sem aprovação no app, nada foi executado | app aberto |
| Ler captura de tela com o modelo local | lê (2 s); errou "o que está faltando" | imagem fictícia |

| Defeito achado | Causa | Como foi conferido |
| --- | --- | --- |
| "o que está aparecendo na minha tela?" abriu o Paint e tentou desenhar | a frase não era reconhecida, e o escolhedor mandou para o Desktop | visto na janela; correção no controlador com executor simulado |
| "como eu abro o paint?" abria o Paint pela conversa | a chamada de ação fora da lista derrubava a conversa e o pedido ia ao executor | controlador com modelo local |
| "o que faz o X.py dessa pasta?" criava um projeto novo | a listagem não guardava a pasta, e o arquivo não era "da conversa" | visto na janela; correção com controlador real |
| Caminho com `claude`, ou `CLAUDE.md`, ia para o Claude Code (pago) | o nome era achado dentro de caminhos e arquivos | controlador real e testes |
| Resposta sobre a tela rotulada `claude-haiku` sendo local | o rótulo usava o modelo configurado | imagem fictícia |
| Ferramenta MCP dizia usar "a API configurada" | texto antigo | leitura do código |

No modo local, um pedido que é só pergunta ("o que", "qual", "quem" e, com "?", "como", "onde", "quando",
"quanto", "por que") não vai para Desktop, Código nem Dados, e a conversa não executa nada a partir dele.
Arquivo de pessoa lido para responder é registrado, para um modelo de API pedir autorização antes de
recebê-lo.

Na janela, com o app reaberto: a pergunta sobre a tela respondeu sem agir (21 s), "como eu abro o paint?"
só explicou (7 s), a pergunta sobre o arquivo leu e explicou (3 s) e a capa da apresentação saiu sem repetir o
pedido. A trava do `claude` em caminho foi conferida só no controlador.

Limites: envio de mensagem não testado. Na resposta sobre a tela o modelo local descreveu uma janela que não
estava aberta: o que ele diz de uma captura precisa ser conferido.

### Pendências fechadas (2026-12-26, terceira rodada)

A regra pela primeira palavra, descrita acima, saiu: quem separa pergunta de ordem é o próprio modelo local.

| Defeito | Causa | Correção | Como foi conferido |
| --- | --- | --- | --- |
| Falso sucesso: "o que eu quero é que você abra a calculadora" respondia "Abri" sem abrir | a regra por frase vetava a ação em silêncio e o modelo narrava sucesso | o modelo decide se é ordem; se nada rodou, o app escreve "Nada foi executado no computador" | 48 frases rotuladas antes de medir; controlador real com modelo local |
| "tem como organizar fotos por data?" planejava mover arquivos | o agente de Arquivos ficava fora da trava | entrou na trava | controlador com executor simulado |
| Memória confundia "pasta A" com "pasta E" | a chave descartava "a" e "e" como palavras vazias | chave própria, mais estrita que a busca | teste |
| "desfaz" só valia para código | arquivos não guardavam como voltar | criar, mover e copiar guardam; só desfaz o que não mudou, e apagar é sempre para a Lixeira | testes e controlador com executor real em pasta temporária |
| Geração de código falhava quando o modelo demorava a começar | a chamada desistia com 60 s sem receber nada, com limite geral de 300 s | usa o limite geral; o "para" continua valendo com o modelo mudo, sem perguntar fora da thread da tarefa | registro do Ollama (três chamadas cortadas em 60,0 s), testes e "para" com o Ollama real (volta em 0,4 s) |
| Primeiro pedido demorava a carga do modelo (perto de 30 s) | o modelo só carregava depois do envio | começa a carregar quando a pessoa começa a escrever ou a ditar | testes; **não medido na janela** |
| Mapa: nota sem ligações não tinha como ser lida | o aviso não trazia botão | botão "Ler a nota" | código e testes da interface |
| Pergunta durante uma tarefa ficava sem sinal por mais de um minuto, e uma ordem recebia um atalho inventado ("Win + .") | o modelo é um só e está ocupado; o aviso de que não podia agir não bastava para o modelo pequeno | aviso imediato "Já respondo", trocado pela resposta; ordem recebe recusa escrita pelo app | testes e Ollama real com o modelo ocupado |
| Projeto gerado abria uma tela que não existia, usava `datetime` sem importar ou trazia só um README, e saía sem pendência | só a sintaxe de cada arquivo era conferida | o app confere o que o código e o README citam, os imports e os nomes sem definição; conserta e declara o que sobrar | testes; nenhum falso alarme nos 549 arquivos Python do repositório; gerações reais |
| O conserto pedia três telas e o modelo devolvia uma ou nenhuma | o modelo pequeno entrega menos do que se pede | o que não vier é pedido um por vez (até seis arquivos) | a resposta que falhou foi reaplicada: cinco telas entregues, 105 s |
| Uma geração ficou 4 min 50 s escrevendo até perto do limite de contexto | o projeto local não tinha teto de saída (a planilha tinha) | teto de 8.000 tokens; cortado, segue em etapas | registro do Ollama; o teto é o dobro da maior geração normal medida |

O app ligou um Ollama fechado em 13 s, em porta separada.

**Código gerado pelo modelo local ainda pode falhar ao rodar.** O sistema de estacionamento, pedido com as palavras da
pessoa, foi gerado onze vezes. Apareceram tela inexistente, `datetime` sem import, projeto só com README, telas não
entregues e uma geração sem fim; para esses há conferência ou teto. Uma versão chama `lastrowid` na conexão do SQLite,
o que quebra o cadastro e **não é detectável sem executar**. O app não executa o que gera (a mensagem já diz isso).
Uma frase a mais no pedido ao modelo, testada para melhorar a usabilidade, derrubou "em python" de 6 em 6 para 3 em 6
e foi retirada.

Escolha das 48 frases (24 para ajustar, 24 guardadas e medidas uma vez): a regra antiga agia sem ordem em 3 das
24 guardadas e perdia 4 ordens (17 certas); o julgamento do modelo acertou as 24, a cerca de 0,5 s por frase. As
frases foram escritas por quem fez a correção: não é avaliação independente.

**Provas fixas do modo local** (casos e critério inalterados; controlador e modelo reais, executor simulado,
nenhuma chamada paga):

| Prova | Antes | Depois |
| --- | --- | --- |
| Fixa | 34/34, mediana 4,0 s, máximo 92 s, 47 chamadas locais | 33/34, mediana 4,1 s, máximo 86 s, 75 chamadas |
| Sem verbo de comando | 15/16, mediana 4,2 s, máximo 84 s | 15/16, mediana 4,3 s, máximo 43 s |

O caso que deixou de passar é "o que tem guardado na minha pasta Documentos?": agora é tratado como pergunta, a
conversa lê a pasta de verdade e responde, em 12 s em vez de 5 s. O critério do caso espera o agente de Arquivos
e não foi mudado. O julgamento "é ordem?" custa cerca de 0,3 s por pedido.

**Casos de código repetidos na versão final** (com a conferência de arquivos e o teto de saída): 5 de 6 na primeira
passada, entre 31 e 114 s. O sexto (`v04`, conversor de temperatura) não agiu uma vez, sem erro registrado, e passou
nas 10 repetições seguintes; causa não identificada. **A demora tem cauda longa:** quando o modelo dispara e bate no
teto, o projeto é refeito em etapas. Um conversor levou 203 s e um site simples, 366 s.

**Onde o tempo vai** (registro do Ollama nesta placa): leitura do pedido por volta de 2.000 tokens por segundo,
geração 50, carga fria perto de 30 s. O Qwen3.5 não reaproveita o que já leu entre pedidos diferentes; encurtar o
que ele escreve e carregar antes é o que reduz a espera.

## Demora da geração de código (2026-12-26, quarta rodada)

Oito pedidos, três vezes cada, com o `qwen3.5:4b-q4_K_M` real e executor simulado. "Certa" é projeto com código, sem
pendência declarada.

| 24 gerações | Antes (`8b678e4`) | Com retomada e corte de linha repetida |
| --- | --- | --- |
| Certas | 23 | 23 |
| Mediana | 54 s | 59 s |
| Média | 59 s | 73 s |
| Pior | 110 s | 211 s |
| Respostas em repetição | 0 | 4 |

**Esta comparação não mostra ganho geral.** Os pedidos ao modelo são os mesmos dos dois lados, então a repetição é
sorteio do modelo; e na segunda rodada outro programa rodava testes na máquina. O que se demonstra, caso a caso:

| Mudança | Efeito medido |
| --- | --- |
| Corte de bloco repetido (ciclos de 2.083 e 4.742 caracteres, que iam até o teto) | Reaplicado nas respostas gravadas: terminam 63% e 38% antes, perto de 105 s e 65 s |
| Projeto cortado no teto mantém os arquivos prontos | Um caso: 28 s para o que faltava, em vez de gerar tudo de novo |
| `import` de módulo padrão esquecido é acrescentado pelo app | Resolve 2 das 3 falhas vistas nas medições, sem chamar o modelo |

Sem alarme falso em 1.500 textos do repositório e em 113 respostas reais; o acréscimo de `import` não mudou nenhum
dos 550 arquivos Python do repositório. Com o corte de linha repetida (antes das duas últimas linhas da tabela), sete
pedidos a mais: 6 certos, e o sétimo declarou os dois `import` que agora são acrescentados.

Continuam: repetição que varia as palavras vai até o teto de 8.000 tokens (perto de 3 min), e um laço no primeiro
arquivo ainda refaz o projeto em etapas.

## Publicação na main (2026-12-26)

- **Saiu do repositório:** 603 arquivos de evidência bruta de `docs/research` (capturas, registros, bancos e
  pacotes), cerca de 72 MB, que traziam caminhos do computador onde foram gerados. Continuam no histórico do git.
- **Varredura** dos arquivos versionados: chaves, CPF, CNPJ e telefones que aparecem são fictícios, de teste. Um
  caminho com o nome de usuário do Windows num teste foi trocado. O CI passou a recusar arquivo com chave de API no
  nome.
- **Instalação a partir de um clone:** as dependências travadas do Python instalaram (`pip check` ok). A versão
  `av==18.1.0` tinha sido retirada do PyPI por defeito de memória e foi trocada pela 18.1.1. Interface: `npm ci` e
  `npm audit` sem vulnerabilidades.
- **Download e uso:** `iniciar.cmd` instala na primeira vez e abre o app; o README aponta o ZIP da `main`. Testado
  com o pacote extraído numa pasta limpa: instalação em 63 s (com os pacotes já em cache neste computador) e app
  aberto fora da tela, com todas as telas capturadas. Não testado num computador sem Python, sem Ollama ou sem o
  modelo.

## Verificações

- Suíte de release sobre o conteúdo publicado (2026-12-26): as 10 verificações passaram (`CODE_READY True`), com
  2.225 testes e 6 pulados. Depois dela mudou só este relatório.
- `MAIN_READY False` neste computador: 3 conjuntos exigem PowerShell 7.4 e ficam como não provados. No CI do GitHub,
  sobre `3b91218`, a suíte completa deu `MAIN_READY True`. Falharam ali a auditoria do Pillow e um teste da interface
  que passou do limite de 5 s (o das malhas dos mascotes), que ganhou 30 s.
- Rode a suíte numa pasta fora de `AppData`: o app recusa ler e gravar documentos lá, e dezenas de testes reprovam
  por isso.
- Testes que dependiam da pasta ou da pressa: um reprovava com `claude` no caminho do clone; o que fecha a janela do
  app passou de 60 s numa cópia recém-criada (o normal são 3 a 12 s) e ganhou 180 s de limite.

## Em aberto

1. Na janela, com o app reaberto: o que mudou na terceira rodada (aviso de "nada foi executado", "desfaz" de
   arquivos, carga ao digitar) e o microfone de verdade.
2. A bancada de 64 cenários com modelo pago (só o ponto da continuação foi comparado).
3. O clique no Mapa do Cérebro que falhou uma vez não se repetiu; achado e corrigido um caso em que a nota não
   tinha como ser aberta (sem ligações), sem certeza de que era aquele.
4. Acabamento dos fundos no nível das referências.
5. No GitHub, a auditoria do Pillow segue vermelha até sair a versão 13.1.0.
6. Decisão pendente: o app executar o projeto gerado, num ambiente isolado, antes de dizer que está pronto. Hoje
   existe só o teste opcional de `unittest` em contêiner, sem bibliotecas como o Flask.
7. Cauda longa na geração de projeto local: diminuiu, não sumiu (ver "Demora da geração de código").

## Estado do repositório

- Este relatório foi publicado na `main` junto com o código que descreve.
- A evolução das ferramentas dos agentes, feita em paralelo, segue à parte no ramo `desenvolvimento-Agents` e não
  está nesta publicação.
- Usado nas medições: Ollama 0.40.26, `qwen3.5:4b-q4_K_M` e `qwen3.5:2b-q4_K_M`, numa RTX 3050 de 6 GB.
