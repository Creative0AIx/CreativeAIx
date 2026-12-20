# Atualização da main e auditoria local — 17/12/2026

## Estado integrado

O workspace permanece em `desenvolvimento`. A integração local `2d9d990` contém
`origin/main` (`380947e`) e `origin/desenvolvimento` (`c1cfb2c`), sem conflitos
textuais. O remoto foi atualizado para o endereço canônico
`https://github.com/Creative0AIx/CreativeAIx.git`, após a transferência do repositório.
As alterações locais anteriores, inclusive a rota H09 de leitura e criação de
documentos e as medições de chat, foram preservadas. Não houve push nesta rodada.

Antes da integração foi criado um arquivo ZIP dos arquivos alterados, um patch
binário e um manifesto em `.venv/backups/before-main-sync-20261217-205417`.
O stash `61bcfa1` também foi conservado. O merge está commitado localmente;
as alterações de trabalho anteriores e as correções desta auditoria continuam
fora de commit para revisão conjunta.

## Mudanças relevantes

- A main acrescenta a publicação de resumos no Discord, com permissões de leitura
  no GitHub e segredo de webhook separado. O gate MAIN_READY e os testes do relay
  já estavam no histórico incorporado.
- A atualização posterior de desenvolvimento remove a delegação do chat para
  CLIs externas e as opções correspondentes da interface. Modelos configurados
  continuam disponíveis; ferramentas executam pelo caminho nativo.
- `chat_targets` vincula os destinos de edição ao projeto da conversa e valida
  a identidade da pasta. FILE normaliza caminhos locais antes do planejamento.
- WEB e DESKTOP revalidam alvos e diferenciam falha anterior ao envio de efeito
  incerto, impedindo novas tentativas depois de um efeito já despachado.
- A janela principal permanece visível quando outra aplicação ganha foco;
  o mini chat aparece sem ativação.

## Correções desta auditoria

1. O publicador Discord esgotava cinco respostas HTTP 429 e podia terminar com
   sucesso sem publicar. Agora falha explicitamente. Três testes usam respostas
   simuladas, incluindo ausência de rede no modo de ensaio. Nenhuma mensagem foi enviada.
2. O cliente MCP fechava o Job Object sem confirmar o encerramento da árvore.
   No Windows, isso podia deixar a pasta da fixture ocupada. Agora termina e
   aguarda os processos do Job antes de liberar seus recursos. Os 12 testes MCP
   passaram. O teste de timeout separa a inicialização da chamada medida.
3. A prova Chromium de interação reutilizava o documento protegido por CSP do
   projeto e bloqueava seu próprio evento inline. A fixture agora navega para
   outro documento; a política do produto continua ativa.
4. A prova Qt de integrações ainda procurava MCP na aba Geral. Foi adaptada à
   aba Conexões. A prova completa passou com chamadas e revogações reais na UI,
   usando um servidor local descartável e zero chamadas de modelo.

## Aplicativo desta máquina

O ambiente recebeu as versões do lock de filelock, pip e setuptools, além das
dependências opcionais Playwright/greenlet e do Chromium correspondente.
A interface distribuída foi reconstruída a partir das fontes integradas.
A instância antiga foi encerrada normalmente, sem encerramento forçado, após
verificação de que o ledger não apontava tarefas vivas em execução. A nova
instância abriu a janela em 1,04 s, iniciou o núcleo em 5,13 s e conectou o relay,
conforme `app/logs/app.log`. Esses são tempos de inicialização, não latência do chat.

## Validação

- CI remota de main: execução `50095275611`, concluída com sucesso nos jobs
  Python, UI e relay. Desenvolvimento: execução `50137380807`, também aprovada.
  O commit da main tem esses três checks; não há check Workers Builds associado.
  Isso não comprova a configuração nem um novo deploy no painel Cloudflare.
- Interface: 130 testes em 18 arquivos e build TypeScript/Vite aprovados.
- Relay: nove testes aprovados.
- Prova Win32/Chromium: foco no alvo, principal visível, edição no mesmo arquivo,
  preenchimento, clique único e recusa após ambiguidade ou mudança de URL aprovados.
- QtWebEngine isolado: 13 capturas, formatação, edição como rascunho, MCP pela UI
  e concessão/revogação de envio de arquivo aprovados. Perfil sintético descartável.
