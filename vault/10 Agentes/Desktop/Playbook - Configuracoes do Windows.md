---
tipo: playbook
agente: DESKTOP
estado: curado
verificado: nao
keywords: configuracoes configurações ajustes bluetooth wifi som tela brilho energia bateria notificacoes impressora mouse teclado idioma
revisado_em: 2026-12-22
tags: [playbook, desktop]
cssclasses: [agent-desktop]
---
# Configuracoes do Windows

Agente: [[Desktop Agent]]

## Caminho
Abra direto a página com `open_path` `ms-settings:<pagina>` (dicionário). Dentro da janela, use a caixa "Localizar uma configuração" em vez de navegar menu a menu. Depois de clicar numa chave ou opção, releia o estado para confirmar.

## Limites e aceite
Contas, senha, segurança, privacidade, antivírus, firewall e desinstalar: pergunte antes. Não redefinir nem formatar.

## Uso, parada e prova
- Usar: abrir uma página de configurações ou mudar uma opção pedida.
- Evitar: contas, senhas, antivírus ou firewall sem confirmação.
- Precisa de: qual ajuste e o estado desejado.
- Parar e perguntar: o ajuste não aparece ou mexe em segurança.
- Se falhar: deixar a página aberta e dizer onde clicar.
- Prova final: estado da opção relido depois do clique.
- Exemplo: “ative o modo escuro”.
- Contraexemplo: “desligue o antivírus” → pedir confirmação explícita ou recusar.
