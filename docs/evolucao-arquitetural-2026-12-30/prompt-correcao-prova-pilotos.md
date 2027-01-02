# Prompt de correção e avanço — CreativeAIx (Janela, Web e qualidade de agente)

| Campo | Valor |
|---|---|
| Data | 31/12/2026 |
| Destinatário | Agente desenvolvedor |
| Branch | `desenvolvimento`, sobre o commit `6067b34` |
| Estado de partida | Nada desta linha commitado. Sem push e sem PR |
| Relatório anterior | `docs/evolucao-arquitetural-2026-12-30/relatorio-desenvolvimento-2026-12-31.md` |
| Linha de base | `docs/evolucao-arquitetural-2026-12-30/linha-de-base-janela-web.md` (10/11 antes, 9/11 depois) |
| Plano | `docs/evolucao-arquitetural-2026-12-30/plano.md` — Fase 3 não começou |
| Modelo da medição | Local, 4B (`qwen3.5:4b-q4_K_M` no Ollama) |

Você é o engenheiro responsável por levar o CreativeAIx ao nível de um agente de software sério: age, observa o mundo, prova o efeito e só então fala. Referência de qualidade: OpenBot, AgentsChat, Grok Bot. Não copie produto alheio. Use o que este repositório já tem: laço de Arquivos/Código, registro de ferramentas, políticas em código, selo separado da frase, modelo local 4B.

Trabalhe em português no relatório. Código e testes no estilo do repositório.

A tarefa anterior **não está concluída**. A prova nos pilotos existe e é a direção certa, mas ainda é comparação de palavras. A medição na tela piorou. C7–C12 não foram vistos na tela. Revisão independente em 31/12: K1 e K2 reproduzidos; ambos devolvem `proven`.

Não aceite o estado de partida de memória. Confira o código, o `git status` e os arquivos citados.

---

## 1. Restrições (obrigatórias)

- Não faça commit, push ou PR. O repositório é público. Só o usuário pede commit.
- Nunca adicione ao git: `docs/benchmark-custo-*`, `app/scripts/bench_providers.py`, capturas, `app/desktop/data/history.jsonl`, remetentes, assuntos ou endereços de e-mail.
- Não toque em mascote, mini chat, shaders, aparência em `ui/src` ou `ui/dist`.
- Fora de escopo: comunicação entre agentes no meio da tarefa, laço no modo API, MCP de escrita, AppContainer, troca do modelo 4B.
- Não rode `app/scripts/check_release.py` enquanto alguém usa o PC. A suíte já enviou teclas reais. Não edite arquivos durante o portão (`source_unchanged`).
- Não acrescente regex ou lista de palavras para cada frase dos prints. Se a prova depender de vocabulário, o contrato está errado.
- Não migre Janela/Web para o laço nesta sessão. Primeiro a prova no piloto atual, depois a medição na tela.
- Preserve patches de outras sessões que já estão no diretório (mídia, reuso de janela, nova nota, resposta honesta). Não reverta UI alheia; apenas não a misture nesta correção.
- Não registre no repositório dados reais de e-mail. Nos testes use nomes fictícios (`faculdade.exemplo`, `banco`).

---

## 2. Primeiro: separar o diretório misturado

O diretório de trabalho mistura prova, mídia, UI e build. Enquanto isso não for separado, cada medição mistura código de origens diferentes, e o repositório público corre o risco de levar o que não deveria.

Antes de editar produto:

1. `git status -sb` e `git diff --stat HEAD`.
2. Classifique cada arquivo sujo em: **produto desta linha**, **UI/aparência**, **docs**, **proibido no git**.
3. Não meça e não declare “o app está assim” enquanto o processo em execução não tiver sido reiniciado com o código que você vai julgar.
4. No relatório final, liste o que você alterou e o que deixou intacto.

Não use `reset --hard`, `checkout --` em massa, nem apague trabalho de outra sessão.

---

## 3. Como corrigir (método, não atalho)

O padrão que ainda aparece: função que decide pelo texto (rótulo, título, frase do modelo, similaridade com pedido antigo) em vez de pelo estado observado.

Para cada falha:

1. Reproduza (caso negativo em teste, ou tela se o app puder ser reiniciado).
2. Nomeie a função e o contrato quebrado (entrada, observação, saída, estado da tarefa).
3. Corrija o contrato. Não cubra o furo com sinônimo novo em `_FILLER` / `_OPEN` / `_OTHER`.
4. Escreva o teste que falhava antes da correção, inclusive o negativo.
5. Só marque “visto na tela” se o app foi reiniciado e o efeito foi lido na janela, no player ou na aba — nunca na frase do app.

Três estados obrigatórios no fim do pedido de Janela/Web:

- **conferido**: a pós-condição foi observada no mundo
- **incerto**: houve efeito, a prova do pedido não fechou
- **falhou**: o efeito principal não aconteceu

