# Mapa do fluxo — antes e depois (2026-12-24)

```mermaid
flowchart TD
  E["Entrada: texto ou voz<br/>desktop/voice.py · core/voice/understand.py"] --> C["Continuação<br/>core/session.py · core/followup.py · controller_aside"]
  C --> R{"Rota sem modelo?<br/>core/quick_routes.py · maestro fast_*_plan"}
  R -- sim --> V
  R -- não --> X["Contexto<br/>core/knowledge_context.py · brain_guide · context_manager"]
  X --> M["Conversa ou Maestro<br/>agents/chat_agent.py · agents/maestro.py"]
  M --> S["Especialistas<br/>agents/*_agent.py · artifact_planner"]
  S --> V["Validação do plano<br/>core/plan_validator.py · clarification_gate"]
  V --> G["Consentimento e execução<br/>controller_gates · core/automation*.py · artifact_builder"]
  G --> F["Conferência<br/>core/goal.py · controller_follow · file_contracts"]
  F --> P["Resposta<br/>controller_reply · core/chat_response.py"]
  P --> MEM["Memória e registro<br/>core/journal.py · task_ledger · Cérebro · RSI"]
```

## O que mudou

| Ponto | Antes | Depois |
|---|---|---|
| Projeto grande (CODE) | Uma resposta só. Cortada, pedia "mais enxuto"; cortada de novo, nada era gravado. | `agents/project_planner.py`: plano dos arquivos, lotes de 3, conferência dos imports. O que faltar fica declarado e o status sai como parcial. O pedido não é reduzido. |
| Envio ao provedor negado | Mensagem repetida e pouco clara. | A conferência fica local e a resposta diz isso. O consentimento não mudou. |
| Busca no Cérebro | Notas aceitas pela busca. | As coleções de casos ficam fora da busca comum e só entram quando nenhuma nota curada cobre o pedido (`EXAMPLE_COVERAGE = 0.6`). |
| Ajudante local (Qwen) | Não existia. | `core/local_helper.py`, no Ollama deste computador. **Desligado** desde 2026-12-25; quando ligado, continuação de conversa (`core/followup.py`); ordenação de notas **desligada** (`knowledge_context._local_order`). |
| Mascotes | 11 peças. | 13 peças (traço do rosto e companhia) em `ui/src/lib/mascot.ts` e `lib/m3d/`. |

## Onde o Qwen entra — e onde não entra

Hoje ele está desligado. Quando ligado:

Na continuação de uma conversa com algo aberto ("agora abra o segundo"), antes do modelo
principal. `followup._trusted_local` confere a resposta; na dúvida, segue como antes. Não decide
ferramenta, acesso nem confirmação, que continuam no app. Não consulta a internet, não prepara
consulta, não condensa contexto e não planeja.

## Gargalos

O único confirmado por registro do app foi o corte de resposta no CODE (`app/logs/app.log`,
2026-12-24 às 16:20 e 16:24, com o código antigo). Não foi feito um estudo geral de gargalos.
