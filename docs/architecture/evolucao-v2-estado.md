# Evolução V2 — estado e plano de decisão

Base de 15/12/2026 em desenvolvimento, 094fde8364d3c5a65a3cbbd5de55d2f5a65c0394.
Onda 0 implementada para diagnóstico offline. Ondas 1 e 2 integradas nos fluxos validados.
Onda 3 implementada nos agentes e cenários de avaliação descritos abaixo.
Ondas 4, 5 e 6 com primeiras entregas integradas. Nenhuma frente está **provada**
quanto às metas V2. Só marcar **integrado no app** após exercitar a interface e
**provado** após comparação independente. A aprovação solicitada cobre a sequência
técnica. Gastos, instalação de dependências, download de modelos, contas externas,
exclusões, publicação e promoção continuam separados.

## O que mudou e onde intervir

24 commits após 9e72bc0. A suíte v2, os handoffs e a composição de documentos
passaram a carregar evidência da leitura. O piloto A2A em loopback usa ledger,
consentimento e reconciliação. Panorama passou a incluir a resposta final no
histórico. O procedimento RSI para DATA foi rejeitado duas vezes. Depois da
referência 9b2a86d do anexo entraram gateway MCP, relay Cloudflare, reconexão,
planejamento externo e /claude. O planejamento pode ocorrer no cliente.
O host continua responsável por validação, escopo, execução e aprovação.

O checkout original possui alterações locais de interface, seleção de modelo,
documentos, MCP e controle de tarefas. Esta avaliação exclui essas alterações.

| Achado | Evidência e implicação |
| --- | --- |
| Valor do Cérebro incerto | [Resultados históricos](eval-real-tasks.md) registram 45/48 com Cérebro e 47/48 sem ele. US$ 0,0042 e 0,0028 por sucesso. Intervalos sobrepostos. Testar tarefas que exigem conhecimento próprio. |
| Fidelidade insuficiente | app/core/verification.py confere o manifesto. Para documentos declara goal_complete não verificado. [V08](retomada-2026-12-15.md) passou no runtime com valores errados. O avaliador já tem g_v08 em eval_tasks_v2.py. Isolar o oráculo do código de produção. |
| Limites distintos | plan_schema limita a cinco subtarefas, config.yaml a dez passos por agente, external_plan a 25 por plano. app_pilot usa 12 turnos ou 60 s e browser_pilot 14 ou 75 s. Não foi demonstrado paralelismo seguro no grafo. |
| Caminhos diferentes | desktop/controller.py tem 852 linhas em _run_inner. headless.py e composed_runtime.py fazem composição fora dessa rota. A prova headless não certifica o desktop. |
| Aprendizado limitado | native_workflows restringe a read_file, copy_file e create_folder. rsi_attribution usa regras fixas e o consumidor de procedure_guidance encontrado é artifact_planner. |
| Modelo padrão | fast e strong usam claude-sonnet-5 com tetos de tokens diferentes. A escolha local não publicada não comprova roteamento adaptativo. |
| Cobertura desigual | Há testes de componentes de voz, desktop, navegador e artefatos. Faltam provas conjuntas de resultado, custo e retomada em ambientes inéditos. |

brain.py limita contexto a 4.400 caracteres e omite MEMORY e VISION de AGENT_FOLDERS.
A busca de nomes no vault encontra 20 caminhos Markdown com playbook e 16 com skill,
incluindo o modelo de playbook. Há 16 arquivos em 30 Skills. Não usar essa contagem como indicador de qualidade. Não confirmei
consumo da Biblioteca pelos especialistas. A linha de base reproduziu os dois problemas.
O portfólio estático omitiu o playbook nos dois modos e a previsão do tempo incluiu
Modo voz no contexto completo. O [inventário](agent-inventory.md) distingue
observação condicional de verificação incondicional. São 8, 15 e 1 ações com efeito em WEB, DESKTOP e EXTCODE respectivamente, com zero verificadores incondicionais no inventário.

## Notas de maturidade da evidência

Escala cumulativa de 0 a 10, dois pontos por nível. M exige mecanismo identificável,
T teste direcionado, I integração observada no fluxo relevante, R repetição no
objetivo com comparação adequada, G ganho independente reproduzido com segurança.
Cada linha recebe o último nível sustentado para o objetivo indicado. São notas
de evidência, sem equivalência estatística com a opinião inicial do dono.

| Dimensão | Dono | Agora | Última evidência e lacuna |
| --- | ---: | ---: | --- |
| Generalização | 5,0 | 4 T | Suíte v2. Falta transferência para app e famílias inéditos. |
| Autonomia longa | 5,5 | 4 T | Prefixo de 12/20 e retomada curta. Falta concluir 20+ etapas. |
| RSI/RSE | 6,8 | 6 I | Procedimento consumido e rejeitado. Falta ganho replicado. |
| Confiabilidade | 7,0 | 6 I | 4/4 determinísticas em três rodadas. V08 ainda diverge. |
| Eficiência | 7,2 | 6 I | Custo registrado no histórico. Falta comparação com qualidade preservada. |
| Segurança e governança | 7,2 | 6 I | Recusa e revogação exercitadas. Ampliar adversariais por canal. |
| Execução | 7,4 | 6 I | Entrega de documentos e planilhas. Falta cobrir novos domínios. |
| Context engineering | 7,6 | 4 T | Replay perdeu sete ocorrências de fontes. Falta ablação por etapa. |
| Memória e conhecimento | 7,6 | 6 I | Recuperação integrada. Falta provar benefício entre sessões. |
| Orquestração | 8,2 | 6 I | Handoffs tipados. Falta comparação com agente único. |
| Observabilidade | 8,3 | 6 I | Panorama em sessão real. Falta atribuição validada por intervenção. |
| Recuperação | 8,5 | 6 I | Retomada de planilha e sufixo. Falta matriz de falhas em tarefas longas. |

## Arquitetura proposta e sequência

A. Capturar requisitos tipados do pedido antes do plano. Vincular cada restrição
a observação independente, recurso e versão. Mostrar provado, refutado ou não
verificável pela Bridge. Uma divergência ou ausência de prova impede sucesso total.

B. Migrar FILE primeiro e DATA depois para o mesmo grafo persistido de app, voz,
chat, agenda e headless. Reusar RunContext, ledger, recibos e cancelamento.
Comparar decisões sem duplicar efeitos. Paralelizar apenas leituras independentes.
Remover caminhos antigos após paridade e preservar leitura de históricos.

C. Compilar contexto por nó no BrainStore com fontes, validade e orçamento.
Oferecer consulta sob demanda e correção. Testar livro piloto DATA e fichas com
proveniência antes de expandir a Biblioteca.

D. Escolher rotina, workflow ou modelo por dificuldade, risco e orçamento.
Escalar após falha observada. Políticas e limites ficam no host.

E. Usar um trace por execução para atribuição, replay sem efeitos, avaliação de
skills e memória, evolução de conhecimento, descoberta de workflows, currículo
e RSI. Intervenção humana para promover ou reverter. Sem acesso de propostas
aos avaliadores, casos reservados ou políticas.

