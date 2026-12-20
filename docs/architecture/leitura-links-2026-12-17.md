# Leitura de links: regressão observada no chat

## Problema observado

O pedido “Abra este link https://github.com/ognistie, leia a página e resuma os principais pontos” recebeu um resumo de trechos de pesquisa de repositórios. O chat informou que não acessou a URL do perfil, mas encerrou como conversa e pediu outra confirmação para uma abertura já solicitada. O conteúdo era explicitamente indireto, não evidência de leitura da página pedida.

## Correção

`core/web_read.literal_read_plan` reconhece um pedido simples e explícito de leitura de uma URL HTTP/HTTPS. O Controller identifica essa rota antes do resolvedor, da conversa e de perguntas sobre artefatos anteriores. O WEB propõe `browser_task` com `read_only=true`; políticas de plano, ferramentas, modo offline, revisão de plano e cancelamento continuam no host.

Nesse modo, o executor usa o mecanismo de abertura do BrowserPilot e a leitura UI Automation já existente, com vínculo de janela e URL. Não há loop de ações do modelo: uma única chamada recebe o pedido e JSON do texto extraído, para produzir a síntese. O texto de saída nunca é interpretado como instrução de navegação ou clique. Não usa pesquisa para substituir o conteúdo que não conseguiu obter.

O host informa título e URL observados e o limite de extração de 12.000 caracteres. Não declara leitura integral nem verificação semântica independente do resumo. A resposta não passa pelo limite de 300 caracteres das frases finais do piloto interativo. Login/CAPTCHA, falha de abertura, texto vazio e mudança de janela/URL produzem falha explícita. HTTP→HTTPS, fragmentos e barra final podem ser normalizados; redirecionamento para outro recurso é informado e não é resumido como se fosse a página original.

## Escopo e limites

- Não é um downloader HTTP novo e não introduz acesso a cookies, perfis ou credenciais. Usa o navegador sob os controles já existentes.
- Pedidos compostos de criação/envio/download, múltiplas URLs, perguntas sobre capacidade, exemplos de comandos e proibições de abrir o navegador não são assumidos pelo atalho.
- Pedidos dependentes de fontes para criar documentos continuam pelo planejamento/conversa existentes; esta entrega corrige a leitura explícita simples.
- O modelo WEB configurado sintetiza o texto; a fonte escolhida para conversa não troca os modelos executores.
- Páginas dinâmicas, imagens, conteúdo fora do trecho e páginas que dependem de login continuam limitados. Não foi medida qualidade do resumo com modelo pago nem validado o perfil real do print nesta rodada.

## Verificação

`app/tests/test_web_read.py` cobre o pedido exato dos prints no Controller, preservação de URL e objetivo, síntese só com o texto observado, ausência de busca alternativa, leitura vazia, login, redirecionamentos, corridas de janela/URL, cancelamento e recusa de URL que não veio da pessoa. A prova do executor confere resposta maior que 300 caracteres e saída com aparência de comando sem executar a ação.

Os testes usam navegador e modelo controlados, sem contas reais nem chamadas pagas. Para provar o caso no uso real, reinicie o app e repita o pedido: a atividade deve mostrar WEB e leitura da página, e a resposta deve conter os metadados observados ou um motivo concreto de falha.

## Consentimento herdado da conversa: segundo resultado de uso

O teste seguinte chegou ao WEB, mas a síntese foi recusada com “Envio de conteúdo de arquivo não autorizado para este provedor”, após cerca de três minutos. `AIClient._gate` estava consultando todas as fontes privadas rastreadas na conversa, mesmo que a chamada carregasse somente a página observada. O prazo coincide com a espera de autorização de 180 segundos do Controller. A interface ainda exibia “Aguardando sua aprovação” após a falha.

A síntese agora constrói um payload fechado com o pedido original e o JSON do texto/metadados da página. Não inclui histórico, hints ou reescrita do planejador. A chamada recebe um escopo de fontes próprio e vazio; não cria concessões e não altera o inventário ou as permissões da conversa. Se alguma leitura privada nova ocorrer nesse escopo, o gate continua recusando o envio sem consentimento. As demais chamadas da conversa conservam sua exigência de autorização por arquivo e versão.

O reducer da interface limpa a aprovação e atualiza a fase ao receber falha, cancelamento, histórico terminal ou encerramento. Pedidos de aprovação atrasados não reabrem tarefas terminadas, e a limpeza de uma aprovação não sobrescreve uma fase de falha.

Validação deste incremento: 26 testes Python de leitura, consentimento e ciclo da porta; 135 testes Vitest; TypeScript e build. Os novos testes atravessam `AIClient._gate` real, com arquivo privado sintético na conversa: a síntese da página passa sem solicitar autorização do arquivo, o payload não contém seus dados e o envio posterior do arquivo continua recusado. Outro caso introduz uma leitura local durante a síntese e confirma a recusa. Uma prova de interface em Chromium, com eventos sintéticos de timeout, terminou em `failed`, `busy=false`, `review=null` e fase “Não deu certo”, sem erros de console. Não houve chamadas pagas nem nova validação do perfil real.

## Caso positivo relatado em 18/12

Os prints seguintes mostram o pedido “resuma este artigo https://synastria.dev/artigos/planos-para-2027” concluído pelo WEB, com título, URL e 3.628 caracteres de extração informados. Não apresentam erro de consentimento nem espera de aprovação no estado terminal. O resumo distingue planos experimentais de resultados demonstrados e declara limites da leitura. Isso é evidência do fluxo no uso real, não uma medição independente de fidelidade, leitura integral, custo ou latência.

A linha de atividade repetia o começo da resposta com Markdown cru. `_report_step_done` agora mostra apenas uma confirmação curta com a quantidade de caracteres extraídos. O resultado completo continua intacto nos registros, no contexto de execução e na resposta principal; falhas mantêm a mensagem original. A regressão confere ambos os caminhos.

A tentativa de consultar o artigo pelo navegador de pesquisa desta sessão retornou indisponibilidade; não foi possível comparar integralmente o resumo com a fonte por esse acesso.
