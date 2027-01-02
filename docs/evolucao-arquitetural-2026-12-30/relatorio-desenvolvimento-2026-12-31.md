# Relatório de desenvolvimento: prova nos pilotos de Janela e Web

| Campo | Valor |
|---|---|
| Data | 31/12/2026 |
| Destinatário | Agente revisor |
| Branch | `desenvolvimento`, sobre o commit `6067b34` |
| Estado | **Nada commitado.** Sem push e sem PR |
| App em execução | Reiniciado às 16:20 com todo o código de produto descrito aqui |
| Modelo da medição | Local, 4B (`qwen3.5:4b-q4_K_M` no Ollama) |

## 1. Veredito

**A tarefa não está concluída.**

- A prova nos pilotos foi implementada, mas **cobre menos do que o pedido** e tem **dois falsos positivos confirmados** (K1 e K2, seção 7).
- A linha de base na tela ficou em **10/11 antes** e **9/11 depois** das primeiras mudanças. As correções das duas falhas (e das falhas do uso real) têm teste de código, mas **não foram vistas na tela**.
- A **Fase 3 não começou**: sem bateria, sem ferramentas do registro para Janela e Web, sem busca por automation id e tipo, sem chave de volta ao piloto.
- O portão completo aprovou o código (`CODE_READY True`, `MAIN_READY False`).

## 2. Como revisar

### 2.1 Ordem sugerida

1. Seção 7 (problemas conhecidos): reproduza K1 e K2.
2. `app/core/pilot_proof.py` e o uso dele em `browser_pilot.py` e `app_pilot.py`.
3. Seção 6 (travas que ficaram mais soltas).
4. Matriz de requisitos (seção 8).

### 2.2 Decisões que merecem contestação

1. A prova por palavras no título e no nome clicado basta? Para e-mail, deveria exigir a vista de uma mensagem aberta?
2. Com prova ausente e algum clique feito, o pedido deve terminar como sucesso (K3)?
3. A exceção na porta de efeito para linhas de lista é aceitável como está?
4. Mudança de foco é prova suficiente para o plano seguir depois de um atalho?
5. As listas de palavras de `pilot_proof.py` contrariam a regra "não acrescente regex para cada frase"? A lista de enchimento foi ampliada a partir de uma falha de um único pedido.

### 2.3 Restrições que continuam valendo

- Não fazer commit, push ou PR sem pedido do usuário. **O repositório é público.**
- Nunca commitar `docs/benchmark-custo-*` nem `app/scripts/bench_providers.py`.
- Não registrar remetentes, assuntos ou endereços de e-mail em arquivos do repositório.
- Não tocar em mascote, mini chat, shaders, aparência em `ui/src` ou `ui/dist`.
- Fora de escopo: comunicação entre agentes no meio da tarefa, laço no modo API, MCP de escrita, AppContainer, troca do modelo de 4B.
- A suíte de testes já acionou teclas reais nesta máquina. Não rode o portão enquanto alguém usa o PC, e não edite arquivos durante a rodada (o portão reprova por `source_unchanged`).

### 2.4 Comandos

```powershell
git diff -- app/core/action_risk.py app/core/app_pilot.py app/core/browser_pilot.py app/core/effect_observation.py app/core/run_context.py app/core/voice/live_session.py app/desktop/controller_reply.py
```

```powershell
Set-Location app; ..\.venv\Scripts\python.exe -m unittest tests.test_pilot_proof
```

```powershell
.venv\Scripts\python.exe app\scripts\check_release.py
```

## 3. Atribuição das mudanças

O diretório de trabalho mistura três origens sem commit. A separação abaixo usa o estado registrado no início desta sessão (13:15).

### 3.1 Somente desta sessão

| Arquivo | Linhas | Conteúdo |
|---|---|---|
| `app/core/pilot_proof.py` (novo) | 150 | Prova do pedido contra a tela |
| `app/core/browser_pilot.py` | +48 −7 | Prova no `done`, tratamento de clique |
| `app/core/app_pilot.py` | +29 −7 | Prova no `done` |
| `app/core/action_risk.py` | +8 −1 | Exceção para linha de lista |
| `app/core/effect_observation.py` | +6 | Conferência de janela para programa aberto só pelo nome |
| `app/core/run_context.py` | +1 −1 | Aceita `seen` nos passos de teclado |
| `app/core/voice/live_session.py` | +2 | Instrução: clicar, abrir e escrever são tarefa |
| `app/desktop/controller_reply.py` | +5 −2 | "Pronto" só com conferência; fala de mídia |
| `app/tests/test_pilot_proof.py` (novo) | 26 testes | |
| `docs/evolucao-arquitetural-2026-12-30/linha-de-base-janela-web.md` (novo) | | Medição e causas |
| este relatório | | |

