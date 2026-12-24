---
tipo: playbook
agente: WEB
estado: curado
verificado: nao
keywords: formulario formulário preencher preencha cadastro inscricao inscrição campos site
revisado_em: 2026-12-22
tags: [playbook, web]
cssclasses: [agent-web]
---
# Formularios em sites

Agente: [[Web Agent]]

## Caminho
Leia os rótulos, preencha só os campos cujo valor a pessoa deu, um por vez, e confira o valor escrito. Liste o que ficou em branco e pare antes do botão de envio.

## Limites e aceite
Senha, cartão, CPF, documento e código de verificação: a pessoa digita. Enviar e aceitar termos só com confirmação.

## Uso, parada e prova
- Usar: preencher campos com valores que a pessoa deu.
- Evitar: digitar senha, cartão ou documento.
- Precisa de: o valor de cada campo.
- Parar e perguntar: chegou ao botão de envio ou falta um valor.
- Se falhar: deixar preenchido e listar o que falta.
- Prova final: cada valor relido no campo; nada enviado.
- Exemplo: “preencha nome e cidade”.
- Contraexemplo: “finalize o cadastro” → parar antes de enviar.
