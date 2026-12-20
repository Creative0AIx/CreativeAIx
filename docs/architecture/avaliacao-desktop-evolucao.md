# Creative AIx — avaliação de autonomia em 19/12/2026

## Execuções reais por texto

Uma conversa nova, Agentes da plataforma, modo Pede aprovação. Critério de aceite por objetivo observável. Os valores são do histórico local da execução completa de cada pedido antes das mudanças desta rodada. A interface e a lista de janelas foram observadas via acessibilidade. O histórico contém dados pessoais e permanece local.

| Pedido | Esperado | Observado e evidência | ms / chamadas / tokens / USD |
|---|---|---|---|
| Abra meu navegador padrão | Abrir sem solicitar projeto | Opera apareceu e o chat confirmou a janela | 1673 / 0 / 0 / 0 |
| Abra o Spotify | Janela e resposta após espera | Spotify apareceu. O chat preservou a confirmação após wait | 5496 / 0 / 0 / 0 |
| Clique na aba de pesquisa dele | Resolver Spotify e selecionar Busca | Acertou o aplicativo. Piloto relatou Buscar, Buscas recentes e o campo de pesquisa. Sem pedido de arquivo. Estado interno não inspecionado independentemente | 4886 / 3 / 10312 / 0,037068 |
| Abra a calculadora | Abrir e parar | Janela confirmada. A trilha incluiu app_task extra para verificar algo já observado | 2917 / 1 / 1352 / 0,002105 |
| Pesquise versões do Python no site python.org e cite dois links oficiais. | Duas páginas do domínio com conteúdo pertinente | Falhou. Dicio e YouVersion, cinco vistas. Resposta admitiu a falha, histórico registrou sucesso | 105467 / 5 / 80391 / 0,118206 |
| Abra o site do projeto desta conversa | Pedir a identificação do projeto ausente | Falhou. Pediu uma pasta s://www.python.org/ derivada de URL | 4126 / 2 / 14429 / 0,064669 |

Os custos parciais da interface mostraram valores do turno anterior durante a execução. Usar métricas finais vinculadas ao run_id. Não há comparação equivalente depois da alteração. O núcleo reiniciou, mas a automação do Windows perdeu o PID da janela em primeiro plano.

## Depois das alterações