- Gate completo local: **CODE_READY=True e MAIN_READY=True**, dez verificações
  aprovadas, 1.784 testes Python executados e dois pulados por condições existentes
  de Excel opcional e privilégio de link simbólico. Sem lacunas de ambiente
  classificadas pelo gate e sem exclusões pendentes no cofre.
  A execução usa uma cópia nativa fora do OneDrive para evitar redirecionamentos
  incompatíveis com os testes de segurança de caminhos.
  A comparação de 599 arquivos encontrou apenas o verificador
  `native_completion_probe.py` diferente: sua adaptação de aba foi feita depois
  do início do gate e aprovada separadamente pela prova Qt completa.

As correções não tiveram chamadas pagas. Os custos históricos do relatório de uso
não foram reinterpretados como saldo confirmado pelo provedor. O teto cumulativo
de US$ 10 continua aplicável.

Evidências: [pacote da atualização](../research/main-sync-2026-12-17/summary.json)
e [prova Qt](../research/main-sync-2026-12-17/native-completion/native-result.json).

## Qualidade e pendências reconciliadas

A engenharia oferece execução observável, limites de efeitos e verificações
reproduzíveis. Isso sustenta um piloto acompanhado nos caminhos exercitados.
Ainda não sustenta afirmar autonomia geral ou prontidão de produção.
Testes locais e CI não medem a qualidade criativa de um modelo nem a robustez em
contas, documentos e aplicativos inéditos.

| Prioridade | Pendência | Critério de encerramento |
| --- | --- | --- |
| 1 | Sessão humana de chat | Obter as opiniões ainda ausentes dos casos 4–7 e repetir o uso com a versão atual, identificando intervenções. |
| 1 | Compreensão de arquivos e pastas | Avaliar fontes inéditas e mais representativas, com respostas esperadas fixadas antes de alterar prompts. |
| 1 | Entrega uniforme de artefatos | Conferir cartão, abrir, salvar e pré-visualizar nos fluxos de planilha e tarefa composta; validar com o usuário. |
| 1 | Rastreabilidade do plano | Reconciliar o MASTER_EXECUTION_TRACKER com evidências atuais e remover referências arquiteturais obsoletas de CLI sem marcar requisitos como verificados automaticamente. |
| 1 | Encerramento formal da Onda 2 | Medir a meta de pelo menos 90% de retomada em tarefas de 20 ou mais etapas de autoria independente, sem duplicação de efeitos. A matriz atual é de autoria da implementação. Reauditar os adaptadores ainda existentes após a remoção de EXTCODE, sem conservar uma migração de componente removido como tarefa ativa. |
| 2 | Conversa longa | Revisar a checagem que reprova a menção ao horário antigo ao explicar uma correção; distinguir erro do oráculo de erro do produto. |
| 2 | Voz humana e computador real | Executar provas acompanhadas de áudio ponta a ponta e tarefas em apps/sites inéditos. Transcrição sintética e planejamento não encerram esses critérios. |
| 2 | Integrações externas | Demonstrar MCP de terceiro e A2A com parceiro real, com conta, escopo e consentimento apropriados. |
| 2 | Publicação do relay | Conferir separadamente a configuração e o deploy no Cloudflare Workers Builds. Testes do relay e reconexão do cliente não comprovam esse pipeline. |
| 2 | Memória, RSI e Onda 3 | Reconciliar fichas de Knowledge Evolution/Curriculum e medir ganhos em tarefas independentes; não generalizar resultados das famílias já avaliadas. |
| 2 | Rotinas e replay | Demonstrar reúso com parâmetros inéditos, descoberta entre moldes e tolerância do replay em registros novos. A medição histórica de 20/26 fica abaixo da meta de 90%. |
| 2 | Computação adaptativa e artefatos | Não promover a política por economia: a medição registrada manteve o acerto e custou cerca de 12% a mais. Ampliar a revisão de artefatos para documentos/apresentações antes de generalizar a prova de Excel. |
| Antes de produção | Aceite e revisão de release | O gate ainda lista aceite de autorização para efeitos GUI consequentes, confirmação de revogação de credenciais históricas e revisão de escopo/dados da release, além das provas humanas de apps e áudio. Esta atualização não fornece essas confirmações. |

O tracker contém 1.236 obrigações registradas, com 609 PENDING, 427 IN_PROGRESS,
83 VERIFIED, 69 INTEGRATED e 48 BLOCKED. É um inventário histórico de requisitos,
não uma porcentagem confiável de conclusão do software. Seu cabeçalho de orçamento
e referências a CLIs refletem uma fase anterior. Os bloqueios escritos como
“download não autorizado” também precisam de revisão por recurso: as dependências
de navegador foram atualizadas nesta sessão, mas isso não valida um MCP externo.

`PRODUCTION_READY` permanece falso. A recomendação continua sendo consolidar a
experiência do piloto e suas evidências antes de reorganizar agentes ou ampliar
a integração GitHub no chat.
