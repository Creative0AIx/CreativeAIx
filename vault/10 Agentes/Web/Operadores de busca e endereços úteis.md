---
tipo: nocao
agente: WEB
estado: curado
verificado: nao
keywords: operador busca google site arquivo gmail maps endereco url
revisado_em: 2026-12-23
tags: [nocao, web]
---
# Operadores de busca e endereços úteis

Agente: [[Web Agent]]

## Operadores de busca

| Quero | Operador | Exemplo |
|---|---|---|
| frase exata | aspas | "nota fiscal eletrônica" |
| só em um site | site: | manual site:gov.br |
| excluir uma palavra | hífen | jaguar -carro |
| um tipo de arquivo | filetype: | relatório filetype:pdf |
| palavra no título | intitle: | intitle:edital concurso |
| uma coisa ou outra | OR | hotel OR pousada |
| publicado num período | after: e before: | python after:2026-01-01 |

## Endereços diretos

| Ação | Endereço |
|---|---|
| pesquisar no Google | https://www.google.com/search?q=termo |
| pesquisar no YouTube | https://www.youtube.com/results?search_query=termo |
| rota entre dois lugares no Maps | https://www.google.com/maps/dir/origem/destino |
| artigo na Wikipédia | https://pt.wikipedia.org/wiki/Assunto |
| repositórios no GitHub | https://github.com/search?q=termo&type=repositories |
| reputação de uma empresa | https://www.reclameaqui.com.br |
| consultar domínio .br | https://registro.br |

## Busca dentro do Gmail

| Quero | Operador |
|---|---|
| de uma pessoa, para uma pessoa | from:nome, to:nome |
| pelo assunto | subject:palavra |
| com anexo, com PDF | has:attachment, filename:pdf |
| não lidos | is:unread |
| mais antigos ou mais novos | older_than:30d, newer_than:2d |
| em todas as pastas | in:anywhere |

## Cuidado

- Não colocar nome, documento, e-mail ou outro dado pessoal no endereço sem a pessoa pedir.
- Anúncio aparece como resultado: conferir o domínio antes de abrir.