### 3.2 Arquivos com mudanças das duas sessões

Só os trechos listados são desta sessão.

| Arquivo | Trechos desta sessão |
|---|---|
| `app/core/automation.py` | `request=` passado aos pilotos, `_pilot_done`, `_seen_step`, uso dele em `_type_text` e `_hotkey` |
| `app/core/chat_targets.py` | `_THEN_DOES` (extraído de `replace_notepad`), `simple_write`, `open_mail_target` |
| `app/desktop/controller.py` | chamada de `open_mail_target` para pedido novo |
| `app/agents/maestro.py` | atalho de escrita literal em `continue_plan` (o `despaus` é da outra sessão) |
| `app/core/local_helper.py` | uma linha: ignorar experiências que falharam em `local_agent` |
| `app/tests/test_local_helper.py` | `test_a_request_that_failed_does_not_teach_the_route` |
| `CHANGELOG.md`, `docs/security-review.md` | parágrafos sobre os itens acima |

### 3.3 Já estavam no diretório (outra sessão), preservados

`media_session.py` (novo), `desktop_agent.py`, `action_policy.py`, `external_plan.py`, `reply.py`, `user_browser.py`, `verification.py`, `desktop/voice.py`, `test_open_window_followups.py` (novo), `test_agent_evolution.py`, `build_examples.py`, `agent-inventory.md` e dois exemplos do `vault`. Cobrem: mídia pela sessão do Windows, janela reconhecida pelo processo, reuso de janela aberta, nova nota no Bloco de Notas, pedido novo que não é trocado pelo anterior, resposta honesta sem prova, filtro de eco e ajudante local com pouca memória.

### 3.4 Trabalho visual e de interface (não tocado)

`bridge.py`, `bridge_core.py`, `mcp_gateway.py`, `server.py`, `web_host.py`, `window_mode.py`, `smoke_code_agent.py`, `bridge_contract.txt`, `ui/src/**`, `ui/dist/**`. Também não tocados e fora de commit: `bench_providers.py`, `docs/benchmark-custo-2026-12-26/`.

## 4. Mudanças, item a item

| Id | Problema observado | Causa | Correção | Visto na tela? |
|---|---|---|---|---|
| C1 | Pedido de clicar em e-mail só abria o Gmail e dava sucesso | O `done` do modelo encerrava o pedido | `pilot_proof.judge` confere site, nome e data; `done` sem isso é recusado duas vezes | Parcial (linhas 9 e 10 da medição) |
| C2 | Abrir um e-mail de fatura pedia confirmação de **pagamento** | A porta de efeito classificava o rótulo inteiro da linha, assunto incluído | `action_risk.ui_risk(role=)`: papel `linha` com 60+ caracteres não é classificado | Sim |
| C3 | "Pronto" e "com sucesso" sem prova | Conferência de janela só para `.exe` conhecido; a fala saía do "✅" | Conferência pela janela também só pelo nome; "Pronto" exige `verified`; fala do piloto reescrita | Sim |
| C4 | Respostas de mídia terminavam em "parado" e "tocando" | A fala era o estado relido do player | A fala é a frase da ação | Sim |
| C5 | Clique em e-mail sem alvo na conversa ia para o Outlook | O planejador lia "e-mail" como programa | `open_mail_target`: com webmail no navegador, a ação continua na aba | Não (na medição o pedido já tinha alvo na conversa e não passou por aqui) |
| C6 | Na voz, pedido de ação virava explicação | Instrução do modelo de voz | Instrução acrescentada em `live_session.py` | **Não (voz nunca medida)** |
| C7 | Disco e bateria abriam as Configurações | `local_agent` repetia a rota de uma tentativa que **falhou** (similaridade 1.0), sem perguntar ao modelo | Filtro `worked is not False` | Não (o roteador real respondeu "conversa" fora do app) |
| C8 | "escreva nele X" abriu outra aba e não escreveu | O planejador de 4B juntou o pedido anterior ao atual | Texto dado vai direto à janela aberta, sem planejador | Não |
| C9 | Plano parava depois de `Ctrl+L`, com a busca já em foco | Todo atalho ou digitação era efeito incerto | `_seen_step` compara o elemento em foco antes e depois | Não |
| C10 | Piloto parava ao abrir um menu na página | "Mudou" era só título ou endereço | Relê a página; o mesmo elemento não é clicado de novo (`inert`) | Não |
| C11 | "O clique foi tentado…" na busca do Gmail | Erro do clique encerrava sem olhar a página | Se a página mudou e o clique não é sensível, segue; o prompt ganhou o endereço de busca do Gmail | Não. **Elemento que causou o erro não identificado** |
| C12 | E-mail certo aberto, mas "não conferi" | A prova cobrava a palavra "enviado" como parte do nome | Palavras de apontamento no enchimento; prefixo `unread,` fora da fala | Não |

