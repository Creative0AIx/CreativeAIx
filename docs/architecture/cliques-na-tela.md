# Cliques na tela e desempenho dos agentes (22/12/2026)

## O que mudou no clique

Antes, a tela 1920x1080 era reduzida para 1280 e um segundo pedido, com um recorte ampliado, corrigia o ponto. Os
modelos Claude 4.7 em diante processam até 2576 px no lado maior sem redimensionar, então agora a captura vai no
tamanho nativo e basta uma chamada. O tamanho é calculado por modelo (`vision.model_size`); em modelos anteriores a
imagem é reduzida ao limite deles. O zoom continua para telas acima do limite, como 4K. O OCR local, gratuito,
continua antes de qualquer chamada.

A captura vai em PNG. Quando o PNG passa de 2 MB em base64 (telas com foto ou vídeo), vai em JPEG 90, que sobe mais
rápido e fica longe do limite de 5 MB por imagem de provedores como o Bedrock.

## Medição

25 alvos em 4 telas desenhadas pelo próprio teste (e-mail, configurações, planilha, navegador), com ícones de
10 a 16 px. Acerto = ponto dentro do alvo (folga de 3 px).

| Variante | Acertos | Chamadas | Latência p50 | US$ por alvo |
|---|---|---|---|---|
| Antes (1280 + zoom), Sonnet 5 | 16/25 | 50 | 2,73 s | 0,0068 |
| Agora (nativo), Sonnet 5 | 25/25 | 25 | 1,47 a 1,51 s | 0,0075 |
| Agora (nativo), Haiku 5.5 | 25/25 | 25 | 1,34 a 1,38 s | 0,0004 |
| Agora, tudo em JPEG, Sonnet 5 | 24/25 | 25 | 1,54 s | 0,0075 |
| Agora, tudo em JPEG, Haiku 5.5 | 25/25 | 25 | 1,52 s | 0,0004 |

As linhas em PNG "agora" têm duas rodadas cada, com 25/25 nas duas; as de JPEG, uma. Limites da medição: telas limpas e em tema claro,
desenhadas pelo teste; o OCR local não entra; a latência é a desta máquina e rede. Não substitui o teste em apps reais.

```powershell
python app/scripts/eval_grounding.py --allow-paid --usd 1 --variants antes,atual,haiku
```

## Desempenho dos agentes

- Bench offline (41 pedidos, sem IA): 29 ficam prontos sem chamar modelo.
- Avaliação paga de planejamento (nada é executado): roteamento 17/18, resolvedor 6/6, voz 5/5, casos 5/5.
  A falha de roteamento é a mesma da rodada de 16/12: o Maestro acrescenta "enviar" a um pedido de escrever no
  WhatsApp e o validador reprova.
- Aprendizado de moldes: com o Maestro real, 4 pedidos do mesmo tipo ficaram como `candidate`. A redação da tarefa
  e a URL variam entre chamadas, e a assinatura do molde inclui as duas.

## Comparação com Skydive e Grok Build

[Skydive](https://openai.com/index/meet-skydive/) é o controle de computador em tempo real do app ChatGPT.
[Grok Build](https://x.ai/cli) é o agente de código de terminal da xAI (recursos conferidos na
[cobertura do lançamento](https://www.fonearena.com/blog/482869/xai-grok-build-coding-agent-features.html)).

| Capacidade | Referência | Creative AIx hoje |
|---|---|---|
| Ver a tela | Skydive: vídeo contínuo | Uma imagem por passo; árvore de acessibilidade e OCR antes do modelo |
| Devolver o controle | Skydive: mexer o mouse ou Esc duas vezes | Botão/voz de parar e o canto de emergência do PyAutoGUI; mexer o mouse não pausa |
| Efeitos sensíveis | Skydive: pausa de alguns segundos para revisão | Confirmação explícita e verificação do resultado |
| Modo plano | Grok Build: aprovar, comentar ou reescrever passos | Aprovar o plano e pular passos |
| Subagentes paralelos | Grok Build: com worktrees | Nós paralelos no plano composto |
| Agente de código externo | Grok Build é a própria CLI | Claude Code/Codex desligados desde 17/12, por decisão registrada em teste |

A API usada pelo app recebe imagens, não vídeo ao vivo. O ganho possível aqui é fazer menos chamadas por ação.

## Estado do código

- Métodos e imports sem chamador removidos. O código de produção ficou 221 linhas menor, já contando o que entrou.
- Sobras à espera de decisão: caminho `/claude` e `/codex` desligado (`extcode_agent.py`, `brain_planner.py`,
  `ui/src/lib/slash.ts` e seu teste, cerca de 410 linhas) e `retry_engine.py` (177 linhas, usado só pelo smoke).
- Maior dívida: `desktop/controller.py::_run_inner`, com mais de 1.000 linhas em uma função.
- CI: a falha vem do `pip-audit` (Pillow 13.0.0, CVE-2026-137940, sem versão corrigida em 22/12). A decisão foi
  esperar a correção.

## Próximos ganhos

1. Usar Haiku 5.5 só para localizar cliques, depois de conferir em apps reais.
2. Pausar quando a pessoa mexer o mouse durante uma tarefa.
3. Ignorar a redação na assinatura do molde quando os parâmetros definem a ação.
4. Dividir `_run_inner` por etapa, com os testes atuais como proteção.
