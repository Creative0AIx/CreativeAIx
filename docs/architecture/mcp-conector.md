# Conector MCP do Creative AIx

Estado em 15/12/2026. Código: `app/mcp_server.py`, `app/desktop/mcp_gateway.py`, `app/desktop/mcp_relay.py`,
`app/core/external_plan.py`, `relay/worker.js`.

## Arquitetura

```
Claude / ChatGPT / Claude Code / Codex
   │  remoto: HTTPS + OAuth 2.1 (DCR, PKCE S256, iss)        local: stdio (mcp_server.py --gateway)
   ▼                                                          ▼
relay/worker.js (Cloudflare, mcp.creativeaix.workers.dev)    proxy stdio → HTTP loopback com token
   │  WebSocket aberto PELO app (nenhuma porta do PC aberta)  │
   └────────────────────────────┬─────────────────────────────┘
                                ▼
                 mcp_server.handle  →  desktop/mcp_gateway.Gateway
                                │
     ┌──────────────────────────┼───────────────────────────────┐
     ▼                          ▼                               ▼
 leitura (Cérebro de      agents_run_plan: plano do         run_task: pedido em linguagem
 fábrica, capacidades,    cliente → core/external_plan →    natural → Maestro e agentes
 harness, Lab, RSI)       Controller sem modelo             do app (usa a API do app)
```

Toda escrita e toda leitura pessoal abrem uma **janela nativa do app** (fora da página web). Ficam fora do
alcance do MCP, por código (`AUTHORITY` em `mcp_gateway.py`): aprovar planos, promover, publicar, rollback,
decidir no RSI, chaves, consentimentos, conexões MCP, anexar arquivo do disco e segurança.

## O Claude como cérebro (sem API no app)

`agents_catalog` lista os agentes, as ações e os esquemas de planilha, documento e projeto. `agents_run_plan`
recebe o plano já pronto, com o conteúdo final. A execução:

1. `core/external_plan.build`: forma, catálogo por agente, `validate_plan` e `validate_steps` (as mesmas
   políticas POL-* do Maestro). Plano recusado volta com o motivo da política, antes de qualquer janela.
2. A pessoa aprova o plano na janela do app.
3. `Controller.execute_task(..., external_plan=plan)`: pula resolvedor, conversa e Maestro; cada subtarefa usa os
   passos recebidos em vez de `agent.plan`; `action_policy`, portas de efeito e confirmações seguem iguais.
4. A thread da execução liga `core.ai_client.block_models`: qualquer chamada a modelo escondida falha
   (`ModelCallBlocked`) em vez de gastar. A resposta final é determinística (`controller_reply`, ramo `external`).

Ações que dependem de modelo dentro do app (`browser_task`, `app_task`, `vision_*`) e as desligadas no executor
(`run_python`, `run_command`, `pip_install`) não estão no catálogo. `use_coding_agent` vai direto ao EXTCODE como
plano externo; o Claude Code e o Codex usam a sessão da própria pessoa, não a API do app.

### Medição (Controller real, dados descartáveis, 15/12/2026)

| Caminho | Pedido | Tempo | Chamadas de modelo no app | Custo no app | Verificação |
| --- | --- | --- | --- | --- | --- |
| `agents_run_plan` | planilha de gastos (4 linhas, total, gráfico) | 0,72 s na ferramenta, 435 ms de execução | 0 | US$ 0,00 | `verified`, evidência nível 3 |
| `run_task` (Maestro) | planilha da validação do Panorama de 15/12 | segundos (planejamento + agente) | 2 ou mais | US$ 0,0012 (1.316 tokens) | `verified` |

No caminho do Claude, quem paga o planejamento é a assinatura do cliente (Claude/ChatGPT); o app só valida e
executa. O custo do app vira zero e a latência cai para o tempo do executor.

### Limites conhecidos

