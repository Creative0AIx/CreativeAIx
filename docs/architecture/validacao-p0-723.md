# Creative AIx — investigação dos achados de 20/12/2026

## Ambiente e critério

A base do código era o commit 2d9d990 com alterações locais das rodadas anteriores. Os ensaios foram iniciados em processos novos do Controller, usando as configurações existentes, arquivos temporários e um diário substituído por dados sintéticos em memória do processo. Houve inferência real nas tarefas que exigiram modelo. Nenhuma nota pessoal foi usada para avaliar o diário. A interface nativa foi localizada pela automação de computador, mas a árvore de acessibilidade estava indisponível e a captura mostrou a janela do Codex. Não foram enviados cliques a partir dessa captura. O Bloco de Notas, a Calculadora, o navegador, a leitura pública e o sistema de arquivos foram exercitados pelo próprio runtime do Creative AIx. A voz física e o frontend permanecem sem validação nessa rodada.

A planilha [ensaios-rsi-723.csv](ensaios-rsi-723.csv) mantém as 26 tentativas, inclusive falhas intermediárias. O histórico final por ID contabilizou 14 objetivos, seis resultados operacionais, uma ação verificada, quatro falhas e uma execução incerta. Foram 25 chamadas e US$ 0,635314 estimados pelo aplicativo. Os dois comparativos do RSI custaram US$ 0,041612 adicionais. Os casos e versões variaram durante a investigação. Os totais não equivalem a uma comparação causal do agente com a rodada 722.

Critérios de aceitação definidos pelos sintomas do relatório do usuário. Pastas devem corresponder ao escopo explícito, arquivos não selecionados permanecem intactos, arquivos vazios devem ter 0 bytes, a aba deve ser identificável e o texto final conferido, fontes devem estar no domínio pedido e efetivamente lidas, e uma substituição exige a aba vinculada. Uma resposta de diário só é legítima quando provém do diário autorizado.

## P0.12 — Continuação de tarefas e arquivos

O contrato anterior aceitava caminhos com gramática restrita e o FILE podia emitir somente passos de inspeção quando a segunda tentativa de planejamento não encontrava uma operação. A rotina agora interrompe com erro específico se a inspeção não produzir o plano de ação. O Lab usa o mesmo mecanismo de segunda passada em suas fixtures. A inspeção direta do planejador se restringe a metadados de pasta. Leitura de conteúdo continua pelo mecanismo de execução e autorização de transferência existente.

A resolução nominal procura uma correspondência exata nas raízes que a conversa já autorizou. Limita a busca a mil diretórios e dez mil entradas, evita redirecionamentos, diferencia busca incompleta e ausência de escopo e exige escolha quando há múltiplas correspondências. A busca nominal registra o pedido original e o caminho resolvido. O contrato local por extensão guarda a seleção inicial, confere a presença e os hashes, impede sobrescrita e verifica que os demais arquivos permanecem iguais. O inventário mantém os limites de arquivos e tamanho da verificação anterior. Árvores complexas podem exigir refinamento ou esclarecimento. A gramática aceita caminhos completos com espaços e acentos, além de nomes de arquivo literais.

A criação de arquivos vazios usa uma ferramenta declarativa exclusiva, com abertura binária em modo de criação exclusiva. A política exige correspondência entre o nome e caminho e o pedido original. A gramática atual suporta TXT, MD, CSV e JSON vazios. Não se presume o formato de um arquivo Office vazio. Os ensaios 0389, 5995, d936 e 99af comprovaram a transferência seletiva e três arquivos de 0 bytes. Testes de regressão exercitaram nomes homônimos, raiz ausente, conflito e contagem divergente. Não foi confirmado o caminho visual no Explorador.

## Notepad — identidade, duplicação e substituição

Na reprodução b840 e 1c04, o agente DESKTOP retornou cinco passos. A abertura e a digitação determinística vinham antes de app_task, que recebia o objetivo completo de novo e tentava criar outra aba. A rotina de documento em branco também podia emitir Ctrl+N até duas vezes se o título demorasse a mudar. Corrigimos as duas causas. Pedidos simples com texto literal em documento em branco usam uma sequência única. O efeito de nova aba é enviado uma vez e o runtime aguarda a mudança. Em tarefas de edição mais amplas, a abertura é preparatória e a edição fica com o piloto. A repetição de uma interação que já foi enviada no mesmo estado observável passa a interromper a tentativa.

