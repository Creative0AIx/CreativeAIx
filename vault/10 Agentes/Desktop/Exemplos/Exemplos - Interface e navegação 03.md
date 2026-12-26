---
tipo: exemplos-de-pedidos
responde: DESKTOP
estado: exemplo
verificado: nao
origem: composto por app/scripts/build_examples.py
tags: [exemplos]
---
# Exemplos - Interface e navegação 03

Agente: [[Desktop Agent]] · Parte 3 de 4.

Jeitos de pedir e o caminho esperado. O app entrega ao modelo local só os mais parecidos com o pedido;
os nomes, textos e caminhos valem os do pedido real. Nenhuma linha foi executada.

| Pedido | Caminho |
|---|---|
| agora abre o histórico da área de transferência pra mim | hotkey keys=win+v |
| agora abre o histórico da área de transferência por favor | hotkey keys=win+v |
| escreve "reunião às 14h" no Bloco de Notas | app_type app=Bloco de Notas text=reunião às 14h |
| abre o Bloco de Notas e escreve reunião às 14h | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=reunião às 14h |
| abre o Word e escreve reunião às 14h | open_app app_name=Word ; app_type app=Word text=reunião às 14h |
| escreve no Excel: reunião às 14h | app_type app=Excel text=reunião às 14h |
| escreve no Teams: reunião às 14h | app_type app=Teams text=reunião às 14h |
| escreve "reunião às 14h" no Telegram | app_type app=Telegram text=reunião às 14h |
| escreve "comprar pão e leite" no Bloco de Notas | app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Bloco de Notas e escreve comprar pão e leite | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Word e escreve comprar pão e leite | open_app app_name=Word ; app_type app=Word text=comprar pão e leite |
| escreve no Excel: comprar pão e leite | app_type app=Excel text=comprar pão e leite |
| escreve no Teams: comprar pão e leite | app_type app=Teams text=comprar pão e leite |
| escreve "comprar pão e leite" no Telegram | app_type app=Telegram text=comprar pão e leite |
| escreve "ligar para o fornecedor" no Bloco de Notas | app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Bloco de Notas e escreve ligar para o fornecedor | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Word e escreve ligar para o fornecedor | open_app app_name=Word ; app_type app=Word text=ligar para o fornecedor |
| escreve no Excel: ligar para o fornecedor | app_type app=Excel text=ligar para o fornecedor |
| escreve no Teams: ligar para o fornecedor | app_type app=Teams text=ligar para o fornecedor |
| escreve "ligar para o fornecedor" no Telegram | app_type app=Telegram text=ligar para o fornecedor |
| escreve "entregar o relatório na sexta" no Bloco de Notas | app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Bloco de Notas e escreve entregar o relatório na sexta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Word e escreve entregar o relatório na sexta | open_app app_name=Word ; app_type app=Word text=entregar o relatório na sexta |
| escreve no Excel: entregar o relatório na sexta | app_type app=Excel text=entregar o relatório na sexta |
| escreve no Teams: entregar o relatório na sexta | app_type app=Teams text=entregar o relatório na sexta |
| escreve "entregar o relatório na sexta" no Telegram | app_type app=Telegram text=entregar o relatório na sexta |
| escreve "olá, tudo bem?" no Bloco de Notas | app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Bloco de Notas e escreve olá, tudo bem? | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Word e escreve olá, tudo bem? | open_app app_name=Word ; app_type app=Word text=olá, tudo bem? |
| escreve no Excel: olá, tudo bem? | app_type app=Excel text=olá, tudo bem? |
| escreve no Teams: olá, tudo bem? | app_type app=Teams text=olá, tudo bem? |
| escreve "olá, tudo bem?" no Telegram | app_type app=Telegram text=olá, tudo bem? |
| escreve "pagar a conta de luz" no Bloco de Notas | app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Bloco de Notas e escreve pagar a conta de luz | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Word e escreve pagar a conta de luz | open_app app_name=Word ; app_type app=Word text=pagar a conta de luz |
| escreve no Excel: pagar a conta de luz | app_type app=Excel text=pagar a conta de luz |
| escreve no Teams: pagar a conta de luz | app_type app=Teams text=pagar a conta de luz |
| escreve "pagar a conta de luz" no Telegram | app_type app=Telegram text=pagar a conta de luz |
| escreve "consulta médica quinta" no Bloco de Notas | app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Bloco de Notas e escreve consulta médica quinta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Word e escreve consulta médica quinta | open_app app_name=Word ; app_type app=Word text=consulta médica quinta |
| escreve no Excel: consulta médica quinta | app_type app=Excel text=consulta médica quinta |
| escreve no Teams: consulta médica quinta | app_type app=Teams text=consulta médica quinta |
| escreve "consulta médica quinta" no Telegram | app_type app=Telegram text=consulta médica quinta |
| escreve "ideias para o projeto" no Bloco de Notas | app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Bloco de Notas e escreve ideias para o projeto | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Word e escreve ideias para o projeto | open_app app_name=Word ; app_type app=Word text=ideias para o projeto |
| escreve no Excel: ideias para o projeto | app_type app=Excel text=ideias para o projeto |
| escreve no Teams: ideias para o projeto | app_type app=Teams text=ideias para o projeto |
| escreve "ideias para o projeto" no Telegram | app_type app=Telegram text=ideias para o projeto |
| digita "reunião às 14h" no Bloco de Notas | app_type app=Bloco de Notas text=reunião às 14h |
| abre o Bloco de Notas e digita reunião às 14h | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=reunião às 14h |
| abre o Word e digita reunião às 14h | open_app app_name=Word ; app_type app=Word text=reunião às 14h |
| digita no Excel: reunião às 14h | app_type app=Excel text=reunião às 14h |
| digita no Teams: reunião às 14h | app_type app=Teams text=reunião às 14h |
| digita "reunião às 14h" no Telegram | app_type app=Telegram text=reunião às 14h |
| digita "comprar pão e leite" no Bloco de Notas | app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Bloco de Notas e digita comprar pão e leite | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Word e digita comprar pão e leite | open_app app_name=Word ; app_type app=Word text=comprar pão e leite |
| digita no Excel: comprar pão e leite | app_type app=Excel text=comprar pão e leite |
| digita no Teams: comprar pão e leite | app_type app=Teams text=comprar pão e leite |
| digita "comprar pão e leite" no Telegram | app_type app=Telegram text=comprar pão e leite |
| digita "ligar para o fornecedor" no Bloco de Notas | app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Bloco de Notas e digita ligar para o fornecedor | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Word e digita ligar para o fornecedor | open_app app_name=Word ; app_type app=Word text=ligar para o fornecedor |
| digita no Excel: ligar para o fornecedor | app_type app=Excel text=ligar para o fornecedor |
| digita no Teams: ligar para o fornecedor | app_type app=Teams text=ligar para o fornecedor |
| digita "ligar para o fornecedor" no Telegram | app_type app=Telegram text=ligar para o fornecedor |
| digita "entregar o relatório na sexta" no Bloco de Notas | app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Bloco de Notas e digita entregar o relatório na sexta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Word e digita entregar o relatório na sexta | open_app app_name=Word ; app_type app=Word text=entregar o relatório na sexta |
| digita no Excel: entregar o relatório na sexta | app_type app=Excel text=entregar o relatório na sexta |
| digita no Teams: entregar o relatório na sexta | app_type app=Teams text=entregar o relatório na sexta |
| digita "entregar o relatório na sexta" no Telegram | app_type app=Telegram text=entregar o relatório na sexta |
| digita "olá, tudo bem?" no Bloco de Notas | app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Bloco de Notas e digita olá, tudo bem? | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Word e digita olá, tudo bem? | open_app app_name=Word ; app_type app=Word text=olá, tudo bem? |
| digita no Excel: olá, tudo bem? | app_type app=Excel text=olá, tudo bem? |
| digita no Teams: olá, tudo bem? | app_type app=Teams text=olá, tudo bem? |
| digita "olá, tudo bem?" no Telegram | app_type app=Telegram text=olá, tudo bem? |
| digita "pagar a conta de luz" no Bloco de Notas | app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Bloco de Notas e digita pagar a conta de luz | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Word e digita pagar a conta de luz | open_app app_name=Word ; app_type app=Word text=pagar a conta de luz |
| digita no Excel: pagar a conta de luz | app_type app=Excel text=pagar a conta de luz |
| digita no Teams: pagar a conta de luz | app_type app=Teams text=pagar a conta de luz |
| digita "pagar a conta de luz" no Telegram | app_type app=Telegram text=pagar a conta de luz |
| digita "consulta médica quinta" no Bloco de Notas | app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Bloco de Notas e digita consulta médica quinta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Word e digita consulta médica quinta | open_app app_name=Word ; app_type app=Word text=consulta médica quinta |
| digita no Excel: consulta médica quinta | app_type app=Excel text=consulta médica quinta |
| digita no Teams: consulta médica quinta | app_type app=Teams text=consulta médica quinta |
| digita "consulta médica quinta" no Telegram | app_type app=Telegram text=consulta médica quinta |
| digita "ideias para o projeto" no Bloco de Notas | app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Bloco de Notas e digita ideias para o projeto | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Word e digita ideias para o projeto | open_app app_name=Word ; app_type app=Word text=ideias para o projeto |
| digita no Excel: ideias para o projeto | app_type app=Excel text=ideias para o projeto |
| digita no Teams: ideias para o projeto | app_type app=Teams text=ideias para o projeto |
| digita "ideias para o projeto" no Telegram | app_type app=Telegram text=ideias para o projeto |
| coloca "reunião às 14h" no Bloco de Notas | app_type app=Bloco de Notas text=reunião às 14h |
| abre o Bloco de Notas e coloca reunião às 14h | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=reunião às 14h |
| abre o Word e coloca reunião às 14h | open_app app_name=Word ; app_type app=Word text=reunião às 14h |
| coloca no Excel: reunião às 14h | app_type app=Excel text=reunião às 14h |
| coloca no Teams: reunião às 14h | app_type app=Teams text=reunião às 14h |
| coloca "reunião às 14h" no Telegram | app_type app=Telegram text=reunião às 14h |
| coloca "comprar pão e leite" no Bloco de Notas | app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Bloco de Notas e coloca comprar pão e leite | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Word e coloca comprar pão e leite | open_app app_name=Word ; app_type app=Word text=comprar pão e leite |
| coloca no Excel: comprar pão e leite | app_type app=Excel text=comprar pão e leite |
| coloca no Teams: comprar pão e leite | app_type app=Teams text=comprar pão e leite |
| coloca "comprar pão e leite" no Telegram | app_type app=Telegram text=comprar pão e leite |
| coloca "ligar para o fornecedor" no Bloco de Notas | app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Bloco de Notas e coloca ligar para o fornecedor | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Word e coloca ligar para o fornecedor | open_app app_name=Word ; app_type app=Word text=ligar para o fornecedor |
| coloca no Excel: ligar para o fornecedor | app_type app=Excel text=ligar para o fornecedor |
| coloca no Teams: ligar para o fornecedor | app_type app=Teams text=ligar para o fornecedor |
| coloca "ligar para o fornecedor" no Telegram | app_type app=Telegram text=ligar para o fornecedor |
| coloca "entregar o relatório na sexta" no Bloco de Notas | app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Bloco de Notas e coloca entregar o relatório na sexta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Word e coloca entregar o relatório na sexta | open_app app_name=Word ; app_type app=Word text=entregar o relatório na sexta |
| coloca no Excel: entregar o relatório na sexta | app_type app=Excel text=entregar o relatório na sexta |
| coloca no Teams: entregar o relatório na sexta | app_type app=Teams text=entregar o relatório na sexta |
| coloca "entregar o relatório na sexta" no Telegram | app_type app=Telegram text=entregar o relatório na sexta |
| coloca "olá, tudo bem?" no Bloco de Notas | app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Bloco de Notas e coloca olá, tudo bem? | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Word e coloca olá, tudo bem? | open_app app_name=Word ; app_type app=Word text=olá, tudo bem? |
| coloca no Excel: olá, tudo bem? | app_type app=Excel text=olá, tudo bem? |
| coloca no Teams: olá, tudo bem? | app_type app=Teams text=olá, tudo bem? |
| coloca "olá, tudo bem?" no Telegram | app_type app=Telegram text=olá, tudo bem? |
| coloca "pagar a conta de luz" no Bloco de Notas | app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Bloco de Notas e coloca pagar a conta de luz | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Word e coloca pagar a conta de luz | open_app app_name=Word ; app_type app=Word text=pagar a conta de luz |
| coloca no Excel: pagar a conta de luz | app_type app=Excel text=pagar a conta de luz |
| coloca no Teams: pagar a conta de luz | app_type app=Teams text=pagar a conta de luz |
| coloca "pagar a conta de luz" no Telegram | app_type app=Telegram text=pagar a conta de luz |
| coloca "consulta médica quinta" no Bloco de Notas | app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Bloco de Notas e coloca consulta médica quinta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Word e coloca consulta médica quinta | open_app app_name=Word ; app_type app=Word text=consulta médica quinta |
| coloca no Excel: consulta médica quinta | app_type app=Excel text=consulta médica quinta |
| coloca no Teams: consulta médica quinta | app_type app=Teams text=consulta médica quinta |
| coloca "consulta médica quinta" no Telegram | app_type app=Telegram text=consulta médica quinta |
| coloca "ideias para o projeto" no Bloco de Notas | app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Bloco de Notas e coloca ideias para o projeto | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Word e coloca ideias para o projeto | open_app app_name=Word ; app_type app=Word text=ideias para o projeto |
| coloca no Excel: ideias para o projeto | app_type app=Excel text=ideias para o projeto |
| coloca no Teams: ideias para o projeto | app_type app=Teams text=ideias para o projeto |
| coloca "ideias para o projeto" no Telegram | app_type app=Telegram text=ideias para o projeto |
| anota "reunião às 14h" no Bloco de Notas | app_type app=Bloco de Notas text=reunião às 14h |
| abre o Bloco de Notas e anota reunião às 14h | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=reunião às 14h |
| abre o Word e anota reunião às 14h | open_app app_name=Word ; app_type app=Word text=reunião às 14h |
| anota no Excel: reunião às 14h | app_type app=Excel text=reunião às 14h |
| anota no Teams: reunião às 14h | app_type app=Teams text=reunião às 14h |
| anota "reunião às 14h" no Telegram | app_type app=Telegram text=reunião às 14h |
| anota "comprar pão e leite" no Bloco de Notas | app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Bloco de Notas e anota comprar pão e leite | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Word e anota comprar pão e leite | open_app app_name=Word ; app_type app=Word text=comprar pão e leite |
| anota no Excel: comprar pão e leite | app_type app=Excel text=comprar pão e leite |
| anota no Teams: comprar pão e leite | app_type app=Teams text=comprar pão e leite |
| anota "comprar pão e leite" no Telegram | app_type app=Telegram text=comprar pão e leite |
| anota "ligar para o fornecedor" no Bloco de Notas | app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Bloco de Notas e anota ligar para o fornecedor | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Word e anota ligar para o fornecedor | open_app app_name=Word ; app_type app=Word text=ligar para o fornecedor |
| anota no Excel: ligar para o fornecedor | app_type app=Excel text=ligar para o fornecedor |
| anota no Teams: ligar para o fornecedor | app_type app=Teams text=ligar para o fornecedor |
| anota "ligar para o fornecedor" no Telegram | app_type app=Telegram text=ligar para o fornecedor |
| anota "entregar o relatório na sexta" no Bloco de Notas | app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Bloco de Notas e anota entregar o relatório na sexta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Word e anota entregar o relatório na sexta | open_app app_name=Word ; app_type app=Word text=entregar o relatório na sexta |
| anota no Excel: entregar o relatório na sexta | app_type app=Excel text=entregar o relatório na sexta |
| anota no Teams: entregar o relatório na sexta | app_type app=Teams text=entregar o relatório na sexta |
| anota "entregar o relatório na sexta" no Telegram | app_type app=Telegram text=entregar o relatório na sexta |
| anota "olá, tudo bem?" no Bloco de Notas | app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Bloco de Notas e anota olá, tudo bem? | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Word e anota olá, tudo bem? | open_app app_name=Word ; app_type app=Word text=olá, tudo bem? |
| anota no Excel: olá, tudo bem? | app_type app=Excel text=olá, tudo bem? |
| anota no Teams: olá, tudo bem? | app_type app=Teams text=olá, tudo bem? |
| anota "olá, tudo bem?" no Telegram | app_type app=Telegram text=olá, tudo bem? |
| anota "pagar a conta de luz" no Bloco de Notas | app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Bloco de Notas e anota pagar a conta de luz | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Word e anota pagar a conta de luz | open_app app_name=Word ; app_type app=Word text=pagar a conta de luz |
| anota no Excel: pagar a conta de luz | app_type app=Excel text=pagar a conta de luz |
| anota no Teams: pagar a conta de luz | app_type app=Teams text=pagar a conta de luz |
| anota "pagar a conta de luz" no Telegram | app_type app=Telegram text=pagar a conta de luz |
| anota "consulta médica quinta" no Bloco de Notas | app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Bloco de Notas e anota consulta médica quinta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Word e anota consulta médica quinta | open_app app_name=Word ; app_type app=Word text=consulta médica quinta |
| anota no Excel: consulta médica quinta | app_type app=Excel text=consulta médica quinta |
| anota no Teams: consulta médica quinta | app_type app=Teams text=consulta médica quinta |
| anota "consulta médica quinta" no Telegram | app_type app=Telegram text=consulta médica quinta |
| anota "ideias para o projeto" no Bloco de Notas | app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Bloco de Notas e anota ideias para o projeto | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Word e anota ideias para o projeto | open_app app_name=Word ; app_type app=Word text=ideias para o projeto |
| anota no Excel: ideias para o projeto | app_type app=Excel text=ideias para o projeto |
| anota no Teams: ideias para o projeto | app_type app=Teams text=ideias para o projeto |
| anota "ideias para o projeto" no Telegram | app_type app=Telegram text=ideias para o projeto |
| bota "reunião às 14h" no Bloco de Notas | app_type app=Bloco de Notas text=reunião às 14h |
| abre o Bloco de Notas e bota reunião às 14h | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=reunião às 14h |
| abre o Word e bota reunião às 14h | open_app app_name=Word ; app_type app=Word text=reunião às 14h |
| bota no Excel: reunião às 14h | app_type app=Excel text=reunião às 14h |
| bota no Teams: reunião às 14h | app_type app=Teams text=reunião às 14h |
| bota "reunião às 14h" no Telegram | app_type app=Telegram text=reunião às 14h |
| bota "comprar pão e leite" no Bloco de Notas | app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Bloco de Notas e bota comprar pão e leite | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=comprar pão e leite |
| abre o Word e bota comprar pão e leite | open_app app_name=Word ; app_type app=Word text=comprar pão e leite |
| bota no Excel: comprar pão e leite | app_type app=Excel text=comprar pão e leite |
| bota no Teams: comprar pão e leite | app_type app=Teams text=comprar pão e leite |
| bota "comprar pão e leite" no Telegram | app_type app=Telegram text=comprar pão e leite |
| bota "ligar para o fornecedor" no Bloco de Notas | app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Bloco de Notas e bota ligar para o fornecedor | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ligar para o fornecedor |
| abre o Word e bota ligar para o fornecedor | open_app app_name=Word ; app_type app=Word text=ligar para o fornecedor |
| bota no Excel: ligar para o fornecedor | app_type app=Excel text=ligar para o fornecedor |
| bota no Teams: ligar para o fornecedor | app_type app=Teams text=ligar para o fornecedor |
| bota "ligar para o fornecedor" no Telegram | app_type app=Telegram text=ligar para o fornecedor |
| bota "entregar o relatório na sexta" no Bloco de Notas | app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Bloco de Notas e bota entregar o relatório na sexta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=entregar o relatório na sexta |
| abre o Word e bota entregar o relatório na sexta | open_app app_name=Word ; app_type app=Word text=entregar o relatório na sexta |
| bota no Excel: entregar o relatório na sexta | app_type app=Excel text=entregar o relatório na sexta |
| bota no Teams: entregar o relatório na sexta | app_type app=Teams text=entregar o relatório na sexta |
| bota "entregar o relatório na sexta" no Telegram | app_type app=Telegram text=entregar o relatório na sexta |
| bota "olá, tudo bem?" no Bloco de Notas | app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Bloco de Notas e bota olá, tudo bem? | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=olá, tudo bem? |
| abre o Word e bota olá, tudo bem? | open_app app_name=Word ; app_type app=Word text=olá, tudo bem? |
| bota no Excel: olá, tudo bem? | app_type app=Excel text=olá, tudo bem? |
| bota no Teams: olá, tudo bem? | app_type app=Teams text=olá, tudo bem? |
| bota "olá, tudo bem?" no Telegram | app_type app=Telegram text=olá, tudo bem? |
| bota "pagar a conta de luz" no Bloco de Notas | app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Bloco de Notas e bota pagar a conta de luz | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=pagar a conta de luz |
| abre o Word e bota pagar a conta de luz | open_app app_name=Word ; app_type app=Word text=pagar a conta de luz |
| bota no Excel: pagar a conta de luz | app_type app=Excel text=pagar a conta de luz |
| bota no Teams: pagar a conta de luz | app_type app=Teams text=pagar a conta de luz |
| bota "pagar a conta de luz" no Telegram | app_type app=Telegram text=pagar a conta de luz |
| bota "consulta médica quinta" no Bloco de Notas | app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Bloco de Notas e bota consulta médica quinta | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=consulta médica quinta |
| abre o Word e bota consulta médica quinta | open_app app_name=Word ; app_type app=Word text=consulta médica quinta |
| bota no Excel: consulta médica quinta | app_type app=Excel text=consulta médica quinta |
| bota no Teams: consulta médica quinta | app_type app=Teams text=consulta médica quinta |
| bota "consulta médica quinta" no Telegram | app_type app=Telegram text=consulta médica quinta |
| bota "ideias para o projeto" no Bloco de Notas | app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Bloco de Notas e bota ideias para o projeto | open_app app_name=Bloco de Notas ; app_type app=Bloco de Notas text=ideias para o projeto |
| abre o Word e bota ideias para o projeto | open_app app_name=Word ; app_type app=Word text=ideias para o projeto |
| bota no Excel: ideias para o projeto | app_type app=Excel text=ideias para o projeto |
| bota no Teams: ideias para o projeto | app_type app=Teams text=ideias para o projeto |
| bota "ideias para o projeto" no Telegram | app_type app=Telegram text=ideias para o projeto |
| clica em Salvar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Salvar |
| clica em Salvar no Excel | uia_click app_name=Excel element=Salvar |
| clica em Salvar no Edge | uia_click app_name=Edge element=Salvar |
| clica em Cancelar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Cancelar |
| clica em Cancelar no Excel | uia_click app_name=Excel element=Cancelar |
| clica em Cancelar no Edge | uia_click app_name=Edge element=Cancelar |
| clica em Enviar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Enviar |
| clica em Enviar no Excel | uia_click app_name=Excel element=Enviar |
| clica em Enviar no Edge | uia_click app_name=Edge element=Enviar |
| clica em Próximo no Bloco de Notas | uia_click app_name=Bloco de Notas element=Próximo |
| clica em Próximo no Excel | uia_click app_name=Excel element=Próximo |
| clica em Próximo no Edge | uia_click app_name=Edge element=Próximo |
| clica em Voltar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Voltar |
| clica em Voltar no Excel | uia_click app_name=Excel element=Voltar |
| clica em Voltar no Edge | uia_click app_name=Edge element=Voltar |
| clica em Atualizar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Atualizar |
| clica em Atualizar no Excel | uia_click app_name=Excel element=Atualizar |
| clica em Atualizar no Edge | uia_click app_name=Edge element=Atualizar |
| clica em Modo escuro no Bloco de Notas | uia_click app_name=Bloco de Notas element=Modo escuro |
| clica em Modo escuro no Excel | uia_click app_name=Excel element=Modo escuro |
| clica em Modo escuro no Edge | uia_click app_name=Edge element=Modo escuro |
| clica em Entrar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Entrar |
| clica em Entrar no Excel | uia_click app_name=Excel element=Entrar |
| clica em Entrar no Edge | uia_click app_name=Edge element=Entrar |
| clica em Fechar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Fechar |
| clica em Fechar no Excel | uia_click app_name=Excel element=Fechar |
| clica em Fechar no Edge | uia_click app_name=Edge element=Fechar |
| clica em OK no Bloco de Notas | uia_click app_name=Bloco de Notas element=OK |
| clica em OK no Excel | uia_click app_name=Excel element=OK |
| clica em OK no Edge | uia_click app_name=Edge element=OK |
| aperta o botão Salvar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Salvar |
| aperta o botão Salvar no Excel | uia_click app_name=Excel element=Salvar |
| aperta o botão Salvar no Edge | uia_click app_name=Edge element=Salvar |
| aperta o botão Cancelar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Cancelar |
| aperta o botão Cancelar no Excel | uia_click app_name=Excel element=Cancelar |
| aperta o botão Cancelar no Edge | uia_click app_name=Edge element=Cancelar |
| aperta o botão Enviar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Enviar |
| aperta o botão Enviar no Excel | uia_click app_name=Excel element=Enviar |
| aperta o botão Enviar no Edge | uia_click app_name=Edge element=Enviar |
| aperta o botão Próximo no Bloco de Notas | uia_click app_name=Bloco de Notas element=Próximo |
| aperta o botão Próximo no Excel | uia_click app_name=Excel element=Próximo |
| aperta o botão Próximo no Edge | uia_click app_name=Edge element=Próximo |
| aperta o botão Voltar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Voltar |
| aperta o botão Voltar no Excel | uia_click app_name=Excel element=Voltar |
| aperta o botão Voltar no Edge | uia_click app_name=Edge element=Voltar |
| aperta o botão Atualizar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Atualizar |
| aperta o botão Atualizar no Excel | uia_click app_name=Excel element=Atualizar |
| aperta o botão Atualizar no Edge | uia_click app_name=Edge element=Atualizar |
| aperta o botão Modo escuro no Bloco de Notas | uia_click app_name=Bloco de Notas element=Modo escuro |
| aperta o botão Modo escuro no Excel | uia_click app_name=Excel element=Modo escuro |
| aperta o botão Modo escuro no Edge | uia_click app_name=Edge element=Modo escuro |
| aperta o botão Entrar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Entrar |
| aperta o botão Entrar no Excel | uia_click app_name=Excel element=Entrar |
| aperta o botão Entrar no Edge | uia_click app_name=Edge element=Entrar |
| aperta o botão Fechar no Bloco de Notas | uia_click app_name=Bloco de Notas element=Fechar |
| aperta o botão Fechar no Excel | uia_click app_name=Excel element=Fechar |
| aperta o botão Fechar no Edge | uia_click app_name=Edge element=Fechar |
| aperta o botão OK no Bloco de Notas | uia_click app_name=Bloco de Notas element=OK |
