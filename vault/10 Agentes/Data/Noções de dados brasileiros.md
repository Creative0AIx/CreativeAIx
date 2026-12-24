---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: real cpf cnpj cep telefone data brasil formato
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Noções de dados brasileiros

Agente: [[Data Agent]]

## Números e moeda

| Assunto | Regra |
|---|---|
| milhar e decimal | 1.234,56: ponto no milhar, vírgula no decimal |
| moeda | R$ como número formatado, nunca texto |
| percentual | guardar 0,15 e formatar como 15% |
| arredondamento | ROUND só na exibição ou no valor final |

## Identificadores são texto

| Campo | Formato | Cuidado |
|---|---|---|
| CPF | 000.000.000-00 | tem dígito verificador; não inventar |
| CNPJ | 00.000.000/0000-00 | validar antes de usar como chave |
| CEP | 00000-000 | zero à esquerda se perde se virar número |
| telefone | (00) 00000-0000 | guardar com DDD |
| nota fiscal | número e série | chave de acesso tem 44 dígitos |

## Datas e períodos

| Assunto | Regra |
|---|---|
| formato | dd/mm/aaaa |
| mês de referência | competência é diferente da data do pagamento |
| dias úteis | considerar feriados nacionais e locais |
| trimestre | jan-mar, abr-jun, jul-set, out-dez |

## Dados pessoais (LGPD)

- Usar só o que o pedido precisa.
- Não repetir documento ou contato completo na resposta.
- Arquivo com dados pessoais não vai para serviço externo sem consentimento.
