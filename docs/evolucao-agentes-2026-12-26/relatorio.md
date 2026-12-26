# Evolução dos agentes: diagnóstico e o que foi feito

26/12/2026. Trabalho feito em duas frentes paralelas, por duas sessões, sobre a mesma base. A primeira (geração local,
publicação e instalação) já está na `main` (`3b91218`). A segunda, descrita aqui, está em `desenvolvimento-Agents`,
por cima dela: mesclar esse ramo traz só o trabalho dos agentes.

## Resumo

- O Agente de Arquivos ganhou seis ferramentas: acrescentar texto, acrescentar linhas em planilha, compactar,
  extrair, achar repetidos e organizar por tipo. Todas têm conferência no disco; as que mudam algo têm desfazer.
- A memória deixou de aprender com "sucesso" que ninguém conferiu.
- Uma falha agora gera lição com rascunho pronto; antes o campo vinha vazio.
- O procedimento aprovado no RSI chega a mais agentes; antes só a geração de arquivos o lia.
- O Desktop não fecha mais janelas às cegas, não confunde "excelente" com Excel e ganhou teclas de música.
- A conversa responde sobre disco, memória e bateria.
- O app passou a contar em quantos pedidos com falha cada agente participou.

Nada disso prova que os agentes ficaram mais inteligentes em uso real: falta medir com o modelo, na janela do app.
O plano para medir está em [avaliacao-agentes-2026-12-26/plano.md](../avaliacao-agentes-2026-12-26/plano.md).

## Onde cada agente falha mais

Contagem local do histórico do app (21/11 a 26/12): 374 pedidos, 51 falhos e 24 sem confirmação. O período mistura
testes e versões antigas, então serve para priorizar, não como linha de base.

| Agente | Pedidos | Com falha | Taxa |
|---|---:|---:|---:|
| Código | 35 | 8 | 23% |
| Dados | 7 | 1 | 14% |
| Arquivos | 38 | 5 | 13% |
| Desktop | 88 | 8 | 9% |
| Conversa | 87 | 7 | 8% |
| Web | 40 | 3 | 8% |

EXTCODE tem um pedido só, que falhou: amostra insuficiente. Em 27 das 51 falhas não há registro de onde começou;
essa é a maior lacuna para corrigir pela causa.

## Agente por agente

### Maestro (decide quem atende)

- **Faz:** escolhe o agente e monta o plano.
- **Falha em:** no modo local ele devolve um agente só, então "pesquise os preços e monte uma planilha" tende a
  entregar uma parte (hipótese, ainda não medida).
- **Feito:** passou a mandar para Arquivos os pedidos de compactar, extrair, achar repetidos e acrescentar texto ou
  linhas.
- **Falta:** dividir pedidos compostos no modo local, se a medição confirmar.

### Conversa

- **Faz:** responde, lê arquivos, Cérebro e Diário, e passa ações aos agentes.
- **Falha em:** não sabia nada sobre o computador; um resultado grande de ferramenta pode passar da janela do
  modelo local (hipótese).
- **Feito:** ferramenta nova, só de leitura, para disco, memória, bateria e tempo ligado. Não lê nome de usuário,
  rede nem lista de programas.
- **Falta:** contar os tokens antes de enviar.

### Arquivos

- **Faz:** listar, procurar, ler, criar, renomear, mover, copiar e mandar para a Lixeira.
- **Falhava em:** compactar, extrair, achar repetidos, acrescentar a um arquivo existente e organizar uma pasta
  inteira. O app reconhecia alguns desses pedidos e não tinha ferramenta para eles.
- **Feito:** as seis ferramentas, em `app/core/file_tools.py`, com estas proteções:
  - nada é sobrescrito: planilha com linhas novas, `.zip` e pasta extraída são sempre arquivos novos;
  - um `.zip` com nome que sairia da pasta, senha ou atalho não extrai nada;
  - a marca "baixado da internet" acompanha o que sai do `.zip`;
  - a soma da linha "Total" passa a incluir as linhas novas, e texto que começa com `=` não vira fórmula;
  - organizar recusa raiz de disco, pasta de usuário, pastas do sistema e pastas de projeto;
  - limites de 5.000 arquivos e 1 GB.
- **Correção posterior:** pelo caminho completo do app, compactar e extrair eram recusados por escopo. Os testes
  chamavam as ferramentas direto e não viam isso. Agora o destino novo ao lado da origem, ou escrito no pedido, é
  aceito. Conferido pelo controlador real, com o validador e o executor reais, em nove cenários.
- **Falta:** `read_file` ainda corta em 5.000 caracteres.

### Desktop

- **Faz:** abre e opera programas.
- **Falhava em:** "feche tudo" mandava três Alt+F4 às cegas, com risco de perder trabalho não salvo; "excelente"
  abria o Excel e "password", o Word; "próxima música" não existia; atalhos dependiam de acento.
- **Feito:** "feche tudo" agora explica e não fecha ("feche todas as abas" segue para o agente); programa só é
  reconhecido pela palavra inteira; atalhos de tocar, pausar, próxima e anterior.
- **Falta:** 22 das 23 ações não têm conferência independente, a maior fonte possível de falso sucesso. A rotina do
  Outlook pode pôr a mensagem no campo de assunto (hipótese, não verificada). Não há encaixe de janelas.

### Código

- **Faz:** cria e edita projetos e documentos.
- **Falha em:** maior taxa de falha do histórico. Não executa nem testa o que gera (decisão de segurança).
- **Feito nesta frente:** a edição de projeto passa a receber o procedimento aprovado no RSI.
- **Feito na outra frente:** ver "Já na `main`" abaixo.

### Dados

