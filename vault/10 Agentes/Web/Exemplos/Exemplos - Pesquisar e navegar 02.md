---
tipo: exemplos-de-pedidos
responde: WEB
estado: exemplo
verificado: nao
origem: composto por app/scripts/build_examples.py
tags: [exemplos]
---
# Exemplos - Pesquisar e navegar 02

Agente: [[Web Agent]] · Parte 2 de 2.

Jeitos de pedir e o caminho esperado. O app entrega ao modelo local só os mais parecidos com o pedido;
os nomes, textos e caminhos valem os do pedido real. Nenhuma linha foi executada.

| Pedido | Caminho |
|---|---|
| joga no google notícias de tecnologia pra mim | web_goto url=https://www.google.com/search?q=not%C3%ADcias+de+tecnologia |
| joga no google hotel em Gramado no google | web_goto url=https://www.google.com/search?q=hotel+em+Gramado |
| joga no google hotel em Gramado na internet | web_goto url=https://www.google.com/search?q=hotel+em+Gramado |
| joga no google manual da impressora | web_goto url=https://www.google.com/search?q=manual+da+impressora |
| joga no google manual da impressora no google | web_goto url=https://www.google.com/search?q=manual+da+impressora |
| joga no google manual da impressora pra mim | web_goto url=https://www.google.com/search?q=manual+da+impressora |
| quanto custa uma cadeira gamer? | browser_task goal=pesquisar preço de uma cadeira gamer |
| quanto custa um fone bluetooth? | browser_task goal=pesquisar preço de um fone bluetooth |
| quanto custa um ventilador? | browser_task goal=pesquisar preço de um ventilador |
| quanto custa uma geladeira? | browser_task goal=pesquisar preço de uma geladeira |
| quanto custa um aspirador? | browser_task goal=pesquisar preço de um aspirador |
| qual o preço de uma cadeira gamer? | browser_task goal=pesquisar preço de uma cadeira gamer |
| qual o preço de um monitor 24 polegadas? | browser_task goal=pesquisar preço de um monitor 24 polegadas |
| qual o preço de um ventilador? | browser_task goal=pesquisar preço de um ventilador |
| qual o preço de um teclado mecânico? | browser_task goal=pesquisar preço de um teclado mecânico |
| qual o preço de um aspirador? | browser_task goal=pesquisar preço de um aspirador |
| me acha o menor preço de um fone bluetooth? | browser_task goal=pesquisar preço de um fone bluetooth |
| me acha o menor preço de um monitor 24 polegadas? | browser_task goal=pesquisar preço de um monitor 24 polegadas |
| me acha o menor preço de uma geladeira? | browser_task goal=pesquisar preço de uma geladeira |
| me acha o menor preço de um teclado mecânico? | browser_task goal=pesquisar preço de um teclado mecânico |
| toca música para estudar | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| toca música para estudar aí | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| toca música para estudar no youtube | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| toca aula de violão | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| toca aula de violão aí | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| toca aula de violão no youtube | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| toca receita de lasanha | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| toca receita de lasanha aí | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| toca receita de lasanha no youtube | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| toca documentário do oceano | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| toca documentário do oceano aí | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| toca documentário do oceano no youtube | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| toca treino em casa | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| toca treino em casa aí | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| toca treino em casa no youtube | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| toca tutorial de excel | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| toca tutorial de excel aí | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| toca tutorial de excel no youtube | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| toca trailer do filme novo | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| toca trailer do filme novo aí | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| toca trailer do filme novo no youtube | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| procura no youtube música para estudar | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| procura no youtube música para estudar aí | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| procura no youtube aula de violão | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| procura no youtube aula de violão aí | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| procura no youtube receita de lasanha | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| procura no youtube receita de lasanha aí | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| procura no youtube documentário do oceano | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| procura no youtube documentário do oceano aí | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| procura no youtube treino em casa | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| procura no youtube treino em casa aí | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| procura no youtube tutorial de excel | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| procura no youtube tutorial de excel aí | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| procura no youtube trailer do filme novo | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| procura no youtube trailer do filme novo aí | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| abre no youtube música para estudar | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| abre no youtube música para estudar aí | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| abre no youtube aula de violão | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| abre no youtube aula de violão aí | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| abre no youtube receita de lasanha | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| abre no youtube receita de lasanha aí | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| abre no youtube documentário do oceano | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| abre no youtube documentário do oceano aí | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| abre no youtube treino em casa | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| abre no youtube treino em casa aí | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| abre no youtube tutorial de excel | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| abre no youtube tutorial de excel aí | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| abre no youtube trailer do filme novo | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| abre no youtube trailer do filme novo aí | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| quero ver vídeo de música para estudar | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| quero ver vídeo de música para estudar aí | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| quero ver vídeo de música para estudar no youtube | web_goto url=https://www.youtube.com/results?search_query=m%C3%BAsica+para+estudar |
| quero ver vídeo de aula de violão | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| quero ver vídeo de aula de violão aí | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| quero ver vídeo de aula de violão no youtube | web_goto url=https://www.youtube.com/results?search_query=aula+de+viol%C3%A3o |
| quero ver vídeo de receita de lasanha | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| quero ver vídeo de receita de lasanha aí | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| quero ver vídeo de receita de lasanha no youtube | web_goto url=https://www.youtube.com/results?search_query=receita+de+lasanha |
| quero ver vídeo de documentário do oceano | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| quero ver vídeo de documentário do oceano aí | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| quero ver vídeo de documentário do oceano no youtube | web_goto url=https://www.youtube.com/results?search_query=document%C3%A1rio+do+oceano |
| quero ver vídeo de treino em casa | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| quero ver vídeo de treino em casa aí | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| quero ver vídeo de treino em casa no youtube | web_goto url=https://www.youtube.com/results?search_query=treino+em+casa |
| quero ver vídeo de tutorial de excel | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| quero ver vídeo de tutorial de excel aí | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| quero ver vídeo de tutorial de excel no youtube | web_goto url=https://www.youtube.com/results?search_query=tutorial+de+excel |
| quero ver vídeo de trailer do filme novo | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| quero ver vídeo de trailer do filme novo aí | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| quero ver vídeo de trailer do filme novo no youtube | web_goto url=https://www.youtube.com/results?search_query=trailer+do+filme+novo |
| abre o site do Google | web_goto url=https://google.com |
| abre o site do Google pra mim | web_goto url=https://google.com |
| abre o site do Google aí | web_goto url=https://google.com |
| abre o site do Google por favor | web_goto url=https://google.com |
| abre a Wikipédia | web_goto url=https://pt.wikipedia.org |
| abre a Wikipédia aí | web_goto url=https://pt.wikipedia.org |
| abre a Wikipédia por favor | web_goto url=https://pt.wikipedia.org |
| abre o Gmail | web_goto url=https://mail.google.com |
| abre o Gmail pra mim | web_goto url=https://mail.google.com |
| abre o Gmail aí | web_goto url=https://mail.google.com |
| abre o YouTube | web_goto url=https://youtube.com |
| abre o YouTube pra mim | web_goto url=https://youtube.com |
| abre o YouTube aí | web_goto url=https://youtube.com |
| abre o YouTube por favor | web_goto url=https://youtube.com |
| abre o site da Receita Federal | web_goto url=https://gov.br/receitafederal |
| abre o site da Receita Federal aí | web_goto url=https://gov.br/receitafederal |
| abre o site da Receita Federal por favor | web_goto url=https://gov.br/receitafederal |
| abre o Mercado Livre | web_goto url=https://mercadolivre.com.br |
| abre o Mercado Livre pra mim | web_goto url=https://mercadolivre.com.br |
| abre o Mercado Livre aí | web_goto url=https://mercadolivre.com.br |
| abre o GitHub | web_goto url=https://github.com |
| abre o GitHub pra mim | web_goto url=https://github.com |
| abre o GitHub aí | web_goto url=https://github.com |
| abre o GitHub por favor | web_goto url=https://github.com |
| abre o LinkedIn | web_goto url=https://linkedin.com |
| abre o LinkedIn aí | web_goto url=https://linkedin.com |
| abre o LinkedIn por favor | web_goto url=https://linkedin.com |
| abre o site do G1 | web_goto url=https://g1.globo.com |
| abre o site do G1 pra mim | web_goto url=https://g1.globo.com |
| abre o site do G1 aí | web_goto url=https://g1.globo.com |
| abre o Google Drive | web_goto url=https://drive.google.com |
| abre o Google Drive pra mim | web_goto url=https://drive.google.com |
| abre o Google Drive aí | web_goto url=https://drive.google.com |
| abre o Google Drive por favor | web_goto url=https://drive.google.com |
| abre o Netflix | web_goto url=https://netflix.com |
| abre o Netflix aí | web_goto url=https://netflix.com |
| abre o Netflix por favor | web_goto url=https://netflix.com |
| abre o site dos Correios | web_goto url=https://correios.com.br |
| abre o site dos Correios pra mim | web_goto url=https://correios.com.br |
| abre o site dos Correios aí | web_goto url=https://correios.com.br |
| entra em o site do Google | web_goto url=https://google.com |
| entra em o site do Google pra mim | web_goto url=https://google.com |
| entra em o site do Google aí | web_goto url=https://google.com |
| entra em o site do Google por favor | web_goto url=https://google.com |
| entra em a Wikipédia | web_goto url=https://pt.wikipedia.org |
| entra em a Wikipédia aí | web_goto url=https://pt.wikipedia.org |
| entra em a Wikipédia por favor | web_goto url=https://pt.wikipedia.org |
| entra em o Gmail | web_goto url=https://mail.google.com |
| entra em o Gmail pra mim | web_goto url=https://mail.google.com |
| entra em o Gmail aí | web_goto url=https://mail.google.com |
| entra em o YouTube | web_goto url=https://youtube.com |
| entra em o YouTube pra mim | web_goto url=https://youtube.com |
| entra em o YouTube aí | web_goto url=https://youtube.com |
| entra em o YouTube por favor | web_goto url=https://youtube.com |
| entra em o site da Receita Federal | web_goto url=https://gov.br/receitafederal |
| entra em o site da Receita Federal aí | web_goto url=https://gov.br/receitafederal |
| entra em o site da Receita Federal por favor | web_goto url=https://gov.br/receitafederal |
| entra em o Mercado Livre | web_goto url=https://mercadolivre.com.br |
| entra em o Mercado Livre pra mim | web_goto url=https://mercadolivre.com.br |
| entra em o Mercado Livre aí | web_goto url=https://mercadolivre.com.br |
| entra em o GitHub | web_goto url=https://github.com |
| entra em o GitHub pra mim | web_goto url=https://github.com |
| entra em o GitHub aí | web_goto url=https://github.com |
| entra em o GitHub por favor | web_goto url=https://github.com |
| entra em o LinkedIn | web_goto url=https://linkedin.com |
| entra em o LinkedIn aí | web_goto url=https://linkedin.com |
| entra em o LinkedIn por favor | web_goto url=https://linkedin.com |
| entra em o site do G1 | web_goto url=https://g1.globo.com |
| entra em o site do G1 pra mim | web_goto url=https://g1.globo.com |
| entra em o site do G1 aí | web_goto url=https://g1.globo.com |
| entra em o Google Drive | web_goto url=https://drive.google.com |
| entra em o Google Drive pra mim | web_goto url=https://drive.google.com |
| entra em o Google Drive aí | web_goto url=https://drive.google.com |
| entra em o Google Drive por favor | web_goto url=https://drive.google.com |
| entra em o Netflix | web_goto url=https://netflix.com |
| entra em o Netflix aí | web_goto url=https://netflix.com |
| entra em o Netflix por favor | web_goto url=https://netflix.com |
| entra em o site dos Correios | web_goto url=https://correios.com.br |
| entra em o site dos Correios pra mim | web_goto url=https://correios.com.br |
| entra em o site dos Correios aí | web_goto url=https://correios.com.br |
| vai para o site do Google | web_goto url=https://google.com |
| vai para o site do Google pra mim | web_goto url=https://google.com |
| vai para o site do Google aí | web_goto url=https://google.com |
| vai para o site do Google por favor | web_goto url=https://google.com |
| vai para a Wikipédia | web_goto url=https://pt.wikipedia.org |
| vai para a Wikipédia aí | web_goto url=https://pt.wikipedia.org |
| vai para a Wikipédia por favor | web_goto url=https://pt.wikipedia.org |
| vai para o Gmail | web_goto url=https://mail.google.com |
| vai para o Gmail pra mim | web_goto url=https://mail.google.com |
| vai para o Gmail aí | web_goto url=https://mail.google.com |
| vai para o YouTube | web_goto url=https://youtube.com |
| vai para o YouTube pra mim | web_goto url=https://youtube.com |
| vai para o YouTube aí | web_goto url=https://youtube.com |
| vai para o YouTube por favor | web_goto url=https://youtube.com |
| vai para o site da Receita Federal | web_goto url=https://gov.br/receitafederal |
| vai para o site da Receita Federal aí | web_goto url=https://gov.br/receitafederal |
| vai para o site da Receita Federal por favor | web_goto url=https://gov.br/receitafederal |
| vai para o Mercado Livre | web_goto url=https://mercadolivre.com.br |
| vai para o Mercado Livre pra mim | web_goto url=https://mercadolivre.com.br |
| vai para o Mercado Livre aí | web_goto url=https://mercadolivre.com.br |
| vai para o GitHub | web_goto url=https://github.com |
| vai para o GitHub pra mim | web_goto url=https://github.com |
| vai para o GitHub aí | web_goto url=https://github.com |
| vai para o GitHub por favor | web_goto url=https://github.com |
| vai para o LinkedIn | web_goto url=https://linkedin.com |
| vai para o LinkedIn aí | web_goto url=https://linkedin.com |
| vai para o LinkedIn por favor | web_goto url=https://linkedin.com |
| vai para o site do G1 | web_goto url=https://g1.globo.com |
| vai para o site do G1 pra mim | web_goto url=https://g1.globo.com |
| vai para o site do G1 aí | web_goto url=https://g1.globo.com |
| vai para o Google Drive | web_goto url=https://drive.google.com |
| vai para o Google Drive pra mim | web_goto url=https://drive.google.com |
| vai para o Google Drive aí | web_goto url=https://drive.google.com |
| vai para o Google Drive por favor | web_goto url=https://drive.google.com |
| vai para o Netflix | web_goto url=https://netflix.com |
| vai para o Netflix aí | web_goto url=https://netflix.com |
| vai para o Netflix por favor | web_goto url=https://netflix.com |
| vai para o site dos Correios | web_goto url=https://correios.com.br |
| vai para o site dos Correios pra mim | web_goto url=https://correios.com.br |
| vai para o site dos Correios aí | web_goto url=https://correios.com.br |
| acessa o site do Google | web_goto url=https://google.com |
| acessa o site do Google pra mim | web_goto url=https://google.com |
| acessa o site do Google aí | web_goto url=https://google.com |
| acessa o site do Google por favor | web_goto url=https://google.com |
| acessa a Wikipédia | web_goto url=https://pt.wikipedia.org |
| acessa a Wikipédia aí | web_goto url=https://pt.wikipedia.org |
| acessa a Wikipédia por favor | web_goto url=https://pt.wikipedia.org |
| acessa o Gmail | web_goto url=https://mail.google.com |
| acessa o Gmail pra mim | web_goto url=https://mail.google.com |
| acessa o Gmail aí | web_goto url=https://mail.google.com |
| acessa o YouTube | web_goto url=https://youtube.com |
| acessa o YouTube pra mim | web_goto url=https://youtube.com |
| acessa o YouTube aí | web_goto url=https://youtube.com |
| acessa o YouTube por favor | web_goto url=https://youtube.com |
| acessa o site da Receita Federal | web_goto url=https://gov.br/receitafederal |
| acessa o site da Receita Federal aí | web_goto url=https://gov.br/receitafederal |
| acessa o site da Receita Federal por favor | web_goto url=https://gov.br/receitafederal |
| acessa o Mercado Livre | web_goto url=https://mercadolivre.com.br |
| acessa o Mercado Livre pra mim | web_goto url=https://mercadolivre.com.br |
| acessa o Mercado Livre aí | web_goto url=https://mercadolivre.com.br |
| acessa o GitHub | web_goto url=https://github.com |
| acessa o GitHub pra mim | web_goto url=https://github.com |
| acessa o GitHub aí | web_goto url=https://github.com |
| acessa o GitHub por favor | web_goto url=https://github.com |
| acessa o LinkedIn | web_goto url=https://linkedin.com |
| acessa o LinkedIn aí | web_goto url=https://linkedin.com |
| acessa o LinkedIn por favor | web_goto url=https://linkedin.com |
| acessa o site do G1 | web_goto url=https://g1.globo.com |
| acessa o site do G1 pra mim | web_goto url=https://g1.globo.com |
| acessa o site do G1 aí | web_goto url=https://g1.globo.com |
| acessa o Google Drive | web_goto url=https://drive.google.com |
| acessa o Google Drive pra mim | web_goto url=https://drive.google.com |
| acessa o Google Drive aí | web_goto url=https://drive.google.com |
| acessa o Google Drive por favor | web_goto url=https://drive.google.com |
| acessa o Netflix | web_goto url=https://netflix.com |
| acessa o Netflix aí | web_goto url=https://netflix.com |
| acessa o Netflix por favor | web_goto url=https://netflix.com |
| acessa o site dos Correios | web_goto url=https://correios.com.br |
| acessa o site dos Correios pra mim | web_goto url=https://correios.com.br |
| acessa o site dos Correios aí | web_goto url=https://correios.com.br |
| me leva para o site do Google | web_goto url=https://google.com |
| me leva para o site do Google pra mim | web_goto url=https://google.com |
| me leva para o site do Google aí | web_goto url=https://google.com |
| me leva para o site do Google por favor | web_goto url=https://google.com |
| me leva para a Wikipédia | web_goto url=https://pt.wikipedia.org |
| me leva para a Wikipédia aí | web_goto url=https://pt.wikipedia.org |
| me leva para a Wikipédia por favor | web_goto url=https://pt.wikipedia.org |
| me leva para o Gmail | web_goto url=https://mail.google.com |
| me leva para o Gmail pra mim | web_goto url=https://mail.google.com |
| me leva para o Gmail aí | web_goto url=https://mail.google.com |
| me leva para o YouTube | web_goto url=https://youtube.com |
| me leva para o YouTube pra mim | web_goto url=https://youtube.com |
| me leva para o YouTube aí | web_goto url=https://youtube.com |
| me leva para o YouTube por favor | web_goto url=https://youtube.com |
| me leva para o site da Receita Federal | web_goto url=https://gov.br/receitafederal |
| me leva para o site da Receita Federal aí | web_goto url=https://gov.br/receitafederal |
| me leva para o site da Receita Federal por favor | web_goto url=https://gov.br/receitafederal |
| me leva para o Mercado Livre | web_goto url=https://mercadolivre.com.br |
| me leva para o Mercado Livre pra mim | web_goto url=https://mercadolivre.com.br |
| me leva para o Mercado Livre aí | web_goto url=https://mercadolivre.com.br |
| me leva para o GitHub | web_goto url=https://github.com |
| me leva para o GitHub pra mim | web_goto url=https://github.com |
| me leva para o GitHub aí | web_goto url=https://github.com |
| me leva para o GitHub por favor | web_goto url=https://github.com |
| me leva para o LinkedIn | web_goto url=https://linkedin.com |
| me leva para o LinkedIn aí | web_goto url=https://linkedin.com |
| me leva para o LinkedIn por favor | web_goto url=https://linkedin.com |
| me leva para o site do G1 | web_goto url=https://g1.globo.com |
| me leva para o site do G1 pra mim | web_goto url=https://g1.globo.com |
| me leva para o site do G1 aí | web_goto url=https://g1.globo.com |
| me leva para o Google Drive | web_goto url=https://drive.google.com |
| me leva para o Google Drive pra mim | web_goto url=https://drive.google.com |
| me leva para o Google Drive aí | web_goto url=https://drive.google.com |
| me leva para o Google Drive por favor | web_goto url=https://drive.google.com |
| me leva para o Netflix | web_goto url=https://netflix.com |
| me leva para o Netflix aí | web_goto url=https://netflix.com |
| me leva para o Netflix por favor | web_goto url=https://netflix.com |
| me leva para o site dos Correios | web_goto url=https://correios.com.br |
| me leva para o site dos Correios pra mim | web_goto url=https://correios.com.br |
| me leva para o site dos Correios aí | web_goto url=https://correios.com.br |