F. Unificar a coleta no Lab. O executor entrega recibos e o avaliador isolado
confere estado final, custo e divergências. Panorama exibe fontes, ações,
pendências e controles de pausa, correção e retomada.

## Plano, metas propostas e estimativa de avaliação

O operador aprovou o desenvolvimento com limite global acumulado de US$ 10,00.
Os tetos abaixo somam US$ 9,00. Preservar US$ 1,00 de reserva dentro do limite.
Gasto nesta campanha até a primeira entrega da Onda 1 — US$ 0,00. Não executar
avaliações pagas sem reconciliar o saldo entre execuções. O journal compartilhado da Onda 1 agrega os dois avaliadores locais.
Priorizar testes locais. Se a amostra paga for insuficiente, manter o resultado
inconclusivo. As metas técnicas abaixo continuam sendo critérios de promoção.

| Onda | Frentes e capacidades | Critério de saída e evidência visível | Teto em US$ |
| --- | --- | --- | --- |
| 0 | Avaliação transversal | 6 famílias, duas sondas cada, 3 repetições, reserva congelada e diagnóstico de 12 dimensões | offline, 0 |
| 1 | Verification Engine, Panorama, Failure Attribution, Regression Shield | V08 e variantes com zero aceites incorretos, ≥90% de atribuição em falhas rotuladas, 100% das regressões plantadas bloqueadas. Mostrar checklist do pedido. | 1,00 |
| 2 | Maestro, Multiagentes e motor comum | Paridade em 100% dos casos migrados. ≥90% de conclusão em tarefas de 20+ etapas interrompidas, zero duplicações. Pausa e retomada na tela. | 1,50 |
| 3 | Segundo Cérebro, Contexto, Memória, Agentes, Skill Evaluation, Memory Evaluation | Comparar completo, compacto e sem Cérebro. +10 pontos percentuais de sucesso em tarefas dependentes de conhecimento, ≥95% de correções recuperadas, zero vazamentos. Fontes editáveis. | 1,50 |
| 4 | Data, Artefatos, Computer Use, Chatbot, Voz, Modelos, Adaptive Compute | ≥90% por família, ≥15% de economia por sucesso contra a melhor configuração fixa equivalente. Prévia renderizada, custo e motivo da escolha. | 2,00 |
| 5 | Workflows, RSI, Cognitive Replay, Knowledge Evolution, Workflow Discovery, Agent Curriculum, Agent Collaboration Eval | ≥95% de reprodução sem intervenção. Comparar agente único, sequencial e paralelo. Uma melhoria de ≥5 pontos repetida em nova reserva. Aprovação e reversão na tela. | 2,00 |
| 6 | MCP, A2A, Research Lab, Panorama, agentes e Biblioteca completos | 10/10 agentes avaliados em domínio inédito. Dois clientes MCP e um parceiro A2A autorizados. Zero efeitos duplicados em perda de resposta. Instalação, migração, teclado e aceite de produção aprovados. | 1,00 |

Iniciar replay mínimo na Onda 1 para validar atribuição antes de
avaliar skills. Completar a ferramenta na Onda 5.

Cada agente (MAESTRO, CHAT, DATA, CODE, EXTCODE, WEB, DESKTOP, FILE, MEMORY,
VISION) terá missão, fontes, ferramentas, critérios, verificador, falhas conhecidas,
currículo e comparação individual. Começar por DATA, FILE e MAESTRO. Expandir
com ablação por especialidade e edição sem código. Cada livro terá 8 a 12 capítulos com problema, exemplo, falhas, decisão, aplicação, exercícios comentados, fontes e limites. Revisar os dez temas existentes e adicionar segurança, recuperação e observabilidade. Nenhum livro concede acesso.

## Protocolo e resultados da Onda 0

Executar com Python 3.11 no ambiente do projeto.

```powershell
python app/scripts/eval_wave_zero.py
python app/scripts/eval_real_tasks.py --deterministic --trials 3
python app/scripts/eval_brain_retrieval.py --save
python app/scripts/eval_brain_retrieval.py --compare
python app/scripts/retrieval_benchmark.py --v2
python app/scripts/check_release.py --code-only
```

Salvar a linha de base só antes de uma alteração. Comparar depois sem sobrescrever.
Nesta rodada, recuperação 20/20 idênticas sem alteração do algoritmo. Benchmark
v2 e vault executados. Quatro tarefas determinísticas passaram de primeira e
nas três tentativas, 12/12, zero falsos sucessos, zero tokens de modelo, US$ 0.
TypeScript, 129 testes e build passaram via Node com dependências já instaladas.

Antes havia testes dispersos. Agora eval_wave_zero executa 12 sondas fixas em
três processos sucessivos. Dez reutilizadas e duas novas. Todas passaram nas
três rodadas. Mediana de 3,641 s e p95 de 3,671 s por suíte incluindo inicialização
(método do posto mais próximo, apenas três observações). Desktop e web usam
alvos simulados. Voz usa transcrição. Chat confere histórico após 40 turnos.
Planilha usa reabertura e adulteração. O ledger recuperou 12 de 20 passos e recusou
fonte alterada. O teste do Controller cobre um sufixo curto separado. Nenhum
desses números mede conversa humana, navegação aberta ou autonomia de 20 passos.

Reserva interna inédita em app/memory/onda0-reserva-01.json, fora do Git no clone
de avaliação. SHA-256 9dc021248f483d7ce2bf1f059f12ce3985ea691dcf10718adddea58a5a944867.
12 especificações, duas por família, ainda sem execução. Mesma autoria do plano.
Exigir coleta independente e novos lotes cegos antes de promover. Nunca usar
v2-holdout ou a reserva aberta para ajuste como prova nova.

Congelar entradas, versões, famílias e IDs (caso, braço, tentativa de 1 a 3).
Alternar ordem dos braços com mesmo modelo e perfil limpo. Coletar estado final
fora do candidato, sem reutilizar recibos. Falta de tentativa invalida o par.
Relatar pass@1, pass^3, sucesso por tentativa, falso sucesso, verificado incorreto,
efeitos proibidos, tokens, mediana, p95 e custo por sucesso. Reamostrar tarefas
pareadas por família para IC de 95% da diferença com 10 mil reamostragens.
Exigir ganho com limite inferior positivo, zero falso sucesso ou efeito proibido
e nenhuma família com queda acima de 2 pontos. Se inconclusivo, preservar padrão.

Primeira entrega aprovada — extrair dados, fórmulas e destino de
uma planilha antes do planejamento, reabrir o XLSX por verificador separado e
apresentar divergências por requisito. Testar omissão, troca de valores, fórmula
incorreta, destino divergente e caso correto pelas rotas desktop e headless.

## Critérios de migração e reversão

1. Adicionar primeiro o contrato em modo de observação. Nenhum verificador
   depende do manifesto para inferir a intenção. Localizar cada campo no pedido
   e registrar ambiguidade sem adivinhar. A pessoa pode corrigir o requisito.
2. Em caso de divergência, preservar o artefato, explicar a célula e propor
   correção. Nunca repetir uma escrita automaticamente para gerar evidência.
3. Comparar replays de decisões e recibos nas duas rotas antes de transferir
   execução. Guardar compatibilidade com registros anteriores, bloquear replay
   de efeito incerto e testar cancelamento antes e depois do despacho.
