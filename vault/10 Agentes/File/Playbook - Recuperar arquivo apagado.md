---
tipo: playbook
agente: FILE
estado: curado
verificado: nao
keywords: recuperar apagado excluido sumiu perdi lixeira versao anterior restaurar
revisado_em: 2026-12-23
tags: [playbook, file]
---
# Recuperar arquivo apagado

Agente: [[File Agent]]

## Caminho
Procurar o arquivo pelo nome nas pastas do escopo; se não estiver, orientar a Lixeira, a lixeira do OneDrive e o histórico de versões, nesta ordem; nunca criar um arquivo com o mesmo nome por cima.

## Cenários
- Apagado há pouco no computador: Lixeira, botão direito, Restaurar.
- Numa pasta do OneDrive: lixeira do site do OneDrive.
- Salvo por cima: histórico de versões do OneDrive ou Versões anteriores.
- Apagado de pen drive ou pasta de rede: não vai para a Lixeira.

## Se der errado
- Sem cópia e sem histórico: dizer a verdade; programas de recuperação dependem de não gravar mais nada no disco.

## Prova final
- O arquivo aparece na pasta original com o tamanho esperado.
