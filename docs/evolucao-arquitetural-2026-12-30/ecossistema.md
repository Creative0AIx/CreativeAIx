# Ecossistema: bots de fora, MCP e proatividade

31/12/2026. Complementa o [plano dos agentes](plano.md). **Estado: proposta. Nada daqui foi implementado.**

## 1. O que foi medido

Histórico do app de 24 a 30/12, sem as pastas de teste e contando cada execução uma vez: 121 pedidos, 79 com sucesso.

| Agente | Deu certo | Situação |
|---|---|---|
| Web | 10 de 20 | Busca sem fonte: testada em 31/12, 5 de 5 funcionando. Navegador fechado e clique sem confirmação: em aberto |
| Janela | 11 de 20 | Em aberto. Age e não consegue provar que funcionou |
| Código | 7 de 11 | Anterior ao laço. Com ele, a bateria geral deu 30 de 32 |
| Arquivos | 11 de 14 | Idem |
| Sem agente (nem chegou a um) | 14 de 26 | 7 falhas foram "Não entendi o que executar", todas em 25/12, em pedidos simples. Não retestado |

Dos 79 sucessos, 46 não tiveram conferência independente. O histórico mistura versões do app: serve para achar as dores, não
como nota. A nota vem do placar da etapa 0.

**MCP de saída (o app usando ferramentas de fora):**

- Só aceita um script Python local de até 1 MB (`mcp_client.register`). Servidor remoto por endereço não entra.
- De 9 formatos comuns de argumento, aceita 1 (`_schema_supported`). Campo opcional, data, padrão e lista de tipos são
  recusados, e a ferramenta fica indisponível.
- Só leitura, e só na conversa. O laço dos agentes não enxerga MCP.
- Fala o protocolo até 2025-06-18. O atual é 2026-07-28, que removeu o aperto de mão inicial.

**Bots de fora:** não há lugar para eles. Existem 16 provedores de modelo, Claude Code e Codex, e um piloto A2A que só um
script usa e que segue o formato anterior ao 1.0.

**Proatividade:** não há rotina, lembrete nem gatilho. O app só age quando recebe um pedido.

## 2. O que cada bot permite (páginas oficiais, lidas em 31/12/2026)

| Bot | Chamar de fora | Devolver a resposta | Caminho aqui |
|---|---|---|---|
| Grok Bot | Sim: rotina com webhook autenticado, com JSON. 200 por hora por rotina | O webhook não devolve. Mas o Bot aceita um MCP nosso | **Ida pelo webhook, volta pelo nosso MCP** |
| Dots | Nenhuma API ou webhook nas páginas lidas. Recebe mensagem no ChatGPT, Slack e Teams | Plugins do ChatGPT valem para os dots. MCP próprio com escrita: só Business, Enterprise e Edu | O dot busca e responde recados, se o plano permitir. Senão, Slack |
| Claude Duet | Nada documentado | Leva os conectores do Claude. MCP próprio: não informado | O Duet busca recados. Testar |
| Grok, GPT, Gemini e outros **modelos** | Sim, por API paga | Sim, na hora | Já existe no app; vira contato |
| Claude Code, Codex, Grok Build | Sim, pela linha de comando | Sim, na hora | Os 2 primeiros existem; falta o Grok Build |
| Bots próprios, n8n, Make | Webhook | Nosso MCP | Mesmo caminho do Grok Bot |
| Agentes com A2A 1.0 | `SendMessage`, `GetTask` | Sim | Atualizar o piloto |

