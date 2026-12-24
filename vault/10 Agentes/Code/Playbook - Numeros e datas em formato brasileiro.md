---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: virgula decimal real moeda data brasileira milhar csv valores
revisado_em: 2026-12-23
tags: [playbook, code]
---
# Numeros e datas em formato brasileiro

Agente: [[Code Agent]]

## Caminho
Aceitar '1.234,56', '1234.56' e 'R$ 10,00'; recusar 'nan', 'inf' e texto; usar Decimal para dinheiro; datas dd/mm/aaaa com datetime.strptime; CSV com ';' é comum no Excel em português.

## Cenários
- '12,5' vira 12.5; '1.000' é mil, não um.
- Data '31/02/2026' é inválida e precisa da linha no aviso.
- Campo vazio não vira zero calado: contar como ignorado.

## Se der errado
- float em dinheiro acumula erro: somar com Decimal.
- Separador errado: detectar pelo cabeçalho e avisar.

## Prova final
- Totais conferidos num exemplo pequeno escrito no README.
