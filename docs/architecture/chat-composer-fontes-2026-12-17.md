# Chat: campo de mensagem e fontes de resposta

## Mudança

O textarea do composer não tinha classes de dimensionamento: aparecia com largura, borda e redimensionamento nativos. A barra inferior acumulava controles sem espaço para encolher. Agora o campo ocupa a largura disponível, cresce até 200 px e mantém as ações dentro do cartão. Anexos, simulação, relatório e memória ficam no menu +; simulação e relatório ativos aparecem como opções removíveis. Voz ao vivo tem rótulo próprio, separado de quem responde.

O seletor grava `chat_response`, independente de `models.fast` e `models.strong`:

- `platform`: CHAT e Maestro com os modelos configurados dos agentes.
- `api`: o modelo escolhido responde pelo ChatAgent e, quando há planejamento pelo Maestro, uma cópia do planejador usa esse modelo. Os especialistas conservam seus modelos.
- `mcp`: uma ferramenta de conversa de um servidor de saída conectado e aprovado recebe apenas a mensagem atual. Não envia histórico nem conteúdo de anexos. Sem modelo intermediário; texto recebido é resposta, nunca ação. Não há fallback silencioso para uma API em falha da fonte externa escolhida.

Atalhos determinísticos continuam evitando chamadas desnecessárias. A execução mantém validação, escopo e confirmações do host.

## Contrato de resposta MCP

A ferramenta precisa estar permitida pelo McpClientManager, com anotação de leitura, schema aceito, nome de conversa e um argumento textual reconhecido (`prompt`, `message`, `question`, `text` ou `query`). Não pode exigir outros argumentos ou vincular esse argumento a recursos do disco. Disponibilidade e permissão são reconferidas a cada chamada; expirou/revogou/desconectou, a conversa informa falha.

Uma resposta normal usa `result.content` com blocos de texto. Opcionalmente, `result.structuredContent.plan` contém o plano declarativo do Maestro (subtasks com agent, task, params e dependências). Só pedidos autorizados a agir admitem esse plano, após `validate_plan`; passos dos especialistas continuam passando pelas verificações normais do Controller e do executor. Campos de texto nunca viram comandos. Custo do serviço externo não é medido pelo app.

O gateway/relay existente permite Claude ou ChatGPT chamarem o Creative AIx. Essa direção de conexão não permite automaticamente solicitar inferência ao cliente. As entradas Claude/ChatGPT permanecem indisponíveis como fonte de resposta enquanto não existir servidor de saída com ferramenta compatível. Não foi validada uma sessão de assinatura desses serviços. MCP de resposta foi exercitado com fixtures, sem chamadas reais ou cobrança.

## Resultados dos prints e correções

- API em três frases: o print mostra atendimento da restrição. Referência à segunda marca e mudança para o tema do céu também funcionaram. Isso não mede uma taxa geral de sucesso.
- Relatório ambíguo: tentou três buscas em pastas não autorizadas. O chat agora recebe as raízes reais e não recebe ferramentas de arquivos quando não há raízes. O prompt pede identificação do arquivo antes de agir.
- PDF: leitura parcial não sustenta promessas de edição direta, conversão fiel ou anotações. As instruções agora distinguem essas capacidades de reconstruir um documento.
- Currículo de LinkedIn: o atalho de geração pulava a conversa e criava um arquivo sem o conteúdo do perfil. Pedidos de artefato baseados em página agora passam pela conversa antes da geração; quando o conteúdo não está disponível, a orientação é pedir a fonte, sem entregar documento vazio como resultado. O teste do Controller usa resposta controlada, não prova recuperação de LinkedIn real.
- Texto repetido: o print contém a repetição. Não foi reproduzida duplicação no envio; não há evidência para atribuir a causa ao app. A prova de interface confere uma mensagem enviada uma vez.
- Os tempos e tokens nos prints são observações do uso anterior. Esta alteração não executou comparação paga de latência, qualidade ou consumo.

## Validação

TypeScript, build, testes Vitest, contratos e tokens gerados. Prova de interface sobre `ui/dist` em Chromium: larguras 1440/1100/760, textarea sem resize nativo, controles dentro do cartão, Shift+Enter, Enter, envio único, simulação e seleção API/plataforma. Host QtWebEngine: tela de conversa e mini chat capturados, núcleo conectado e console sem erros.

Testes Python direcionados cobrem persistência independente, escolha do planejador, roteamento do currículo, ausência de ferramentas fora do escopo, respostas MCP, revogação, desconexão, cancelamento e planos MCP. O teste existente de publicação por hard link falhou com WinError 5 no sandbox e passou fora dele. Nenhuma mudança foi feita para dispensar a verificação.

Para carregar o Python e a UI compilada atualizados, reinicie o aplicativo quando não houver uma tarefa em execução. Não houve commit, push ou publicação.