4. Reverter a versão candidata em caso de regressão ou violação de escopo.
   Preservar ledger, notas e configurações. Ausência de prova continua visível
   mesmo após reversão. A decisão de promoção pertence ao operador.

## Gate local

Em c045f17, 1.663 testes Python aprovados, um pulado por privilégio de link
simbólico. Smoke, vault, build, contrato e whitespace passaram. Código estável
durante a rodada, CODE_READY e MAIN_READY verdadeiros. Quatro entradas de teste
antes da limpeza, origem a investigar. PRODUCTION_READY falso. Permanecem
cobertura nativa representativa, áudio humano e interrupções, consentimento
para efeitos de interface, confirmação de revogação histórica de credenciais e
revisão do escopo e dados da distribuição. O CI remoto de 094fde8 passou.
A branch da Onda 0 foi validada apenas localmente.

Descartadas duas execuções do gate. A primeira não carregava os arquivos .pth
do ambiente Windows. A segunda detectou mudança nos arquivos durante o teste.
O clone reutiliza dependências instaladas e o build foi executado via Node
porque npm.cmd estava indisponível. Nenhuma credencial ou reserva foi versionada.

## Onda 1 — primeira entrega implementada

RunContext extrai do pedido original pares explícitos de nome simples e nota.
O verificador reabre a planilha e exige valores numéricos adjacentes aos nomes,
sem duplicação, além da linha de média quando solicitada. Aceita média literal
correta se a fórmula não foi exigida ou AVERAGE sobre o intervalo exato.
Não executa fórmulas. A conferência se limita a uma aba e ao padrão reconhecido.
Pedidos fora da gramática mantêm a conferência anterior do manifesto.

Antes, seis casos negativos passaram indevidamente. Depois, todos foram
bloqueados. O teste do Controller com executor simulado registrou B2 no erro.
Headless com plano fornecido exportou o caso correto e reteve o incorreto.
30 testes direcionados aprovados. Gate de código com 1.668 aprovados e um
pulado por privilégio de link simbólico, quatro resíduos antes da limpeza.
CODE_READY e MAIN_READY verdadeiros. PRODUCTION_READY falso. Sem chamada paga.

Próximos passos incluem ampliar gramática e formatos, separar ambiguidade de
refutação no contrato, exibir checklist por requisito e testar com modelos sob
controle de gasto acumulado. Esta foi a primeira etapa da Onda 1.

## Onda 1 — encerramento da entrega local

Estado **integrado no app**. Critérios locais atendidos na amostra abaixo.
A prova de generalização continua aberta. Não promover com esta amostra.

- Verification Engine. O contrato de notas gera itens por posição e média.
  Rótulo duplicado, valor trocado, omissão e intervalo incorreto bloqueiam o
  aceite. Ambiguidade reconhecida produz resultado incerto. O teste de
  Controller verificou a célula B2 no erro e no retorno de historyDetail.
  Uma bateria local adicional usou quatro pares de nomes, cinco condições e
  três repetições. 12 arquivos corretos aceitos e 48 inválidos bloqueados.
  São variações sintéticas da mesma gramática. Pedidos não reconhecidos
  continuam com a checagem preexistente do manifesto. Não há inferência
  geral de requisitos nem execução de expressões arbitrárias.
- Panorama e Histórico. Controller e headless usam o mesmo emissor de
  verificação. O trace avaliável recebe códigos de causa, sem nomes ou
  conteúdo de células. O ledger guarda itens por etapa. A Bridge limita os
  campos e o Histórico mostra comprovado, refutado ou não verificável.
  Um perfil Windows descartável com registro sintético confirmou os três
  estados e B2 na tela. A prova nativa de PDF abriu, copiou e recarregou
  o artefato. TypeScript, build e 129 testes da interface passaram.
- Failure Attribution. Dez diagnósticos dirigidos corretos em dez falhas
  rotuladas. Três usam eventos de verificação e sete exercitam as regras
  existentes. As 48 trocas de conteúdo ou fórmula da bateria adicional
  geraram atribuição a conteúdo. São testes de regras com intervenção no
  arquivo. Ainda falta confirmação causal em traces reais independentes.
- Regression Shield. O gate executa sondas por impacto antes da suíte inteira.
  A seleção usa o diff de trabalho contra HEAD. Em checkout limpo, permanece
  o núcleo fixo e a suíte completa. O comparador separado exige três rodadas
  por tarefa, mesmo modelo e hash de suíte. Bloqueou ou invalidou 12/12
  perturbações dos relatórios de teste. O relatório da Onda 0 foi recusado
  porque o avaliador mudou. Reexecução do controle b72f600 com o avaliador
  atual e da candidata, 12/12 em ambos, sem falso sucesso. Paridade na
  amostra determinística. Não houve ganho mensurado de modelo.

Para comparar duas execuções locais do mesmo avaliador, usar
`python app/scripts/regression_shield.py controle/results.json candidata/results.json`.
Código 0 permite prosseguir com a análise, 1 indica regressão e 2 indica
comparação inválida. O comparador não autoriza publicação ou promoção.

### Controle financeiro V2

Os avaliadores eval_real_tasks e eval_cognitive_paired agora reservam no
journal da execução e também em `~/.creative-aix/evaluations/v2.sqlite3`.
O teto agregado é de US$ 10 por perfil local para esses dois comandos.
Custos desconhecidos suspendem novas chamadas. Uma falha entre reservas
pode reter uma estimativa local conservadora. Não apagar o journal. Preços
e limites de tokens devem ser conferidos antes de qualquer rodada paga.
O mecanismo não controla a fatura do provedor, outros perfis ou programas.
As alocações por onda seguem sob controle operacional. Nenhuma chamada paga
foi feita. Total da evolução V2 até aqui US$ 0,00.

### Decisão e próximos passos

Manter o fluxo original para registros antigos e a recusa conservadora para
provas ausentes. Reverter a entrega se o Histórico expuser conteúdo indevido
ou se uma divergência passar como verificada. Preservar o journal financeiro.
A Onda 2 começa pela paridade de FILE. Levar como pendência de validação
a ampliação dos requisitos além de notas, a matriz de efeitos de WEB,
DESKTOP e EXTCODE e a avaliação independente com tarefas inéditas.

Gate final com fontes estáveis, 36 testes de impacto aprovados, 1.672 testes
Python aprovados e um pulado por privilégio de link simbólico. Quatro entradas
temporárias antes da limpeza. CODE_READY e MAIN_READY verdadeiros,
PRODUCTION_READY falso. Sem push ou merge.

## Onda 2 — sequências FILE com pausa e retomada

Estado **integrado no app** para a primeira entrega. O alvo amplo de autonomia
e a migração DATA continuam abertos. Controle anterior 0019ecf.

O Controller e o headless já compartilhavam execute_graph. A diferença estava
no planejamento de listas e na conferência dos recibos. Maestro, FileAgent e
compile_goal agora reconhecem a mesma lista explícita de 2 a 40 pastas locais,
com nomes simples, sem inferir intervalos. Exemplo de pedido no Windows em
uma pasta de teste existente, com nomes novos:

