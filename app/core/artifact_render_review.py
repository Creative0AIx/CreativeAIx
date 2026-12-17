"""Revisão renderizada de planilhas pelo motor do próprio Excel (evolução V2, Onda 4, Artefatos e Data).

Antes a conferência lia o arquivo com openpyxl: células, fórmulas e gráficos existiam, mas ninguém olhava o que a
pessoa vê ao abrir. Um valor em moeda numa coluna estreita aparece como "####", uma fórmula quebrada como
"#DIV/0!" e um gráfico pode sair em branco, tudo com "verificado". Agora, quando o Excel está instalado:

- o arquivo abre numa instância invisível e só leitura, num processo filho com tempo limite (Excel travado ou
  diálogo inesperado nunca prende a execução);
- as fórmulas são recalculadas pelo Excel e o texto exibido de cada célula é conferido;
- cada gráfico é exportado como imagem e a imagem precisa ter conteúdo;
- o resultado vem com os valores calculados das linhas de total, para comparar com a soma esperada.

Sem Excel (ou com falha da automação) a revisão devolve `available=False`: a planilha continua conferida pela
estrutura, e a evidência diz que a revisão visual não rodou. Nunca há efeito fora do arquivo aberto.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

# Liga no app de desktop (main.py). Biblioteca, testes e scripts não abrem o Excel sem pedir.
ENABLED = False
TIMEOUT_S = 60
MAX_CELLS = 20000
_ERRORS = ("#DIV/0!", "#REF!", "#NAME?", "#VALUE!", "#N/A", "#NUM!", "#NULL!", "#SPILL!", "#CALC!")


def review_workbook(path, timeout: float = TIMEOUT_S) -> dict:
    """Revisão num processo filho. Nunca lança: falha vira `available=False` com o motivo."""
    path = Path(path)
    if os.name != "nt" or not path.is_file():
        return {"available": False, "reason": "Excel indisponível neste sistema"}
    try:
        done = subprocess.run([sys.executable, "-X", "utf8", __file__, str(path)], capture_output=True, text=True,
                              encoding="utf-8", timeout=timeout,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        out = json.loads((done.stdout or "").strip().splitlines()[-1]) if done.stdout.strip() else None
    except subprocess.TimeoutExpired:
        return {"available": False, "reason": f"Excel não respondeu em {int(timeout)} s"}
    except (OSError, ValueError, IndexError):
        out = None
    if not isinstance(out, dict):
        return {"available": False, "reason": "automação do Excel falhou"}
    return out


def issues_by_column(review: dict) -> dict[str, set[int]]:
    """Colunas com valor exibido como "####", por aba (para alargar e conferir de novo)."""
    narrow: dict[str, set[int]] = {}
    for issue in review.get("issues") or []:
        if issue.get("kind") == "coluna_estreita":
            narrow.setdefault(issue["sheet"], set()).add(int(issue["column"]))
    return narrow


def summary(review: dict) -> str:
    """Uma frase para o resultado da tarefa: o que a revisão viu, ou por que não rodou."""
    if not review.get("available"):
        return f"Revisão visual não rodou ({review.get('reason', 'indisponível')})."
    issues = review.get("issues") or []
    charts = review.get("charts", 0)
    if not issues:
        return f"Revisão visual no Excel: nenhuma célula com erro ou cortada; {charts} gráfico(s) com conteúdo."
    kinds = {"coluna_estreita": "valor cortado (####)", "erro_formula": "fórmula com erro",
             "grafico_vazio": "gráfico em branco"}
    seen = sorted({kinds.get(i.get("kind"), i.get("kind")) for i in issues})
    where = ", ".join(f"{i['sheet']}!{i['cell']}" for i in issues[:4] if i.get("cell"))
    return f"Revisão visual no Excel encontrou: {'; '.join(seen)}" + (f" em {where}" if where else "") + "."


# ── processo filho: automação do Excel ──────────────────────────────────────

def _image_has_content(png: Path) -> bool:
    from PIL import Image, ImageStat
    with Image.open(png) as image:
        gray = image.convert("L")
        return ImageStat.Stat(gray).stddev[0] > 2.0          # imagem lisa = gráfico sem desenho


def _review_in_excel(path: Path) -> dict:
    import pythoncom
    import win32com.client
    pythoncom.CoInitialize()
    excel = book = None
    issues, totals, charts, cells = [], [], 0, 0
    try:
        excel = win32com.client.DispatchEx("Excel.Application")   # instância própria; nunca a da pessoa
        excel.Visible = False
        excel.DisplayAlerts = False
        excel.AskToUpdateLinks = False
        excel.EnableEvents = False
        book = excel.Workbooks.Open(str(path), UpdateLinks=0, ReadOnly=True)
        excel.CalculateFull()
        with tempfile.TemporaryDirectory(prefix="aix-render-") as folder:
            for sheet in book.Worksheets:
                used = sheet.UsedRange
                rows, cols = used.Rows.Count, used.Columns.Count
                first_row, first_col = used.Row, used.Column
                for r in range(first_row, first_row + rows):
                    for c in range(first_col, first_col + cols):
                        cells += 1
                        if cells > MAX_CELLS:
                            break
                        cell = sheet.Cells(r, c)
                        shown = str(cell.Text or "")
                        address = cell.Address.replace("$", "")
                        if shown and set(shown) == {"#"}:
                            issues.append({"kind": "coluna_estreita", "sheet": sheet.Name, "cell": address,
                                           "column": c})
                        elif shown in _ERRORS:
                            issues.append({"kind": "erro_formula", "sheet": sheet.Name, "cell": address,
                                           "shown": shown})
                    label = str(sheet.Cells(r, first_col).Text or "").strip().lower()
                    if label in ("total", "totais", "soma", "total geral"):
                        for c in range(first_col + 1, first_col + cols):
                            cell = sheet.Cells(r, c)
                            try:                        # moeda chega do COM como Decimal
                                value = float(cell.Value) if cell.HasFormula and cell.Value is not None else None
                            except (TypeError, ValueError):
                                value = None
                            if value is not None:
                                totals.append({"sheet": sheet.Name, "cell": cell.Address.replace("$", ""),
                                               "calculated": value})
                for index in range(1, sheet.ChartObjects().Count + 1):
                    charts += 1
                    png = Path(folder) / f"chart-{charts}.png"
                    sheet.ChartObjects(index).Chart.Export(str(png), "PNG")
                    if not png.is_file() or not _image_has_content(png):
                        issues.append({"kind": "grafico_vazio", "sheet": sheet.Name, "chart": index})
        return {"available": True, "issues": issues, "totals": totals, "charts": charts,
                "cells": min(cells, MAX_CELLS), "engine": "excel"}
    finally:
        try:
            if book is not None:
                book.Close(SaveChanges=False)
        finally:
            if excel is not None:
                excel.Quit()
            pythoncom.CoUninitialize()


if __name__ == "__main__":                                         # pragma: no cover - roda só no processo filho
    try:
        result = _review_in_excel(Path(sys.argv[1]))
    except Exception as error:                                     # COM: nome da classe basta, sem caminho
        result = {"available": False, "reason": f"automação do Excel falhou ({type(error).__name__})"}
    print(json.dumps(result, ensure_ascii=False))
