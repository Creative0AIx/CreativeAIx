---
tipo: playbook
agente: WEB
estado: curado
verificado: nao
keywords: comparar preco mais barato lojas oferta produto
revisado_em: 2026-12-23
tags: [playbook, web]
---
# Comparar precos entre lojas

Agente: [[Web Agent]]

## Caminho
Buscar o produto exato; ler ao menos 2 resultados; anotar preço, frete se visível, loja e URL; dizer a data; nunca comprar nem entrar em conta.

## Cenários
- Modelos diferentes no resultado: separar.
- Preço só com login: registrar como indisponível.

## Se der errado
- Página pede CAPTCHA: parar e avisar.

## Prova final
- Tabela com loja, preço, link e hora da leitura.