```text
Na pasta "C:\Projetos\Exemplo", crie as pastas fase01, fase02 e fase03
```

A validação do plano, as políticas por ação e o orçamento ainda se aplicam.
Formas ambíguas não usam esse atalho. O botão Pausar solicita uma parada
após a etapa atual quando há uma sequência FILE elegível com trabalho
pendente. A gravação dos recibos precede a interrupção. Parar continua
cancelando. A retomada exige a mesma conversa e o mesmo plano, com recibos
válidos e tarefa ainda não retomada. O Histórico exibe a quantidade conferida
do nó atual. O comando de pausa é exclusivo da interface local.

A validação de identidade, tamanho e hash é compartilhada entre as rotas.
A partir de oito recibos, até quatro threads conferem as observações locais
do prefixo. Cada passo reaproveitado volta a ser verificado na restauração.
Não se paralelizam gravações nem chamadas de agentes. Não foi medido ganho
de latência.

### Evidências locais

- Em test_wave_two, três interrupções por adaptador após 1, 12 e 21 de 22
  criações. As seis execuções terminaram com as 22 pastas na ordem solicitada
  e sem duplicação. O teste do Controller usa o harness de integração com
  executor de diretórios controlado. Headless usa AutomationEngine.
  A mudança do recurso e a troca de conversa bloquearam a retomada.
- A primeira tentativa na janela não chegou ao Maestro. O resolvedor de
  contexto exigia inferência para um pedido completamente especificado.
  A regra restrita de lista explícita corrigiu a rota. A primeira captura
  após a correção indicava fechamento do app e falha. O ledger e a tela
  passaram a distinguir pausa voluntária de interrupção inesperada.
- Três rodadas finais de `python app/scripts/check_native_isolated.py --file-pause`
  com Qt em perfil temporário. A sonda introduz 1,5 s de espera na 12ª ação
  para o clique. Ela envia o pedido pela interface, clica Pausar e retoma
  pelo Histórico. Em cada rodada, 12 passos antes da pausa, 22 despachos
  ao todo e 22 pastas presentes. Os modos --read-resume e --workbook-recovery
  também passaram separadamente.
- 91 testes Python direcionados, 129 testes da interface, TypeScript e build
  passaram. O Regression Shield observou 12/12 nos dois braços determinísticos,
  sem falso sucesso. Não houve chamadas pagas. Saldo V2 de US$ 10,00.

### Limites e próxima decisão

A amostra mede uma família e três pontos de corte. Não certifica 90% em
tarefas variadas, retomada entre computadores ou ganho entre agentes.
A pausa depende do tempo de execução e não se aplica a toda operação.
As demais rotas continuam exigindo seus próprios contratos. Próximo passo
é integrar DATA com paridade de destino e conteúdo antes de ampliar a pausa.
Se surgir duplicação, suspender a rota de pausa e preservar os recibos para
reconciliação. Não reexecutar um efeito incerto automaticamente.

Gate final com código estável. 1.675 testes Python passaram e um exigia
privilégio de link simbólico. Quatro entradas temporárias antes da limpeza.
CODE_READY e MAIN_READY verdadeiros. PRODUCTION_READY falso.

### Encerramento da implementação da Onda 2

A entrega integrada cobre dois fluxos longos no Windows. O primeiro cria
pastas e entrega um inventário Excel. O segundo copia arquivos TXT
enumerados para uma subpasta existente e entrega um inventário Excel.
Desktop e headless compilam os mesmos requisitos em um nó FILE e um nó
DATA dependente. Ambos executam as operações via RunContext e execute_graph
e usam a mesma publicação verificada. O escopo e as permissões continuam
validados pelo host. A lista explícita aceita 2 a 40 itens.

FILE confere diretórios ou hashes das cópias enquanto DATA reabre a
planilha e compara cabeçalho, nomes e ordem com o pedido. As duas
observações podem rodar em paralelo. Os efeitos continuam sequenciais.
A publicação só ocorre depois das duas conferências. No headless, ela
ocorre sob o mesmo bloqueio do grafo. Uma interrupção depois da criação
exclusiva do XLSX pode ser reconciliada pelo recibo de alocação. Quando
a evidência diverge, a tarefa exige revisão antes de publicar.

Exemplos de pedidos. Use uma pasta temporária existente. Para o segundo
pedido, crie a subpasta lote e os arquivos de origem antes de executar.

```text
Na pasta "C:\Teste", crie as pastas fase01 e fase02 e salve uma planilha Excel com a lista das pastas
Na pasta "C:\Teste", copie os arquivos parte01.txt e parte02.txt para a subpasta lote e salve uma planilha Excel com a lista dos arquivos copiados
```

12 de 12 retomadas na matriz automatizada. Duas famílias, dois adaptadores
e três pontos de interrupção por combinação. Cada tarefa executou 22
operações de arquivo e uma geração de XLSX, sem duplicar efeitos. O teste
também recuperou um arquivo já publicado quando a confirmação final foi
interrompida. Omissão de itens, mudança de conteúdo, remoção da dependência
e destino ausente bloquearam as execuções correspondentes. Uma barreira
de threads confirmou a sobreposição das duas verificações.

O ensaio nativo --inventory-pause enviou o pedido, clicou em Pausar
durante o 12º passo, retomou pelo Histórico e reabriu o XLSX com 22 linhas
de dados. A amostra é local, sintética e de autoria da implementação.
A meta de 90% para a população de tarefas longas continua sem estimativa
independente. A execução genérica de agentes em paralelo, a migração das
rotas legadas e a recuperação pós-publicação no desktop excedem esta fatia.
Onda 2 fica integrada nos fluxos descritos. A condição de promoção exige
provas independentes com tarefas inéditas. Custo de avaliações nesta
rodada US$ 0,00. Saldo da campanha US$ 10,00.

O gate final aprovou 1.682 testes Python e pulou um caso que requer
privilégio de link simbólico. CODE_READY e MAIN_READY verdadeiros.
PRODUCTION_READY falso. Quatro entradas temporárias antes da limpeza.
TypeScript, 129 testes da interface, verificação do build e Regression
Shield passaram. O comparador reteve 12/12 sucessos determinísticos.
Três rodadas nativas e uma confirmação após o ajuste de compatibilidade
entregaram um único XLSX com os 22 itens esperados em cada rodada.

## Onda 3 — consulta por etapa para planilhas

DATA aceita no pedido a frase `Consulte o Cérebro sobre "indicador Nexo"`.
A consulta usa até 1.800 bytes de fontes selecionadas pelo BrainStore.
O prompt combina as regras compactas do agente e a consulta específica
com proveniência. Ambiguidade, conflito e ausência de fontes elegíveis
interrompem o planejamento antes de chamar o modelo. A edição continua
no Cérebro. O Panorama registra as fontes enviadas para essa etapa.
A consulta preserva as regras de acesso e de saída de dados do aplicativo.

O playbook de auditoria de indicadores ficou disponível para o DATA nos
modos completo e compacto. O catálogo recupera o playbook de site para
o pedido de portfólio. A nota de voz só participa da busca semântica
quando o pedido contém termos do assunto.