A sessão conserva a identidade UIA da aba, associada ao processo e tempo de criação. O verificador lê o documento em branco antes de digitar e confere o texto final na mesma identidade. Para nova aba, observa os identificadores anteriores e confere que continuam presentes. Uma aba diferente com título semelhante não autoriza escrever. A substituição integral depende de uma referência de aba vinda do host, conferência do foco e comparação dos extremos da seleção UIA antes de colar. Autoriza somente o texto literal do pedido. A seleção e o texto são observados localmente, e o recibo armazena hashes.

| Ensaio | Pedido | Evidência | Resultado |
| --- | --- | --- | --- |
| b840 | Abrir Notepad e escrever em branco | Piloto voltou a criar a aba após a rotina | Falhou, 14,005 s, 5 chamadas |
| 1c04 | Voltar ao Notepad e escrever em nova aba | Piloto observou apenas a aba da segunda etapa | Falhou, 14,235 s, 4 chamadas |
| 7761 | Criar documento com texto sintético | Identidade da aba e texto literal observados | Objetivo, 2,635 s, 0 chamadas |
| cb15 | Abrir Calculadora | Processo e janela conferidos | Objetivo, 1,193 s, 0 chamadas |
| 247c | Voltar ao Notepad e criar nova aba | Nova identidade, abas anteriores presentes e texto literal | Objetivo, 3,126 s, 0 chamadas |
| d221 | Retomar conversa e substituir texto | Aba vinculada e texto final observado | Objetivo, 1,398 s, 0 chamadas |
| b0f4 | Substituir texto novamente, sem aspas | Seleção integral, identidade e conteúdo conferidos | Objetivo, 1,373 s, 0 chamadas |

Os textos sintéticos mudaram entre repetições. O ganho observado é principalmente do fluxo determinístico, e não de melhoria do modelo. Os recibos e os títulos observados confirmam os efeitos do controlador. Não inspecionamos visualmente todas as abas na interface depois da execução. Outros editores e alterações arbitrárias ainda podem depender do piloto.

## Diário

O diário possui armazenamento próprio, separado do índice de notas do cérebro. O mecanismo de recuperação anterior tratava palavras como diário, nota e hoje como termos relevantes. Agora as consultas temporais explícitas usam data local, incluindo hoje, ontem, anteontem e ISO, e as consultas de assunto priorizam títulos e termos normalizados. A rota explícita para ler a nota do dia consulta o Journal local, respeita a opção Usar na Conversa e jamais recupera entrada privada. O conteúdo retornado localmente fica fora do turno encaminhado aos modelos, evitando o envio desnecessário a um provedor. O histórico registra a consulta e não a cópia integral do diário.

Testes sintéticos abrangem notas atuais e antigas, entrada privada, assunto e opção desligada. As três consultas pelo controlador retornaram sucesso operacional em 5–7 ms, sem chamadas aos modelos. Não foi atribuído goal_verified, porque o recibo de identidade da nota ainda não está conectado ao avaliador geral. A resposta local não constitui autorização para resumir ou enviar notas privadas a provedores externos. Identificamos ainda uma segunda rota de recuperação automática no cérebro e no Maestro. Ela agora exige a permissão de memória pessoal no escopo do host e, para provedor externo, o grant da versão exata da fonte no provedor selecionado. A opção Usar na Conversa permanece necessária para entradas comuns. A recuperação sem grant não dispara uma aprovação durante tarefas não relacionadas. A continuação de conversas sobre conteúdo do diário requer evolução adicional de autorização e recuperação.

## P1.2 e P1.3 — Pesquisa e continuidade das fontes

O atalho de projeto capturava pedidos com abrir, site e navegador. O novo plano composto separa abertura e pesquisa. Na primeira reprodução d0db, descobrimos outra causa: o executor de pesquisa utilizava sempre os parâmetros da primeira subtask. A primeira era DESKTOP, sem query. O executor agora resolve exatamente a etapa WEB autorizada pelo pedido original.

A identificação do navegador também dependia de foco em primeiro plano. O caso 908c mostrou que o Windows podia negar esse foco apesar de abrir uma janela. A correção captura a associação de navegador antes do lançamento e confere o executável completo do processo de uma nova janela única ou da janela em primeiro plano. Múltiplas janelas indistinguíveis permanecem bloqueadas. O caso db29 comprovou a abertura e dois links oficiais com hashes conferidos.

| Ensaio | Resultado | Tempo | Chamadas | Tokens | Custo |
| --- | --- | --- | --- | --- | --- |
| d0db | Falhou antes da leitura | 10,132 s | 1 | 1.201 | US$ 0,002642 |
| a670 | Duas fontes, sem prova do objetivo composto | 82,934 s | 7 | 98.671 | US$ 0,237552 |
| db29 | Objetivo composto conferido | 91,539 s | 7 | 100.218 | US$ 0,246898 |

