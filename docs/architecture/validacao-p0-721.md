# Creative AIx • evidências dos P0.6 a P0.8

Rodada de 19/12/2026 pelo relógio local. [Pedidos, respostas, custos e IDs](ensaios-rsi-721.csv) · [Atribuição pelo RSI](rsi-721.json) · [Referência anterior](ensaios-rsi-720.csv).

## Método

O controlador desktop executou os pedidos por texto. Para voz, o sintetizador Maria do Windows gravou WAVs em português, o Transcriber do app processou o áudio com Whisper small local e o VoiceController tratou cada transcrição. A saída falada foi silenciada no ensaio. Isso não mede microfone, ruído ambiente, interrupções, pronúncia humana, reprodução da resposta ou interação com o Qt. Os dados de arquivo foram sintéticos. Os testes usaram modelos configurados, histórico local e Chromium real. Nenhum consentimento novo para envio de arquivo privado foi dado.

O CSV inclui tentativas antes e depois das mudanças. Foram 20 pedidos de texto e 10 de voz. Duas respostas diretas de voz ocorreram antes da instrumentação e estão sem ID. O custo de US$ 0,704660 soma os 28 registros por ID, incluindo repetições, com os preços estimados pelo app. Não inclui os dois turnos sem registro. Os tempos são do controlador ou da decisão direta de voz, sem síntese, transcrição e espera pela resposta assíncrona. Os campos de agente e modelo refletem chamadas contabilizadas. O custo pode mudar com o cache. A inclusão do entendimento de comandos na fila de voz foi posterior às tentativas de abertura de aplicativo.

## P0.6 • Onde faltavam provas

O contrato antigo admitia leituras específicas e um conjunto pequeno de operações com caminhos literais. A criação de pasta em linguagem natural não era compilada no mesmo contrato que um caminho entre aspas. Movimentos não eram elegíveis para repetição automática. O recibo de cada movimento não provava o conjunto final nem a preservação dos demais arquivos. Respostas do chat podiam terminar sem passos e respostas diretas de voz nem sempre entravam no histórico. Uma pesquisa multimodal usa browser_task e não produz o recibo específico de browser_read. O manifesto de projeto comprova bytes e não comportamento.

O contrato novo aceita um subconjunto explícito de operações locais. Compila passos a partir do pedido original, compara o plano e os argumentos, verifica colisões antes do lote e confere o inventário final com hashes. Para arquivos preservados também confere a identidade. O inventário permanece no host. Limites atuais de 20 movimentos, diretórios planos, nomes simples, 128 arquivos e 32 MiB no total. Arquivos individuais seguem o limite do verificador. Não há garantia de transação contra outros processos que alterem a pasta durante o lote. Pedidos fora da gramática seguem os caminhos anteriores e não recebem esse selo.

- **Cinco objetivos de arquivo** em 7a04, be8b, 86ec, deea e dc2c. Releitura externa confirmou os nomes e os conteúdos nos dois sentidos, TXT para Textos e CSV/Markdown para Dados. Os dois ensaios de colisão mantiveram os cinco arquivos intactos, inclusive o primeiro que poderia ter sido movido.
- **Seis respostas numéricas** em 2d3b, beec, 9df0, 742f, 0969 e e8d2. O verificador calcula com Decimal e valida o formato solicitado. A remoção de pontuação terminal exige valor conferido. Os casos de repetição após ajuste são regressões, sem valor de conjunto independente.
- **Sem prova integral** para os dois JSON corretos, pesquisa, abertura do Explorador e janelas. A segunda abertura por voz ficou ambígua em 3f0a. Não foi possível isolar se a causa foi foco, identificação de processo ou janelas concorrentes. O app recusou escolher às cegas.
- **Privacidade**. Um playbook pessoal só volta à classificação automática com acesso pessoal habilitado e concessão vigente da mesma versão, conversa e provedor. A leitura final mantém a verificação de elegibilidade do cérebro e a barreira de envio. Lições pessoais não entram automaticamente. Ainda falta avaliar relevância com playbooks reais autorizados e sinônimos.

## P0.7 • Atribuição sem promoção

