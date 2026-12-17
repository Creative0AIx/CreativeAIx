# Execução e continuidade no chat • 17/12/2026

Base `bea522f` de `desenvolvimento`. As capturas e o relatório de testes de 17/12 motivaram a investigação.
Os pedidos foram reproduzidos com dados descartáveis. Nenhum arquivo pessoal da Excel 99 foi usado.

## Responsabilidades

| Componente | Comportamento | Evidência |
| --- | --- | --- |
| Interface, Bridge e gateway | O seletor oferece modelos configurados. Preferências antigas de CLI não delegam pedidos. Os clientes MCP recebem o catálogo nativo e as operações continuam sujeitas às aprovações do host. | Contrato Qt, testes do gateway e preferências antigas |
| WindowMode | A detecção de outra janela em primeiro plano costumava minimizar a principal inclusive durante esperas. Agora só mostra o mini chat sem ativá-lo. | GetForegroundWindow e IsIconic no Windows |
| Controller e Session | O projeto pertence à conversa. Pasta, nome, identidade no disco e página principal acompanham a edição. Uma pasta trocada exige nova confirmação. | Testes de continuidade, ausência de contexto e substituição da pasta |
| FILE | O pedido de criação é normalizado antes do planejamento. O executor exige caminho absoluto local, rejeita redirecionamentos e compara o destino resolvido com o diretório observado. | Pastas com acentos, caminhos 8.3, cancelamento e retomada |
| WEB e DESKTOP | O executor revalida alvos, separa falha anterior ao envio de efeito incerto e não tenta outro seletor depois do envio. | Corridas de foco e identidade, contador de cliques no Chromium |

## Reprodução local

Execute `.venv\Scripts\python.exe -X utf8 app/scripts/check_chat_focus.py` em uma sessão interativa do Windows.
O script abre três janelas Qt temporárias, transfere o foco, confere o estado Win32 e usa Chromium com uma página local.
Verifica a edição no mesmo endereço, o texto de um campo, um clique único, dois controles homônimos e uma troca de URL.
O contador deve continuar em um após as duas recusas. O script exige Playwright e Chromium já instalados.

Na prova adicional pelo Controller, a resposta do modelo foi fixa. O editor escreveu as seções Produtos e Comunidade
no HTML original. O agente FILE criou Imagens dentro do projeto e Gestão fora dele no caminho absoluto pedido.
Os três pedidos tiveram zero encaminhamentos ao ChatAgent. A prova verifica roteamento e conteúdo gravado.
A qualidade criativa do modelo, contas MCP reais, aplicativos de terceiros e latência em produção permanecem fora dessa medição.

## Custo da resolução local

Foram feitas 101 chamadas a `resolve_native` por frase no Windows, na mesma sessão com pasta descartável
e um HTML local. Tempos em milissegundos por chamada, medidos com `perf_counter_ns` durante a suíte de testes.
O percentil 95 usa a posição 96 da amostra ordenada.

| Pedido | Mediana | Percentil 95 |
| --- | ---: | ---: |
| Pergunta geral | 0,0051 | 0,007 |
| Crie um site | 0,0059 | 0,016 |
| Agora melhore o cabeçalho do site | 5,5463 | 24,633 |
| Crie a pasta Imagens | 4,2393 | 19,3037 |

O tempo inclui verificações locais de identidade quando há um destino anterior. Não houve comparação de
latência ponta a ponta com a versão anterior nem chamadas pagas nesta avaliação.

Para revisar uma atualização, interrompa a distribuição caso uma CLI seja iniciada pelo chat, o foco seja perdido,
o contador ultrapasse um ou outra conversa receba o projeto. Restaure a versão anterior do pacote e preserve os dados
da conversa e as versões dos arquivos para diagnóstico.