Fontes do caso db29 — python.org/downloads/windows/ (hash 38a538ef2225, uma vista) e python.org/downloads/ (hash 104a45317a60, cinco vistas). Os hashes completos foram recalculados a partir da sessão salva. A captura do usuário mostrou outra execução e configuração, então seus 174 segundos e 18 chamadas não são uma comparação experimental controlada. A qualidade semântica permanece limitada. A seleção exige maior correspondência de termos e normaliza sinônimos usados em alguns domínios. O leitor também coleta datas de publicação e modificação declaradas nos metadados da página e passa essas declarações à síntese, com distinção da data de coleta. Os testes de código e parser cobrem datas inválidas. A avaliação semântica independente da relevância e a qualidade editorial continuam pendentes.

A referência a uma fonte usa os links efetivamente apresentados no último turno pertinente, na ordem de apresentação, vinculados a fontes observadas. Um link entre crases provocou a primeira recusa 8a57. A extração foi corrigida e a tentativa da2c abriu o segundo endereço correto, python.org/downloads/, com pós-condição de URL. Custou zero chamadas, mas demorou 51,231 s. Não houve confirmação de identidade de janela interativa que pudesse ser reutilizada. O observador evita adotar abas de mesmo domínio em outro endereço e evita misturar o leitor público isolado com a janela interativa. Permanece necessário controlar a identidade da aba do Chromium entre threads e processos.

## P0.13 — RSI e ciclo científico

A correção vincula uma avaliação reservada observada no processo ao registro da hipótese e aos hashes exatos das versões comparadas. O evento conserva o identificador do experimento reservado, o conjunto e as taxas, sem copiar seu conteúdo para a memória da hipótese. Mantém a avaliação independente exigida para promoção. Os testes verificaram a rejeição da evidência ausente e refutação diante de regressão.

- Desenvolvimento 20261220-012320-348629-53527c — base 3/3 e candidata 3/3.
- Reserva 20261220-012339-324995-db254b — base 3/3 e candidata 3/3, em três casos inéditos desta rodada. Base fez 4 chamadas, US$ 0,010584, média de 3.078 ms. Candidata fez 3 chamadas, US$ 0,010936, média de 2.841 ms.
- A memória registrou automaticamente o vínculo reservado, com resultado inconclusivo. A promoção foi bloqueada por empate e falta de atestado independente. Não houve mudança da versão publicada.

Os resultados são compatíveis com uma melhoria do fluxo de continuação compartilhado por ambas as versões. A amostra é pequena e não permite atribuir ganho à instrução candidata. Os dados agregados estão em [rsi-723.json](rsi-723.json).

## P0.14 — Testes isolados

Docker Desktop e Podman não estavam disponíveis e o WSL informou que o subsistema não está instalado. O executor Python permanece condicionado à imagem local fixada por SHA-256 e à autorização existente. Os testes de contrato e cancelamento foram repetidos na regressão. A execução real de código gerado, isolamento físico de rede e limpeza do contêiner seguem pendentes neste host.

## Regressão e próximos pontos

A primeira regressão no sandbox apresentou limitações de Chromium e publicação de resultado em diretório redirecionado. A execução escalonada corrigiu o ambiente. Uma lista de teste incluía um módulo inexistente. Depois de corrigir o comando, a bateria afetada passou com 146 testes. A rodada de 154 testes teve uma expectativa de teste desatualizada diante da nova mensagem de efeito incerto, corrigida para verificar a ausência de repetição. A bateria ampliada passou com 156 testes em 86,096 segundos. A rodada adicional de 76 testes, após implementar a substituição integral e os últimos contratos, passou em 10,005 segundos. A regressão ampliada de contexto e permissões inicialmente encontrou uma expectativa antiga de injetar uma nota sem autorização de contexto. O teste foi atualizado para verificar que a recuperação é excluída sem autorização e permitida com o grant do provedor. Os 106 testes dessa última bateria passaram em 13,509 segundos. As baterias se sobrepõem e não devem ser somadas. Não foi repetida nesta rodada a descoberta completa de todos os módulos do repositório.

Prioridades seguintes incluem a comprovação independente de notas do diário e a continuidade segura de conversa sobre elas, validação no frontend, identificação visual do caminho do Explorador, operações em árvores profundas com inventário escalável, identidade persistente do navegador entre threads, avaliação semântica e editorial das fontes e execução real em contêiner autorizado. A pesquisa ainda consome múltiplas análises visuais e de texto. A redução de contexto deve ser comparada em três ou mais repetições com os mesmos modelos, fontes e condições, preservando a cobertura visual.
