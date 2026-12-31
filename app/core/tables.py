"""Tabela lida do disco (.csv ou .xlsx) e conta feita pelo código.

O modelo pequeno inventa valores e erra soma; aqui ele só escolhe as colunas. Usado pela ação sum_table e pelo
planejador de planilhas, documentos e código quando o pedido cita uma tabela que existe.
"""
from __future__ import annotations

import csv
import io
import os
import re
from pathlib import Path

from core.file_tools import MAX_TEXT_FILE, _cell

EXTENSIONS = (".csv", ".xlsx")
MAX_ROWS = 5000
SAMPLE_ROWS = 60
SHORT_LIST = 40
HOW = {"soma": "Soma", "media": "Média", "contagem": "Contagem", "maior": "Maior valor", "menor": "Menor valor"}
_ALIASES = {"": "soma", "sum": "soma", "total": "soma", "avg": "media", "average": "media", "mean": "media",
            "count": "contagem", "quantidade": "contagem", "max": "maior", "maximo": "maior", "min": "menor", "minimo": "menor"}
_MONTH = re.compile(r"(\d{4})-(\d{2})(?:-\d{2})?(?:[ T].*)?|\d{2}/(\d{2})/(\d{4})")


def _key(text) -> str:
    from core.paths import _norm
    return " ".join(_norm(str(text)).split())


def read(path: str) -> tuple[list, list]:
    """-> (cabeçalho, linhas). ValueError com o motivo em português."""
    name = os.path.basename(path)
    if not os.path.isfile(path) or not path.lower().endswith(EXTENSIONS):
        raise ValueError(f"Não encontrei a tabela {name}.")
    if os.path.getsize(path) > MAX_TEXT_FILE * 4:
        raise ValueError(f"{name} é grande demais para eu somar.")
    if path.lower().endswith(".csv"):
        data = Path(path).read_bytes()
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", errors="replace")
        head = text.splitlines()[0] if text.strip() else ""
        delimiter = max((";", ",", "\t"), key=head.count)
        rows = [[_cell(c.strip()) for c in row] for row in csv.reader(io.StringIO(text), delimiter=delimiter)]
    else:
        import zipfile

        from openpyxl import load_workbook
        try:
            book = load_workbook(path, read_only=True, data_only=True)
        except (OSError, KeyError, ValueError, zipfile.BadZipFile):
            raise ValueError(f"Não consegui abrir {name}.") from None
        try:
            rows = [["" if v is None else v.date().isoformat() if hasattr(v, "date") else v for v in row]
                    for row in book.active.iter_rows(values_only=True)]
        finally:
            book.close()
    rows = [row for row in rows if any(v not in ("", None) for v in row)]
    if len(rows) < 2:
        raise ValueError(f"{name} não tem linhas de dados.")
    if len(rows) - 1 > MAX_ROWS:
        raise ValueError(f"{name} tem mais de {MAX_ROWS} linhas.")
    header = [str(v).strip() for v in rows[0]]
    body = [(row + [""] * len(header))[:len(header)] for row in rows[1:]]
    # A linha de total no fim entraria duas vezes na soma
    if len(body) > 1 and _key(body[-1][0]) in ("total", "total geral", "soma"):
        body.pop()
    return header, body


def column(header: list, asked: str) -> int:
    """Coluna pelo nome (sem acento nem maiúscula). ValueError diz quais existem: o modelo refaz com o nome certo."""
    wanted = _key(asked)
    found = [i for i, name in enumerate(header) if _key(name) == wanted]
    if len(found) != 1:
        raise ValueError(f"A tabela não tem a coluna {asked}. As colunas são: {', '.join(header)}.")
    return found[0]


def how_of(asked) -> str:
    key = _key(asked or "")
    return _ALIASES.get(key, key)


def check(path: str, params: dict) -> str:
    """Motivo para o planejador refazer (coluna que não existe, conta desconhecida); "" = pode executar."""
    try:
        summarize(path, params["column"], str(params.get("by") or ""), how_of(params.get("how")))
    except ValueError as error:
        return str(error)
    return ""


