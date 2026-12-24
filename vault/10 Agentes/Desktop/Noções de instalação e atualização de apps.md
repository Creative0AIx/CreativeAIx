---
tipo: nocao
agente: DESKTOP
estado: curado
verificado: nao
keywords: instalar desinstalar atualizar programa aplicativo winget loja padrao
revisado_em: 2026-12-23
tags: [nocao, desktop]
---
# Noções de instalação e atualização de apps

Agente: [[Desktop Agent]]

## De onde instalar

| Origem | Observação |
|---|---|
| Microsoft Store | atualiza sozinha |
| site oficial do fabricante | conferir o endereço |
| `winget` | a pessoa roda no terminal |

## Comandos que a pessoa roda

| Comando | Faz |
|---|---|
| `winget search nome` | procurar o pacote |
| `winget install --id Editor.App` | instalar pelo identificador |
| `winget upgrade` | listar atualizações |
| `winget uninstall --id Editor.App` | desinstalar |

## Configurações relacionadas
- Apps instalados: `ms-settings:appsfeatures`.
- Apps padrão (navegador, PDF): `ms-settings:defaultapps`.
- Atualização do Windows: `ms-settings:windowsupdate`.

- Instalar, desinstalar e aceitar termos são decisões da pessoa; o agente abre a tela e explica.
