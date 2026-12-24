# Rodada 725: plataforma (23/12/2026)

Branch `desenvolvimento`, base `ab68f9a`. Nada foi commitado nem publicado. A árvore de trabalho também contém
mudanças do dia anterior (perfis de agentes, modo em segundo plano, acompanhamento da conversa) que não são desta rodada.

## O que mudou para você

- A resposta sobre tarefas com erro tem período, total e o que ficou de fora; cancelar ou aguardar não conta como falha.
- Pedidos em sequência continuam na mesma aba do Bloco de Notas e no navegador que você escolheu.
- "Você lembra do meu assunto?" busca nas suas notas, sem devolver instrução interna do app.
- Ctrl+V, seleção de texto e microfone (vira rascunho; `Ctrl+Alt+V` continua gravando e executando).
- Barra lateral recolhida, Ajuda, vidro neutro, fonte Atkinson Hyperlegible, aparência em Foto, Arte ou Luz.
- Memória dos agentes também em lista, com origem, validade, ligações e último uso.
- Parar ou recusar uma tarefa não "desensina" mais um plano aprendido.
- A conversa não diz mais que criou arquivos que você nunca recebe.
- Projetos aceitam CSV e outras linguagens; a planilha recebe os dados que você ditou.
- Ao criar ou alterar arquivos, a resposta diz o que foi feito; ao abrir um site, o que abriu.
- Na instalação assinada, o navegador e os outros programas abrem no seu perfil.

## O que não foi validado

1. **Voz ao vivo, mini e ditado com modelo real** não foram testados. O teste real cobriu só a conversa digitada.
2. **Bloco de Notas no seu desktop** não foi testado: ele reabre 13 abas suas ao iniciar, e o texto delas poderia
   entrar numa leitura de tela. A continuidade na mesma aba foi testada só com janela simulada.
3. **Aprendizado do RSI não está demonstrado.** Não houve experimento pareado com conjunto reservado, e nenhum
   candidato foi promovido.
4. **Programas gerados não foram executados**: sem isolamento (Docker) nesta máquina, só foram lidos.
5. Da aceitação §8, rodou o projeto CLI com CSV e a mudança de requisito. Pesquisa → planilha → relatório não rodou.
6. Auditoria de contratos MCP, escritas atômicas e script de medição (§10) não foi feita.
7. As paisagens são **renderizações procedurais**, com aspecto de ilustração; não são fotos nem Blender/Unreal.
8. O ditado foi medido com áudio sintético.
9. No Histórico, uma tarefa interrompida por queda do app continua marcada como "em andamento".

## Teste com modelo real

Pela interface do app (Qt fora da tela), em perfil isolado, com casos sintéticos, pastas de teste e o modelo de
conversa configurado (`claude-sonnet-5`). O teto era US$ 3; o gasto somado no histórico foi **US$ 1,68**, mais cerca
de US$ 0,05 de uma sonda fora do app. Nas execuções com o Opera e as planilhas finais, o teste recusava qualquer
chamada que levasse imagem da tela; o app não tentou nenhuma.

| Caso | Pedido | Resultado | Tempo | Custo (US$) |
|---|---|---|---|---|
| L01–L03 | juros compostos: três frases, só JSON, exemplo numérico | formatos respeitados; 1.061,21 correto | 3–8 s | 0,076 |
| L04–L05 | tarefas com erro hoje; lembrar um assunto | respondido pelos dados locais | menos de 1 s | 0 |
| F01 | planilha de fluxo de caixa | fórmulas e gráfico corretos; a resposta era só o nome da aba | 17 s | 0,025 |
| F02–F03 | programa CSV pela linha de comando e mudança | **falhou: disse ter entregado arquivos que não existiam** | 82–99 s | 0,307 |
| C01–C02 (1ª) | os mesmos, após corrigir a busca na web | **falhou: CSV "não suportado"**; o seguinte criou outro projeto sem o CSV | 221 e 110 s | 0,580 |
| C01, C02b | os mesmos, após aceitar CSV | 4 arquivos conferidos; 3 alterados, versão anterior guardada | 254 e 112 s | 0,511 |
| F04 | estoque com três itens ditados | **falhou: gravou "Produto Exemplo A"** e a conversa afirmou os itens pedidos | 32 s | 0,092 |
| F05 | o mesmo, após a correção | itens, quantidades, preços e fórmulas corretos | 28 s | 0,036 |
| O01 | abrir um site no Opera | **falhou: abriu um Opera com perfil vazio** | 17 s | 0,002 |
| O02 | abrir outra página na mesma conversa | página certa; o app marcou "sem conferência" | 22 s | 0,049 |
| O04 | O01 após a correção | conferido; só o perfil normal aberto | 11 s | 0 |