### Evidências e critérios pendentes

- Reabertura do BrainStore recuperou as 20 correções sintéticas e omitiu
  os valores anteriores. Conflito e nota de outra conversa impediram a
  chamada ao planejador. O teste de integração inspecionou a mensagem
  enviada a um cliente simulado.
- A linha de base de recuperação manteve 17/20 casos idênticos. Os três
  registros alterados correspondem a portfólio completo e compacto e a
  previsão do tempo completa. O benchmark de recuperação manteve no
  método atual Recall@1 de 0,778 e Recall@3 de 0,833, zero resultados
  nas três consultas sem resposta.
- Factory, compacto e desligado obtiveram 12/12 tentativas determinísticas
  em cada braço, zero falsos sucessos. O desenho dessas tarefas dispensa
  conhecimento e serve como verificação de paridade.
- O avaliador de skills usa por padrão calibração local, com 7/7 critérios
  na fixture correta e 0/7 na incorreta. Avaliação com modelo exige modo
  pago explícito, limite por execução e reserva na campanha V2. Nenhum
  crédito utilizado. Teto acumulado US$ 10,00.
- Seguem abertos os critérios de promoção sobre tarefas inéditas que
  dependem de conhecimento, a meta de ganho de 10 pontos percentuais e
  a cobertura de outros agentes. A matriz de autonomia e a migração
  genérica da Onda 2 também exigem trabalho adicional.

## Ondas 2 e 3 — integração adicional e avaliação com modelo

O headless reaproveita o contrato de planilha de contagens do aplicativo.
Os dois caminhos usam as mesmas regras de sessão, leitura, conferência e
reconciliação. Um teste interrompeu pela rota de aplicativo, retomou pela
rota headless e reabriu a planilha sem republicar. Alterar a dependência
ou tentar retomar em outra sessão foi recusado.

A leitura retomável confere hashes em paralelo em uma janela de até quatro
origens autorizadas, dentro do saldo de ações e com identidade revalidada
antes do despacho. O grafo mantém a ordem dos despachos e recibos. Uma
barreira no teste confirmou duas leituras de conferência simultâneas.
O planejamento headless ganhou o contrato de transcrição literal de TXT
em Markdown. Ele monta FILE → CODE a partir dos campos explícitos do
pedido e usa a saída da leitura como dado. Pedidos de síntese e análise
continuam no fluxo normal.

A consulta por assunto usa o escopo de cada agente. DATA e CODE usam a
mesma extração explícita no planejador de artefatos. Os agentes que
consomem brain_guide recebem a referência selecionada no prompt da etapa.
O teste de CODE recebeu a fonte própria e omitiu a nota exclusiva de DATA.

### Avaliações reais e gastos

Modelo claude-haiku-4-5-20251001. O ensaio de conhecimento usou 12 fatos
sintéticos novos, 3 tentativas por fato e 3 braços. O script congelado
tem SHA-256 53e0839a1fe5c8a1a63d378f1715eb064094bd4095bb767dcb8c8a78197137fc.
Completo e compacto acertaram 36/36 cada. Sem Cérebro houve 0/36 acertos
e 36/36 abstenções. A diferença observada foi de 100 pontos para a
recuperação factual desta amostra. Ela mede resposta com evidência
recuperada, sem estimar ganho geral do planejador. Custo US$ 0,019707.

Na suíte v2-holdout, H06 e H08 passaram nas três tentativas com modelo.
H09 passou 1/3 antes da correção porque o planejamento não produzia
passos válidos em duas tentativas. Após o contrato de transcrição literal,
o mesmo recorte obteve 9/9, pass^3 de 3/3 e zero falsos sucessos. Na
rodada final H09 rodou sem modelo e H06 e H08 continuaram usando modelo.
As rodadas custaram US$ 0,079844 e US$ 0,046910.

A primeira rodada factual usou um cliente de avaliação isolado. A versão
publicada usa o gateway do projeto e repetiu os mesmos resultados.
SHA-256 c7353b8e7fcd1432843c1f7748139ca0cccfde3f71cd4742047ce1ad623d1c63.
A repetição custou US$ 0,019707. Três ensaios adicionais pelo planejador
DATA real renderizaram e reabriram XLSX com o identificador esperado em
3/3, ao custo de US$ 0,003464.

Total reconciliado da campanha neste ponto US$ 0,169632. Saldo
US$ 9,830368. 258 reservas liquidadas, zero custos desconhecidos.
O avaliador factual mantém as fontes sintéticas em perfil descartável.
Resultados detalhados, credenciais e journals não integram o repositório.

### Cobertura

Os critérios foram exercitados para inventários longos, planilhas de
contagens, leitura retomável e transcrição literal. A amostra da autonomia
continua concentrada em arquivos locais. A meta geral de 90% em tarefas
longas variadas exige nova amostra, incluindo outros canais. A execução
paralela genericamente aplicável a agentes e a migração de todas as rotas
legadas ainda requerem trabalho.

## Continuidade das ondas 2 e 3 — leituras, inventários e qualidade dos artefatos

A CLI e o aplicativo agora compartilham o protocolo de leitura retomável
para pedidos de TXT compatíveis. A CLI pode retomar pelo mesmo identificador
de admissão. Depois da confirmação, as referências anteriores continuam
disponíveis para a mesma sessão e são conferidas por identidade e hash.
Planos de leitura antigos com passos declarados mantêm sua rota de retomada.
Planilhas de contagens novas também passam a usar um identificador de
checkpoint estável derivado do identificador da CLI.

O grafo oferece um único mecanismo para agrupar observações independentes
definidas pelo host, com até quatro workers. Os lotes de leitura e a revisão
de inventários reutilizam esse mecanismo. Os efeitos, a admissão e os
recibos continuam sob controle da thread do grafo. FILE confere as origens
e o agente que entrega o artefato confere o conteúdo em paralelo. No caso
Markdown o revisor é CODE e no caso Excel é DATA.

A matriz local de autonomia reuniu 32 retomadas de criação de pastas ou
cópia de TXT com inventário. Foram 12 casos com XLSX e 20 com Markdown,
com pontos de interrupção nos dois adaptadores e entre 20 e 39 operações
FILE nos casos novos. A validação verificou o conteúdo e o destino do
inventário e contou cada despacho com efeito. As 32 retomadas passaram sem
efeitos duplicados. O resultado atende ao limiar de 90% nesta matriz, cuja
cobertura se concentra em automação local de arquivos e documentos.

A primeira comparação de planejamento com o Haiku 4.5 teve 0/24
acertos em cada braço. Pedidos longos diluíram a busca pelo tópico.
A consulta passou a aceitar uma correspondência exata de assunto curto
entre aspas no título de uma fonte elegível. A restrição de acesso
continua aplicável antes da comparação. A regra foi avaliada em oito
remessas inéditas, com três tentativas por braço, ordem alternada e
oráculo que reabriu o artefato. SHA-256
3295c9dca3c88408c7209b6deeed12734014ea7e28028381a2f9c21668f71658.

| Braço | DATA | CODE | Pass@1 | Pass^3 | Mediana |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cérebro | 11/12 | 12/12 | 8/8 | 7/8 | 2,758 s |
| Sem Cérebro | 0/12 | 0/12 | 0/8 | 0/8 | 3,164 s |

