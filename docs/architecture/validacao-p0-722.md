# Creative AIx · P0.9 a P1.1

## Critério e amostra

Foram 27 tentativas no controlador real, incluindo as falhas durante a implementação. A planilha [ensaios-rsi-722.csv](ensaios-rsi-722.csv) registra pedido, canal, critério, observação, estado, objetivo, modelo e métricas. Os caminhos pessoais foram abreviados. O controlador recebeu 20 pedidos de texto. Para os outros sete, SAPI Maria gerou WAV em português, Whisper transcreveu e VoiceController recebeu texto e confiança em modo de gravação. Não houve microfone, fala espontânea, retorno sonoro ou clique no frontend. As medições vêm do histórico final por ID, incluindo chamadas de resposta registradas. Não medem o ciclo externo de áudio, o custo de hardware ou a fatura.

O histórico registrou 16 objetivos, quatro conclusões operacionais, duas verificações de ação, duas entregas parciais, duas interrupções por política e um efeito incerto. Foram 33 chamadas e US$ 0,706146 estimados. O [relatório de atribuição](rsi-722.json) inclui 11 tentativas sem objetivo comprovado. Duas delas protegeram corretamente os dados. A categoria de falha do avaliador inclui recusas seguras.

A rodada 721 tinha 11 objetivos entre 28 registros. Como a composição mudou, a comparação descritiva usa 17 pares de mesmo pedido normalizado e canal, incluindo repetições. Na 721 foram 9 objetivos comprovados e na 722 foram 12. Os ganhos vieram da confirmação da Calculadora em texto e voz e da conferência da pesquisa em Python. O recorte compara a versão final da Calculadora, mantendo também as tentativas anteriores no CSV. Não mede melhoria causal do modelo. Índices de dados a partir de zero nos CSVs, na ordem de pareamento.

- 721 — 0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 17, 24, 25
- 722 — 6, 7, 14, 15, 21, 1, 2, 3, 4, 8, 10, 11, 12, 24, 25, 17, 18

## P0.9 · Efeitos

A tentativa 32cf abriu a Calculadora, mas a identidade da janela era ApplicationFrameHost.exe. O observador agora exige um único processo filho visível do pacote esperado quando encontra esse intermediário. A janela precisa ser nova ou estar em primeiro plano. O objetivo simples vincula o executável solicitado ao recibo e exclui ações extras. A tentativa 83a8 confirmou a ação. A 8156 e as de voz f363 e a19b também comprovaram o objetivo, sem chamada ao modelo. Isso não prova que foi criada uma nova instância.

Chromium real em página local confirmou mudança de aba ARIA e preenchimento. Clique repetido, valor já presente, substituição do campo e troca para aba preexistente não receberam prova de transição. Uma aba nova no mesmo contexto passou. A digitação nativa foi testada com controles simulados. Continuam pendentes cliques nativos arbitrários, campos reais em aplicativos de terceiros e confirmação do caminho do Explorador. O controle de arquivos também foi conferido diretamente no disco, comparando caminhos e conteúdo de todos os arquivos de quatro pastas, inclusive uma colisão que preservou cinco arquivos.

## P0.11 · Código

O projeto de mediana foi gerado e os arquivos conferidos contra o manifesto. O diretório protegido foi recusado antes da geração. O projeto de soma revelou uma regressão durante a rodada. O executor restringia a lista inteira a Python, rejeitando README.md. Agora aceita documentação Markdown sem enviá-la ao contêiner e limita a memória mais swap. Na repetição em nova pasta, o motivo correto foi a indisponibilidade do Docker ou imagem fixada. Os projetos gerados não foram executados. O driver unittest foi exercitado separadamente com código de teste controlado, em pastas temporárias. Retornou 0 para aprovação, 1 para falha e teste ignorado, 2 para suíte vazia. O comando Docker, a recusa e o encerramento por tempo foram simulados. Falta testar o contêiner real com imagem autorizada e sem rede.

## P1.1 · Pesquisa e respostas

Para pedidos simples de links por domínio e quantidade, o leitor registra hashes durante a coleta. A verificação exige domínio, HTTPS, páginas distintas, correspondência de termos e links presentes no resultado. O recibo entra na avaliação do objetivo. As duas páginas Python tiveram hashes idênticos aos da rodada 721, com oito vistas totais, mesmo modelo Sonnet e quatro chamadas em cada execução. A duração caiu de 69,514 para 63,511 segundos, os tokens estimados de 54.104 para 53.285 e o custo de US$ 0,141746 para US$ 0,137391. Uma observação por versão não demonstra ganho estável. SQLite coletou três páginas em cinco vistas e entregou os dois links pedidos em 59,320 segundos, com quatro chamadas e US$ 0,099613. Os hashes foram recalculados na sessão salva.

