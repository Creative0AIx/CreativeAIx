---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: site estatico portfolio paginas html css javascript landing componente
revisado_em: 2026-10-31
tags: [playbook, code]
---
# Site estatico

Agente: [[Code Agent]]

## Caminho
create_project com HTML/CSS/JS completos e caminhos relativos; conferir gravacao, sem executar ou abrir automaticamente.

## Limites e aceite
Tema e conteudo do pedido; layout responsivo, semantica, teclado e foco. Nao usar contagem de linhas como criterio de qualidade. Portfolios, landing pages e componentes seguem o mesmo contrato.

## Uso, parada e prova
- Usar: site, landing page ou componente em HTML, CSS e JS.
- Evitar: publicar o site ou criar backend.
- Precisa de: tema, seções e textos obrigatórios.
- Parar e perguntar: faltam dados que não podem ser inventados (preço, contato).
- Se falhar: edit_project no arquivo afetado.
- Prova final: arquivos gravados com caminhos relativos que existem.
- Exemplo: “portfólio com três páginas” → create_project.
- Contraexemplo: “coloque no ar” → publicar é da pessoa.