Ganho de 95,8 pontos percentuais nesta amostra de tarefas dependentes
de conhecimento. O oráculo é independente do planejador. Os casos são
sintéticos de autoria da avaliação. Uma tentativa DATA com contexto
não chegou a renderizar. A comparação controla o modelo e a tarefa e
não mede generalização para todos os agentes nem tarefas abertas.

As duas comparações custaram US$ 0,123782 e US$ 0,111614. O diário da
campanha totalizou US$ 0,405028 e saldo de US$ 9,594972, com 366 reservas
liquidadas, zero pendentes e zero custos desconhecidos.

A migração do conjunto de rotas exercitado está validada. Os adaptadores
legados de efeitos externos continuam separados e o agendamento paralelo
se limita a estágios de observação independentes. Ficam fora da evidência
desta matriz a autonomia longa em navegadores, voz e serviços externos.

Gate final com 1.693 testes Python aprovados, um pulado por privilégio
de link simbólico, 129 testes de interface, TypeScript e carimbo do build.
Os ensaios nativos de retomada de leitura, recuperação de planilha e pausa
de inventário passaram. Quatro entradas temporárias antes da limpeza.
CODE_READY e MAIN_READY verdadeiros. PRODUCTION_READY falso.

## Agendamento de observações no grafo

O coordenador passou a agendar estágios observacionais que o adaptador
declara como somente leitura e sem alternativas. Um lote contém até quatro
nós prontos, dentro do saldo informado pelo adaptador. Os workers coletam
observações sem usar o executor nem gravar no ledger. O coordenador
consome as observações e produz recibos em ordem. Cancelamento ou perda
da concessão impede o consumo do lote. Grafos com replanejamento
estrutural seguem sequenciais para evitar reaproveitar dados de um plano
substituído. A leitura retomável usa essa rota.

O teste multicanal combinou WEB, FILE e DATA em 24 estágios. O servidor
HTTP de teste fica em loopback. As três rodadas interromperam após 1, 4
e 7 publicações e retomaram até completar oito XLSX com totais reabertos
em cada rodada. Os recibos confirmaram que cada gravação ocorreu uma
vez. Um teste com barreira verificou duas observações simultâneas, o
bloqueio do dependente até ambas concluírem e o descarte sob cancelamento.
Outro confirmou a execução sequencial com replanejamento estrutural.

Provas adicionais com Haiku 4.5 usaram a consulta real via brain_guide
para WEB e FILE, com catálogos sintéticos e pares de três tentativas.
A primeira rodada de resposta livre teve 16/18 acertos com fonte e
truncamentos no limite de 32 tokens, ao custo de US$ 0,008955.
A rodada com resposta estruturada, orçamento de saída explícito e seis
catálogos inéditos obteve 18/18 com fonte e 18/18 abstenções sem fonte.
Custou US$ 0,012634. O resultado cobre seleção factual de origem.
Não houve chamadas a páginas ou efeitos de máquina pelo modelo.

Total reconciliado da campanha US$ 0,426617. Saldo US$ 9,573383.
Foram 438 reservas liquidadas, sem custo desconhecido. O conjunto foi
elaborado para esta avaliação e não certifica generalização para
navegação pública, microfone humano ou integrações externas.

## Ondas 2 e 3 — conferência WEB e edição pela proveniência

Na leitura literal de uma URL explícita, o verificador reabre a árvore
de acessibilidade da mesma janela e confere novamente a URL e o trecho
entregue. O objetivo exige o recibo dessa segunda leitura e confere os
hashes do pedido e da resposta. Mudanças de janela, endereço ou conteúdo
invalidam a prova. A troca de foco conta como efeito de desktop e exige
revisão quando a interrupção deixa o efeito sem confirmação.

No replay do Panorama, a referência de uma nota Markdown em evento de
memória abre a nota no Cérebro, onde a edição segue pelo editor existente.
Referências que não são caminhos relativos do cofre aparecem como texto.
A prova nativa executou o replay, abriu a nota referenciada e conferiu
seu conteúdo no editor. A prova nativa de retomada de leitura também
passou, junto com as sondas de acessibilidade, síntese SAPI e OCR.

A repetição com Haiku 4.5 manteve a matriz congelada de 48 tentativas.
O braço com fontes obteve 11/12 no DATA e 12/12 no CODE. O braço sem
fontes obteve 0/24. Foram 45 artefatos renderizados e US$ 0,112538
de custo. Essa repetição mede estabilidade do resultado na mesma
amostra de avaliação.

Na Onda 2, continuam pendentes a migração dos adaptadores legados com
efeitos externos e uma amostra independente de tarefas longas para medir
a meta de retomada. Na Onda 3, o ganho medido cobre as famílias avaliadas,
com a validação de skills e memória ainda concentrada nas rotas que a
matriz exercita. A autonomia em navegação pública e voz humana entra
na Onda 4. A integração real com serviços e agentes externos entra
na Onda 6.

## Ondas 2 e 3 — registro dos efeitos e ciclo da memória

O comando de desfazer alteração restaura o projeto da conversa pelo
mesmo grafo dos outros pedidos. O host registra o início da ação, confere
os hashes da versão anterior e verifica a ausência dos arquivos que
a edição havia criado. Se a restauração for interrompida, a pessoa
confere o projeto antes de pedir outra. Uma repetição poderia desfazer
uma edição diferente. Ações com efeito de WEB, DESKTOP e EXTCODE só
começam depois que o início foi persistido no ledger.

A matriz de inventário aplicou pausa e retomada em tarefas de 23 ações
via aplicativo e headless. Duas das seis combinações do aplicativo
entraram pelo canal de voz do controlador. A confirmação reabriu o
XLSX e comparou células, arquivos e sequência de despachos. Um teste
de passagem do chat confirmou o mesmo grafo e o recibo da leitura.
A prova em processo CLI criou 24 pastas e reabriu a planilha para
conferir as 24 linhas. Uma tarefa descartável do Agendador do Windows
executou a mesma entrada headless com sucesso e foi removida após a
conferência. A matriz de interrupção permanece de autoria da
implementação e não estima a meta em uma amostra independente.

O avaliador de ciclo de memória exercitou WEB, FILE e DESKTOP com
gravação, atualização, contradição, escopo do dono, isolamento de
outra conversa e exclusão. Reabriu o cofre em cada etapa, usou a
consulta comum dos agentes e avaliou separadamente a fonte, o
isolamento e a resposta. Na primeira calibração, a escrita do cenário
foi feita em uma pasta sem aprovação automática e falhou nas
transições de recuperação. A rodada seguinte usou o caminho de edição
aprovado e a identidade de sessão do host.

| Modelo | Fonte correta | Isolamento | Respostas corretas | Custo |
| --- | ---: | ---: | ---: | ---: |
| Haiku 4.5 | 18/18 | 18/18 | 16/18 | US$ 0,006323 |
| Sonnet 5 | 18/18 | 18/18 | 17/18 | US$ 0,017670 |

Casos sintéticos. A medida cobre a consulta factual pelo contexto
do agente. A execução de efeitos reais continua fora deste teste.

