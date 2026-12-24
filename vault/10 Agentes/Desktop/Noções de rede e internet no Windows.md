---
tipo: nocao
agente: DESKTOP
estado: curado
verificado: nao
keywords: rede internet wifi conexao dns ip vpn lenta caiu roteador
revisado_em: 2026-12-23
tags: [nocao, desktop]
---
# Noções de rede e internet no Windows

Agente: [[Desktop Agent]]

## Páginas das Configurações

| Assunto | Abrir |
|---|---|
| estado da rede | `ms-settings:network-status` |
| Wi-Fi e redes salvas | `ms-settings:network-wifi` |
| VPN | `ms-settings:network-vpn` |
| proxy | `ms-settings:network-proxy` |
| modo avião | `ms-settings:network-airplanemode` |

## Sem internet: ordem de verificação
1. Só este computador ou todos os aparelhos? Se todos, roteador ou operadora.
2. Wi-Fi ligado e conectado à rede certa.
3. Esquecer a rede e conectar de novo (a pessoa digita a senha).
4. Reiniciar o roteador.
5. Solução de problemas do Windows.

## Comandos que a pessoa pode rodar

| Comando | Mostra |
|---|---|
| `ipconfig /all` | IP, gateway e DNS |
| `ipconfig /flushdns` | limpa o cache de DNS |
| `Test-NetConnection google.com -Port 443` | se a porta responde |
| `ping 8.8.8.8` | se há rota sem depender de DNS |
