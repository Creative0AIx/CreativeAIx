---
tipo: playbook
agente: DESKTOP
estado: curado
verificado: nao
keywords: volume minimizar screenshot bloquear utilitarios
revisado_em: 2026-10-31
tags: [playbook, desktop]
---
# Utilitarios do Windows

Agente: [[Desktop Agent]]

## Caminho
Identificar o alvo e a rotina app_search/hotkey apropriada para o pedido explicito; observar resultado quando disponivel.
Para abrir, identificar a janela pelo processo. Para selecionar uma aba, conferir a seleção. Se a janela perder foco, interromper antes de digitar. Não repetir efeitos incertos.

## Limites e aceite
Nao executar atalhos no alvo errado. Capturas so quando necessarias e com cuidado de privacidade; nao alegar destino de screenshot que nao foi produzido. Fechar todas as janelas, bloquear e alterar estado exigem tratamento proprio.

## Uso, parada e prova
- Usar: abrir utilitário, trocar de janela ou capturar a tela.
- Evitar: digitar quando o foco não é o alvo.
- Precisa de: qual utilitário ou janela.
- Parar e perguntar: a janela perde o foco ou há duas iguais.
- Se falhar: parar e informar o que foi feito.
- Prova final: janela identificada pelo processo.
- Exemplo: “abra a calculadora”.
- Contraexemplo: “feche tudo” → pedir confirmação.