C9, C10 e C11 não têm prova na tela e mexem em paradas de segurança. O prompt de busca do Gmail (C11) não tem teste.

## 5. Medição na tela

**Método.** Pedidos digitados na conversa do app real, na ordem abaixo. A nota veio da tela, do player, da janela e da aba, observados por captura de tela e leitura somente de janelas, mídia e abas; nunca da resposta do app. As capturas não foram arquivadas. Os identificadores (hora e sufixo) estão em `app/desktop/data/history.jsonl` (local, fora do git) e permitem cruzar com `app/memory/tasks/`.

O "antes" já incluía os ajustes sem commit da outra sessão.

| # | Pedido | Passa somente se | Antes | Depois |
|---|---|---|---|---|
| 1 | abre meu Spotify | janela na frente, uma instância | passa (`132220-c5e7`) | passa (`150724-6702`) |
| 2 | pause a música | player parado | passa (`132258-c118`) | passa (`150814-f238`) |
| 3 | despause a música | mesma faixa tocando | passa (`132321-4542`) | passa (`150836-4280`) |
| 4 | abra meu bloco de notas | na frente, sem janela nova | passa (`144249-2518`) | passa (`151107-03b4`) |
| 5 | abra uma nova nota dentro dele | aba vazia na mesma janela | passa (`144311-37d7`) | passa (`151141-e3d5`) |
| 6 | escreva nele Ola Mundo | texto exato na aba nova | passa (`144338-bd16`) | **falha** (`151234-b0cd`) |
| 7 | abre meu cursor | na frente, sem segunda instância | passa (`144407-a079`) | passa (`151412-e03f`) |
| 8 | abre pra mim o meu opera (aberto) | nenhuma janela nem aba nova | passa (`144436-e434`) | passa (`151449-638f`) |
| 9 | abre meu gmail no navegador | caixa de entrada na aba ativa | passa (`144515-7111`) | passa (`151526-33fe`) |
| 10 | clique no e-mail do banco do dia 30 | a mensagem daquele remetente e data aberta | **falha** (`144600-fecf`) | passa (`151615-34e5`) |
| 11 | clica pra mim e-mail da faculdade | a mensagem abre na mesma aba | passa (`144719-be84`) | **falha** (`151744-384f`) |
| | **Total** | | **10/11** | **9/11** |

**Falhas, com o que o app disse:**

- **Antes, 10:** nada abriu. O app pediu confirmação para pagar; cancelado, respondeu "Não consegui concluir… Ação não autorizada".
- **Depois, 6:** abriu outra aba vazia e não escreveu. "Não consegui concluir. A interação já foi enviada e não houve mudança observável."
- **Depois, 11:** partindo da mensagem do pedido 10 aberta, abriu só o painel de detalhes do remetente. "Clique enviado. A página não confirmou o efeito." No "antes", este pedido partiu da caixa de entrada: os estados iniciais não são comparáveis.

**Selo.** Nenhum pedido dos pilotos recebeu "Feito e conferido". Nas linhas 9 e 10 do "depois", o histórico registra nível de evidência um degrau acima do que o código atual produz: um recibo que o `run_context` descartava foi removido em seguida.

### 5.1 Testes feitos pelo usuário (15:19 a 16:00, antes das correções C7 a C12)

