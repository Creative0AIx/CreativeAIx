# Creative AIx • validação dos cinco P0

Rodada de 19/12/2026 pelo relógio do histórico local. O [CSV](ensaios-rsi-720.csv) preserva as 17 execuções, incluindo repetições e incidentes, e associa cada uma ao [ensaio anterior](ensaios-rsi-719.csv). Os pedidos estão abreviados somente nos caminhos. QA representa QA-Aix-720. A pasta separado começou com o mesmo conjunto de quatro arquivos de entrada para não reaproveitar o estado do primeiro movimento.

## Método e evidências

O aplicativo foi reiniciado. O Windows não forneceu o processo em primeiro plano para a automação da janela. O teste usou Controller.execute_task por texto, com configurações locais, provedores reais, arquivos sintéticos e navegador real. Sem injeção de planos, sem autorizar envio de notas privadas. Não exercitou digitação no Qt, áudio ou microfone. A janela aberta antecede os últimos ajustes e precisa de reinício para carregá-los. Os IDs abaixo são sufixos únicos na rodada.

| Item | Observação | Limite |
|---|---|---|
| P0.1 | e6b1 e 0568 moveram a.txt e b.txt para Textos. Releitura confirmou os quatro caminhos e conteúdos em cada conjunto, inclusive c.csv e manter.md. b1ff criou o diretório. Colisão controlada no executor manteve os dois conteúdos intactos. | O agente respondeu apenas “listagem conferida”. O controle de colisão cobriu destino preexistente, sem concorrência. |
| P0.1 | a285 e 7911 ainda pediram nota pessoal na geração de código. Após filtrar também o contexto automático dos especialistas, 2f41 e de49 registraram zero fontes privadas. A seleção automática de lições e referências usa a camada base. A consulta explícita e os vínculos pessoais continuam sujeitos ao consentimento. | O filtro pode perder procedimentos pessoais úteis. Os logs de depuração usam identificadores e motivos, ainda sem correlação completa por chamada. O coletor de QA da primeira rodada recebeu um evento de fechamento sem plano e registrou KeyError ao imprimir. Foi ajustado na repetição. |
| P0.2 | 50d9 e 1d94 abriram Calculadora. ea51 ainda delegou o cálculo ao desktop. Após corrigir o segundo roteador, 2299 respondeu só 31 via CHAT. 20f8 e 46fb deram 31. 53a6 e 6d37 mantiveram JSON e corrigiram saldo de 7 para 8. | A lista de janelas mostrou duas novas Calculadoras e um novo Explorador chamado entrada. O caminho completo do Explorador veio do controlador em 1f1e. |
| P0.3 | 353f leu /downloads/release/python-3153/ e /downloads/ em www.python.org. Recalculei os dois SHA-256 dos textos da sessão. Coincidiram para 6.111 e 20.822 caracteres, com 3 e 5 vistas. Chromium local passou com figura alta e timeout de captura induzido. | Integridade e cobertura não certificam a interpretação de cada imagem. A contagem mínima reconhece formas comuns em português e não avalia a qualidade editorial. |
| P0.4 | 2f41 recusou a pasta protegida sem criar codigo. de49 entregou na pasta QA-Aix-720-mediana do usuário. Revisei os fontes e rodei separadamente 14 testes gerados e 1.092 listas de tamanho 1 a 6 com valores −5, 0 e 9 contra statistics.median, verificando imutabilidade. Tudo passou. | A recusa veio depois de 3 chamadas. Antecipar a validação antes da geração economizaria trabalho. |
| P0.5 | O contrato compara destino pedido e observado, trata divergência como parcial e impede aprendizado positivo nesse caminho. O teste de componente separa manifesto de execução. | de49 só respondeu que os três arquivos correspondiam ao manifesto. A mensagem explícita sobre testes foi adicionada depois e validada em componente. Repetir em chat e voz, inclusive em planos compostos. |

## Métricas e RSI

327 testes automatizados passaram na bateria final selecionada. O histórico reporta US$ 0,970107 somando os 17 IDs uma vez cada. São estimativas do app. Há custo com zero chamadas em 1f1e, portanto falta conciliar a narração assíncrona antes de comparar cobrança. Com o mesmo modelo e uma chamada, 2299 levou 971 ms e custou US$ 0,004136 com aplicativo aberto, contra 583 ms e US$ 0,003805 em conversa limpa em 46fb. São controles de contexto, uma amostra cada. A pesquisa passou de falha em 25,665 s para entrega em 93,184 s, seis chamadas e US$ 0,168101. Os trabalhos concluídos diferem e a rodada anterior usou a interface.

Os 17 registros ficaram sem goal_verified e sem indicadores learned, workflow_learning ou rsi_workflow. Na pasta pessoal do Lab, evals.json e versions.json antecediam a rodada e science.jsonl estava ausente. Não há promoção demonstrada. As regressões adicionadas ao repositório são trabalho de engenharia. Não houve treinamento nem publicação de versão pelo ensaio.

## Próxima validação

1. Reiniciar a versão final em desktop desbloqueado e repetir por voz e chat. Verificar a mensagem de projeto, os nomes dos arquivos movidos e as recusas sem duplo pedido de aprovação.
2. Vincular provas de cada arquivo movido e dos arquivos a preservar ao contrato original. Exigir destino e conteúdo corretos antes de promover um fluxo. Isolar e autorizar execução de código gerado separadamente.
3. Adicionar avaliação do Lab com os casos de falha, controles positivos e negativos e conjuntos inéditos. Comparar o mesmo modelo, estado inicial, limite, cache e canal em várias repetições. Medir custo por objetivo aceito incluindo todas as etapas.
