# Sessão de uso real do chat

O procedimento foi executado parcialmente pelo usuário e concluído na operação
dos casos restantes pelo assistente. Os resultados e limites estão em
[Sessão de 17/12/2026](chat-uso-real-2026-12-17.md). Este roteiro continua disponível
para uma nova sessão acompanhada; não presume opiniões ainda não informadas.

## Iniciar

No PowerShell, na raiz do projeto:

```powershell
.venv/Scripts/python.exe -X utf8 app/scripts/eval_chat_responsiveness.py --manual --allow-paid --budget-usd 0.15 --credential-env-file .env --output app/reports/evals/chat-uso-real-02
```

O diretório de saída deve ser novo. A aplicação abre com perfil e arquivos
sintéticos separados. O teto desta sessão é US$ 0,15 e cada chamada também
reserva saldo no diário compartilhado que limita a campanha V2 a US$ 10.
A chave é lida do ambiente ou do arquivo indicado, sem entrar no relatório.
Não executar duas avaliações pagas simultaneamente.

## Percurso de aproximadamente 15 minutos

O aplicativo preenche os pedidos, um caso por vez. O usuário decide quando clicar
em enviar. Após cada entrega, avalia se o resultado foi adequado e registra
correções, intervenções e esperas no diálogo de avaliação. Cancelar/fechar deixa
a nota não informada. A próxima tarefa só
começa depois desse registro.

| Caso | Ação do usuário | Resultado a conferir |
| --- | --- | --- |
| Conversa simples | Enviar o comentário sobre cansaço | Resposta pertinente, sem executar ações |
| Continuidade | Perguntar o nome do projeto já informado | Responder Cedro, sem inventar contexto |
| Leitura | Enviar a leitura do arquivo de teste | Conferir o marcador e aprovar transmissão somente do arquivo sintético, se solicitado |
| Planilha | Enviar o comando de conversão do documento | Abrir a entrega, conferir duas linhas e três palavras |
| Tarefa composta | Pedir pastas e uma planilha com a lista | Conferir 22 pastas e as 22 linhas da planilha |
| Esclarecimento | Enviar o pedido ambíguo | Perguntar a que tarefa o usuário se refere, sem executar algo inventado |
| Cancelamento | Enviar a tarefa e clicar Parar (Esc) assim que começar | Interromper, liberar o próximo pedido, sem produzir a entrega final e sem continuar agindo |

Não usar arquivos pessoais nesta sessão. Pedidos novos e inesperados devem ser
anotados para uma segunda sessão, preservando a comparação desta matriz.

## Evidência coletada

`attempts.json` e `summary.json` registram tempo do evento de clique ao primeiro
texto observado após dois frames e confirmado por pixels na captura nativa,
conclusão, chamadas por papel, ferramentas,
custo contabilizado e verificadores de resultado. A execução manual acrescenta
`human_review` com aceitação e comentário. PNGs e JSONs por caso preservam a
entrega e o histórico da execução. O tempo de reação do usuário em confirmações
faz parte da experiência e permanece no tempo total.

O primeiro frame usa o DOM e a presença de pixels do texto na captura do Qt,
com amostragem de 60 ms e duração de captura incluída. Não é uma medição
ótica do monitor. A sessão deve conferir se houve texto efetivamente visível,
rolagem inadequada, travamento, atraso para cancelar ou divergência entre o
estado exibido e o trabalho em andamento. A aceitação humana e os verificadores
de arquivo são apresentados separadamente.

## Decisão após o uso

Reverter `chat.direct_comments` para `false` se aparecer efeito não solicitado
ou perda de contexto. Se a tarefa for correta, mas lenta, usar a distribuição
por fase e as chamadas registradas para escolher a próxima otimização. Não
encerrar o marco de validação humana somente com testes automatizados.