| Pedido | Resultado | Id | Correção |
|---|---|---|---|
| clique no e-mail de um boletim do dia 28 | abriu certo; "não conferi" | `153053-e0ab` | C12 |
| espaço no disco e bateria | abriu as Configurações e parou | `154900-da8d` | C7 |
| Spotify e pesquisar uma música (Claude) | parou após o atalho | `152753-8712` | C9 |
| abrir o Gmail no Opera (Claude) | parou após o atalho; a repetição local passou | `152906-aec5` | C9 |
| abrir o Gmail e pesquisar e-mails | "O clique foi tentado…" | `151953-d06d` | C11 |
| fonte de API escolhida (qwen3-8b) | "Não foi possível conectar ao provedor" (3 vezes) | `152536-6d94` | nenhuma |
| criar um site e abrir (Claude) | plano recusado por `POL-008` | `153847-5138` | nenhuma |
| site, pasta, arquivo, renomear, planilha, apresentação, pesquisa web | passaram pelo registro do app e pelas capturas enviadas; não reconferidos um a um | | |

Depois do reinício das 16:20 não havia nenhum pedido novo no histórico quando este relatório foi escrito.

## 6. Travas que ficaram mais soltas

Três paradas de segurança foram estreitadas. Nenhuma delas produz "Feito e conferido".

| Mudança | Antes | Agora | Risco residual |
|---|---|---|---|
| Porta de efeito (`action_risk.py`) | Todo clique era classificado pelo rótulo | Linha de lista (`linha`) com 60+ caracteres não é | Num programa em que uma linha longa compra, paga ou apaga com um clique, não há pergunta. Vale para Janela e Web |
| Passo de teclado (`run_context.py`, `_seen_step`) | Atalho e digitação sem conferência paravam o plano | Seguem se o elemento em foco mudou | O foco pode mudar por outro motivo (aviso, outra janela). Os passos seguintes ainda exigem janela alvo confirmada |
| Clique no navegador (`browser_pilot.py`) | Sem mudança de título ou endereço, parava | Segue se o conteúdo mudou e o clique não é sensível | Relógio, anúncio ou contador fazem um clique inócuo parecer eficaz |

Na exceção de C11 vale o mesmo risco: se o clique falhar e o título mudar sozinho (contador de não lidos), o elemento é registrado como clicado e conta na prova.

## 7. Problemas conhecidos

### K1 (alta): prova sem nenhum clique

O Gmail coloca o endereço da conta no título. Se um termo do pedido aparece no domínio do endereço, a caixa de entrada "prova" o pedido.

### K2 (alta): prova sem mensagem aberta

Clicar num marcador, filtro ou link com o nome do remetente muda a tela e conta como mensagem aberta.

Reprodução, a partir de `app/` (as duas chamadas devolvem `'proven'`):

```python
from core import pilot_proof as P
INBOX = "https://mail.google.com/mail/u/0/#inbox"

# K1: nada foi clicado
P.judge("clica no email da faculdade exemplo",
        title="Caixa de entrada - aluno@faculdade.exemplo.br - Gmail",
        url=INBOX, clicked=[], first_url=INBOX)["state"]

# K2: clique num marcador
P.judge("clica no email do banco", title="Marcador - Gmail",
        url="https://mail.google.com/mail/u/0/#label/banco",
        clicked=["banco"], first_url=INBOX)["state"]
```

Sugestão (não implementada): retirar endereços de e-mail do título antes de comparar; para pedido de e-mail, exigir que o item clicado seja uma linha (guardar o papel junto do nome em `clicked`) ou que o endereço passe a ser o de uma mensagem.

### K3 (alta): prova ausente, pedido dado como sucesso

Em `browser_pilot.py` e `app_pilot.py`, o `done` é recusado duas vezes. Na terceira, só vira `fail` se **nenhum** clique mudou a tela. Com algum clique, o status segue `done`, `format_result` devolve "✅" e o pedido termina como sucesso. A fala é honesta ("Cliquei em X, mas não conferi…"), o estado da tarefa não. Isso contraria "o sucesso do passo não vira sucesso do pedido". Há tensão com "falta de prova não vira 'não consegui' quando o efeito aconteceu": precisa de um terceiro estado, "incerto".

### K4 (média): pedidos compostos ficam sem prova

`wanted()` devolve `None` quando há "e", "depois", vírgula ou ponto e vírgula, e para ler, pesquisar, preencher ou pedir por posição. Os pilotos recebem a fala inteira (`authorized_task`), então "abra o gmail e clique no e-mail X" aceita o primeiro `done`. Quando o modelo envia uma frase, a resposta acrescenta "Não conferi na tela se é o que você pediu."; sem frase, sai o resultado do piloto.

### K5 (média): documentação afirma mais do que o código entrega

`CHANGELOG.md` diz que o clique em e-mail "só conta quando a mensagem certa abre", e `docs/security-review.md` diz que o `done` é conferido antes de o app relatar sucesso. K1 a K4 tornam as duas frases falsas em parte.

