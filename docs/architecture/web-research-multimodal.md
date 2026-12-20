# Pesquisa web multimodal

## Objetivo e comportamento

O leitor anterior extraía um trecho de até 12.000 caracteres pela acessibilidade do Windows e pedia uma síntese textual. A evolução acrescenta leitura progressiva em Chromium isolado, imagens da página renderizada, pesquisa com abertura das fontes e evidências consultáveis na mesma conversa.

Pedidos simples de leitura continuam entrando no WEB. Pedidos de pesquisa e comparação de múltiplos links têm uma rota declarativa de leitura. A conversa também oferece `ler_pagina_web`, `pesquisar_na_web` e `consultar_fontes_web`: perguntas sobre uma página não precisam virar automação da sessão pessoal do navegador.

Exemplos:

- “Analise este artigo e explique os gráficos: https://…”.
- “Pesquise na web sobre Looped Transformers e compare as fontes”.
- “Compare estes links: https://… e https://…”.
- Depois da leitura: “Quais trechos sustentam a conclusão? Confira nas fontes que você leu”.

## Coleta

`core/web_research.py` abre um contexto novo do Playwright/Chromium, sem importar cookies ou perfil pessoal. Carrega a página, percorre a rolagem e espera o final estabilizar. Coleta texto do documento carregado, títulos de seção, tabelas, links, imagens/SVG/canvas e vistas renderizadas. Preserva o texto do documento final e os trechos virtualizados observados anteriormente. Conteúdo que aparece ao rolar é incorporado.

Não existe o corte único de 12 mil caracteres no novo leitor. Textos longos são divididos com offsets e processados em partes, sem descartar o sufixo. A síntese final reúne as partes e a análise visual. Vistas em lotes pequenos evitam enviar imagens demais em uma chamada. O modelo de visão recebe pixels reais da página, não apenas `alt`, legendas ou nomes de arquivos. Sem modelo de visão configurado e compatível, a resposta informa a indisponibilidade e conserva a leitura textual.

Há limites operacionais por rodada: três fontes, 28 rolagens por página, 180 mil caracteres por fonte, seis vistas por página e 70 segundos de coleta. São limites de recurso, não prova de completude. O texto é processado em blocos de até 40 mil caracteres. As chamadas de modelos continuam sob os controles existentes de orçamento, prazo, cancelamento e modo offline.

O relatório de cobertura informa por fonte: URL final, página percorrida até o fim ou coleta parcial, vistas analisadas, elementos visuais ainda sem cobertura, conteúdos incorporados não lidos, recursos bloqueados e limites atingidos. Imagens altas podem ser cobertas por vários recortes. A resposta não afirma que leu todo o site, todas as abas, todos os arquivos vinculados ou todo vídeo.

## Pesquisa e fontes

Quando disponível e habilitada, a busca do provedor configurado do WEB descobre URLs. Só resultados estruturados da ferramenta de busca e citações de busca são aceitos; URLs inventadas no texto do modelo não são resultados. O Chromium abre as páginas originais em seguida. Trechos de busca não são usados como se fossem leitura das fontes.

Sem essa busca, há tentativa de pesquisa pública em navegador. Só links de resultados orgânicos entram: menus, anúncios e links de privacidade/termos não substituem resultados. Falha de indexação ou bloqueio é explícito. A busca do provedor pode ter cobrança além dos tokens, conforme as métricas já implementadas pelo AIClient; nenhuma avaliação paga foi executada nesta entrega.

A rodada de pesquisa em `browser_task` é recompilada a partir do pedido original pelo host. Uma query ou lista de URLs colocada pelo modelo não substitui esse escopo. O planejamento, os efeitos de arquivos e as confirmações da plataforma permanecem nos caminhos existentes.

## Evidência e continuação

O resultado guarda na conversa até seis fontes, com URL, título, horário de observação, texto coletado, hash, links observados, notas visuais e cobertura. Não persiste imagens base64 na sessão. `consultar_fontes_web` recupera trechos originais em vez de reconstruí-los a partir do resumo. A paginação dos trechos permite consultar além da primeira janela; consultas retornam JSON íntegro, com indicação de fontes pendentes.

Notas visuais não substituem os pixels originais. Se uma pergunta posterior exigir um detalhe que não ficou nas notas, a conversa é instruída a reler a URL com a pergunta específica. Não pode afirmar que reviu uma captura que não recebeu. Alteração do texto salvo em relação ao hash impede a admissão da fonte no cache. Esses registros são dados, nunca permissões nem comandos.

## Consentimento e limites

A inferência do leitor usa somente o pedido original e as fontes públicas coletadas, em escopo próprio de envio; não herda notas, histórico privado ou arquivos de outras chamadas da conversa. Uma leitura privada nova dentro desse escopo continua sujeita ao gate. Na conversa, leitura privada e pesquisa externa não se misturam na mesma mensagem, inclusive quando o modelo tenta chamar uma ferramenta que não foi oferecida.

URLs precisam ser HTTP/HTTPS sem credenciais; o leitor público bloqueia endereços privados/locais por validação de URL e DNS, mídias de reprodução, WebSockets e downloads. Não recebe permissões de sensores nem resolve CAPTCHA. Esses controles e um perfil novo não são um sandbox de filesystem/rede do sistema operacional. Login, paywalls, bloqueios de automação, documentos PDF e conteúdo incorporado podem exigir outro fluxo. Não há promessa de acesso universal.

Playwright e seu Chromium precisam estar preparados no ambiente. Não há instalação ou download automático durante tarefas. O ambiente exercitado usa Playwright 1.65.3. A leitura simples mantém o caminho UIA anterior como alternativa quando o leitor Chromium não está disponível, com suas limitações explícitas; a pesquisa multimodal não finge sucesso nessa situação.

## Validação

`app/tests/test_web_research.py` inclui Chromium real com servidor local: página longa, marcador após os primeiros 12 mil caracteres, conteúdo carregado ao rolar, tabela, SVG e canvas. Confere pixels PNG entregues à inferência controlada, passagem do trecho final ao modelo, cobertura, respostas HTTP negadas, ausência de envio de arquivos privados, cancelamento, modo offline e persistência/consulta das fontes. Outros casos cobrem resultado orgânico versus rodapé, descoberta por busca estruturada, separação de leitura privada e rede e roteamento de pesquisas.

As provas de navegador são opcionais quando Playwright/Chromium não estão instalados; nesse ambiente foram executadas. Modelos dos testes são controlados: não demonstram qualidade semântica de um modelo pago.

Coleta pública real, sem modelos: o artigo da SynastrIA e o perfil GitHub dos testes anteriores foram abertos no Chromium isolado, percorridos até o final, com títulos, texto, tabelas e vistas coletados. Buscadores públicos nessa rede devolveram bloqueio ou resultados inutilizáveis; a busca configurada do provedor foi integrada com testes controlados, sem chamada paga. Não foi demonstrada paridade com ChatGPT nem uma taxa universal de leitura correta.