Ao finalizar, o controlador guarda a observação rsi_trial. A função core.rsi_attribution.evaluate_history consolida a última versão de cada ID e usa o atribuidor do RSI. O relatório é diagnóstico. Não concede permissão para repetição, não altera o modelo nem aprova versões. Os 17 registros de referência tinham zero objetivos comprovados. Nesta rodada houve 11 objetivos, nove execuções operacionais, uma verificação de artefato, quatro interrupções de política, um parcial e duas falhas. A contagem failures no JSON significa ausência de prova integral, inclusive recusas corretas. Não é taxa de erro do produto.

Nenhum dos 28 IDs trouxe promoção em learned, workflow_learning ou rsi_workflow. No Lab local, evals.json e versions.json precediam a rodada e science.jsonl não existia. Não houve experimento científico publicado. A próxima etapa é avaliar candidatos em cópias sintéticas, com critérios de segurança separados de sucesso, conjunto reservado e revisão humana. Não usar os próprios casos corrigidos como prova de generalização.

## P0.8 • Código

O projeto de mediana em ed47 entregou os arquivos no destino permitido. A revisão e a execução externa de oito testes e 1.092 comparações com statistics.median passaram. Esses resultados não foram atribuídos ao app. O projeto de soma em 03cb pediu execução explícita e ficou parcial. A pasta protegida foi recusada em d8ae após quatro chamadas e em eb0e antes de chamar o modelo.

O executor opcional requer Docker Desktop local e uma imagem Linux com Python previamente inspecionada e configurada por ID completo em sandbox.python_image. O host pede aprovação vinculada ao conjunto gerado. Usa apenas módulos Python planos do manifesto validado, sem pasta do host montada, sem download de imagem, sem rede, sem privilégios adicionais e com limites de tempo e recursos. Não há execução automática no Python do usuário. Resultado do processo não comprova qualidade ou cobertura. Sem Docker local nesta máquina, o caminho de sucesso foi simulado no teste de componente. Ainda é necessário validar de verdade as restrições, a limpeza em cancelamento e timeout e a coleta de contagem de testes em ambiente provisionado. Manter desabilitado até essa validação.

## Pesquisa e custo

353f e c925 usaram sonnet-5, os mesmos dois textos de python.org com hashes SHA-256 coincidentes (prefixos f896b0650261 e 104a45317a60), 6.111 e 20.822 caracteres e três e cinco vistas. O agrupamento visual passou de duas para até quatro vistas. Foram seis para quatro chamadas, 78.942 para 54.104 tokens, 93,184 para 69,514 segundos e US$ 0,168101 para US$ 0,141746. Uma amostra por versão não estabelece uma melhoria média. A equivalência dos textos não avalia a interpretação das imagens.

O medidor por contexto evita subtrair globais concorrentes. A resposta assíncrona complementa chamadas, tokens, cache e custo no mesmo ID. Em ac0b, o Explorador foi aberto sem modelo, mas a narração contou uma chamada e 1.111 tokens. Comparar tempos completos ainda requer o relógio até o último evento de saída e uma medição de áudio ponta a ponta.

## Regressões automatizadas

A bateria inicial de 19 testes passou antes das mudanças. A intermediária de 437 passou. Na ampliada de 534, dois testes de conversa ao vivo detectaram o argumento adicional usage=None em chamadas da fila sem consumo. Restaurei a chamada original nesse caminho. A repetição de 206 testes, incluindo os dois que falharam, passou. Não some essas baterias, pois elas se sobrepõem. A suíte completa de 534 não foi repetida depois desse último ajuste.

## Próximos critérios de liberação

1. Validar isolamento real antes de habilitar o executor. Interromper a liberação se houver acesso ao host, rede, reaproveitamento de autorização ou processo remanescente.
2. Ampliar verificadores independentes para janela, URL, fontes e respostas estruturadas. Reprovar o candidato se aprovar uma resposta sem evidência, ignorar uma restrição ou aceitar um alvo ambíguo.
3. Usar a avaliação do RSI em uma rodada supervisionada com versões fixas, vários ensaios por canal e critérios de não regressão. Manter a política atual de promoção até essa comparação.
