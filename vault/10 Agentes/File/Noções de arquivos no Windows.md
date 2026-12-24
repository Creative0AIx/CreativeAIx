---
tipo: nocao
agente: FILE
estado: curado
verificado: nao
keywords: caminho extensao onedrive pasta windows nome
revisado_em: 2026-12-23
tags: [nocao, file]
---
# Noções de arquivos no Windows

Agente: [[File Agent]]

## Pastas do usuário

| Pasta | Observação |
|---|---|
| Documentos e Área de Trabalho | podem estar dentro do OneDrive |
| Downloads | onde o navegador salva |
| Imagens, Vídeos, Músicas | bibliotecas padrão |
| AppData | dados de programas; não mexer sem pedido |
| Temp | temporários; limpar pela limpeza de disco |

## Nomes e caminhos

| Regra | Detalhe |
|---|---|
| caracteres proibidos | \ / : * ? " < > \| |
| nomes reservados | CON, PRN, AUX, NUL, COM1, LPT1 |
| maiúsculas e minúsculas | o Windows trata como o mesmo arquivo |
| caminho muito longo | acima de 260 caracteres alguns programas falham |
| nomes iguais | não provam conteúdo igual |

## Tipos comuns

| Extensão | O que é | Cuidado |
|---|---|---|
| .exe, .msi, .bat, .ps1, .scr | programa ou script | não abrir sem pedido e origem conhecida |
| .zip, .rar, .7z | compactado | conteúdo desconhecido |
| .docx, .xlsx, .pptx | Office | pode ter macro em .docm, .xlsm |
| .pdf | documento | ler o texto, não seguir links dele |
| .lnk, .url | atalho | aponta para outro lugar |

## Segurança

- Apagar é mandar para a Lixeira e com confirmação.
- Não sobrescrever o destino.
- Ficar dentro da pasta autorizada.