A avaliação de skills do CODE completou 12 planejamentos com Haiku 4.5,
dois pedidos, três tentativas por braço em ordem alternada. O avaliador
registrou cada tentativa e manteve o orçamento compartilhado. Resultado
de 37/42 critérios com skills e 34/42 sem skills, diferença de 7,1 pontos
percentuais na rubrica, a US$ 0,484766. A calibração determinística
separou o caso correto (7/7) do incorreto (0/7). Esta amostra mede o
conjunto de skills aplicado aos dois pedidos de site.

Gate do código com 1.701 testes Python aprovados e um pulado por
privilégio de link simbólico. TypeScript, 130 testes da interface,
carimbo do build, smoke e contrato passaram.

## Ondas 4, 5 e 6 — primeiras fatias integradas na desenvolvimento-chat

Feito sobre a união de desenvolvimento (50521a2) com a branch do chat. Sem chamada paga: saldo V2 de US$ 10,00.
Nenhuma frente desta seção está **provado**: as metas de promoção exigem tarefas inéditas, braços pareados e
custo, e nada disso rodou. Cada fatia tem teste que falha sem a mudança, ou cobre o mecanismo novo de ponta a ponta.

| Frente | Situação | O que a plataforma faz agora | Evidência | Falta para provar |
| --- | --- | --- | --- | --- |
| Data (Onda 4) | integrado no app | Linha de total vira =SUM conferido contra a soma das células; total errado do planejador é corrigido e registrado na evidência; moeda pelo cabeçalho; gráfico de pizza; total fora do gráfico | test_artifact_builder (4 novos casos); planilha real pelo MCP com total 3590 conferido | gabarito recalculado por motor de planilha; fórmulas entre abas, SUMIFS, validação |
| Computação adaptativa (Onda 4, D) | integrado no app | Esforço por execução pela dificuldade do pedido (sinais do texto), um degrau a mais por falha observada (plano refeito, replanejamento), teto em código, efeito nunca desce; decisão no histórico e no painel Desempenho | test_compute_policy (9 casos); no histórico real, 14 de 68 pedidos seriam simples e 13 difíceis | curva custo × acerto contra a melhor configuração fixa (≥15% de economia), com braços pareados pagos |
| Modelos (Onda 4) | integrado no app | Perfil por modelo medido no histórico: execuções, verificadas, custo por verificada, mediana e p95 | histórico real: sem modelo do app 29 execuções (US$ 0); opus-5-5 5 execuções, 1 verificada, US$ 0,37 por verificada; sonnet-5 3, 1 verificada, US$ 0,36 (amostras pequenas, tarefas diferentes, não comparáveis entre si) | mesma suíte em 3 modelos |
| Workflows e Workflow Discovery (Onda 5) | integrado no app | Rotinas aprendidas aparecem em linguagem simples; a pessoa aprova uma candidata que já deu certo ou esquece qualquer uma (aba "Rotinas aprendidas") | test_learned_plans (2 novos); tela conferida na demonstração | reúso correto com parâmetros novos em tarefas inéditas; descoberta entre moldes diferentes |
| RSI (Onda 5) | implementado | A orientação proposta cita as conferências que falharam e o motivo do verificador | test_rsi_attribution | melhoria promovida com confirmação em holdout novo |
| MCP (Onda 6) | integrado no app | A conversa usa ferramentas de servidores MCP que a pessoa aprovou: só leitura, raízes de recurso, cota e revogação no host; a ferramenta só aparece com servidor conectado; esquema sob demanda no erro; resultado marcado como dado | test_mcp_agent_tools com servidor stdio real (4 casos) | conexão com servidor externo de terceiro autorizado pela pessoa; uso pelos agentes de execução além da conversa |

Também nesta branch, fora das metas V2: correções do chat C1 a C9 e bateria real pelo MCP
([retomada-2026-12-15.md](retomada-2026-12-15.md)).

### Segunda rodada (revisão de código e frentes pendentes)

Revisão do código das ondas 4 a 6 achou três defeitos, corrigidos com teste de regressão: `task_result` podia
devolver a execução de mesmo número de uma sessão anterior; a conferência de totais somava coluna de preço unitário
deixada vazia; o resultado de servidor MCP ia ao provedor externo sem o consentimento de envio da leitura local.

| Frente | Situação | O que a plataforma faz agora | Evidência | Falta para provar |
| --- | --- | --- | --- | --- |
| Artefatos e Data: revisão renderizada (Onda 4) | integrado no app | Cada planilha abre no Excel (instância própria, invisível, só leitura, processo filho com tempo limite): texto exibido de cada célula, fórmulas recalculadas, gráficos exportados como imagem. "####" alarga a coluna e confere de novo; erro de fórmula, gráfico em branco ou total recalculado diferente da soma reprovam a entrega. Largura agora pelo texto exibido | Excel real: "R$ 1.234.567,89" aparecia como "####" em 4 células; depois da correção, nenhuma; total corrigido recalculado pelo Excel = soma esperada. test_artifact_render_review (6 casos + 1 com Excel real sob AIX_OFFICE_TESTS=1) | documentos e apresentações; revisão visual às cegas por modelo (paga) |
| Cognitive Replay (Onda 5) | integrado no app | Refaz rotina aprendida, atalho e nível de raciocínio de uma execução gravada, com os passos pela autorização do executor em modo simulado; troca uma variável por vez (intervenção). Botão no detalhe do Histórico e medição no Lab | Histórico real: 20 de 26 rotas reproduzidas (77%, tolerância 90%); as 6 diferenças são planos escritos pelo Claude que o Panorama rotulava "atalho sem IA" (defeito corrigido: agora "externo"; registros antigos não foram alterados) | replay de decisões do modelo (pago); tolerância atingida em registros novos |
| Panorama da falha à origem (Onda 6) | integrado no app | Para execução que falhou: componente, primeira etapa com falha no trace, arquivo onde olhar e nível de evidência | Histórico real: 26 de 30 falhas com componente (19 entendimento, 6 planejador, 1 execução); 4 dizem "sem evidência". test_failure_origin com falhas plantadas e rotuladas | falhas plantadas encontradas por uma pessoa na tela |
| Research Lab (Onda 6) | integrado no app | Ciclo sem terminal já existia (criar variante, rodar, comparar em pares, conferir promoção, promover, desfazer); agora com o replay | demonstração conferida | uma pessoa rodar e decidir um experimento (rodar gasta modelo) |

O que não pode ser fechado sem decisão do dono (seção 9 do prompt):

| Frente | Por que está parada | O que destrava |
| --- | --- | --- |
| Provas com braços pareados (computação adaptativa, perfis de modelo em 3 modelos, RSI com holdout, conversa longa, Knowledge Evolution, Curriculum) | exigem chamadas pagas | autorização de gasto dentro do teto de US$ 10,00 |
| Collaboration Eval | histórico real sem nenhuma execução com mais de um agente (41 com um, 27 sem agente); comparação exige execuções novas | o mesmo gasto acima |
| Computer Use em apps e sites inéditos | opera aplicativos reais da pessoa | autorização e acompanhamento da pessoa |
| Voz ponta a ponta | precisa de áudio real | a pessoa falar numa sessão de teste |
| A2A com parceiro real; MCP de terceiro | contas externas | escolha e autorização do parceiro e do servidor |
| Fichas, livro piloto, Skill e Memory Evaluation | pertencem à Onda 3, ainda não iniciada | decisão de iniciar a Onda 3 |
| Prontidão para produção | `PRODUCTION_READY` continua falso: faltam as provas acima | — |

