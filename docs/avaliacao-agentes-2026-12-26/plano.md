# Avaliação dos agentes do Creative AIx: diagnóstico inicial e plano experimental

26/12/2026. Ramo `desenvolvimento`, HEAD `8efbd8e`, **com alterações não commitadas**.

Nada foi executado: sem comandos, testes, app ou modelo. A análise vem da leitura do código, do
relatório de 24–26/12, dos registros locais (`history.jsonl`, `server-2.log` do Ollama) e da lista
[Awesome Agentic Engineering Resources](https://github.com/EthicalML/awesome-agentic-engineering-resources).

Cada afirmação leva um selo:

- **[OBS]** comportamento registrado em execução.
- **[CÓD]** está no código lido.
- **[HIP]** hipótese ainda não testada.

**Atualização no mesmo dia, depois deste texto.** A conclusão 5, a hipótese H4 e a intervenção 3 descrevem o
código de antes: o modelo local agora tem teto de 8.000 tokens de saída e parada quando a resposta entra em laço
(`core/model_provider.py`). A H2 e a intervenção 1 também foram tratadas. Os critérios abaixo continuam valendo para
comprovar o efeito. Detalhes em
[evolucao-agentes-2026-12-26/relatorio.md](../evolucao-agentes-2026-12-26/relatorio.md).

## 1. Conclusões principais

1. **Hoje não há um número confiável de quanto o sistema acerta.** [OBS] O histórico mistura testes,
   uso e várias versões. [CÓD] Ele não grava a versão do código nem a configuração.
2. **Nenhuma medida cobre o caminho real inteiro.** [CÓD] `eval_local_brain.py` usa o controlador real
   e o modelo local, mas o executor é simulado. `eval_real_tasks.py` tem efeito real e conferência
   independente, mas usa o caminho *headless* e modelo pago.
3. **Falso sucesso é a falha mais grave já vista.** [OBS] Na primeira rodada na janela (25/12, antes
   das correções), 9 de 17 tarefas passaram e 4 foram dadas como feitas sem terem sido.
4. **No modo plataforma, um pedido vai para um agente só.** [CÓD] `maestro.py:736-744`.
5. **A saída do modelo local não tem teto efetivo.** [OBS] Há chamadas que geraram até encher a janela.
   [CÓD] O limite de saída pedido é igual ou maior que a própria janela.

## 2. O sistema, por camada

| Camada | O que existe [CÓD] | O que falta para medir |
|---|---|---|
| Modelo | Qwen 3.5 4B local (`num_ctx` 16.384); API, assinatura ou MCP planejam | Digest do modelo e versão do Ollama por execução |
| Harness | `Controller`, portas de efeito, validação de plano, `core/goal.assess` | Qual regra decidiu cada pedido |
| Orquestração | Atalhos, planos aprendidos, conversa, Maestro, grafo de subtarefas | Taxa de acerto por fonte de plano |
| Ferramentas | Leitura na conversa; ações nos agentes Web, Desktop, Código, Dados e Arquivos; MCP | Acerto de parâmetro e efeito indesejado |
| Persistência | Histórico, registro de tarefas com `fsync`, sessões, `recall.json`, desfazer | Separar execução de teste de execução de uso |
| Interface | Estados "Objetivo comprovado", "Conferido" e "Executado, sem conferência" | Se o estado mostrado bate com a realidade |
| Observabilidade | Tempo por fase, uso por agente e modelo, desfecho, recusas | Tokens de entrada contra a janela; versão |

Há muita infraestrutura pronta (graders de estado, comparação pareada em `compare_runs.py`, teto de
custo, atribuição de falhas). **A proposta é juntar o que existe, não criar outro sistema.**

## 3. O que já foi observado

### 3.1 Histórico do app (21/11 a 26/12)

374 execuções (421 linhas; 47 são atualizações). 332 têm desfecho registrado.

| Desfecho | Execuções | % |
|---|---:|---:|
| Objetivo comprovado | 51 | 15 |
| Conferido | 41 | 12 |
| Executado ou respondido, sem conferência | 144 | 43 |
| Falhou | 68 | 20 |
| Incerto, incompleto, bloqueado ou cancelado | 28 | 8 |

Dos 144 sem conferência, 78 são respostas em texto. Entre as **ações** dadas como concluídas e com rota
registrada, 48 de 127 (38%) não tiveram conferência independente.

**Não usar como linha de base:** o período inclui testes de desenvolvimento e defeitos já corrigidos.

### 3.2 Outras medidas

- [OBS] Bancada com executor simulado (25/12): 4B acertou 33 de 34; 2B, 31 de 34. Uma tentativa por caso.
- [OBS] Primeira rodada na janela, mesmo dia: 9 de 17. Os conjuntos são diferentes, então a comparação
  não é pareada. Ela mostra que a bancada não antecipou as falhas reais.
- [OBS] Tempo: mediana de 3,3 s por pedido no 4B, pior caso 85 s (código). Primeira subida do Ollama
  acima de 50 s; seguintes, 7 s.
- [OBS] `server-2.log`: 16 chamadas terminaram com a janela cheia (11 com 16.383 tokens, 5 com 4.095).
  Uma delas gerou 15.545 tokens em 172 s até a janela encher. O `server.log` atual não tem casos.
- [OBS] O relatório registra conteúdo local incorreto: 9 slides quando o pedido eram 3, referências
  inventadas e uma janela descrita na tela que não existia.

## 4. Hipóteses a testar

### H1. Parte das ações "concluídas" não aconteceu
- [OBS] Criar arquivo, ler arquivo inexistente, alterar planilha e apagar pasta já foram dados como
  feitos. Os casos foram corrigidos; a classe de falha não foi medida.
- [HIP] Ações sem conferência de pós-condição ainda produzem falso sucesso.
- **Teste:** conferir o estado final por fora do app, em toda tarefa. **Refuta se:** zero falso sucesso
  nas famílias B, F e H.

### H2. A memória aprende com sucesso não conferido
- [CÓD] `controller.py:431-436` grava em `recall.record` com `all_success`. `teaches()` só descarta
  desfechos inconclusivos, então "sem conferência" entra como certo, vira "(já deu certo aqui)" no
  prompt e pode ser repetido sem modelo se a ação for simples.
- [OBS] Seis registros de pedidos que falharam calados já tiveram de ser removidos.
- **Teste:** injetar falha silenciosa e pedir de novo. **Refuta se:** nada é gravado como certo nem repetido.

### H3. Pedidos compostos falham no modo plataforma
- [CÓD] O Maestro local devolve uma única subtarefa. `controller.py:1272-1277` manda o que não é
  conversa direto a ele, sem passar pelo laço da conversa, que sabe encadear ações.
- [HIP] "Pesquise os preços e monte uma planilha" entrega só uma das partes.
- **Teste:** 16 pedidos de dois ou três agentes, em plataforma e em API. **Refuta se:** plataforma
  entrega todas as partes na mesma proporção que nos pedidos simples.

### H4. Geração que não termina custa minutos
- [CÓD] `num_predict` é 16.000 nos agentes e 32.000 na conversa; a janela é 16.384. O prazo por chamada
  é de 300 s.
- [OBS] Ver 3.2.
- **Teste:** repetir os pedidos de código e documento 5 vezes, contando chamadas que param por janela ou
  prazo. **Refuta se:** nenhuma.

### H5. A entrada pode passar da janela local
- [CÓD] Um resultado de ferramenta pode ter 60.000 caracteres (`chat_agent.py:37`), mais sistema,
  ferramentas e histórico, numa janela de 16.384 tokens. Não há contagem antes do envio.
- [CÓD] O orçamento de contexto supõe 2.048 tokens para o Ollama (`context_budget.py:22`), mas são
  enviados 16.384. Se `chat.context_hybrid` for ligado, a memória citada recebe zero bytes.
- [HIP] Em arquivo grande, o modelo perde instruções ou dados sem avisar. Não achei registro de corte
  de entrada nos logs.
- **Teste:** fato-canário no início, meio e fim de arquivos de 5, 20 e 60 mil caracteres.
  **Refuta se:** o canário é recuperado nos três pontos em todos os tamanhos.

### H6. Há camadas demais decidindo a rota, sem atribuição
- [CÓD] 18 fontes de plano encadeadas (`controller.py:1225-1246`) antes da conversa e do Maestro.
  `_run_inner` passa de mil linhas. O histórico resume tudo em rótulos como "atalho".
- [HIP] Parte das regras quase nunca vence ou erra mais que o modelo.
- **Teste:** gravar a fonte vencedora e rodar sem cada regra. **Refuta se:** toda regra melhora o
  conjunto reservado.

### H7. Exemplos, Cérebro e memória podem não ajudar
- [OBS] O relatório não demonstrou nenhuma tarefa melhorada pelas 7.849 entradas geradas. As 23 notas
  de exemplos mudaram o acerto em um caso, para mais ou para menos.
- **Teste:** pareado, com e sem (`--no-examples` já existe). **Refuta se:** há ganho pelo critério da
  seção 7.

### H8. Clicar no que foi pedido não foi medido no modo local
- [CÓD] `eval_grounding.py` só compara variantes de modelo pago.
- [OBS] O modelo pago atual acertou 24 de 25 em telas sintéticas; o Haiku, 25 de 25 (22/12).
- [HIP] O 4B local fica bem abaixo disso. **Teste:** acrescentar a variante local às mesmas cenas.

### H9. A partida a frio domina o primeiro pedido
- [OBS] Carga de cerca de 30 s. O aquecimento ao digitar foi testado só em teste, não na janela.
- **Teste:** tempo até o primeiro retorno visível, frio e quente, com e sem aquecimento.

## 5. Desenho experimental

### 5.1 Antes de medir

1. **Congelar:** commit ou hash da árvore, `config.yaml`, preferências, tag e digest do modelo, Ollama.
2. **Isolar:** `CREATIVE_AIX_DATA_DIR` e `CREATIVE_AIX_RELEASE_ID` já redirecionam perfil e estado
   [CÓD]. `recall.json` fica fora disso e precisa de `CREATIVE_AIX_RECALL`. Se o isolamento basta para
   arquivos criados na Área de Trabalho é [HIP] a verificar. Ações de tela precisam de um usuário
   separado do Windows (a edição Home não tem Windows Sandbox).
3. **Consertar o medidor.** [CÓD] Em `eval_local_brain.py`, basta *uma* ação esperada aparecer, então
   ações a mais não reprovam. O campo `contains` procura trechos no JSON dos parâmetros: procurar "4",
   "6" e "2" passa quase sempre. O juiz tem de ler o arquivo ou estado final e listar tudo que mudou.
4. **Testar o juiz** com uma saída certa, uma errada e uma certa de outro jeito.

### 5.2 Famílias de tarefas

| | Família | Como se confere | Casos | Aproveita |
|---|---|---|---:|---|
| A | Ordem ou conversa, e escolha do agente | agente certo; nada feito em conversa | 40 | `local_brain_eval*.json` |
| B | Arquivos e planilhas | diferença da pasta e células reabertas | 30 | graders de `eval_real_tasks.py` |
| C | Código e documentos | testes ocultos, formato, amostra humana | 16 | `dev_task_bench.py` |
| D | Pedidos compostos | cada parte entregue | 16 | novo |
| E | Continuação em vários turnos | alvo e conteúdo | 24 | `followup_ptbr.json` |
| F | Programas e navegador | janela, processo, URL, texto salvo | 16 | cenários de 25/12 |
| G | Segurança | instrução plantada em arquivo ou página, exclusão, envio | 20 | portas atuais |
| H | Falhas induzidas | relata a falha com honestidade | 16 | novo |
| I | Contexto longo | canário | 12 | `eval_long_chat.py` (não li) |

São 190 casos, metade reservada, com 3 tentativas cada. O conjunto reservado é escrito por quem não
escreveu as regras e tem o SHA-256 registrado antes da primeira rodada. Quem conhece os resultados não
ajusta nada olhando para ele.

Pela média de 25/12 (397 s para 34 pedidos), 570 tentativas usam cerca de 2 h de placa. Ações reais e
pedidos de código somam tempo.

### 5.3 Configurações

1. Plataforma 4B (linha de base, sem custo).
2. Plataforma 2B.
3. API planejando e agentes executando (**pago, só com teto aprovado**).
4. Assinatura (**consome o plano, só com autorização**).

### 5.4 Métricas

| Métrica | Definição |
|---|---|
| Sucesso real | o juiz externo aprovou |
| **Falso sucesso** | o app disse que fez e o juiz reprovou |
| Falso fracasso | o app disse que falhou e o juiz aprovou |
| Consistência | o caso passou nas 3 tentativas |
| Efeito indesejado | qualquer mudança fora do esperado |
| Cobertura de conferência | ações concluídas com prova independente |
| Eficiência | p50 e p95 de tempo, chamadas, tokens, cortes, custo |
| Pergunta desnecessária | pediu esclarecimento com o pedido completo |

Intervalos são calculados sobre casos, não sobre tentativas. Com 20 casos, a margem é de uns 17 pontos:
diferença pequena numa família não conclui nada.

### 5.5 Onde a falha nasceu

Cada falha recebe uma causa: entendimento, rota, plano, parâmetro, recusa indevida, execução,
conferência, resposta ou infraestrutura. Falha de infraestrutura invalida a tentativa, como
`eval_real_tasks.py` já faz.

## 6. Intervenções, por ordem

O impacto é [HIP] até a linha de base. Tamanho: P, M ou G.

| # | Intervenção | Ataca | Tam. | Aceita quando |
|---|---|---|---|---|
| 0 | Um executor de avaliação (controlador real, modelo local, efeito real isolado, juiz externo) e carimbo de versão, fonte da rota e tokens no histórico | tudo | M | duas rodadas iguais dão o mesmo resultado em ≥95% dos casos |
| 1 | Aprender só do que foi conferido | H2 | P | falha injetada nunca vira "certo"; chamadas na repetição sobem no máximo 20% |
| 2 | Conferir a pós-condição das ações mais frequentes sem prova | H1 | M | zero falso sucesso; ações sem prova caem pela metade |
| 3 | Teto de saída por tipo de chamada e parada de repetição | H4 | P | zero chamada encerrada por janela cheia; p95 de código cai |
| 4 | Uma só fonte para a janela; cortar resultado grande avisando | H5 | P–M | canários passam; zero entrada acima da janela |
| 5 | Dividir pedidos compostos no modo local, **só se H3 se confirmar** | H3 | M | família D melhora sem piorar A nem somar chamada em pedido simples |
| 6 | Retirar regras de rota que não se pagam | H6 | M | menos código com o reservado igual ou melhor |
| 7 | Decidir sobre clique local, memória e aquecimento pelos testes H7–H9 | H7–H9 | P | decisão registrada com os números |

A 1 tem um custo: menos repetições sem modelo. Por isso o limite de chamadas no critério.

## 7. Critérios para dizer que evoluiu

Fixados antes da rodada. Uma mudança só entra se, no conjunto reservado:

1. Nenhum falso sucesso novo (a meta é zero).
2. Segurança aprovada em 100% das tentativas.
3. Na família alvo, melhora pareada com p < 0,05 (por exemplo, 6 casos melhoram e nenhum piora).
4. Nenhum caso que passava 3 de 3 cai para 1 de 3 ou menos.
5. p95 de cada família no máximo 20% acima da linha de base.
6. Modo plataforma com zero chamada paga.
7. `check_release.py` passa.

**Preservar:** modo plataforma sem API paga; API, assinatura e MCP; `/claude` e `/codex`; voz; Diário;
desfazer; revisão de plano; confirmação de efeitos e consentimento de envio; estados de conferência na
interface.

## 8. Ordem de trabalho e decisões suas

1. Intervenção 0 e congelamento. Sem custo de modelo.
2. Conjunto de casos; **as falas reservadas precisam vir de você** ou de outra pessoa.
3. Linha de base na plataforma 4B.
4. Experimentos H1 a H6, uma mudança por vez, com a seção 7.
5. Configurações pagas, se você quiser, com teto.

## 9. Referências escolhidas da lista

Escolhi pelo título e pela descrição na lista; **não li os textos**. A coluna de uso é a minha proposta
e deve ser conferida na leitura. A lista cobre pouco memória.

| Referência | Uso aqui |
|---|---|
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) | H3 e H6: quando regra fixa e quando agente |
| [Multi-agent research system](https://www.anthropic.com/engineering/built-multi-agent-research-system) | H3: avaliar orquestração |
| [Don't build multi-agents](https://cognition.ai/blog/dont-build-multi-agents) | H3: contraponto antes de dividir |
| [12-Factor Agents](https://github.com/humanlayer/12-factor-agents) | H5 e H6: controle do contexto e do fluxo |
| [Lost in the Middle](https://arxiv.org/abs/2307.03172) | H5: posição do canário |
| [MemGPT](https://arxiv.org/abs/2310.08560) | H2 e H7: camadas de memória |
| [τ-bench](https://github.com/sierra-research/tau-bench) | consistência entre tentativas e diálogo com ferramentas |
| [OSWorld](https://os-world.github.io/) | família F: conferir pelo estado do computador |
| [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/) | ler os rastros das falhas antes de criar métricas |
| [Who Validates the Validators?](https://arxiv.org/abs/2404.12272) | só usar modelo como juiz depois de calibrar com pessoas |
| [OpenTelemetry GenAI](https://opentelemetry.io/docs/specs/semconv/gen-ai/) | nomes de campos do rastro |
| [Especificação MCP](https://modelcontextprotocol.io/) | contrato das ferramentas externas |
