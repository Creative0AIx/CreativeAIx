---
tipo: playbook
agente: WEB
estado: curado
verificado: nao
keywords: comprar reservar carrinho hotel ingresso produto preco frete pagamento
revisado_em: 2026-12-23
tags: [playbook, web]
---
# Compras e reservas

Agente: [[Web Agent]]

## Caminho
Pesquisar o item no site pedido (ou em pelo menos duas lojas), comparar preço total com frete e prazo, montar o carrinho ou a reserva e parar antes do pagamento, mostrando o resumo para a pessoa decidir.

## Cenários
- "compra" um produto: chegar até o resumo e pedir a confirmação.
- Reserva de hotel: datas, pessoas, política de cancelamento e taxas no resumo.
- Ingresso: setor, quantidade e taxa de conveniência.

## Se der errado
- Exige login: a pessoa entra; continuar depois.
- Preço mudou no carrinho: avisar antes de seguir.

## Prova final
- Resumo com item, total, prazo e o que falta a pessoa fazer.
