# Rodada consolidada: correções, contexto e provedores (23/12/2026)

Branch `desenvolvimento`, sobre `ab68f9a`. Nada foi commitado nem publicado. Os dois stashes que já existiam
continuam intactos.

## Como ler a evidência

| Marca | O que significa |
|---|---|
| AUTO | teste automatizado (Python ou `vitest`), com dados sintéticos |
| DEMO | interface no navegador com dados simulados, sem o núcleo |
| APP | o aplicativo da pessoa, aberto na máquina e reiniciado com este código (23/12, Windows 11, Anthropic `claude-sonnet-5-5`) |
| PENDENTE | não verificado |

## Matriz

| ID | Pedido | Causa encontrada | Correção | AUTO / DEMO | APP |
|---|---|---|---|---|---|
| CON-1 | conector se perde | o processo do servidor MCP morria e continuava marcado como conectado, sem reabrir | `core/mcp_client.py`, `desktop/server.py` | `test_mcp_client` | relé e Claude Desktop seguiram ligados depois dos reinícios controlados; após o último, uma leitura pelo MCP local respondeu sem novo login. Queda de rede, renovação e revogação de token não testadas |
| TAR-1 | tarefa interrompida | era marcada, mas não aparecia no Histórico | `desktop/history_store.py`; fica "incerta" quando um passo ficou sem resultado; nada é repetido | `test_interrupted_history` | PENDENTE; nenhuma tarefa foi interrompida de propósito no app |
| INT-1 | "abrir o GitHub Desktop" abria a pasta Desktop | o atalho casava a palavra "desktop" sem olhar o nome do programa; a resposta era redigida por um modelo que não via o que foi aberto | `core/installed_apps.py`, `core/paths.py`, `core/automation.py`, `agents/maestro.py`, `desktop/controller_reply.py` | `test_installed_apps`, `test_brain_planner` | "abra o github desktop" abriu o programa em 8 s, sem chamar modelo |
| DIA-1 | agente não achava a nota do Diário | o agente não tinha ferramenta para o Diário | `core/journal.py`, `agents/chat_agent.py`; respeita "Usar na Conversa", notas privadas e aprovação | `test_diary_agent` | achou uma nota de teste, pediu aprovação antes de enviar o texto e respondeu certo; depois de editada, respondeu o valor novo |
| API-1 | usar todos os provedores | DeepSeek e Gemini falhavam no segundo passo com ferramentas; o erro do provedor ficava escondido | `core/model_provider.py`, `core/provider_registry.py` (16 predefinições), busca no seletor de modelos | `test_model_providers` | "Buscar modelos disponíveis" listou os modelos da Anthropic e o filtro funcionou. Sem chamada real a outro provedor |
| CLA-1 | `/claude` sem projeto | o login do Claude Code usado pelo app venceu e o erro aparecia como "não veio no formato de plano" | mensagem real com o comando de login; "Pasta do projeto (opcional)" | AUTO | `/claude` sem pasta foi aceito e mostrou o comando de login; a resposta do Claude Code segue PENDENTE até `claude auth login` |
| UI-1 | piscadas e travamentos | telas recarregavam a cada visita, a foto trocava antes de decodificar, miniaturas vinham em tamanho cheio | `HarnessView`, `App.tsx`, `desktop/web_host.py` | `test_web_host`, DEMO | parcial: ver UI-5, UI-6 e DIA-2; quadros longos não medidos |
| UI-2 | Aparência quebrada e foto quebrada | tipo WebP sem registro, cartão sem limite para nomes longos, orientação EXIF ignorada | `AppearancePanel.tsx`, `appearance.css`, `web_host.py`, `core/wallpapers.py` | `test_web_host`, `test_wallpapers` | a foto importada aparece com miniatura e como fundo |
| UI-3 | mascote maior na tela inicial | | `TaskView` | DEMO | visto na tela inicial |
| UI-4 | app pesado e travando | parado e sem foco, o app usava cerca de 45% de um núcleo no processo principal e 42% no de renderização (medido em 20 s, código anterior); animações CSS infinitas não paravam sem foco | enfeites pausam sem foco; o laço dos olhos do mascote (60 quadros/s, contínuo) pausa sem foco e dorme entre piscadas (`lib/appearance.ts`, `lib/agentGaze.ts`, `agents.css`) | `agentGaze.test.ts` | parado e sem foco: de cerca de 88% para 0,6% de um núcleo (soma dos processos, 20 s, mesma conversa) |
| AGE-1 | criar e personalizar agente com opções diferentes | eram duas telas com catálogos diferentes; a janela passava da borda | mesmo catálogo e montador nas duas | `vitest`, DEMO | "Novo agente" e "Editar" com as mesmas opções; personalização salva e exibida no cartão. Criação não repetida depois do último reinício |
| ART-1 | 4 mascotes novos com variações | | recortes em `ui/public/agents`; montador de 10 peças em SVG com sombreado (não é 3D real); animações novas | `vitest`, `test_agent_profiles`, DEMO | predefinição, óculos e acessório escolhidos, salvos e exibidos |
| ART-2 | Dithering e Halftone mais aparentes | rampas de cor próximas do fundo | intensidade (Suave, Auto, Forte); técnica aplicada sobre fotos, gerada uma vez e apagada com a foto | `test_wallpaper_art`, DEMO (cenas) | Dithering, Halftone e Original trocam o fundo inteiro; intensidade Forte visivelmente mais marcada |
| ART-3 | fundos realistas novos | | aguarda permissão para baixar 10 fotos CC0 ou de domínio público | | PENDENTE |
| UI-5 | o fundo não trocava ao aplicar Dithering ou Halftone (só depois de rolar a página) | o mesmo `<img>` recebia outro endereço com decodificação assíncrona e o QtWebEngine não redesenhava | imagem nova por endereço, desenhada no mesmo quadro (`App.tsx`) | | visto antes e depois da correção |
| UI-6 | texto fantasma atrás de listas e diálogos | 5% de transparência sem desfoque para disfarçar | opacos sem desfoque (`styles/index.css`) | medido no QtWebEngine | lista de modelos conferida |
| DIA-2 | ao criar uma nota, a tela piscava e o texto digitado em seguida se perdia; "Voltar" rápido descartava o que foi escrito | o editor era recriado quando a nota ganhava o id; o salvamento pendente era cancelado na saída | chave estável, salvamentos em fila e gravação na saída (`JournalView.tsx`) | DEMO: foco mantido, texto completo gravado, sem duplicar | a falha foi vista no app; a correção está no app reiniciado, mas o fluxo não foi repetido nele |
| CON-2 | conhecimento dos agentes | os especialistas tinham poucas notas e playbooks | 34 playbooks e 31 notas; playbooks do Maestro entram na recuperação | `check_vault` sem erros; 14 de 18 frases novas acharam a nota certa | PENDENTE; não conferido por um pedido no app |
| ACE-1 | programa gerado aceitava `NaN` e recusava `1.234,50` | o pedido de projeto não dizia como validar entrada | regra geral em `agents/artifact_planner.py` | sem teste com modelo | PENDENTE |

