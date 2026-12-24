---
tipo: nocao
agente: CODE
estado: curado
verificado: nao
keywords: seguranca vulnerabilidade injecao senha token chave autenticacao permissao owasp xss
revisado_em: 2026-12-23
tags: [nocao, code]
---
# Noções de segurança de aplicações

Agente: [[Code Agent]]

## Riscos mais comuns

| Risco | Defesa |
|---|---|
| controle de acesso quebrado | conferir no servidor se o usuário pode ver aquele registro |
| injeção (SQL, comando) | parâmetros; nunca montar comando com texto do usuário |
| XSS | escapar saída; evitar `innerHTML` com dado externo |
| senha mal guardada | argon2id ou bcrypt, nunca texto ou MD5 |
| segredo no código | variável de ambiente e `.env` fora do git |
| dependência vulnerável | atualizar e rodar auditoria |
| caminho de arquivo vindo do usuário | resolver e exigir que fique dentro da pasta permitida |
| servidor buscando URL do usuário (SSRF) | lista de domínios permitidos |

## Sempre
- Validar tipo, tamanho e formato na entrada.
- Mensagem de erro sem detalhes internos; detalhe no log, sem dados sensíveis.
- Cookie de sessão com `HttpOnly`, `Secure` e `SameSite`.
- Nunca colocar chave ou senha em arquivo gerado.