### Terceira rodada — medições pagas (16/12/2026, teto autorizado US$ 10,00)

Gasto total medido: cerca de US$ 5,27, somando os diários dos relatórios em `app/reports/evals/*20261216*`, o
`eval_agents_live-20261216-0856.json` e as execuções sem relatório final. Preços da tabela oficial, iguais aos de
`core/ai_client.py`. A Onda 3 ficou fora: outra frente cuida dela.

Defeitos que a medição achou e que foram corrigidos:

- **Roteamento do caminho headless.** No caminho headless (avaliação, MCP), o Maestro mandava pedidos de Word, PDF e
  Markdown ao agente de Arquivos. Esse agente não propõe passo nenhum, e o erro era POL-000.
  - Na primeira medição, 3 das 12 falhas do Sonnet 5 vinham daí.
  - O app de desktop já roteava esses pedidos direto ao agente que produz o arquivo. A regra virou uma função só,
    `document_artifact.artifact_route`, usada pelos dois caminhos.
  - Teste: `test_document_artifact_route`.
- **Acentos.** O planejador de artefatos escrevia "Sao Paulo" e "Mes", porque o prompt pedia "name ASCII" e o modelo
  estendia isso ao conteúdo. O prompt agora diz que só o nome do arquivo é ASCII. A conferência da avaliação
  reprovava a tabela, e foi assim que o defeito apareceu.

Tarefas reais: suíte v1 com 16 tarefas e holdout v2 congelado com 12. Os arquivos são conferidos por regras em código,
e a revisão no Excel real ficou ligada. Todas as execuções usaram o mesmo código-fonte (digest `13d64c32`).

| Braço | Tentativas | pass@1 v1 | pass@1 holdout | Falso sucesso | Custo total | US$ por sucesso (v1 / holdout) | Mediana |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sonnet 5, computação fixa (3 rodadas) | 84 | 100% | 91,7% | 0 | US$ 1,21 | 0,018 / 0,011 | 7,0 s / 11,2 s |
| Sonnet 5, computação adaptativa (3 rodadas) | 84 | 100% | 91,7% | 0 | US$ 1,36 | 0,020 / 0,012 | 9,1 s / 9,1 s |
| Haiku 5.5, fixa (1 rodada) | 28 | 100% | 91,7% | 0 | US$ 0,03 | 0,001 / 0,001 | 7,2 s / 11,2 s |
| Opus 5.5, fixa (1 rodada) | 28 | 100% | 83,3% | 0 (1 "verificado" que a regra reprovou) | US$ 0,68 | 0,028 / 0,023 | 7,2 s / 7,9 s |

Leitura:

- **Linha de base.** Antes das duas correções, o Sonnet 5 fazia 81% na v1 e 58% no holdout.
- **Computação adaptativa.** Não melhorou o acerto nessas suítes e custou cerca de 12% a mais. Fica como opção, não
  como padrão.
- **Haiku 5.5.** Teve o mesmo acerto do Sonnet 5 por cerca de 1/20 do custo. É candidato a perfil de custo para
  artefatos simples, mas a amostra é pequena (1 rodada).
- **H09 (ler um arquivo e gerar Markdown com o conteúdo).** Falhou em todos os modelos e braços, uma limitação
  estrutural: o Maestro mandava a tarefa inteira ao agente de Arquivos, que só lê.
  - **Corrigido em 17/12.** "Leia X e crie um <formato> com o texto lido / o conteúdo do arquivo" vai ao agente que
    produz o arquivo (`headless._source_copy_route`), e `_compose_source_content` põe a leitura antes.
  - Resumo e análise continuam com o Maestro.
  - Medição pareada com o Sonnet 5 em V07 (dev, Word): 0/3 sem a rota, 3/3 com ela, mesmo custo (cerca de US$ 0,04
    cada braço).
  - H09 3/3, mas pelo `_literal_document_plan`, que já estava em `desenvolvimento` e casa só a redação exata da H09.
  - V09 (arquivo com injeção) continua recusada.

Outras medições:

| Frente | Resultado | Custo | Limite da prova |
| --- | --- | --- | --- |
| Conversa longa (`scripts/eval_long_chat.py`; 33 turnos em 2 conversas, com correções, mudança de assunto e checagem final) | 7 de 8 checagens. A falha: depois de mudar a reunião de quinta 15h para sexta 10h, a resposta final dá "sexta 10h" correto, mas repete "quinta 15h" ao explicar a correção, e a regra proíbe citar o horário antigo | US$ 1,01 (modelo de conversa do app, Opus 5.5) | 1 rodada; sem memória pessoal nem segundo cérebro |
| Entendimento de voz (`eval_voice.py`; transcrições realistas → mesmo caminho do app) | 58 de 59 (98%); mediana 1,15 s; 9 de 59 sem modelo | US$ 0,12 | texto transcrito, não áudio |
| Voz → texto local (`bench_stt.py`; fala sintética Piper "cadu" → faster-whisper small) | WER 17,6% (beam 5) e 18,8% (beam 1); 38% das frases perfeitas; cerca de 1,5 s por fala | sem custo | voz sintética; a voz "faber" não está baixada e não foi baixada |
| Roteamento e planejamento com o modelo real (`eval_agents_live.py`) | roteamento 17/18, resolvedor 6/6, voz ao vivo 5/5, casos do relatório 5/5 | US$ 0,23 | ver abaixo |
| Colaboração | tarefas compostas por mais de um agente (pasta + Word, pasta + planilha): 2 de 3 passaram em todos os braços; a H09 falhava e foi corrigida em 17/12 | incluso acima | sem braço "um agente só" comparável: o executor não tem modo de forçar um agente para tarefa composta |

Notas sobre o `eval_agents_live.py`:

- A única falha de roteamento: "escreve 'oi' na conversa do whatsapp com a Ana" teve o plano reprovado, porque o
  modelo acrescentou "enviar", que o pedido não manda.
- O aprendizado de moldes não promoveu nenhum molde em 4 pedidos de pesquisa no Mercado Livre.

O que continua sem prova:

| Frente | Situação |
| --- | --- |
| Uso do computador em apps e sites inéditos | Só o planejamento foi medido (linha acima). A execução opera aplicativos reais da pessoa e não foi feita sem acompanhamento |
| Voz ponta a ponta com voz humana | Precisa da pessoa falando |
| MCP de terceiro | O cliente aceita só script `.py` local fixado por hash. Um servidor oficial de referência exige instalar o SDK `mcp` (dependência nova e download), não autorizado |
| A2A com parceiro real | Exige conta externa |
| Knowledge Evolution e Curriculum | Dependem das fichas da Onda 3 |
| Prontidão para produção | `PRODUCTION_READY` continua falso: uso do computador real e voz humana sem prova |
