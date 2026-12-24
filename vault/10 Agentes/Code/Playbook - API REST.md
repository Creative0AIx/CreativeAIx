---
tipo: playbook
agente: CODE
estado: curado
verificado: nao
keywords: api rest backend fastapi flask endpoints
revisado_em: 2026-10-31
tags: [playbook, code]
---
# API REST

Agente: [[Code Agent]]

## Caminho
create_project com modulos, dependencias, README e exemplos de requisicao. Entrega de fontes; servidor nao e iniciado pelo agente.

## Limites e aceite
Validacao de entradas, codigos de resposta e erros explicitos. Nao anunciar autenticacao segura ou API funcional sem testes reais; bibliotecas extras sao instaladas pelo operador em ambiente separado.

## Uso, parada e prova
- Usar: entregar os fontes de uma API nova com README.
- Evitar: rodar, publicar ou testar o servidor: não há ferramenta para isso.
- Precisa de: recursos, campos e formato das respostas.
- Parar e perguntar: falta saber o que a API guarda ou quem pode chamar.
- Se falhar: relatar o arquivo que não foi gravado; corrigir com edit_project.
- Prova final: arquivos relidos do projeto com hashes; comportamento fica declarado como não testado.
- Exemplo: “crie uma API de reservas em Python” → create_project.
- Contraexemplo: “suba a API e me dê o link” → entregar fontes e dizer que não hospedamos.
