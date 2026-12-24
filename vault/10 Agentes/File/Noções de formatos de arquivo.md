---
tipo: nocao
agente: FILE
estado: curado
verificado: nao
keywords: formato extensao pdf docx xlsx imagem video audio zip abrir converter
revisado_em: 2026-12-23
tags: [nocao, file]
---
# Noções de formatos de arquivo

Agente: [[File Agent]]

## Extensões

| Extensão | O que é | Abre com |
|---|---|---|
| `.docx`, `.xlsx`, `.pptx` | documentos do Office (são ZIP por dentro) | Word, Excel, PowerPoint |
| `.pdf` | documento de leitura fiel | navegador ou leitor de PDF |
| `.csv`, `.tsv` | tabela em texto | Excel ou editor de texto |
| `.md`, `.txt`, `.json`, `.yaml` | texto | editor de texto ou VS Code |
| `.png`, `.jpg`, `.webp`, `.heic` | imagem | Fotos (HEIC pode pedir extensão) |
| `.mp4`, `.mkv`, `.mov` | vídeo | Reprodutor de mídia ou VLC |
| `.mp3`, `.m4a`, `.wav` | áudio | Reprodutor de mídia |
| `.zip`, `.7z`, `.rar` | compactado | Explorador abre ZIP e 7z recente |
| `.exe`, `.msi`, `.bat`, `.ps1` | executável | cuidado: só de fonte confiável |

## Converter
- Renomear a extensão não converte o conteúdo.
- Office para PDF: Salvar como ou Exportar no próprio programa.

- O agente lê texto de planilha, documento, apresentação e PDF; não altera o layout deles.
