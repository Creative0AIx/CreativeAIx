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
