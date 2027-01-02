# Matriz de capacidades

Fase C, seção "Ferramentas e competências". Estado de 02/01/2027 no modo local. "Qualidade" vem do que foi medido; onde
não houve medição, está escrito. Prioridade: 1 trava tarefa comum, 2 limita, 3 pode esperar.

"Ferramenta ausente" e "não entregue" são coisas diferentes: a primeira não existe; a segunda existe e o roteador não a leva
até quem precisa.

| Frente | Tarefa desejada | Ferramenta hoje | Qualidade medida | Lacuna | Tipo | Prioridade |
|---|---|---|---|---|---|---|
| Sistema | disco, memória, bateria, tempo ligado | `info_do_computador` | certa na conversa | — | — | — |
| Sistema | hora e data | contexto da conversa | 02/01: ia pesquisar na internet; corrigido | — | — | — |
| Sistema | programas abertos e memória por programa | `info_do_computador` (só modo local) | 02/01: 2 de 2 no app | não existe fora do modo local (nomes não saem da máquina) | escolha | — |
| Sistema | processos em detalhe, encerrar programa | não há | — | ferramenta ausente; encerrar pede política de confirmação | ausente | 3 |
| Arquivos | buscar, ler paginado, editar, copiar, mover, apagar, compactar, repetidos, organizar | registro (`core/tool_registry.py`) com releitura do disco | o caminho mais confiável | — | — | — |
| Arquivos | maiores arquivos | `maiores_arquivos` (conversa) | 02/01: 5 redações chegam à conversa | o laço de Arquivos não a tem; "apaga o maior deles" depende do nome na conversa | não entregue | 2 |
| Arquivos | arquivo citado só pelo nome | `source_files` | 02/01: inventava o texto quando não existia; corrigido | sem pasta na conversa, o app pede a pasta; não procura sozinho | escolha (privacidade) | — |
| Arquivos | comparar dois arquivos | `python` no laço | não medida | sem ferramenta própria | ausente | 3 |
| Arquivos | desfazer | `core/undo_files.py` | testado em unidade | não desfaz edição dentro de documento binário | integração | 3 |
| Código | inspecionar, buscar, editar, rodar, testar | `ler`, `procurar`, `editar`, `python` | projetos pequenos passam; grandes param no limite de passos | o modelo de 4B se perde; isolamento não é do sistema operacional | modelo | 2 |
| Dados | ler tabela, somar, agrupar, mudar célula, acrescentar | `somar_tabela`, `mudar_celula`, `acrescentar_linhas` | cálculo em código | juntar duas planilhas por chave depende de `python` | ausente | 3 |
| Documentos | gerar PDF e Word, juntar PDF | `criar_documento`, `juntar_pdfs` | conferem o arquivo | juntar perde links e nitidez sem `pypdf` | dependência | 3 |
| Documentos | revisar documento que existe | `ler` e gravar cópia | não medida | não edita o PDF no lugar | ausente | 3 |
| Web | pesquisar e ler com fontes | leitor próprio (`core/web_research.py`) | fontes e cobertura declaradas | o 4B pode distorcer um fato no resumo; a lista de fontes acompanha o texto | modelo | 2 |
| Web | navegar, identificar item, preencher | `browser_pilot.py` | só o e-mail nomeado foi medido na tela | sem prova independente na maioria das ações | integração | 1 |
| Desktop | reusar janela, digitar, ler de volta | `app_pilot.py`, `core/effect_observation.py` | abrir e digitar no Bloco de Notas medidos | 1 verificador (mídia) entre 24 ferramentas | integração | 1 |
| Memória | recuperar por escopo e utilidade | `core/recall.py`, Cérebro | 02/01, estado descartável: pedidos parecidos 5/5, sem relação 5/5, repetição sem modelo 5/5, parecido mas diferente 4/4, contradição 2/2 (um furo corrigido), ferramenta removida 1/1 | um caminho parado há um ano ainda repete: não há validade nem requalificação por versão | integração | 2 |

As duas prioridades 1 dependem dos 11 pedidos na tela (`roteiro-na-tela.md`) antes de qualquer migração de Janela e Web.
