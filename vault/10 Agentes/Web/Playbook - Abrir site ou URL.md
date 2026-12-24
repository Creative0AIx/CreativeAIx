---
tipo: playbook
agente: WEB
estado: curado
verificado: nao
keywords: abrir site url acessar nova aba
revisado_em: 2026-10-31
tags: [playbook, web]
---
# Abrir site ou URL

Agente: [[Web Agent]]

## Caminho
open_url ou web_goto conforme o backend, com HTTP/HTTPS e URL sem credenciais; confirmar destino quando houver leitura disponivel.

## Limites e aceite
Abertura solicitada nao e pagina observada. Nao usar Python, protocolos arbitrarios, seletor fixo ou sessao/aba de identidade desconhecida.

## Uso, parada e prova
- Usar: abrir um endereço.
- Evitar: ler ou resumir a página (outro playbook).
- Precisa de: o site ou URL, e o navegador quando citado.
- Parar e perguntar: o navegador citado não está disponível ou o endereço é ambíguo.
- Se falhar: avisar e não trocar de navegador sozinho.
- Prova final: página observada com o domínio esperado; sem leitura, dizer só que pediu a abertura.
- Exemplo: “abra o youtube no opera”.
- Contraexemplo: “entre na minha conta” → a pessoa digita a senha.