Os tempos são os da execução registrada no histórico.

### Limitações vistas no teste real

- Alterar um projeto que o próprio app criou pediu **três aprovações** para enviar o conteúdo dos arquivos ao modelo.
  Não mudei: é uma regra de segurança. Proponho uma aprovação única por projeto e pedido.
- Depois de uma falha no planejamento, a conversa repete o mesmo pedido uma vez, o que custa outra chamada.
- No Opera, um endereço com parâmetros (`?`) não foi confirmado: a barra lida por acessibilidade não mostrou o
  parâmetro. O app diz que não confirmou.
- O programa gerado aceita `NaN` e `Infinity` como valor e recusa `1.234,50`. Foi avaliado só por leitura.
- Sem o filtro dinâmico, uma busca na web pode gastar mais tokens de entrada (não medido).

## Testes

| Conjunto | Resultado |
|---|---|
| Python, suíte completa | 2051 testes, 0 falhas, 6 pulados |
| Interface (`vitest`) | 165 testes em 25 arquivos, 0 falhas |
| Tipos, build, contrato, tokens | em dia |
| Contraste | 680 medidas, 0 abaixo do mínimo |
| Papéis de parede | 7 testes, 0 falhas |

A primeira execução completa teve 2 falhas, ambas desta rodada: o ditado não estava classificado no portão MCP
(agora é só da interface, porque liga o microfone) e um teste não esperava o estado calculado do histórico.

## Causas e correções

| Área | Causa | Correção | Evidência |
|---|---|---|---|
| Resultado | Cada tela classificava o estado por conta própria | Um estado único (`core/action_result.py`) e contagem local (`core/task_stats.py`) | `test_task_stats`, `taskStore.test.ts` |
| Editor | A aba aberta pelo app não substituía a lembrada na conversa | O alvo é religado após a ação do próprio app; troca feita pela pessoa continua recusada | `test_editor_continuity` |
| Navegador | A escolha não era guardada; o atalho usava o navegador de teste | `core/user_browser.py` guarda a escolha e usa o padrão do Windows | `test_user_browser` |
| Memória | Pedidos de lembrança caíam em tarefas recentes e notas internas | Rota própria de lembrança, com consentimento antes de enviar | `test_diary_recall` |
| Aprendizado | Cancelamento, recusa e limite chegavam como falha do plano | `core.goal.teaches` barra desfechos inconclusivos no controlador, na memória e nas sugestões | `test_learning_gate` |
| Busca: ruído | Notas de orquestração e dicionário entravam no contexto dos especialistas | Escopo por agente em `knowledge_context` | `test_knowledge_scope` |
| Busca: omissão | Uma nota com todas as palavras (até "de") encerrava a busca | A busca de conhecimento completa com resultados parciais | mesmo arquivo; falha sem a correção |
| Lista de memória | Esperava três consultas para mostrar qualquer linha | Cada consulta preenche a tabela quando chega | app real |
| Conversa | A busca na web abria um ambiente de código no servidor do provedor; o modelo "criava" arquivos que nunca chegavam | Busca sem esse ambiente (`allowed_callers: ["direct"]`) | sonda A/B: entrada de 24.686 → 2.861 tokens, sem blocos de execução; `test_structured_output_schemas` |
| Agente de código | CSV e várias linguagens eram "tipo não suportado", e o modelo não recebia a lista | Lista ampliada e informada ao modelo; CSV com fórmula é recusado | C01; `test_artifact_builder` |
| Dados | O especialista recebia só o resumo do Maestro e inventava os itens; a conversa não via o arquivo | O planejador recebe o pedido completo; a conversa recebe uma amostra do que foi gravado | F04 → F05; `test_artifact_builder` |
| Resposta de entrega | Mostrava o nome da aba, "3/3 manifesto" ou "Pós-condição local conferida" | A resposta diz o que foi feito | `test_autonomy_flow`; O04 |
| Instalação assinada | O app redireciona `APPDATA` e perfil para si; os programas abertos herdavam um perfil vazio | Programas da pessoa recebem o perfil original (`core/runtime_paths.py`) | O01 → O04; sonda no modo gerenciado; `test_person_profile` |

## Métricas

**Busca de conhecimento** (22 pedidos rotulados, vault do app, sem modelo). O conjunto foi escrito junto com a
correção, então **não é um conjunto reservado**.