Fontes: [gatilhos do Grok Bot](https://docs.grok.com/grok-bot/routine-triggers),
[MCP no Grok Bot](https://docs.grok.com/grok-bot/mcp), [Dots](https://openai.com/index/introducing-dots/),
[MCP próprio no ChatGPT](https://help.openai.com/en/articles/12584461),
[Claude Duet](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet),
[Grok Build](https://docs.x.ai/build/cli/headless-scripting), [A2A](https://a2a-protocol.org/latest/specification/),
[MCP 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog).

## 3. Arquitetura

```
Você ou um agente
      │  perguntar_bot(bot, pergunta)
      ▼
Central de Bots (app) ── confirmação de envio, limite de voltas, registro
      │ ida: webhook, API, linha de comando ou A2A
      ▼
Bot de fora
      │ volta: responder_recado(conversa, texto)
      ▼
Relé (já publicado) ── guarda o recado cifrado se o app estiver fechado
      ▼
Central de Bots ── entra como dado de terceiro, nunca como ordem
```

| Peça | Dona de | Se falhar |
|---|---|---|
| Contato | Nome, caminho de ida, o que pode receber, limite. Chave cifrada no Windows | Contato fica "precisa reconectar" |
| Adaptador | Um por caminho: webhook, API, linha de comando, A2A | Envio incerto não é repetido sozinho |
| Caixa de recados | Número da conversa, estado (enviado, aceito, respondido, expirou) | Sem resposta no prazo: avisa, não finge |
| Acesso por bot no relé | Cada bot vê só os recados dele | Revogar um não derruba os outros |
| `perguntar_bot` | Uma ferramenta do laço e do Maestro | O agente segue sem o bot e diz isso |

**Mudança obrigatória no relé:** hoje toda conexão recebe o mesmo acesso e enxerga as ferramentas do Cérebro e do app. Um
bot de fora precisa de acesso próprio, só com `ler_recados` e `responder_recado`. O endereço de retorno dele também precisa
entrar na lista permitida.

**Escada de capacidade.** O agente deixa de parar no "não consigo": ferramenta própria, outro agente, um bot ou IA que você
marcou, e só então uma pergunta objetiva a você.

**Regras em código:**

- Enviar para fora pede confirmação e mostra o texto exato. Conteúdo de arquivo pede sempre.
- Resposta de bot não autoriza efeito. Se ela levar a uma ação que o pedido não citou, o app pergunta.
- Conversa entre bots tem limite de voltas e para se repetir.
- No modo "Agentes da plataforma", um bot só participa se você marcar, como já é com MCP.

## 4. Etapas

| # | Entrega | O que você vê | Pronto quando |
|---|---|---|---|
| 0 | Placar com 30 pedidos seus (fáceis, difíceis, confusos) e commit da fase 0 | Uma nota por agente, repetível | Mesma nota em 2 rodadas, com margem de 2 casos |
| 1 | Sessão **Bots**, com o Grok Bot indo e voltando | Você escreve e a resposta aparece no app | 19 de 20 recados voltam; nenhum se perde com o app fechado |
| 2 | Agentes falam com bots, sobre o registro único de ferramentas (fase 1 do plano) | "Pede para o Grok pesquisar e salva num arquivo" | 8 pedidos combinados, 3 vezes, 80% |
| 3 | MCP remoto com login, formatos comuns, uso dentro do laço, escrita com confirmação | Conectar por endereço, sem script | 9 de 9 formatos; servidor hostil não causa efeito |
| 4 | Janela e navegador com prova do resultado (fase 3 do plano) | Menos "não confirmei" e nenhum "feito" falso | 85% em 20 casos, 3 vezes; zero "conferido" falso |
| 5 | Rotinas: por horário, arquivo novo ou resposta de bot | O app avisa e propõe antes de você pedir | 3 rotinas por 7 dias sem disparo repetido |
| 6 | Dots, Duet, Grok Build e A2A como contatos | Mais bots na mesma tela | Cada um com ida e volta provada, ou marcado como não suportado |

O que muda em cada agente, e a ordem recomendada entre agentes e bots, está em [por-agente.md](por-agente.md).

A etapa 1 começa por uma **prova de conexão** pequena, antes de qualquer tela: um webhook para o Grok Bot e a resposta chegando
pelo relé. Se não fechar, o plano muda ali.

Rotina começa só com leitura e proposta: efeito sempre passa por você. Desliga sozinha depois de falhas seguidas.

## 5. O que não muda

Enviar, pagar, excluir e publicar pedem confirmação. Comando livre no terminal continua recusado. Nenhuma etapa promete que
o agente faça qualquer tarefa: promete tentar mais caminhos e dizer a verdade quando não conseguir.

## 6. Ameaça que sobra

- Um bot de fora pode mentir ou trazer instrução escondida. O app trata como dado, mas a qualidade da resposta é dele.
- O que você confirmar sai do computador e segue a política daquela plataforma.
- O relé passa a guardar recados por um tempo curto, cifrados com chave que só o app tem. Horário e tamanho ficam visíveis.
- Quem tiver a chave do webhook consegue acionar a sua rotina no Grok. Ela fica cifrada no Windows e pode ser trocada lá.