def _numeric(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def summarize(path: str, value: str, by: str = "", how: str = "soma") -> dict:
    """{"groups": [(nome, resultado)], "all": resultado, "skipped": linhas sem número}. by="mes" agrupa pela data."""
    header, body = read(path)
    if how not in HOW:
        raise ValueError(f"Conta não aceita: {how}. Use {', '.join(HOW)}.")
    amount = column(header, value)
    month = _key(by) in ("mes", "por mes") and "mes" not in map(_key, header)
    if month:
        dated = [i for i in range(len(header)) if all(_MONTH.fullmatch(str(row[i])) for row in body)]
        if len(dated) != 1:
            raise ValueError(f"Não achei uma coluna de data para agrupar por mês. As colunas são: {', '.join(header)}.")
    group = dated[0] if month else column(header, by) if by.strip() else None
    groups: dict = {}
    skipped = 0
    for row in body:
        if how != "contagem" and not _numeric(row[amount]):
            skipped += 1
            continue
        label = "" if group is None else str(row[group])
        if month:
            found = _MONTH.fullmatch(label)
            label = f"{found[1] or found[4]}-{found[2] or found[3]}"
        groups.setdefault(label, []).append(row[amount])
    if not groups:
        raise ValueError(f"A coluna {header[amount]} não tem números.")

    def result(values):
        if how == "contagem":
            return len(values)
        total = {"soma": sum, "media": lambda v: sum(v) / len(v), "maior": max, "menor": min}[how](values)
        return round(total, 2) if isinstance(total, float) else total

    names = sorted(groups) if month else list(groups)
    return {"groups": [(name, result(groups[name])) for name in names if group is not None],
            "all": result([v for values in groups.values() for v in values]), "skipped": skipped,
            "by": "mês" if month else header[group] if group is not None else "", "value": header[amount]}


def shown(value) -> str:
    if not _numeric(value):
        return str(value)
    text = f"{value:,.2f}" if isinstance(value, float) and not value.is_integer() else f"{value:,.0f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def describe(path: str, found: dict, how: str) -> str:
    title = f"{HOW[how]} de {found['value']}" + (f" por {found['by']}" if found["by"] else "")
    lines = [f"{title}, em {os.path.basename(path)}:"]
    lines += [f"- {name or '(vazio)'}: {shown(value)}" for name, value in found["groups"][:SHORT_LIST]]
    if len(found["groups"]) > SHORT_LIST:
        lines.append(f"(mais {len(found['groups']) - SHORT_LIST} grupos)")
    lines.append(f"\n{'Total' if how in ('soma', 'contagem') else 'Na tabela toda'}: {shown(found['all'])}")
    if found["skipped"]:
        lines.append(f"{found['skipped']} linha(s) sem número em {found['value']} ficaram de fora.")
    return "\n".join(lines)


_CITED = re.compile(r"[^\s\"'<>|?*\\/]+\.(?:csv|xlsx)\b", re.I)


def cited(task: str) -> list[str]:
    """Tabelas citadas no pedido que existem no escopo dele (caminho completo ou nome na pasta citada)."""
    names = list(dict.fromkeys(_CITED.findall(task or "")))
    if not names:
        return []
    from core.file_contracts import request_roots
    found = []
    for root in request_roots(task):
        for name in names:
            path = root if os.path.basename(root).casefold() == name.casefold() else os.path.join(root, name)
            if os.path.isfile(path) and path not in found:
                found.append(path)
    return found[:3]


def _raw_start(path: str, header: list) -> str:
    """O começo do arquivo como está no disco: quem escreve um programa precisa do separador e do formato reais."""
    if path.lower().endswith(".csv"):
        from core.file_tools import _csv_text
        return "\n".join(_csv_text(path)[0].splitlines()[:4])
    return "Colunas: " + ", ".join(map(str, header))


def context_for(task: str, code: bool = False) -> str:
    """O que as tabelas citadas têm de verdade, para o planejador usar em vez de inventar. "" sem tabela citada.
    code: vai virar programa, que faz a própria conta; recebe só o caminho e o começo do arquivo."""
    parts = []
    said = _key(task)
    for path in cited(task):
        try:
            header, body = read(path)
        except ValueError:
            continue
        if code:
            parts.append(f"{path} ({len(body)} linhas) começa assim:\n{_raw_start(path, header)}")
            continue
        lines = [f"{os.path.basename(path)} (caminho {path}; {len(body)} linhas). Colunas: {'; '.join(header)}"]
        lines += ["; ".join(map(str, row)) for row in body[:SAMPLE_ROWS]]
        if len(body) > SAMPLE_ROWS:
            lines.append(f"(só as {SAMPLE_ROWS} primeiras linhas; as somas abaixo são da tabela inteira)")
        numbers = [name for i, name in enumerate(header) if all(_numeric(row[i]) or row[i] == "" for row in body)
                   and any(_numeric(row[i]) for row in body)]
        labels = [name for i, name in enumerate(header) if name not in numbers
                  and len({str(row[i]) for row in body}) <= min(SHORT_LIST, max(1, len(body) - 1))]
        # As somas que a pessoa citou ("por vendedor"); as outras viravam seções que ninguém pediu
        groups = [*labels[:4], "mes"]
        groups = [g for g in groups if re.search(rf"\b{re.escape(_key(g))}(?:es|s)?\b", said)] or groups
        for number in numbers[:2]:
            for label in groups:
                try:
                    total = summarize(path, number, label)
                except ValueError:
                    continue
                lines.append(f"Soma de {number} por {total['by']}: "
                             + "; ".join(f"{name} = {value}" for name, value in total["groups"][:SHORT_LIST])
                             + f"; total = {total['all']}")
        parts.append("\n".join(lines))
    if code and parts:
        return "\nARQUIVO DE DADOS CITADO (lido agora do disco; use este caminho, separador e colunas):\n" + "\n\n".join(parts)
    return ("\nDADOS REAIS DAS TABELAS CITADAS (lidos agora do disco; use só estes valores e estas somas prontas, "
            "nunca invente linhas):\n" + "\n\n".join(parts)) if parts else ""
