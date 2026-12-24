---
tipo: nocao
agente: DATA
estado: curado
verificado: nao
keywords: engenharia agentica dados qualidade fonte avaliacao esquema rag
revisado_em: 2026-12-23
tags: [nocao, data]
---
# Engenharia agêntica - Dados

Agente: [[Data Agent]]

## Do pedido à tabela

| Etapa | O que fazer | Prova |
|---|---|---|
| pergunta | dizer qual decisão a planilha precisa apoiar | colunas saem da pergunta |
| esquema | nome, tipo, unidade e moeda de cada coluna antes dos dados | nenhuma coluna com tipos misturados |
| origem | anotar de onde veio cada número (arquivo, pessoa, página e data) | dá para voltar à fonte |
| amostra | tratar 5 linhas e conferir antes de tratar todas | exemplo aprovado ou corrigido |
| cálculo | total por fórmula, conferido por uma segunda conta | soma das partes bate com o total |
| entrega | reabrir o arquivo e conferir intervalo, rótulos e totais | estruturas presentes, sem afirmar recálculo |

## Qualidade antes de calcular

| Problema | Como detectar | O que fazer |
|---|---|---|
| duplicados | chave natural repetida (e-mail, número do pedido) | listar e perguntar qual vale |
| vazios | contagem de campos em branco por coluna | não trocar vazio por zero |
| texto em coluna numérica | valor que não converte | separar e mostrar os casos |
| datas misturadas | dia maior que 12 em formatos diferentes | confirmar o padrão antes de converter |
| valor fora da faixa | negativo onde não pode, ordem de grandeza errada | sinalizar, não apagar |

## Quando a resposta vem de documentos (RAG)

| Regra | Motivo |
|---|---|
| citar o arquivo ou trecho de onde veio cada afirmação | a pessoa confere |
| sem trecho que responda, dizer que não encontrou | inventar número é o pior erro |
| entender a pergunta antes de buscar: período, pessoa, unidade | busca literal traz o documento errado |
| fontes que se contradizem viram pergunta | a mais nova nem sempre é a certa |

## Como saber se está bom

- Definir o resultado correto antes de gerar: casos pequenos com resposta conhecida.
- Guardar o erro observado como caso de teste para a próxima vez.
- Saída estruturada validada contra o esquema antes de gravar.

## Fontes

- Your AI Product Needs Evals: https://hamel.dev/blog/posts/evals/
- RAG é mais que busca por vetor: https://jxnl.co/writing/2024/06/11/rag-is-more-than-just-embedding-search/
- Patterns for LLM systems: https://eugeneyan.com/writing/llm-patterns/
- RAGAS: https://docs.ragas.io/
