---
tipo: nocao
agente: DESKTOP
estado: curado
verificado: nao
keywords: powershell windows processo memoria disco rede internet bateria programa instalado
revisado_em: 2026-12-23
tags: [nocao, desktop]
---
# Comandos PowerShell - Windows

Agente: [[Desktop Agent]]

Para orientar a pessoa: o agente opera apps pelas ferramentas dele; comandos de terminal quem roda é ela.

## Desempenho e sistema

- Ver os 10 programas que mais usam memória: a pessoa roda `Get-Process | Sort-Object WorkingSet -Descending | Select-Object -First 10 Name, Id, @{n='MB';e={[int]($_.WorkingSet/1MB)}}`
- Ver os processos que mais usaram processador: a pessoa roda `Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Name, CPU`
- Conferir há quanto tempo o computador está ligado: a pessoa roda `(Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime`
- Ver espaço livre nos discos: a pessoa roda `Get-Volume`
- Gerar relatório de saúde da bateria: a pessoa roda `powercfg /batteryreport`
- Ver programas que iniciam com o Windows: a pessoa roda `Get-CimInstance Win32_StartupCommand | Select-Object Name, Command`
- Ler os últimos eventos do sistema: a pessoa roda `Get-WinEvent -LogName System -MaxEvents 20`

## Rede e internet

- Ver endereço IP e gateway: a pessoa roda `Get-NetIPConfiguration`
- Testar se a internet responde: a pessoa roda `Test-Connection google.com -Count 4`
- Testar se um site atende na porta segura: a pessoa roda `Test-NetConnection exemplo.com -Port 443`
- Ver para qual IP um endereço aponta: a pessoa roda `Resolve-DnsName exemplo.com`
- Limpar o cache de DNS quando um site não abre: a pessoa roda `Clear-DnsClientCache`

## Programas

- Descobrir o nome exato de um app instalado: a pessoa roda `Get-StartApps | Where-Object Name -like "*nome*"`
- Listar programas instalados pelo winget: a pessoa roda `winget list`
- Procurar um programa para instalar (instalar muda o computador: confirmar): a pessoa roda `winget search nome`
- Abrir um programa ou página pelo terminal: a pessoa roda `Start-Process notepad`
- Copiar texto para a área de transferência: a pessoa roda `Set-Clipboard "texto"`

## Não rodar sem pedido claro

- Reiniciar ou desligar (`Restart-Computer`, `Stop-Computer`) perde o que não foi salvo.
- Mostrar senha de Wi-Fi ou ler credenciais expõe segredos.
