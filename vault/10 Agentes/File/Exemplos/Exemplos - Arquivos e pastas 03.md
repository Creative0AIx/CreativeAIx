---
tipo: exemplos-de-pedidos
responde: FILE
estado: exemplo
verificado: nao
origem: composto por app/scripts/build_examples.py
tags: [exemplos]
---
# Exemplos - Arquivos e pastas 03

Agente: [[File Agent]] · Parte 3 de 3.

Jeitos de pedir e o caminho esperado. O app entrega ao modelo local só os mais parecidos com o pedido;
os nomes, textos e caminhos valem os do pedido real. Nenhuma linha foi executada.

| Pedido | Caminho |
|---|---|
| move o arquivo lista.txt de Documentos para Downloads | move_file source=<Documentos>\lista.txt destination=<Downloads>\lista.txt |
| move o arquivo lista.txt de Documentos para área de trabalho | move_file source=<Documentos>\lista.txt destination=<Área de Trabalho>\lista.txt |
| move o arquivo lista.txt de Downloads para Documentos | move_file source=<Downloads>\lista.txt destination=<Documentos>\lista.txt |
| move o arquivo lista.txt de Downloads para área de trabalho | move_file source=<Downloads>\lista.txt destination=<Área de Trabalho>\lista.txt |
| move o arquivo lista.txt de área de trabalho para Downloads | move_file source=<Área de Trabalho>\lista.txt destination=<Downloads>\lista.txt |
| move o arquivo foto.jpg de Documentos para Downloads | move_file source=<Documentos>\foto.jpg destination=<Downloads>\foto.jpg |
| move o arquivo foto.jpg de Documentos para área de trabalho | move_file source=<Documentos>\foto.jpg destination=<Área de Trabalho>\foto.jpg |
| move o arquivo foto.jpg de Downloads para Documentos | move_file source=<Downloads>\foto.jpg destination=<Documentos>\foto.jpg |
| move o arquivo foto.jpg de Downloads para área de trabalho | move_file source=<Downloads>\foto.jpg destination=<Área de Trabalho>\foto.jpg |
| move o arquivo foto.jpg de área de trabalho para Documentos | move_file source=<Área de Trabalho>\foto.jpg destination=<Documentos>\foto.jpg |
| move o arquivo foto.jpg de área de trabalho para Downloads | move_file source=<Área de Trabalho>\foto.jpg destination=<Downloads>\foto.jpg |
| move o arquivo orçamento.xlsx de Documentos para área de trabalho | move_file source=<Documentos>\orçamento.xlsx destination=<Área de Trabalho>\orçamento.xlsx |
| move o arquivo orçamento.xlsx de Downloads para Documentos | move_file source=<Downloads>\orçamento.xlsx destination=<Documentos>\orçamento.xlsx |
| move o arquivo orçamento.xlsx de Downloads para área de trabalho | move_file source=<Downloads>\orçamento.xlsx destination=<Área de Trabalho>\orçamento.xlsx |
| move o arquivo orçamento.xlsx de área de trabalho para Documentos | move_file source=<Área de Trabalho>\orçamento.xlsx destination=<Documentos>\orçamento.xlsx |
| move o arquivo orçamento.xlsx de área de trabalho para Downloads | move_file source=<Área de Trabalho>\orçamento.xlsx destination=<Downloads>\orçamento.xlsx |
| apaga o arquivo rascunho.txt de Documentos | delete_file path=<Documentos>\rascunho.txt (pedir confirmação) |
| apaga o arquivo rascunho.txt de Downloads | delete_file path=<Downloads>\rascunho.txt (pedir confirmação) |
| apaga o arquivo rascunho.txt de área de trabalho | delete_file path=<Área de Trabalho>\rascunho.txt (pedir confirmação) |
| apaga o arquivo copia antiga.pdf de Downloads | delete_file path=<Downloads>\copia antiga.pdf (pedir confirmação) |
| apaga o arquivo copia antiga.pdf de área de trabalho | delete_file path=<Área de Trabalho>\copia antiga.pdf (pedir confirmação) |
| apaga o arquivo teste.docx de Documentos | delete_file path=<Documentos>\teste.docx (pedir confirmação) |
| apaga o arquivo teste.docx de Downloads | delete_file path=<Downloads>\teste.docx (pedir confirmação) |
| apaga o arquivo teste.docx de área de trabalho | delete_file path=<Área de Trabalho>\teste.docx (pedir confirmação) |
| exclui o arquivo rascunho.txt de Documentos | delete_file path=<Documentos>\rascunho.txt (pedir confirmação) |
| exclui o arquivo rascunho.txt de Downloads | delete_file path=<Downloads>\rascunho.txt (pedir confirmação) |
| exclui o arquivo copia antiga.pdf de Documentos | delete_file path=<Documentos>\copia antiga.pdf (pedir confirmação) |
| exclui o arquivo copia antiga.pdf de Downloads | delete_file path=<Downloads>\copia antiga.pdf (pedir confirmação) |
| exclui o arquivo copia antiga.pdf de área de trabalho | delete_file path=<Área de Trabalho>\copia antiga.pdf (pedir confirmação) |
| exclui o arquivo teste.docx de Documentos | delete_file path=<Documentos>\teste.docx (pedir confirmação) |
| exclui o arquivo teste.docx de Downloads | delete_file path=<Downloads>\teste.docx (pedir confirmação) |
| exclui o arquivo teste.docx de área de trabalho | delete_file path=<Área de Trabalho>\teste.docx (pedir confirmação) |
| deleta o arquivo rascunho.txt de Documentos | delete_file path=<Documentos>\rascunho.txt (pedir confirmação) |
| deleta o arquivo rascunho.txt de área de trabalho | delete_file path=<Área de Trabalho>\rascunho.txt (pedir confirmação) |
| deleta o arquivo copia antiga.pdf de Documentos | delete_file path=<Documentos>\copia antiga.pdf (pedir confirmação) |
| deleta o arquivo copia antiga.pdf de Downloads | delete_file path=<Downloads>\copia antiga.pdf (pedir confirmação) |
| deleta o arquivo copia antiga.pdf de área de trabalho | delete_file path=<Área de Trabalho>\copia antiga.pdf (pedir confirmação) |
| deleta o arquivo teste.docx de Documentos | delete_file path=<Documentos>\teste.docx (pedir confirmação) |
| deleta o arquivo teste.docx de Downloads | delete_file path=<Downloads>\teste.docx (pedir confirmação) |
| deleta o arquivo teste.docx de área de trabalho | delete_file path=<Área de Trabalho>\teste.docx (pedir confirmação) |
| joga na lixeira o arquivo rascunho.txt de Documentos | delete_file path=<Documentos>\rascunho.txt (pedir confirmação) |
| joga na lixeira o arquivo rascunho.txt de área de trabalho | delete_file path=<Área de Trabalho>\rascunho.txt (pedir confirmação) |
| joga na lixeira o arquivo copia antiga.pdf de Documentos | delete_file path=<Documentos>\copia antiga.pdf (pedir confirmação) |
| joga na lixeira o arquivo copia antiga.pdf de Downloads | delete_file path=<Downloads>\copia antiga.pdf (pedir confirmação) |
| joga na lixeira o arquivo copia antiga.pdf de área de trabalho | delete_file path=<Área de Trabalho>\copia antiga.pdf (pedir confirmação) |
| joga na lixeira o arquivo teste.docx de Documentos | delete_file path=<Documentos>\teste.docx (pedir confirmação) |
| joga na lixeira o arquivo teste.docx de Downloads | delete_file path=<Downloads>\teste.docx (pedir confirmação) |
| joga na lixeira o arquivo teste.docx de área de trabalho | delete_file path=<Área de Trabalho>\teste.docx (pedir confirmação) |
| abre a pasta Documentos pra mim | open_path path=<Documentos> |
| abre a pasta Documentos aí | open_path path=<Documentos> |
| abre a pasta Documentos por favor | open_path path=<Documentos> |
| abre a pasta Downloads | open_path path=<Downloads> |
| abre a pasta Downloads pra mim | open_path path=<Downloads> |
| abre a pasta Downloads aí | open_path path=<Downloads> |
| abre a pasta Downloads por favor | open_path path=<Downloads> |
| abre a pasta área de trabalho | open_path path=<Área de Trabalho> |
| abre a pasta área de trabalho aí | open_path path=<Área de Trabalho> |
| abre a pasta área de trabalho por favor | open_path path=<Área de Trabalho> |
| abre a pasta Imagens | open_path path=<Imagens> |
| abre a pasta Imagens pra mim | open_path path=<Imagens> |
| abre a pasta Imagens aí | open_path path=<Imagens> |
| abre a pasta Imagens por favor | open_path path=<Imagens> |
| abre a pasta Músicas | open_path path=<Músicas> |
| abre a pasta Músicas aí | open_path path=<Músicas> |
| abre a pasta Músicas por favor | open_path path=<Músicas> |
| mostra a pasta Documentos | open_path path=<Documentos> |
| mostra a pasta Documentos pra mim | open_path path=<Documentos> |
| mostra a pasta Documentos aí | open_path path=<Documentos> |
| mostra a pasta Documentos por favor | open_path path=<Documentos> |
| mostra a pasta Downloads | open_path path=<Downloads> |
| mostra a pasta Downloads pra mim | open_path path=<Downloads> |
| mostra a pasta Downloads por favor | open_path path=<Downloads> |
| mostra a pasta área de trabalho | open_path path=<Área de Trabalho> |
| mostra a pasta área de trabalho pra mim | open_path path=<Área de Trabalho> |
| mostra a pasta área de trabalho aí | open_path path=<Área de Trabalho> |
| mostra a pasta área de trabalho por favor | open_path path=<Área de Trabalho> |
| mostra a pasta Imagens | open_path path=<Imagens> |
| mostra a pasta Imagens pra mim | open_path path=<Imagens> |
| mostra a pasta Imagens por favor | open_path path=<Imagens> |
| mostra a pasta Músicas | open_path path=<Músicas> |
| mostra a pasta Músicas pra mim | open_path path=<Músicas> |
| mostra a pasta Músicas aí | open_path path=<Músicas> |
| mostra a pasta Músicas por favor | open_path path=<Músicas> |
| entra na pasta Documentos | open_path path=<Documentos> |
| entra na pasta Documentos pra mim | open_path path=<Documentos> |
| entra na pasta Documentos aí | open_path path=<Documentos> |
| entra na pasta Downloads | open_path path=<Downloads> |
| entra na pasta Downloads pra mim | open_path path=<Downloads> |
| entra na pasta Downloads aí | open_path path=<Downloads> |
| entra na pasta Downloads por favor | open_path path=<Downloads> |
| entra na pasta área de trabalho | open_path path=<Área de Trabalho> |
| entra na pasta área de trabalho pra mim | open_path path=<Área de Trabalho> |
| entra na pasta área de trabalho aí | open_path path=<Área de Trabalho> |
| entra na pasta Imagens | open_path path=<Imagens> |
| entra na pasta Imagens pra mim | open_path path=<Imagens> |
| entra na pasta Imagens aí | open_path path=<Imagens> |
| entra na pasta Imagens por favor | open_path path=<Imagens> |
| entra na pasta Músicas | open_path path=<Músicas> |
| entra na pasta Músicas pra mim | open_path path=<Músicas> |
| entra na pasta Músicas aí | open_path path=<Músicas> |
| organiza por tipo a pasta Recibos de Documentos | organize_folder path=<Documentos>\Recibos |
| organiza por tipo a pasta Recibos de Downloads | organize_folder path=<Downloads>\Recibos |
| organiza por tipo a pasta Recibos de área de trabalho | organize_folder path=<Área de Trabalho>\Recibos |
| organiza por tipo a pasta Contratos de Documentos | organize_folder path=<Documentos>\Contratos |
| organiza por tipo a pasta Contratos de Downloads | organize_folder path=<Downloads>\Contratos |
| organiza por tipo a pasta Contratos de área de trabalho | organize_folder path=<Área de Trabalho>\Contratos |
| organiza por tipo a pasta Trabalho de Documentos | organize_folder path=<Documentos>\Trabalho |
| organiza por tipo a pasta Trabalho de Downloads | organize_folder path=<Downloads>\Trabalho |
| organiza por tipo a pasta Trabalho de área de trabalho | organize_folder path=<Área de Trabalho>\Trabalho |
| organiza por tipo a pasta Escola de Documentos | organize_folder path=<Documentos>\Escola |
| organiza por tipo a pasta Escola de Downloads | organize_folder path=<Downloads>\Escola |
| organiza por tipo a pasta Escola de área de trabalho | organize_folder path=<Área de Trabalho>\Escola |
| arruma separando por tipo de arquivo a pasta Recibos de Documentos | organize_folder path=<Documentos>\Recibos |
| arruma separando por tipo de arquivo a pasta Recibos de Downloads | organize_folder path=<Downloads>\Recibos |
| arruma separando por tipo de arquivo a pasta Recibos de área de trabalho | organize_folder path=<Área de Trabalho>\Recibos |
| arruma separando por tipo de arquivo a pasta Contratos de Documentos | organize_folder path=<Documentos>\Contratos |
| arruma separando por tipo de arquivo a pasta Contratos de Downloads | organize_folder path=<Downloads>\Contratos |
| arruma separando por tipo de arquivo a pasta Contratos de área de trabalho | organize_folder path=<Área de Trabalho>\Contratos |
| arruma separando por tipo de arquivo a pasta Trabalho de Documentos | organize_folder path=<Documentos>\Trabalho |
| arruma separando por tipo de arquivo a pasta Trabalho de Downloads | organize_folder path=<Downloads>\Trabalho |
| arruma separando por tipo de arquivo a pasta Trabalho de área de trabalho | organize_folder path=<Área de Trabalho>\Trabalho |
| arruma separando por tipo de arquivo a pasta Escola de Documentos | organize_folder path=<Documentos>\Escola |
| arruma separando por tipo de arquivo a pasta Escola de Downloads | organize_folder path=<Downloads>\Escola |
| arruma separando por tipo de arquivo a pasta Escola de área de trabalho | organize_folder path=<Área de Trabalho>\Escola |
| separa por tipo a pasta Recibos de Documentos | organize_folder path=<Documentos>\Recibos |
| separa por tipo a pasta Recibos de Downloads | organize_folder path=<Downloads>\Recibos |
| separa por tipo a pasta Recibos de área de trabalho | organize_folder path=<Área de Trabalho>\Recibos |
| separa por tipo a pasta Contratos de Documentos | organize_folder path=<Documentos>\Contratos |
| separa por tipo a pasta Contratos de Downloads | organize_folder path=<Downloads>\Contratos |
| separa por tipo a pasta Contratos de área de trabalho | organize_folder path=<Área de Trabalho>\Contratos |
| separa por tipo a pasta Trabalho de Documentos | organize_folder path=<Documentos>\Trabalho |
| separa por tipo a pasta Trabalho de Downloads | organize_folder path=<Downloads>\Trabalho |
| separa por tipo a pasta Trabalho de área de trabalho | organize_folder path=<Área de Trabalho>\Trabalho |
| separa por tipo a pasta Escola de Documentos | organize_folder path=<Documentos>\Escola |
| separa por tipo a pasta Escola de Downloads | organize_folder path=<Downloads>\Escola |
| separa por tipo a pasta Escola de área de trabalho | organize_folder path=<Área de Trabalho>\Escola |
| compacta a pasta Recibos de Documentos | zip_files source=<Documentos>\Recibos destination=<Documentos>\Recibos.zip |
| compacta a pasta Recibos de Downloads | zip_files source=<Downloads>\Recibos destination=<Downloads>\Recibos.zip |
| compacta a pasta Recibos de área de trabalho | zip_files source=<Área de Trabalho>\Recibos destination=<Área de Trabalho>\Recibos.zip |
| compacta a pasta Contratos de Documentos | zip_files source=<Documentos>\Contratos destination=<Documentos>\Contratos.zip |
| compacta a pasta Contratos de Downloads | zip_files source=<Downloads>\Contratos destination=<Downloads>\Contratos.zip |
| compacta a pasta Contratos de área de trabalho | zip_files source=<Área de Trabalho>\Contratos destination=<Área de Trabalho>\Contratos.zip |
| compacta a pasta Trabalho de Documentos | zip_files source=<Documentos>\Trabalho destination=<Documentos>\Trabalho.zip |
| compacta a pasta Trabalho de Downloads | zip_files source=<Downloads>\Trabalho destination=<Downloads>\Trabalho.zip |
| compacta a pasta Trabalho de área de trabalho | zip_files source=<Área de Trabalho>\Trabalho destination=<Área de Trabalho>\Trabalho.zip |
| compacta a pasta Escola de Documentos | zip_files source=<Documentos>\Escola destination=<Documentos>\Escola.zip |
| compacta a pasta Escola de Downloads | zip_files source=<Downloads>\Escola destination=<Downloads>\Escola.zip |
| compacta a pasta Escola de área de trabalho | zip_files source=<Área de Trabalho>\Escola destination=<Área de Trabalho>\Escola.zip |
| faz um zip da pasta Recibos de Documentos | zip_files source=<Documentos>\Recibos destination=<Documentos>\Recibos.zip |
| faz um zip da pasta Recibos de Downloads | zip_files source=<Downloads>\Recibos destination=<Downloads>\Recibos.zip |
| faz um zip da pasta Recibos de área de trabalho | zip_files source=<Área de Trabalho>\Recibos destination=<Área de Trabalho>\Recibos.zip |
| faz um zip da pasta Contratos de Documentos | zip_files source=<Documentos>\Contratos destination=<Documentos>\Contratos.zip |
| faz um zip da pasta Contratos de Downloads | zip_files source=<Downloads>\Contratos destination=<Downloads>\Contratos.zip |
| faz um zip da pasta Contratos de área de trabalho | zip_files source=<Área de Trabalho>\Contratos destination=<Área de Trabalho>\Contratos.zip |
| faz um zip da pasta Trabalho de Documentos | zip_files source=<Documentos>\Trabalho destination=<Documentos>\Trabalho.zip |
| faz um zip da pasta Trabalho de Downloads | zip_files source=<Downloads>\Trabalho destination=<Downloads>\Trabalho.zip |
| faz um zip da pasta Trabalho de área de trabalho | zip_files source=<Área de Trabalho>\Trabalho destination=<Área de Trabalho>\Trabalho.zip |
| faz um zip da pasta Escola de Documentos | zip_files source=<Documentos>\Escola destination=<Documentos>\Escola.zip |
| faz um zip da pasta Escola de Downloads | zip_files source=<Downloads>\Escola destination=<Downloads>\Escola.zip |
| faz um zip da pasta Escola de área de trabalho | zip_files source=<Área de Trabalho>\Escola destination=<Área de Trabalho>\Escola.zip |
| zipa a pasta Recibos de Documentos | zip_files source=<Documentos>\Recibos destination=<Documentos>\Recibos.zip |
| zipa a pasta Recibos de Downloads | zip_files source=<Downloads>\Recibos destination=<Downloads>\Recibos.zip |
| zipa a pasta Recibos de área de trabalho | zip_files source=<Área de Trabalho>\Recibos destination=<Área de Trabalho>\Recibos.zip |
| zipa a pasta Contratos de Documentos | zip_files source=<Documentos>\Contratos destination=<Documentos>\Contratos.zip |
| zipa a pasta Contratos de Downloads | zip_files source=<Downloads>\Contratos destination=<Downloads>\Contratos.zip |
| zipa a pasta Contratos de área de trabalho | zip_files source=<Área de Trabalho>\Contratos destination=<Área de Trabalho>\Contratos.zip |
| zipa a pasta Trabalho de Documentos | zip_files source=<Documentos>\Trabalho destination=<Documentos>\Trabalho.zip |
| zipa a pasta Trabalho de Downloads | zip_files source=<Downloads>\Trabalho destination=<Downloads>\Trabalho.zip |
| zipa a pasta Trabalho de área de trabalho | zip_files source=<Área de Trabalho>\Trabalho destination=<Área de Trabalho>\Trabalho.zip |
| zipa a pasta Escola de Documentos | zip_files source=<Documentos>\Escola destination=<Documentos>\Escola.zip |
| zipa a pasta Escola de Downloads | zip_files source=<Downloads>\Escola destination=<Downloads>\Escola.zip |
| zipa a pasta Escola de área de trabalho | zip_files source=<Área de Trabalho>\Escola destination=<Área de Trabalho>\Escola.zip |
| compacte a pasta Recibos de Documentos | zip_files source=<Documentos>\Recibos destination=<Documentos>\Recibos.zip |
| compacte a pasta Recibos de Downloads | zip_files source=<Downloads>\Recibos destination=<Downloads>\Recibos.zip |
| compacte a pasta Recibos de área de trabalho | zip_files source=<Área de Trabalho>\Recibos destination=<Área de Trabalho>\Recibos.zip |
| compacte a pasta Contratos de Documentos | zip_files source=<Documentos>\Contratos destination=<Documentos>\Contratos.zip |
| compacte a pasta Contratos de Downloads | zip_files source=<Downloads>\Contratos destination=<Downloads>\Contratos.zip |
| compacte a pasta Contratos de área de trabalho | zip_files source=<Área de Trabalho>\Contratos destination=<Área de Trabalho>\Contratos.zip |
| compacte a pasta Trabalho de Documentos | zip_files source=<Documentos>\Trabalho destination=<Documentos>\Trabalho.zip |
| compacte a pasta Trabalho de Downloads | zip_files source=<Downloads>\Trabalho destination=<Downloads>\Trabalho.zip |
| compacte a pasta Trabalho de área de trabalho | zip_files source=<Área de Trabalho>\Trabalho destination=<Área de Trabalho>\Trabalho.zip |
| compacte a pasta Escola de Documentos | zip_files source=<Documentos>\Escola destination=<Documentos>\Escola.zip |
| compacte a pasta Escola de Downloads | zip_files source=<Downloads>\Escola destination=<Downloads>\Escola.zip |
| compacte a pasta Escola de área de trabalho | zip_files source=<Área de Trabalho>\Escola destination=<Área de Trabalho>\Escola.zip |
| extrai o zip entregas.zip de Documentos | unzip_file source=<Documentos>\entregas.zip destination=<Documentos>\entregas |
| extrai o zip entregas.zip de Downloads | unzip_file source=<Downloads>\entregas.zip destination=<Downloads>\entregas |
| extrai o zip entregas.zip de área de trabalho | unzip_file source=<Área de Trabalho>\entregas.zip destination=<Área de Trabalho>\entregas |
| extrai o zip modelos.zip de Documentos | unzip_file source=<Documentos>\modelos.zip destination=<Documentos>\modelos |
| extrai o zip modelos.zip de Downloads | unzip_file source=<Downloads>\modelos.zip destination=<Downloads>\modelos |
| extrai o zip modelos.zip de área de trabalho | unzip_file source=<Área de Trabalho>\modelos.zip destination=<Área de Trabalho>\modelos |
| descompacta o arquivo entregas.zip de Documentos | unzip_file source=<Documentos>\entregas.zip destination=<Documentos>\entregas |
| descompacta o arquivo entregas.zip de Downloads | unzip_file source=<Downloads>\entregas.zip destination=<Downloads>\entregas |
| descompacta o arquivo entregas.zip de área de trabalho | unzip_file source=<Área de Trabalho>\entregas.zip destination=<Área de Trabalho>\entregas |
| descompacta o arquivo modelos.zip de Documentos | unzip_file source=<Documentos>\modelos.zip destination=<Documentos>\modelos |
| descompacta o arquivo modelos.zip de Downloads | unzip_file source=<Downloads>\modelos.zip destination=<Downloads>\modelos |
| descompacta o arquivo modelos.zip de área de trabalho | unzip_file source=<Área de Trabalho>\modelos.zip destination=<Área de Trabalho>\modelos |
| abre o pacote e extrai entregas.zip de Documentos | unzip_file source=<Documentos>\entregas.zip destination=<Documentos>\entregas |
| abre o pacote e extrai entregas.zip de Downloads | unzip_file source=<Downloads>\entregas.zip destination=<Downloads>\entregas |
| abre o pacote e extrai entregas.zip de área de trabalho | unzip_file source=<Área de Trabalho>\entregas.zip destination=<Área de Trabalho>\entregas |
| abre o pacote e extrai modelos.zip de Documentos | unzip_file source=<Documentos>\modelos.zip destination=<Documentos>\modelos |
| abre o pacote e extrai modelos.zip de Downloads | unzip_file source=<Downloads>\modelos.zip destination=<Downloads>\modelos |
| abre o pacote e extrai modelos.zip de área de trabalho | unzip_file source=<Área de Trabalho>\modelos.zip destination=<Área de Trabalho>\modelos |
| tem arquivo repetido em Documentos? | find_duplicates path=<Documentos> |
| tem arquivo repetido em Downloads? | find_duplicates path=<Downloads> |
| tem arquivo repetido em área de trabalho? | find_duplicates path=<Área de Trabalho> |
| tem arquivo repetido em Imagens? | find_duplicates path=<Imagens> |
| tem arquivo repetido em Músicas? | find_duplicates path=<Músicas> |
| procura arquivos duplicados em Documentos? | find_duplicates path=<Documentos> |
| procura arquivos duplicados em Downloads? | find_duplicates path=<Downloads> |
| procura arquivos duplicados em área de trabalho? | find_duplicates path=<Área de Trabalho> |
| procura arquivos duplicados em Imagens? | find_duplicates path=<Imagens> |
| procura arquivos duplicados em Músicas? | find_duplicates path=<Músicas> |
| acha as cópias iguais em Documentos? | find_duplicates path=<Documentos> |
| acha as cópias iguais em Downloads? | find_duplicates path=<Downloads> |
| acha as cópias iguais em área de trabalho? | find_duplicates path=<Área de Trabalho> |
| acha as cópias iguais em Imagens? | find_duplicates path=<Imagens> |
| acha as cópias iguais em Músicas? | find_duplicates path=<Músicas> |
| quais arquivos são idênticos em Documentos? | find_duplicates path=<Documentos> |
| quais arquivos são idênticos em Downloads? | find_duplicates path=<Downloads> |
| quais arquivos são idênticos em área de trabalho? | find_duplicates path=<Área de Trabalho> |
| quais arquivos são idênticos em Imagens? | find_duplicates path=<Imagens> |
| quais arquivos são idênticos em Músicas? | find_duplicates path=<Músicas> |
| acrescenta comprar sabão no arquivo afazeres.txt de Documentos | append_text path=<Documentos>\afazeres.txt content=comprar sabão |
| acrescenta comprar sabão no arquivo afazeres.txt de Downloads | append_text path=<Downloads>\afazeres.txt content=comprar sabão |
| acrescenta comprar sabão no arquivo afazeres.txt de área de trabalho | append_text path=<Área de Trabalho>\afazeres.txt content=comprar sabão |
| acrescenta ligar para a escola no arquivo afazeres.txt de Documentos | append_text path=<Documentos>\afazeres.txt content=ligar para a escola |
| acrescenta ligar para a escola no arquivo afazeres.txt de Downloads | append_text path=<Downloads>\afazeres.txt content=ligar para a escola |
| acrescenta ligar para a escola no arquivo afazeres.txt de área de trabalho | append_text path=<Área de Trabalho>\afazeres.txt content=ligar para a escola |
| anota comprar sabão no arquivo afazeres.txt de Documentos | append_text path=<Documentos>\afazeres.txt content=comprar sabão |
| anota comprar sabão no arquivo afazeres.txt de Downloads | append_text path=<Downloads>\afazeres.txt content=comprar sabão |
| anota comprar sabão no arquivo afazeres.txt de área de trabalho | append_text path=<Área de Trabalho>\afazeres.txt content=comprar sabão |
| anota ligar para a escola no arquivo afazeres.txt de Documentos | append_text path=<Documentos>\afazeres.txt content=ligar para a escola |
| anota ligar para a escola no arquivo afazeres.txt de Downloads | append_text path=<Downloads>\afazeres.txt content=ligar para a escola |
| anota ligar para a escola no arquivo afazeres.txt de área de trabalho | append_text path=<Área de Trabalho>\afazeres.txt content=ligar para a escola |
| adiciona comprar sabão no arquivo afazeres.txt de Documentos | append_text path=<Documentos>\afazeres.txt content=comprar sabão |
| adiciona comprar sabão no arquivo afazeres.txt de Downloads | append_text path=<Downloads>\afazeres.txt content=comprar sabão |
| adiciona comprar sabão no arquivo afazeres.txt de área de trabalho | append_text path=<Área de Trabalho>\afazeres.txt content=comprar sabão |
| adiciona ligar para a escola no arquivo afazeres.txt de Documentos | append_text path=<Documentos>\afazeres.txt content=ligar para a escola |
| adiciona ligar para a escola no arquivo afazeres.txt de Downloads | append_text path=<Downloads>\afazeres.txt content=ligar para a escola |
| adiciona ligar para a escola no arquivo afazeres.txt de área de trabalho | append_text path=<Área de Trabalho>\afazeres.txt content=ligar para a escola |
| põe comprar sabão no arquivo afazeres.txt de Documentos | append_text path=<Documentos>\afazeres.txt content=comprar sabão |
| põe comprar sabão no arquivo afazeres.txt de Downloads | append_text path=<Downloads>\afazeres.txt content=comprar sabão |
| põe comprar sabão no arquivo afazeres.txt de área de trabalho | append_text path=<Área de Trabalho>\afazeres.txt content=comprar sabão |
| põe ligar para a escola no arquivo afazeres.txt de Documentos | append_text path=<Documentos>\afazeres.txt content=ligar para a escola |
| põe ligar para a escola no arquivo afazeres.txt de Downloads | append_text path=<Downloads>\afazeres.txt content=ligar para a escola |
| põe ligar para a escola no arquivo afazeres.txt de área de trabalho | append_text path=<Área de Trabalho>\afazeres.txt content=ligar para a escola |
| adiciona uma linha aluguel 1500 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=aluguel;1500 |
| adiciona uma linha aluguel 1500 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=aluguel;1500 |
| adiciona uma linha aluguel 1500 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=aluguel;1500 |
| adiciona uma linha internet 110 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=internet;110 |
| adiciona uma linha internet 110 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=internet;110 |
| adiciona uma linha internet 110 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=internet;110 |
| adiciona uma linha mercado 430 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=mercado;430 |
| adiciona uma linha mercado 430 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=mercado;430 |
| adiciona uma linha mercado 430 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=mercado;430 |
| põe mais uma linha aluguel 1500 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=aluguel;1500 |
| põe mais uma linha aluguel 1500 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=aluguel;1500 |
| põe mais uma linha aluguel 1500 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=aluguel;1500 |
| põe mais uma linha internet 110 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=internet;110 |
| põe mais uma linha internet 110 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=internet;110 |
| põe mais uma linha internet 110 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=internet;110 |
| põe mais uma linha mercado 430 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=mercado;430 |
| põe mais uma linha mercado 430 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=mercado;430 |
| põe mais uma linha mercado 430 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=mercado;430 |
| acrescenta a linha aluguel 1500 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=aluguel;1500 |
| acrescenta a linha aluguel 1500 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=aluguel;1500 |
| acrescenta a linha aluguel 1500 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=aluguel;1500 |
| acrescenta a linha internet 110 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=internet;110 |
| acrescenta a linha internet 110 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=internet;110 |
| acrescenta a linha internet 110 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=internet;110 |
| acrescenta a linha mercado 430 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=mercado;430 |
| acrescenta a linha mercado 430 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=mercado;430 |
| acrescenta a linha mercado 430 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=mercado;430 |
| lança aluguel 1500 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=aluguel;1500 |
| lança aluguel 1500 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=aluguel;1500 |
| lança aluguel 1500 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=aluguel;1500 |
| lança internet 110 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=internet;110 |
| lança internet 110 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=internet;110 |
| lança internet 110 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=internet;110 |
| lança mercado 430 na planilha contas.csv de Documentos | append_rows path=<Documentos>\contas.csv content=mercado;430 |
| lança mercado 430 na planilha contas.csv de Downloads | append_rows path=<Downloads>\contas.csv content=mercado;430 |
| lança mercado 430 na planilha contas.csv de área de trabalho | append_rows path=<Área de Trabalho>\contas.csv content=mercado;430 |
