---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: arquitetura camadas modulos acoplamento sistema escala servico api cache fila
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de arquitetura de software

Agente: [[Code Agent]]

## Decisões que importam primeiro

| Pergunta | Por que muda o desenho |
|---|---|
| onde o dado mora e quem pode escrever | define a fonte da verdade e evita duas cópias divergentes |
| quantas pessoas usam ao mesmo tempo | um processo e SQLite bastam para uso pessoal |
| precisa funcionar sem internet | dado local primeiro, sincronização depois |
| o que pode falhar (rede, disco, serviço externo) | tempo limite, nova tentativa e mensagem clara |

## Camadas

| Camada | Faz | Não faz |
|---|---|---|
| interface | mostra e coleta | regra de negócio |
| aplicação | orquestra casos de uso | detalhe de banco ou HTTP |
| domínio | regras e validações | acesso a disco ou rede |
| infraestrutura | banco, arquivos, APIs | decisão de negócio |

## Padrões que valem em projetos pequenos
- Comece num monólito modular: módulos por assunto (clientes, pedidos), não por tipo técnico.
- Validação na borda (entrada do usuário, API); dentro, tipos confiáveis.
- Operação de escrita repetível: chave de idempotência ou verificação antes de gravar.
- Cache só com regra de invalidação escrita.
- Fila quando o trabalho é demorado e a pessoa não precisa esperar.

## Evitar
- Microsserviços, fila distribuída e cache antes de medir necessidade.
- Camada que só repassa chamada sem acrescentar regra.
