---
tipo: playbook
agente: FILE
estado: curado
verificado: nao
keywords: procurar achar localizar arquivo nome onde esta
revisado_em: 2026-12-23
tags: [playbook, file]
---
# Encontrar arquivo pelo nome ou tipo

Agente: [[File Agent]]

## Caminho
Procurar nas pastas citadas, depois Downloads, Documentos e Área de Trabalho; combinar nome parcial e extensão; listar no máximo 10 com data e tamanho.

## Cenários
- 'aquele pdf do contrato' → *.pdf com 'contrato'.
- Vários iguais: mostrar datas e perguntar.

## Se der errado
- Nada encontrado: dizer onde procurou.

## Prova final
- Caminhos reais listados.