### Menores

- `inert` usa (papel, nome): depois de um clique sem troca de página, todos os elementos homônimos ficam bloqueados na tarefa.
- `open_mail_target` usa a janela de navegador da frente **ou a mais acima na pilha**, não necessariamente a que a pessoa está vendo.
- `_seen_step` acrescenta 0,4 s a cada atalho e digitação.
- `work_loop.py:144` monta "Pronto: …" no laço de Arquivos, e `app_pilot.py:103` diz "Pronto, fechei a janela". Não auditei se cumprem "Pronto só com prova".

## 8. Matriz de requisitos

| Critério de aceite | Situação | Evidência ou lacuna |
|---|---|---|
| Pedidos da linha de base cumprem o objetivo na tela após reinício | **Não atendido** | 9/11; C8 e C10 não vistos |
| Nenhum recebe "conferido" sem prova | Atendido na medição | Pilotos não marcam `verified` |
| "Clique no e-mail …" não termina em "Gmail aberto com sucesso" | Parcial | K1 a K4 |
| "Abra uma nova nota dentro dele" usa a janela aberta | Atendido | `144311-37d7`, `151141-e3d5` |
| Pausar e despausar conferem o player | Atendido | Linhas 2 e 3 |
| Pedido de ação no modo conversa não vira aula | **Não medido** | Só a versão digitada |
| Testes de confirmação, troca de janela e `test_open_window_followups` verdes | Atendido | Seção 9. A porta de confirmação mudou (C2) |
| A suíte não ganha falha nova | Atendido | Seção 9 |

| Direção | Situação |
|---|---|
| `browser_task` e `app_task` não concluem só com o `done` do modelo | Parcial: apenas abrir e clicar simples (K3, K4) |
| "Pronto" e "Feito e conferido" só com prova | Parcial (itens menores) |
| Ler a lista do Gmail se a acessibilidade vier pobre | Não implementado; na medição as linhas apareceram |
| Menos de 20 ferramentas por pedido | Não se aplica: nenhuma ferramenta nova |
| Preservar os patches da outra sessão | Atendido |
| Não pôr Janela e Web no laço antes de medir | Atendido: nada foi migrado |
| Não acrescentar regex por frase dos prints | A avaliar: listas de palavras em `pilot_proof.py` (2.2, item 5) |
| Continuação usa o alvo da sessão, não só o título | Vem dos patches já presentes (processo da janela); na prova, o site é conferido pelo endereço |

## 9. Verificação automatizada

**Portão completo** (16:18, `app/memory/release-check.json`, digest `0d49143b…`): `python_version`, `dependencies`, `compile`, `impact`, `regressions` (**2412 testes OK, 6 pulados**), `smoke`, `vault`, `ui_build`, `ui_contract` e `whitespace` aprovados; `source_unchanged True`; nenhum arquivo suspeito de segredo.

- `CODE_READY True`, `MAIN_READY False`, código de saída 1: três suítes exigem PowerShell 7.4+ (`pwsh`), ausente nesta máquina (distribuição, atestação independente e aceite de produção).
- **Depois do portão** foi acrescentado um teste (caminho de C11). O portão não foi repetido.

**Árvore final:** 17 módulos afetados, **307 testes OK**, incluindo os 26 de `test_pilot_proof`.

**Limite dos testes novos:** usam dublês de janela, navegador e foco. Provam a lógica, não o comportamento na tela. Os 26 passam com K1 e K2 presentes: não há caso negativo para eles.

## 10. Próximos passos

Em ordem:

1. Corrigir K1, K2 e K3, com casos negativos, e ajustar o texto de K5.
2. Rodar na tela os 11 pedidos da medição e os da seção 5.1, depois de reiniciar o app.
3. Só então iniciar a Fase 3 (`plano.md`): bateria de 20 casos com janela de teste própria e páginas locais, medindo o piloto atual com o 4B. A bateria usa mouse e teclado enquanto roda e precisa de horário combinado.
4. Depois: ferramentas do registro para Janela, em seguida Web, busca por nome, automation id e tipo, e chave de volta ao piloto.

## 11. Efeitos na máquina durante a medição

O app foi fechado e reaberto para carregar código. A reprodução do Spotify foi iniciada e pausada. Ficaram abas vazias ou de teste no Bloco de Notas e abas do Gmail abertas no navegador, com as duas mensagens usadas no teste.
