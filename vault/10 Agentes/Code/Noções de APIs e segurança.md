---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: api http rest autenticacao segredos validacao sql injecao
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de APIs e segurança

Agente: [[Code Agent]]

## Métodos HTTP

| Método | O que faz | Pode repetir sem efeito extra |
|---|---|---|
| GET | lê, nunca muda nada | sim |
| POST | cria ou dispara uma ação | não, usar chave de idempotência |
| PUT | substitui o recurso inteiro | sim |
| PATCH | altera parte do recurso | depende |
| DELETE | apaga | sim, mas confirmar antes |

## Códigos de resposta

| Código | Significado | O que fazer |
|---|---|---|
| 200, 201, 204 | deu certo, criado, sem conteúdo | seguir |
| 301, 302 | mudou de endereço | conferir o destino antes de seguir |
| 400, 422 | entrada inválida | mostrar qual campo |
| 401 | não sabe quem é você | entrar de novo, sem expor o token |
| 403 | sabe quem é, mas não pode | não tentar contornar |
| 404 | não existe | conferir o endereço e o id |
| 409 | conflito de versão | reler e aplicar de novo |
| 429 | limite de uso | esperar o tempo indicado e reduzir o ritmo |
| 500, 502, 503 | falha do servidor | repetir com espera crescente, poucas vezes |

## Segurança

| Risco | Proteção |
|---|---|
| segredo no código ou no repositório | variável de ambiente ou cofre, .env fora do Git |
| injeção de SQL | consultas parametrizadas |
| XSS no navegador | textContent para dado externo, escapar no servidor |
| acesso ao registro de outra pessoa | conferir dono no servidor a cada pedido |
| senha armazenada | hash com sal (argon2 ou bcrypt), nunca texto |
| log vazando dados | não registrar senha, token nem documento |
| dependência vulnerável | versões fixadas e auditoria periódica |

## Confiabilidade

- Timeout em toda chamada externa.
- Repetir só o que é idempotente, com espera crescente e limite.
- Paginar listas grandes e limitar o tamanho do corpo recebido.
- Validar a entrada na fronteira e confiar nos tipos por dentro.
