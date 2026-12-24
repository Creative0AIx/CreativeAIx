---
tipo: nocao
agente: MAESTRO
estado: curado
verificado: nao
keywords: arquitetura orquestracao agentes dependencia paralelo verificacao repeticao idempotencia retomada
revisado_em: 2026-12-23
tags: [nocao, maestro]
---
# Noções de arquitetura de agentes

Agente: [[Maestro]]

## Escolher a forma

| Caso | Forma |
|---|---|
| um resultado, uma ferramenta | um agente, um passo |
| passos que dependem do anterior | fila, com conferência entre eles |
| partes independentes (pesquisar três lojas) | paralelo, depois juntar |
| pedido com risco de efeito externo | plano explícito com a porta de confirmação no passo do efeito |

## Regras de confiabilidade
- Cada passo diz o que prova que terminou: arquivo existe, janela com o título, texto na tela.
- Efeito incerto não se repete: enviar, pagar e gravar são conferidos antes de qualquer nova tentativa.
- Falha transitória (site lento) admite uma nova tentativa; falta de permissão não.
- Retomar trabalho parte do que foi verificado, não do que foi planejado.

## Contexto
- O pedido completo da pessoa acompanha a subtarefa: resumo perde dados (nomes, valores, prazos).
- Só o necessário vai para o agente: notas e trechos do assunto, não o histórico inteiro.
- Agente certo: arquivos para o File, sites para o Web, programas para o Desktop, código para o Code, planilhas para o Data.