A verificação é lexical e cobre uma gramática restrita. Não certifica qualidade editorial, data, leitura integral, imagens ou todas as afirmações do resumo. O JSON puro teve formato conferido no primeiro pedido e valores conferidos manualmente em dois turnos, com saldo 7 e variação -3, depois 8 e -2. Ambos ficaram operacionais. O segundo pedido não herda automaticamente o contrato de formato. A conta reformulada com a restrição de não consultar a tela retornou 31 sem prova automática do objetivo.
## P0.10 · O que o RSI aprendeu

O Lab isolado usou inferência real e arquivos sintéticos. O custo somado dos sete comparativos foi US$ 0,137404, separado das 27 tentativas. Os [resultados do Lab e registros da memória](rsi-722.json) incluem IDs, contagens e métricas. As propostas foram escritas para este experimento. O RSI fez a avaliação e o controle de admissão. Nenhum agente publicado mudou.

| Comparativo FILE | Base v1 | Candidata | Interpretação |
| --- | --- | --- | --- |
| v2, desenvolvimento | 2/3 | 1/3 | A memória registrou a refutação e impediu novo gasto na reapresentação |
| v2, repetição direta | 1/3 | 1/3 | Uma falha de ferramenta na candidata |
| v2, reservado original | 1/1 | 1/1 | Empate com amostra insuficiente |
| v3, três rodadas de desenvolvimento | 2/3 em cada | 3/3 em cada | Repetição dos mesmos três casos |
| v3, cinco casos inéditos com duas repetições | 10/10 | 9/10 | Regressão em renomeação, sem promoção |

A v2 enfatizou preservação e escopo. Vários planos das duas versões terminaram em list_files sem copiar ou mover. A v3 orientou planejar até o estado final. Nos casos inéditos de duplicação, transferência seletiva, renomeação, colisão e cópia em subpasta, a v3 custou US$ 0,031382 contra US$ 0,025602 da base, com dez chamadas por versão. A latência média por caso foi 2.300 ms contra 2.276 ms. O Lab conferiu presença, ausência e trechos de conteúdo. Na colisão, a preservação por si só pode passar sem demonstrar compreensão. O ganho de desenvolvimento não se repetiu. A promoção também carecia de atestado independente.

A regra de memória agora exige comparação real completa, contagens iguais e válidas, sem falhas de ferramenta e com queda estrita para refutar pela taxa. Empate não vira refutação. A memória registra a v3 como inconclusiva. A avaliação reservada avulsa bloqueou a promoção, mas não atualizou esse registro automaticamente. O próximo passo é vincular essa avaliação ao histórico da hipótese e verificar se a condição observada após uma listagem permite continuar dentro das permissões originais. Evitar promover por uma única rodada ou aprender com respostas parciais.

## Regressão e limites de ambiente

- Bateria de 553 testes aprovada. O teste novo de múltiplas abas exigiu contexto explícito do Playwright.
- Primeira descoberta de 1.847 testes com quatro falhas e duas omissões. Dois testes usavam uma pasta inexistente. Agora usam pasta temporária e há um teste adicional sem raiz autorizada. Dois testes de distribuição recusaram o interpretador redirecionado pelo OneDrive, como previsto pela proteção.
- A tentativa com Python global e dependências por caminho relativo teve 13 falhas e 16 erros. Subprocessos que trocam de diretório ou redefinem o caminho perderam dependências. A repetição em ambiente virtual temporário fora do OneDrive carregou as bibliotecas do projeto por caminho absoluto sem desativar as proteções.
- Resultado completo nessa configuração em 359,261 s, com 1.848 testes encontrados, 1.846 aprovados e dois pulados. Excel real depende do modo de integração do Office e a criação de link simbólico não tinha privilégio. Uma thread de captura de diagnóstico do instalador teve erro de decodificação apesar do teste aprovado. O teste passou a preservar os bytes dos subprocessos e foi repetido isoladamente com sucesso sem a exceção.
- Validar manualmente voz com ruído e interrupções, seleção de abas nativas, foco entre janelas, leitura do caminho do Explorador e execução de código em Docker autorizado. Para pesquisa, acrescentar páginas irrelevantes do domínio correto, datas conflitantes e fontes que dependam de imagens.