- **Faz:** cria planilhas e gráficos.
- **Falhava em:** alterar uma planilha que já existe.
- **Feito:** acrescentar linhas, pelo Agente de Arquivos. Editar células, fórmulas ou gráficos existentes continua
  sem suporte.

### Web

- **Faz:** pesquisa, abre e lê páginas.
- **Falha em:** não baixa arquivos nem salva página. 11 das 13 ações não têm conferência independente.
- **Feito:** quando recorre ao modelo, recebe o procedimento aprovado no RSI.

### Memória

- **Faz:** guarda rotas, experiências e notas.
- **Falhava em:** gravava como "deu certo" o que ninguém tinha conferido, e depois podia repetir sozinho.
- **Feito:** sucesso só é lembrado com todos os passos conferidos; falhas continuam registradas.
- **Custo:** menos repetições sem modelo, porque parte das ações ainda não tem conferência.

### EXTCODE (Claude Code e Codex)

- **Faz:** entrega o pedido à CLI, só na pasta escolhida.
- **Falha em:** sem histórico suficiente para afirmar. Não foi alterado.

## Memória, lições e RSI

O ciclo agora é: a execução é conferida, o sucesso comprovado vira experiência, a falha vira um rascunho de lição e
**a pessoa aprova** antes de qualquer lição ou procedimento guiar um agente.

A aprovação humana foi mantida de propósito. Automatizar a promoção faria um erro do modelo virar regra. Também
ficou como estava a decisão de não mostrar falhas ao modelo pequeno, porque ele copiava o exemplo ruim.

O RSI continua sem ciclo automático: as rodadas partem do Lab.

> **Atenção.** O RSI invalida componentes aprovados quando o código que ele vigia muda. Esta entrega altera
> `controller.py`, `maestro.py`, `file_contracts.py` e `file_agent.py`, entre outros. Componentes aprovados antes
> precisam ser reavaliados no Lab para voltar a valer.

## Placar por agente

Perguntar na conversa "quantos erros teve?" agora mostra também, por agente, em quantos pedidos com falha ele
participou. É só contagem: o texto dos pedidos não aparece.

## Já na `main` (outra frente)

- Geração local: a resposta que entra em repetição é cortada, a saída tem teto de 8.000 tokens e um projeto cortado
  mantém os arquivos inteiros e pede só o que falta. Erro de sintaxe conserta só o arquivo, e import de módulo
  padrão esquecido é acrescentado sem chamar o modelo.
- Instalação: `iniciar.cmd` instala na primeira vez e abre o app; README reorganizado.
- Repositório: a evidência bruta de pesquisa saiu (cerca de 72 MB), chaves são opcionais e a CI recusa arquivo com
  chave no nome.

As medidas de tempo dessa frente estão nos documentos que ela publicou, não neste.

## Frases para experimentar

- "compacte a pasta `<caminho>` em um zip"
- "extraia o arquivo `<caminho do zip>`"
- "tem arquivo repetido na pasta `<caminho>`?"
- "organize por tipo a pasta `<caminho>`" e, depois, "desfaz"
- "acrescente a linha Internet; 99,90 na planilha `<caminho>`"
- "próxima música", "pausa a música"
- "quanto espaço tenho no computador?"

## Verificações

- Portão de release numa cópia limpa do commit `ad75f3f`: 2.245 testes passam (6 pulados), assim como compilação,
  smoke, cofre de notas e interface (`CODE_READY` verdadeiro).
- `MAIN_READY` fica falso neste computador porque três conjuntos de teste de distribuição exigem PowerShell 7.4.
- 20 testes novos em `app/tests/test_agent_evolution.py`. Nenhum chama modelo, e os de arquivo só usam pastas
  temporárias.

## O que não foi verificado

- Nada disto foi usado na janela do app nem com o modelo local. Falta confirmar que o modelo escolhe as ferramentas
  novas a partir de frases naturais.
- A conversa ganhou uma ferramenta e o catálogo de capacidades, uma linha: o prompt do modelo local ficou um pouco
  maior, e o efeito no tempo não foi medido.
- A CI do GitHub não roda no envio deste ramo; roda quando houver um pull request.

## Pendências

Do pedido original:
- O RSI continua sem ciclo automático e nenhuma rodada foi executada.
- Nada se promove sozinho, e a memória de sucesso agora cresce mais devagar.
- Os textos de erro escritos em cada agente não foram listados aqui.
- EXTCODE, Visão e os subagentes não foram analisados a fundo.
- Atalhos novos: só os de música e mais frases de volume.

Pontos fracos conhecidos, sem correção:
- Código é o agente que mais falha, e a causa não foi tratada.
- 27 das 51 falhas do histórico não registram onde começaram.
- Sem conferência independente: 22 de 23 ações do Desktop e 11 de 13 da Web.
- No modo local o Maestro usa um agente só por pedido (efeito não medido).
- `read_file` corta em 5.000 caracteres; Dados não edita células existentes; Web não baixa nem salva página.
- O orçamento de contexto supõe 2.048 tokens para o Ollama, e são enviados 16.384.
- Sobrou código de `run_python` nos agentes de Código e Dados.
- A rotina do Outlook pode pôr a mensagem no assunto (não verificado).
- As ferramentas novas não entram no modo de linha de comando (`core/headless.py`).

## Como experimentar e mesclar

Para testar antes de mesclar, troque de ramo e reabra o app:

```powershell
git switch desenvolvimento-Agents
```

Para mesclar, abra um pull request:
<https://github.com/Creative0AIx/CreativeAIx/compare/main...desenvolvimento-Agents>. A CI roda nele. Ao chegar à
`main`, os itens novos do CHANGELOG são publicados automaticamente no Discord da comunidade.
