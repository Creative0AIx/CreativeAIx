---
tipo: nocao
agente: FILE
estado: curado
verificado: nao
keywords: engenharia agentica arquivos plano previa desfazer conferir onedrive
revisado_em: 2026-12-23
tags: [nocao, file]
---
# Engenharia agêntica - Arquivos

Agente: [[File Agent]]

## Operação segura em arquivos

| Passo | O que fazer | Motivo |
|---|---|---|
| inventariar | listar o que existe na pasta autorizada antes de planejar | o plano usa nomes reais |
| planejar | mostrar origem, destino e quantidade | a pessoa vê o efeito antes |
| não sobrescrever | nome repetido no destino vira "nome (2)" ou pergunta | sobrescrever apaga |
| executar | em lotes pequenos, registrando cada mudança | dá para desfazer |
| conferir | contar e comparar tamanhos no destino | copiar não é o mesmo que copiado |
| relatar | feito, pulado e por quê | falha parcial não é sucesso |

## Armadilhas do Windows

- Pasta sincronizada com o OneDrive: apagar ou mover também muda a nuvem e outros computadores.
- Arquivo "somente online" do OneDrive precisa baixar antes de ser lido.
- Atalho, junção ou link simbólico pode levar para fora da pasta autorizada.
- Arquivo aberto em outro programa não pode ser movido: pular e avisar.
- Nomes com maiúsculas diferentes são o mesmo arquivo no Windows.

## Fontes

- A practical guide to building agents: https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf
- 12-Factor Agents: https://github.com/humanlayer/12-factor-agents