- O app precisa estar aberto; com o app fechado o relé responde que ele não está conectado.
- Uma execução por vez (o Controller recusa outra enquanto há tarefa rodando).
- O cliente só recebe o resultado se pedir `wait_seconds` (até 100 s); senão usa `task_result`.
- Em ações de desktop e navegador o Claude não vê a tela (não há `vision_*` no catálogo); planos longos de UI
  tendem a falhar mais que arquivos, planilhas e documentos.

## Publicação (etapa 4)

Requisitos levantados em 15/12/2026 nas páginas oficiais (fontes no fim). O que depende de conta, identidade,
vídeo ou envio é da pessoa responsável; o código e os textos estão prontos.

### Antes de qualquer envio

- [ ] Ligar o modo diretório: `mcp.generic_tools: false` no `config.yaml` (os diretórios recusam ferramentas
      pega-tudo como `platform_read`/`platform_change`).
- [ ] Definir o contato de suporte: `RELAY_SUPPORT_CONTACT=` (e-mail ou URL) no `.env` e rodar `deploy_relay.py`.
- [ ] Revisar e aprovar o texto de `/privacidade` e `/termos` (compromisso legal do responsável).
- [ ] Logo quadrado PNG (≥ 48×48; o ícone vetorial está em `/icon.svg`).

### Claude (diretório de conectores)

Envio em claude.ai/directory/manage → Submit new → MCP connector (qualquer plano pago).

| Campo | Valor |
| --- | --- |
| URL | `https://mcp.creativeaix.workers.dev/mcp` |
| Nome | Creative AIx |
| Uma linha | Os agentes do Creative AIx no seu Windows: arquivos, planilhas, documentos, apps e código, com aprovação no app. |
| Documentação | `https://mcp.creativeaix.workers.dev/docs` |
| Privacidade | `https://mcp.creativeaix.workers.dev/privacidade` |
| Autenticação | OAuth com registro dinâmico (DCR); callback `https://claude.ai/api/mcp/auth_callback` já permitido |
| Uso | leitura e escrita |

Pontos de revisão: toda ferramenta tem `title` e `readOnlyHint`/`destructiveHint` (teste
`DirectoryModeTests`); erros devolvem motivo, não "Internal Server Error". Conta de teste: o revisor precisa do
app instalado e aberto, então combine pelo e-mail que a Anthropic enviar (mcp-review@anthropic.com). Não há regra
publicada sobre servidores que agem no computador da própria pessoa: vale perguntar antes.

### ChatGPT (plugins)

Envio em platform.openai.com/plugins com um ZIP (`relay/openai-plugin/plugin.json`, `mcp.json`, logo).

- [ ] Verificar a identidade da organização na OpenAI Platform e ter a permissão `api.apps.write`.
- [ ] Verificação de domínio: colocar o token em `RELAY_OPENAI_APPS_CHALLENGE=` no `.env` e rodar `deploy_relay.py`; o relé serve em
      `/.well-known/openai-apps-challenge`.
- [ ] Gravar o vídeo de demonstração e preencher `review.demo_recording_url`.
- [ ] Conta de teste no formulário "Review details" (sem MFA). Como o produto roda no Windows da pessoa, explique
      ao revisor; a OpenAI limita servidores locais a parceiros aprovados, e um conector que age no desktop pode
      cair nessa regra.

O relé já devolve `iss` (RFC 9207), exigido para o callback estável `https://chatgpt.com/connector_platform_oauth_redirect`.

### Registro oficial de MCP

Não é por PR. Com o `mcp-publisher` instalado: `mcp-publisher login github` (como `ognistie`) e
`mcp-publisher publish` na pasta `relay/` (`relay/server.json`). Conferir em
`https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.ognistie/creative-aix`. O registro está
em prévia e pode ser reiniciado.

### DeepSeek

Não foi possível confirmar um diretório de MCP da DeepSeek. Clientes que aceitam MCP remoto usam a mesma URL.

### Fontes

- claude.com/docs/connectors/building/submission, …/review-criteria, …/authentication
- developers.openai.com/plugins/deploy/submission, …/app-review, …/desktop-only; …/plugins/build/auth
- github.com/modelcontextprotocol/registry (docs/modelcontextprotocol-io/quickstart.mdx)