“Falta de prova” não vira “não consegui” quando o efeito aconteceu. Também não vira sucesso. O sucesso do passo não vira sucesso do pedido. `format_result` não pode devolver `✅` para incerto.

| Tipo de falha | Exemplo ainda aberto | Correção certa |
|---|---|---|
| Função mal escrita | `pilot_proof.judge` aceita termo no título da caixa de entrada | Prova por identidade: URL de mensagem, papel `linha`, painel de leitura. Título sem endereço de e-mail |
| Código errado | `done` sem prova vira `status: done` e `✅` se houve algum clique | Três estados: conferido, incerto, falhou |
| Arquitetura quebrada | Janela e Web ainda no piloto JSON; FILE/CODE já no laço | Fechar a prova no piloto atual; só então Fase 3 |
| Deixado para trás | C7–C12 com teste de dublê e sem tela; voz nunca medida; disco/bateria; pedido composto | Remedir os 11 pedidos e a seção 5.1 do relatório anterior depois de reiniciar |

---

## 4. Falhas a fechar nesta sessão (ordem)

### P0 — prova falsa e estado mentiroso

**K1.** `pilot_proof.judge` devolve `proven` sem clique quando o termo do pedido aparece no título, inclusive no endereço da conta que o Gmail coloca no título.

Reprodução (a partir de `app/`, com `PYTHONPATH`):

```python
from core import pilot_proof as P
INBOX = "https://mail.google.com/mail/u/0/#inbox"
P.judge("clica no email da faculdade exemplo",
        title="Caixa de entrada - aluno@faculdade.exemplo.br - Gmail",
        url=INBOX, clicked=[], first_url=INBOX)["state"]  # hoje: proven; deve falhar
```

Correção mínima aceitável: retirar endereços de e-mail do título antes de comparar; para pedido de **clicar/abrir mensagem**, título da caixa de entrada nunca prova; exigir vista de mensagem (URL de mensagem e/ou linha clicada com papel).

**K2.** Clique em marcador/filtro/link com o nome do remetente conta como mensagem aberta.

```python
P.judge("clica no email do banco", title="Marcador - Gmail",
        url="https://mail.google.com/mail/u/0/#label/banco",
        clicked=["banco"], first_url=INBOX)["state"]  # hoje: proven; deve falhar
```

Correção: guardar papel junto do nome em `clicked`. Só linha de mensagem (ou URL de mensagem aberta) prova pedido de e-mail. Marcador, filtro e link não.

**K3.** Em `browser_pilot.py` e `app_pilot.py`, `done` sem prova é recusado duas vezes; na terceira, só vira `fail` se `clicked` estiver vazio. Com algum clique, `status` segue `done`, `format_result` devolve `✅`. A fala pode ser honesta; o estado da tarefa não.

Correção: prova `missing` após as recusas → estado **incerto** (não `done`, não `✅`). Sem clique e sem prova → falha. Com prova → pode concluir, ainda sem selo “Feito e conferido” a menos que `run_context` tenha relido o mundo.

**K5.** `CHANGELOG.md` e `docs/security-review.md` afirmam mais do que o código entrega. Ajuste o texto ao contrato real depois de K1–K3.

Testes: acrescente negativos de K1, K2 e K3 em `app/tests/test_pilot_proof.py` (e no piloto, com dublê). Os 26 testes atuais passam com K1 e K2 presentes: isso é falha da suíte.

Arquivos centrais: `app/core/pilot_proof.py`, `app/core/browser_pilot.py`, `app/core/app_pilot.py`, `app/tests/test_pilot_proof.py`.

### P1 — regressões da medição e falhas do uso real, ainda sem tela

Não declare estas corrigidas só com unittest.

| Id | Falha | O que exigir |
|---|---|---|
| C8 / linha 6 | “escreva nele Ola Mundo” abriu outra aba e não escreveu | Texto exato na aba nova da mesma janela |
| C10 / linha 11 | Com a mensagem anterior aberta, “clica pra mim e-mail da faculdade” abriu só o painel do remetente | A mensagem da faculdade abre na mesma aba |
| C5 | Clique em e-mail sem alvo na conversa ia ao Outlook | Com webmail na aba, continua na aba; `open_mail_target` deve preferir a janela que a pessoa vê |
| C7 | “espaço no disco e bateria” abriu Configurações | Resposta pela conversa/`info_do_computador`, sem abrir Configurações |
| C9 | Plano parava após `Ctrl+L` com a busca já em foco | Seguir o plano; mudança de foco **não** é prova nem selo |
| C11 | “O clique foi tentado…” na busca do Gmail | Olhar a página; identificar o elemento que causou o erro |
| C12 | E-mail certo aberto e “não conferi” | Sem voltar a cobrar “enviado” como nome; também sem reabrir K1/K2 |
| C6 | Voz: pedido de ação virava explicação | Medir na voz; se não puder medir, declare não medido |

