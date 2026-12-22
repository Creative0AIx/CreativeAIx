# Revisão do código de `desenvolvimento` (22/12/2026)

Revisão do que a branch acrescentou sobre a `main` (cerca de 250 arquivos). Não foi uma leitura linha a linha: uma
varredura por nomes indefinidos, imports e chamadas sem destino em todo o `app/`, mais leitura dirigida dos caminhos
que escrevem no computador, falam com a rede ou tratam voz e chat.

## Defeitos encontrados e corrigidos

| Defeito | Efeito para quem usa | Correção |
|---|---|---|
| Voz ao vivo usava uma variável que não existia (`voice_usage`) | Todo comando falado virava conversa: nada era executado e nenhum erro aparecia | Variável definida; teste pelo mesmo caminho do app, nos dois modos de voz |
| Leitor de pesquisa conferia só o primeiro endereço | Um link público podia redirecionar para a rede local, e o pedido chegava lá | Cada redirecionamento é conferido antes de sair |
| Atalho de teclado sempre exigia janela-alvo | "Bloqueie o PC", volume, "minimize tudo", Alt+Tab e abrir o Explorer eram recusados | Atalhos do próprio Windows não exigem janela |
| Aba aberta pelo app só era lembrada com URL idêntica | Depois de abrir um site que redireciona (www, `/browse`, parâmetros), o pedido seguinte não a encontrava | Compara a página aberta, tolerando esses redirecionamentos |
| Custo de entender a fala ficava fora do total (modo gravação) | Uso e custo mostrados abaixo do real | O consumo acompanha o comando |
| Ajuda da interface e biblioteca citavam `/claude` e `/codex` | Instrução para um recurso desligado | Textos atualizados |

Voz, leitor e aba entraram com o commit 0b250d9; a exigência de janela nos atalhos, com o c1cfb2c. Nada disso está
na `main`. No caso da voz, a suíte passava porque os testes injetavam o entendimento e nunca percorriam o caminho do
app.

## Como está construído

| Camada | Papel |
|---|---|
| `app/core` | Regras, executor, verificação, memória, modelos |
| `app/agents` | Planejam passos declarativos; não executam |
| `app/desktop` | Ponte com a janela Qt, controlador da tarefa, voz |
| `app/scripts` | Portão, avaliações e benchmarks |
| `ui/` | React e TypeScript; `ui/dist` é versionado e conferido pelo portão |

O que se sustenta: agentes só planejam e o motor autoriza e executa; efeitos sensíveis pedem confirmação; o
resultado é verificado fora do texto do modelo; não há ciclos de import no topo dos módulos.

O que está fora do padrão:

- `core.voice.demand` importa `desktop.event_bus`: o núcleo depende da camada de tela.
- `desktop.bridge_core` e `desktop.controller` importam módulos de `scripts`.
- `core` e `agents` dependem um do outro.
- 59 funções têm 100 linhas ou mais; `desktop.controller._run_inner` tem 1085.

## Pendências

Decisão do responsável:

- Remover o caminho `/claude` e `/codex` desligado. `brain_planner.py` não tem quem o importe e chama funções que
  não existem mais; `extcode_agent.py` e `ui/src/lib/slash.ts` também estão sem uso no app.
- "Feche tudo" agora para com "Janela do atalho não confirmada". Antes mandava Alt+F4 para o que estivesse na
  frente. Manter a recusa ou definir quais janelas fechar.
- Usar Haiku 5.5 só para localizar cliques.
- Integrar `desenvolvimento` na `main` depois que a CI passar.

Trabalho que falta:

- Testar a voz com microfone real no app reiniciado (P1.5).
- Pillow: a CI fica vermelha no `pip-audit` (CVE-2026-137940) até sair a versão corrigida.
- Executar o conjunto 725 do RSI (cerca de US$ 0,30).
- Pausar a tarefa quando a pessoa mexer o mouse.
- Dividir `_run_inner` por etapa e inverter as dependências listadas acima.
- `retry_engine.py` (usado só pelo smoke) e um ramo morto em `file_agent.py` (`_last_audit`).

Limites conhecidos:

- O leitor de pesquisa resolve o nome do site antes do Chromium; um DNS que muda entre as duas consultas
  (rebinding) não é barrado.
- Os testes de voz ao vivo e de edição de arquivos já falharam sob carga e passaram isolados.
- Boa parte do diff passou só pela varredura automática e pela suíte, sem leitura manual.