## Testes automatizados

Suíte Python completa depois das correções: 2082 testes, nenhuma falha, 6 pulados (1016 s). Interface: 169 testes
em 26 arquivos e checagem de tipos sem erros, depois da última mudança.

## Recuperação do conhecimento

Medida uma vez com 18 frases que não estavam no Cérebro: 12 acertos antes e 14 depois de incluir os playbooks do
Maestro. As quatro que faltam falham por casamento de palavras ("conserta" não casa com "corrigir", por exemplo).

## Depois desta rodada

O modo Arte (dithering e halftone) foi removido do app, com `photoStyle`, `art.intensity` e o cache
`app/memory/wallpaper-art`. As linhas ART-2 e UI-5 acima descrevem a versão anterior. Ver `wallpapers.md`.

## O que não foi feito

- **Voz e mini** com modelo real.
- **RSI:** não há experimento pareado; o aprendizado continua não demonstrado. Nada é promovido sozinho.
- **Bloco de Notas:** não aberto, porque reabre abas pessoais salvas.
- **Desempenho:** latência de clique, quadros longos, crescimento de memória e CPU com a janela em foco não foram medidos.
- **Programas gerados:** não são executados, porque não há isolamento.
- **Opera:** endereço com `?` não é confirmado, porque a barra lida por acessibilidade não mostra o parâmetro.
- **Aprovação única por projeto:** continua sendo três aprovações; é regra de segurança e não foi mudada.

## Custo e rastros dos testes no app

- Modelo pago: cerca de US$ 0,06 (as perguntas sobre o Diário). Listar modelos, abrir o programa e ler pelo MCP não gastaram.
- Criados para teste e ainda no app: o agente "QA teste (pode apagar)", a nota "QA busca (pode apagar)" e as
  conversas dos pedidos acima. O GitHub Desktop ficou aberto.
- A aparência voltou ao que era. O histórico de Versões guarda 30 entradas e os testes de aparência ocuparam 18.

## Como desfazer

Tudo está na árvore de trabalho. As preferências novas (`photoStyle`, `art.intensity`) são opcionais e o código
anterior as ignora. O cache de variantes fica em `app/memory/wallpaper-art` (fora do Git) e pode ser apagado.