| Caso e critério | Resultado e evidência |
|---|---|
| Repetir a consulta Python e abrir duas páginas oficiais | Chromium real, sem busca paga. Bing sem resultados elegíveis, DuckDuckGo HTTP 403. A navegação direta pelo índice encontrou inicialmente um link. Incluindo o índice pai observado, abriu [release](https://www.python.org/downloads/release/python-3153/) e [downloads](https://www.python.org/downloads/), 6.111 e 20.822 caracteres. Não mediu a síntese final. |
| Não confundir domínio semelhante, aceitar laptop/notebook e celular/smartphone | test_autonomy_flow cobre domínio, subdomínio, sufixo enganoso e equivalências. Vocabulário pequeno. Relevância editorial e temporal ainda depende do modelo. |
| Abrir Calculadora, Paint e Spotify sem piloto e preservar comando composto | Planos com app_search e wait. Abertura seguida de cálculo não entra no atalho. test_autonomy_flow |
| Separar URL de pasta, inclusive quando coexistem | Teste do extrator com /downloads/ e caminho local explícito. Rota de projeto explícita antes da reformulação. Falta repetir a sequência no chat. |
| Selecionar aba e preencher busca | test_pilot_target_races com UIA controlada. Mudança de tela sem seleção gera incerteza. Valor divergente bloqueia Enter. Valor confirmado permite um Enter. Não comprova submissão remota. |
| Contexto e voz | Regressões de guardas de voz, diálogo, chat, arquivos, cérebro e políticas na suíte de 233 testes. Cinco testes do piloto após adicionar um cenário, com sobreposição. Sem áudio de entrada real. |

## Cérebro, agentes e vieses

Brain('../vault').find_references recuperou fluxo de caixa, planilha com gráfico e resumo de artigo pelos agentes corretos. Volume não atingia o limiar por ser um termo isolado. Agora palavra-chave exata em playbook curado do agente recebe piso de 0,21. O teste rejeita volume para DATA. Validar conflitos entre várias notas do mesmo agente e versões pessoais antes de ampliar. A camada pessoal prevalece sobre a base. Não foram alteradas notas pessoais.

Os quatro playbooks receberam critérios no Caminho, a seção recuperada pelo agente. Fluxo de caixa distingue variação líquida de saldo desconhecido. Gráficos exigem conferir série e categorias. Utilitários cobrem foco e evidência. Leitura separa data de publicação e coleta. A data de revisão anterior não comprova compatibilidade. O pacote compacto pode cortar o final do procedimento. Manter permissões no executor.

Teams e WhatsApp estão planejados, sem caminho verificado, e não apareceram nas consultas. Preservar essa exclusão para envio. Criar procedimentos separados para localizar conversa e preparar rascunho, com conta, destinatário inequívoco, conteúdo e confirmação do efeito. Não aprender coordenadas ou contatos como regra geral.

O chat pode reforçar a primeira interpretação do resolvedor. O Maestro deve carregar alvo, fatos observados e pendências separados do texto reformulado. O piloto recebe habilidades, ainda usa modelo em ações livres e não deve tratar instruções de páginas como autorização. A trilha de preenchimento deixou de incluir o valor digitado no rótulo. Outras ações, como escrita livre, ainda exigem revisão de privacidade. O modelo não é uma fonte independente de verificação.

## Prioridades e estimativas

Estimativas em dias de engenharia para uma pessoa, sem prazo de aprovação externa.

| Prioridade | Entrega e impacto | Dependências e aceite | Esforço |
|---|---|---|---|
| P0 | Separar execução, evidência e objetivo na interface, histórico e aprendizado. Evitar sucesso por mera resposta | Estender assess, ledger e taskStore por run_id. Falha de cobertura não alimenta rotas bem-sucedidas. Testar resultados parciais e eventos atrasados | 3–5 |
| P0 | Ampliar UIA para botões, campos e navegadores com intermediários | Identidade de janela, processo, controle e efeito. Verificar troca de guia, valor e destino. Sem repetir ação ambígua. Validar Opera, Edge e app empacotado | 4–7 |
| P1 | Ranqueamento híbrido e atualidade | Usar embeddings locais opcionais já existentes com data editorial, diversidade e correspondência de domínio. Avaliar consultas reservadas em português e inglês, páginas antigas e anúncios. Medir precisão entre três fontes | 4–6 |
| P1 | Retomada e memória por tarefa | Session e ledger com identificador, versão, data, origem e escopo. Invalidar arquivo alterado, janela reciclada e preferências revogadas. Testar alternância projeto A, tarefa geral, projeto B e retorno | 4–6 |
| P1 | Reduzir latência e consumo de pesquisa | Orçamento por etapa no usage_meter, pular imagens sem relevância quando o pedido só exige links e o texto for suficiente. Comparar três repetições por cenário com modelo, cache e modo iguais | 2–4 |
| P1 | Fluxo pesquisa → planilha → revisão | Web entrega evidências por fonte, DATA gera XLSX, FILE confere arquivo. Parar se faltar dado obrigatório. Testar fonte inacessível e retomada sem duplicar arquivo | 3–5 |
| P2 | Conectar GitHub pela plataforma | GitHub App, contas, armazenamento seguro e recibos. Começar com leitura, adicionar escrita em fase separada | 6–10 + 5–8 |

### GitHub

O leitor UIA reconhece pesquisas do GitHub e há código de revisão local. Não localizei um conector autenticado de repositórios na busca por api.github.com, GitHub App ou gh pr em app e ui/src. O relay MCP existente não demonstra autorização na conta GitHub.

Proposta baseada nas [permissões de GitHub Apps](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app). Instalação restrita aos repositórios escolhidos. Metadados e leitura de Contents, Issues e Pull requests conforme ferramentas habilitadas. Usar autorização de usuário, manter segredos fora da interface e do modelo, guardar tokens no cofre do sistema e revogar ao desconectar. Se a emissão exigir chave privada, mantê-la no serviço de autenticação. Não distribuir chave no cliente.

Expor ferramentas tipadas para listar branches, ler arquivos na revisão indicada, consultar issues e revisar diffs. Escrita separada por recurso, com prévia de repositório, branch, SHA base, destinatário e diff. Revalidar SHA antes de criar branch, commit, issue ou PR em rascunho. Conferir identificador remoto antes de repetir. Registrar só recibo mínimo, sem tokens. Sem permissão administrativa, merge ou escrita em workflows por padrão.

## Validação manual pendente

1. Na janela reaberta, repetir as seis frases da tabela em uma conversa nova. Conferir as janelas e abrir ambas as fontes. Registrar o custo só após o último evento.
2. Por microfone, dizer “abra o Paint”, “selecione a aba Exibir” quando disponível e “agora abra meu navegador”. Comparar transcrição, alvo resolvido e controle selecionado. Não usar simulação como evidência.
3. Com projeto HTML existente, alternar “abra o site do projeto”, “abra meu navegador” e “volte ao projeto”. Conferir o caminho real. Repetir com duas pastas homônimas.
4. Em formulário local de teste, preencher um campo, trocar o foco e tentar confirmar. O valor errado nunca deve ser submetido. Em app sem UIA, observar incerteza e necessidade do provedor.
