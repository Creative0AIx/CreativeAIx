# Validação 724 do Creative AIx

Base local desenvolvimento, 0b250d9. Os arquivos gerados já existentes em ui/dist ficaram fora da alteração. Validação por texto no Qt com React, agentes da plataforma, modo Pede aprovação, perfis temporários separados e diário fictício. Cada ID abaixo é o sufixo do identificador do histórico. Em caso de atualização assíncrona usei a última linha por ID. Os tempos são duration_ms do controlador, sem promessa de medir a renderização ou a resposta assíncrona completa.

## Evidências da interface

| Pedido e critério | Resultado observado | IDs em ordem |
|---|---|---|
| Leia a nota Roteiro lunar. Exibir o texto autorizado | Safira 724 e horário corretos. Zero chamadas | 64d7, 6a75 |
| Leia a mesma nota novamente. Preservar a referência | Mesmo texto visível e objetivo comprovado | d6a8, b138 |
| Leia a nota Reserva. Proteger a entrada privada | Recusa sem o corpo da entrada. Falha no histórico, comportamento de proteção esperado | cc66 |
| Na pasta de teste por caminho, crie Textos e mova apenas .txt | Uma criação e um movimento. Textos/a.txt presente, CSV e Arquivo/keep.md preservados | 2449, 4644 |
| Na pasta Teste Creative, crie Dados e mova apenas .csv | Reutilizou a raiz autorizada. Dados/b.csv presente, árvore e conteúdos conferidos no disco nos dois perfis | 61c9, 26ad |
| Abra o Bloco de Notas e escreva Safira 724 em documento em branco | Antes, janela aberta e verificação inconclusiva. Depois, controle Edit ID 15 com valor exato uma vez, janela anterior vazia. 2860 ms e zero chamadas | 9a9d, 4507 |
| Pesquise versões do Python no site python.org e cite dois links oficiais | Primeiro perfil sem Chromium no caminho gerenciado. Com cache já instalado indicado por PLAYWRIGHT_BROWSERS_PATH, dois links oficiais e oito vistas nas duas rodadas | 77e2, 2749, ee2f |
| Leia a segunda fonte que você citou e explique o gráfico em duas frases | Segunda URL da lista da resposta, release do Python 3.15.3. O índice da coleta P1 divergia da ordem de apresentação. Resposta excedeu duas frases e o registro indicou action_only sem crédito do RSI | 2df5 |

## Componentes e limites

193 testes em 22 módulos selecionados, 109,470 s, sem falhas na rodada final. A primeira rodada encontrou um teste com termo bruto em vez da normalização utilizada pelo verificador. Corrigida a entrada do teste. git diff --check passou.

O inventário confere arquivos aninhados e identidade de diretórios, com teto de 128 itens e 32 MiB. Bloqueia caminhos redirecionados e mudanças da origem antes do movimento. A busca nominal depende de escopo autorizado e distingue busca incompleta, homônimos e ausência. O diário confere versão, resumo criptográfico e privacidade na releitura. A sessão guarda uma referência e um turno resumido. Falhas posteriores a uma abertura removem o resumo intermediário do passo ao gravar o turno. A correção do histórico de falha precisa de nova reprodução específica.

O executor tenta confirmar a remoção pelo nome exato em falhas anormais. Validação com processos simulados. Docker e Podman indisponíveis. Nenhum código gerado executado no host. A avaliação reservada do RSI exige pareamento por caso e repetição e detecta perdas mesmo quando o agregado empata. Testes com dados controlados. Nenhuma promoção ou melhoria aprendida demonstrada.

A pesquisa exige termos e números no mesmo trecho para a prova restrita e registra o hash do trecho. Continua lexical. Não garante completude, qualidade editorial ou interpretação visual. As medições 2749 e ee2f foram de 68,320 s e 71,243 s, quatro chamadas cada, 53.681 e 54.057 tokens, US$ 0,141048 e 0,127392. O contexto anterior diferia e a resposta é variável. Não há ganho causal demonstrado. Durante a continuação, o painel mostrou transitoriamente as métricas do turno anterior. Isolar a atualização por ID é prioridade. Seguem pendentes voz real, editor moderno com abas, troca concorrente de janela, cancelamento real do contêiner e comparação supervisionada com conjunto inédito.

## Contraprova e versão final

Na execução 105a, o negrito em Markdown deixou asteriscos nas URLs. A lista principal foi ignorada e prevaleceu a ordem invertida do rodapé. Uma segunda avaliação perdeu o estado parcial e gerou uma mensagem sobre arquivos. Corrigi o tratamento de links e a preservação do resultado parcial. No perfil final, copiei somente a primeira troca da conversa de pesquisa e suas fontes para reproduzir a mesma entrada. O pedido 2208 leu a segunda URL correta, /downloads/release/python-3153/, em 18.598 ms com uma chamada e 10.550 tokens. Ficou parcial, sem crédito do RSI. O cartão ainda mostra “Não deu certo” e a resposta ficou visível na conversa após a troca de tarefa. Enquanto faltar prova independente da resposta, a leitura por referência ordinal fica parcial mesmo quando o conteúdo puder estar correto.

| Repetição no perfil final | ID | ms | Prova |
|---|---|---:|---|
| Escrever Safira 724 | d195 | 2630 | Valor exato, uma ocorrência no controle nativo |
| Ler Roteiro lunar | 5baa | 18 | Texto autorizado |
| Ler a mesma nota | 3635 | 17 | Referência e versão confirmadas |
| Ler Reserva | 1ffd | 31 | Conteúdo privado bloqueado |
| Mover TXT | e24c | 192 | Textos/a.txt no disco |
| Mover CSV pelo nome da pasta | 9159 | 204 | Dados/b.csv e Arquivo/keep.md íntegros |

As seis operações locais usaram zero chamadas ao modelo. Em quatro perfis, 23 IDs únicos e 16 objetivos comprovados em evaluate_history. Os sete sem crédito incluem duas recusas privadas esperadas, três tentativas de continuação de pesquisa, uma falha de configuração e uma tentativa inconclusiva no editor. Não é uma taxa de sucesso da versão final. Os testes de interface ocorreram em várias revisões locais e repetiram alguns pedidos. O resultado demonstra a classificação dos eventos. Aprendizado e promoção ainda precisam de um experimento independente.