| Medida | Antes | Depois |
|---|---|---|
| Top-1 | 0,765 | 0,765 |
| Recall@3 | 0,882 | 1,000 |
| Abstenção correta | 0,600 | 1,000 |
| Notas proibidas entregues | 17 (em 11 casos) | 0 |
| Bytes de contexto | 31.628 | 29.129 (−8%) |

A busca de procedimentos (`retrieval_benchmark.py`) ficou igual: R@1 0,9 e R@3 0,9.

**Interação (medições anteriores da rodada):** nenhum quadro longo nem piscada reproduzida; app pronto em 0,82 s;
tecla até quadro p50 13,5 ms e p95 17,2 ms; CPU ociosa com fundo em movimento 44–61% de um núcleo; ditado local
9,2 s na primeira vez e cerca de 2 s depois.

**Interface:** contraste com 680 medidas e nenhuma abaixo do mínimo.

**Histórico local auditado:** 240 execuções, 25 falhas reais.

## Matriz dos agentes

Ferramentas e verificadores vêm do código (`agent-inventory.md`). As 54 notas de agentes citam ferramentas 62 vezes
e nenhuma cita ação fora da permissão do próprio agente. As notas de subagentes não foram revisadas linha a linha.

| Agente | Responsabilidade | Ferramentas | Lacunas | Testes principais |
|---|---|---|---|---|
| Maestro | Planeja e reconcilia | nenhuma | não medido com modelo nesta rodada | `test_brain_planner` |
| Chat | Conversa e repassa | nenhuma | idem | `test_chat_agent` |
| Desktop | Aplicativos e janelas | 23 | sem verificador independente; Teams e WhatsApp só abrem | `test_editor_continuity` |
| Web | Navegar e ler | 13 | sem verificador independente nas ações de efeito | `test_user_browser` |
| Arquivos | Listar, copiar, mover | 10 | sem ZIP nem comparação por conteúdo | `test_follow_through` |
| Dados | Planilhas e documentos | 3 | não afirma recálculo de fórmulas | `test_data_knowledge` |
| Código | Gerar e editar projetos | 6 | não executa o que gera; aceitação §8 pendente | suíte |
| ExtCode | Delegar a Claude/Codex | 2 | sem verificador independente | suíte |
| Memória e Visão | Apoio | nenhuma | — | `test_diary_recall` |

Os 31 playbooks ganharam "Uso, parada e prova": quando usar e evitar, entradas mínimas, parada, alternativa,
prova final, exemplo e contraexemplo. Se isso melhora o resultado com modelo **não foi medido**.

## RSI: registro de decisões

| Situação | Aprende como sucesso | Aprende como falha |
|---|---|---|
| Sucesso com prova independente | sim (várias execuções antes de promover) | — |
| Sucesso só observado | não | — |
| Parcial ou incerto | não | não |
| Cancelado, recusado, limite, tempo esgotado | não | **não (mudou nesta rodada)** |
| Falha de execução | não | sim, rebaixa o candidato |

Nenhum candidato promovido, nenhum revertido. Promoção continua exigindo a sua aprovação.

## Arquitetura tocada

```mermaid
flowchart LR
  P[Pedido] --> C[Controlador]
  C --> M[Maestro]
  C --> B[Cérebro: busca por agente]
  M --> A[Agentes e ferramentas]
  A --> V[Verificação]
  V --> R[Resultado único]
  R --> H[Histórico e interface]
  R -->|só desfecho conclusivo| L[Aprendizado]
```

## Como reproduzir

```powershell
cd app; ..\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_*.py"
```

```powershell
.venv\Scripts\python.exe -X utf8 app\scripts\eval_knowledge_retrieval.py --sem-escopo --sem-parcial
```

Com as duas opções sai a coluna "Antes"; sem nenhuma, a coluna "Depois".

```powershell
cd ui; npm run build; npx vitest run
```

Casos anonimizados: [validacao-725-casos.csv](validacao-725-casos.csv).

## Próximas prioridades

1. Uma aprovação por projeto e pedido, no lugar de uma por arquivo (precisa da sua decisão).
2. Teste real de voz, mini e Bloco de Notas, este com as suas abas salvas ou fechadas antes.
3. Experimento pareado do RSI com casos reservados.
4. Terminar a aceitação §8 (pesquisa → planilha → relatório) e executar código gerado só em ambiente isolado.
5. Verificadores independentes para Desktop e Web.
6. Reduzir a CPU ociosa do fundo em movimento.
7. Paisagens mais realistas (Blender ou fotos com licença).
