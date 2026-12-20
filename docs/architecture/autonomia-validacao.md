# Autonomia no desktop e na pesquisa

## Evidências locais

O histórico de 19/12/2026 contém quatro turnos consecutivos. Os dados abaixo vêm de desktop/data/history.jsonl e logs/actions.jsonl. Os registros privados não fazem parte deste documento.

| Pedido | Observação | Correção |
|---|---|---|
| Abrir aplicativo | app_search em 3.584 ms, wait em 412 ms, zero chamadas. O motor zerava last_say a cada passo e a abertura devolvia uma string. | O controlador preserva a identificação da janela durante esperas. Uma falha posterior invalida a fala anterior. |
| Continuar na janela | app_task falhou em 21.600 ms antes de uma chamada faturada. A varredura do cérebro registrava notas pessoais antes de decidir se eram úteis. | Dicas dos pilotos limitadas ao catálogo de habilidades. Referências selecionadas são relidas com rastreamento. Lições sem correspondência ficam fora do inventário. Permissões existentes continuam válidas. |
| Navegador | A reformulação incluiu “sem navegar para nenhum site específico”. A combinação site e navegador ativou a rota de projeto. Uma chamada, 10.482 tokens, US$ 0,053936. | Pedidos simples reconhecidos no original usam a associação HTTPS do Windows. Uma janela sem confirmação retorna estado incerto. |
| Links | 70.277 ms, 4 chamadas CHAT e 2 WEB_SEARCH. 95.378 tokens de leitura de cache, 18.298 de escrita, 28 de entrada e 2.755 de saída. US$ 0,221213. | Pedido direto de links segue para pesquisa. Descoberta usa fontes estruturadas ou buscadores, filtra candidatos e verifica o texto. Falhas esgotadas retornam erro. |

Os registros não preservam o corpo de cada chamada nem a causa interna de cada ValueError. As contagens são agregadas. O histórico de versão inclui c1cfb2c, que trata de continuidade nativa. Não foi isolado um commit que tenha causado todos os sintomas.

## Verificação em desktop interativo

1. Em uma conversa nova, use voz para abrir Spotify. Confira a janela real e a resposta. Peça “clique na aba de pesquisa” e confira o foco nessa mesma janela. Repita por texto no Paint com a aba Exibir. Registre se o controle existe nessa versão.
2. Com um projeto HTML aberto, alterne “abra meu navegador” e “abra o site do projeto no navegador”. Confira a associação do Windows e o arquivo do projeto separadamente.
3. Repita as pesquisas de notebooks e de versões do Python. Abra os links citados, confirme tema e data, e peça detalhes da segunda fonte. Verifique se a resposta distingue página de produto, categoria e avaliação independente.
4. Em uma conversa separada, leia um documento local de teste e negue o envio. Confira se a negativa permanece em vigor. Use uma conversa nova para comparar um clique sem documentos.
5. Para medir, mantenha modelo, cache, autorização, voz e rede comparáveis. Anote duração, chamadas por agente, tokens de cache, custo e confirmação do objetivo em cada execução. Não some descoberta isolada a tempos de outra execução nem compare coleta sem inferência com a resposta completa.

O filtro lexical pode perder sinônimos e não mede qualidade editorial. A associação do Windows pode apontar para um intermediário. O piloto ainda pode depender do provedor de desktop para interpretar a interface. A autorização de fontes privadas já registradas continua sendo exigida.
