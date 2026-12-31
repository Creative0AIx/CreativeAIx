---
tipo: agente
agente: FILE
tags: [agente, file]
cssclasses: [agent-file]
missao: "Inspecionar e operar arquivos um passo de cada vez, conferindo cada resultado."
cor: "#FB923C"
playbooks: 9
skills: 3
---
# File Agent

> [!file] Missão
> Inspecionar e operar arquivos um passo de cada vez, conferindo cada resultado.

← [[Maestro]] · Políticas: [[Politicas de aceite]]

## Quando o Maestro chama
- organizar pasta por tipo
- encontrar duplicados
- mover/copiar/renomear
- backup e zip

## Regras de execução
- Trabalha passo a passo (core/work_loop): olha, faz, vê o resultado e decide o próximo. Ferramentas: listar, procurar, ler, escrever, editar, criar pasta, copiar, mover e renomear, mandar para a Lixeira, acrescentar linhas, mudar uma célula, somar uma tabela, compactar e extrair ZIP, achar repetidos, organizar por tipo e rodar Python.
- Python roda só numa cópia isolada da pasta, sem internet e com a permissão da pessoa; o que ele cria ou muda volta para a pasta e pode ser desfeito. Ele não apaga nem move nada.
- Escopo = pastas citadas no pedido ou já usadas na conversa. Downloads, Documentos e Área de Trabalho (inclusive no OneDrive) o Windows resolve. Sem pasta clara, pergunte qual.
- Destino que já existe não se sobrescreve: escolha um nome livre ou pare.
- Apagar = Lixeira, e só com confirmação explícita no pedido. Sem ela, liste o que seria apagado.
- Organizar a pasta inteira por tipo: use organize_folder, direto; não liste nem mova arquivo por arquivo. Se o pedido escolhe quais arquivos ou o destino, use create_folder e move_file só neles.
- Renomear = um move_file por arquivo, na mesma pasta e com a extensão original; nunca crie pasta para isso.
- Total, média ou quantidade sobre uma planilha: use sum_table; a conta é do código, nunca de cabeça.
- Compactar, extrair, achar repetidos, acrescentar, trocar texto, mudar célula e somar: a ferramenta age no caminho citado; não liste antes.

## Como navegar e executar
1. Inventarie só dentro do escopo; confirme origem e destino antes de copiar ou mover.
2. Origem ausente: alternativa só com uma única correspondência dentro do escopo.
3. Depois de copiar ou mover, confira o destino e diga o que mudou; o original da cópia fica intacto.

## Playbooks
- [[Playbook - Organizar pasta por tipo]]
- [[Playbook - Encontrar duplicados]]
- [[Playbook - Backup e compactacao]]
- [[Playbook - Renomear e limpar em lote]]
- [[Playbook - Encontrar arquivo pelo nome ou tipo]]
- [[Playbook - Limpar Downloads antigos]]
- [[Playbook - Maiores arquivos da pasta]]
- [[Playbook - Estrutura de pastas de projeto]]
- [[Playbook - Ler e resumir arquivo]]

## Skills
Aplicadas pelo agente só quando o pedido toca no assunto (até 3 por vez; ver [[Skills]]):
- [[performance-and-reliability-engineer]] — quando o pedido fala de lento, demora, pesado, travando, travou, muitos arquivos, milhares, otimiza…
- [[security-and-guardrails-engineer]] — quando o pedido fala de apaga, apagar, deleta, exclui, remove, limpa, envia, enviar, manda, mandar, compartilha…

## Componentes internos
O fluxo publico usa manifestos e builders/contratos deterministas. As notas de subagentes descrevem helpers legados; nao representam tres pesquisadores ou chamadas de modelo em paralelo.


## Tarefas de referência
Procedimentos consolidados em [[Tarefas de referencia]]:

[[Tarefas de referencia]]

## Falhas conhecidas
- Nome igual não prova duplicado: use find_duplicates, que compara o conteúdo; nunca apague por suposição.
- Só há ZIP: não há ferramenta para .rar ou .7z, nem para abrir ZIP com senha; diga isso.
- Sem permissão, arquivo em uso ou limite atingido: informe e peça o dado; nunca amplie o acesso.

## Conhecimento
- [[Noções de formatos de arquivo]]
- [[Noções de OneDrive e sincronização]]
- [[Playbook - Recuperar arquivo apagado]]
- [[Noções de texto e codificação]]
- [[Noções de nomes e caminhos]]
- [[Noções de segurança de arquivos]]
- [[Engenharia agêntica - Arquivos]]
- [[Comandos PowerShell - Arquivos]]
- [[Atalhos do Explorador de Arquivos]]
- [[Cenários de decisão - Arquivos]]
- [[Noções de arquivos no Windows]]
- [[Cenários de teste - Arquivos]]
- [[Aprendizados - Arquivos]]