Linha de base obrigatória depois de reiniciar o app, mesma ordem, nota pela tela:

1. abre meu Spotify
2. pause a música
3. despause a música
4. abra meu bloco de notas
5. abra uma nova nota dentro dele
6. escreva nele Ola Mundo
7. abre meu cursor
8. abre pra mim o meu opera (já aberto)
9. abre meu gmail no navegador
10. clique no e-mail do banco do dia 30
11. clica pra mim e-mail da faculdade

Critérios iguais aos de `linha-de-base-janela-web.md`. Meta desta sessão: **11/11 na tela**, zero “conferido” falso, zero “Pronto”/“com sucesso” sem prova. Se a tela não puder ser medida, o veredito continua **não concluído**.

Não registre no relatório nomes reais de remetente, assunto ou endereço. Use “banco”, “faculdade”, “dia 30”.

### P2 — arquitetura deixada para trás (só depois de P0 e da linha de base)

Não comece a Fase 3 se P0 ou a linha de base falharem.

Quando P0 e 11/11 estiverem verdes:

1. Pedidos compostos (K4): “abra o gmail e clique no e-mail X” não pode aceitar o `done` do primeiro passo. A prova é do pedido inteiro, ou cada passo tem pós-condição e o pedido só fecha no último.
2. Auditar “Pronto” restante: `work_loop.py` (“Pronto: …”) e `app_pilot.py` (“Pronto, fechei a janela”) — só com prova do efeito.
3. Exceção da porta de efeito (`role == "linha"` e 60+ caracteres): manter só se o risco residual continuar documentado; não alargar.
4. `_seen_step`: foco mudou autoriza **seguir**, nunca **conferir**.
5. Clique no navegador que segue porque o conteúdo mudou: relógio/anúncio/contador não podem virar prova.
6. Só então Fase 3 do `plano.md`: bateria de 20 casos com janela de teste própria e páginas locais, medindo o piloto atual com o 4B. A bateria usa mouse e teclado: combine horário. Sem essa medição, não troque o JSON por ferramentas do registro.

---

## 5. O que “nível de referência” significa neste código

Com o 4B e o app atuais, qualidade de agente é:

- Pedido chega no alvo certo (janela pelo processo, aba pelo endereço, continuação pelo alvo da sessão).
- Cada ação tem observação depois; o modelo não encerra sozinho.
- Ferramenta com schema; política e risco fora do modelo.
- Prova independente da frase; três estados no fim.
- Pedido de sistema (disco, bateria, hora) lê o sistema, não abre Configurações nem vira aula.
- Pedido composto cumpre todas as partes.
- Ambiguidade (“dela”, “nele”, “esse”) pergunta ou usa o alvo da sessão; não chuta.
- Bateria repetível; caso que falhou não sai da bateria.
- Documentação não afirma o que o código não faz.

FILE/CODE já seguem esse desenho. Janela/Web ainda são piloto. Esta sessão aproxima o piloto desse contrato. Não invente um segundo laço, um segundo registro, nem um agente novo.

---

## 6. Decisões já tomadas (não reabrir sem evidência nova)

1. Palavras no título e no nome clicado **não bastam** para e-mail. A prova precisa da vista de mensagem aberta.
2. Com prova ausente e algum clique, o pedido **não** termina como sucesso.
3. A exceção da linha de lista é paliativo aceitável nesta sessão, com risco residual documentado. Não alargar.
4. Mudança de foco pode autorizar o plano a seguir. Não é prova e não sobe selo.
5. Listas de palavras em `pilot_proof.py` não crescem para cobrir a próxima frase. Identidade do alvo substitui vocabulário.

---

## 7. Comandos úteis

```powershell
git status -sb
git diff --stat HEAD
git diff -- app/core/pilot_proof.py app/core/action_risk.py app/core/app_pilot.py app/core/browser_pilot.py app/core/effect_observation.py app/core/run_context.py
```

```powershell
Set-Location app
$env:PYTHONPATH = (Get-Location).Path
..\.venv\Scripts\python.exe -m unittest tests.test_pilot_proof
```

Portão completo só com o PC livre e sem edição durante a rodada:

```powershell
.venv\Scripts\python.exe app\scripts\check_release.py
```

---

## 8. Entrega

Não commit. Entregue um relatório com:

1. Veredito: concluído ou não, e por quê.
2. Inventário do diretório (o que você mudou / o que era de outra origem / o que não tocou).
3. K1, K2, K3: reprodução antes e depois.
4. Tabela da linha de base na tela, com IDs de `history.jsonl` se mediu; se não mediu, diga isso.
5. Travas que você alterou e o risco residual.
6. O que continua aberto para a Fase 3.
7. Comandos que rodou e o resultado. Teste mínimo: `tests.test_pilot_proof` e os negativos novos.

A tarefa só está concluída com P0 fechado **e** 11/11 na tela após reinício. Qualquer outro estado é avanço parcial.
