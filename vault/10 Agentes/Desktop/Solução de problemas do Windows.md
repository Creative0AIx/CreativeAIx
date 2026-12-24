---
tipo: nocao
agente: DESKTOP
estado: curado
verificado: nao
keywords: problema erro travou nao abre nao responde reiniciar recuperar atualizacao
revisado_em: 2026-12-23
tags: [nocao, desktop]
---
# Solução de problemas do Windows

Agente: [[Desktop Agent]]

## Quando algo não abre ou travou

| Situação | Primeiro passo |
|---|---|
| app não responde | fechar pela janela; se não fechar, Gerenciador de Tarefas |
| app não abre | reiniciar o computador e tentar de novo |
| erro depois de atualizar | ver o histórico de atualizações e reparar o app |
| tela preta por um instante | Win+Ctrl+Shift+B reinicia o driver de vídeo |
| Explorador travado | reiniciar o processo Windows Explorer no Gerenciador |

## Reparar apps
- Apps instalados, menu do app, Opções avançadas: Reparar antes de Redefinir (redefinir apaga dados).

## Ferramentas
- Solução de problemas: `ms-settings:troubleshoot`.
- Comandos de reparo do sistema (`sfc /scannow`, `DISM`) pedem administrador: a pessoa decide e roda.

## Relatar
- Copie o texto exato do erro e o que a pessoa estava fazendo.
