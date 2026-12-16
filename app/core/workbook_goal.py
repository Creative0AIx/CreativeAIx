"""Independent, deliberately narrow contract for explicit named grades."""
from dataclasses import dataclass
from decimal import Decimal
import re
import unicodedata


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", str(text).casefold())
                   if not unicodedata.combining(c)).strip()


@dataclass(frozen=True)
class Grades:
    pairs: tuple[tuple[str, Decimal], ...]
    mean: bool
    formula: bool


def extract(goal):
    text = fold(goal or "")
    start = re.search(r"\bnotas\s*:?\s*(?=[a-z]+\s*[:=]?\s+\d)", text)
    if not start:
        if re.search(r"\bnotas\b.{0,80}\d", text) and "media" in text:
            return Grades((), True, False)
        return None
    tail = text[start.end():]
    pairs = []
    while True:
        match = re.match(r"([a-z]+)\s*[:=]?\s+(\d{1,10}(?:[.,]\d{1,8})?)(?!\d|[.,]\d)", tail)
        if not match:
            break
        pairs.append((match[1], Decimal(match[2].replace(",", "."))))
        tail = re.sub(r"^(?:\s*[,;]\s*|\s+e\s+)", "", tail[match.end():], count=1)
    if not pairs:
        return None
    mean = bool(re.search(r"\bmedia\b", tail))
    if len(dict(pairs)) != len(pairs) or re.search(r"\d", tail):
        return Grades((), mean, False)
    return Grades(tuple(pairs), mean, mean and bool(re.search(r"\bformula\b", tail)))


def compare(wb, contract):
    """Compare independent requirements. Keep names and values out of telemetry."""
    from openpyxl.utils import get_column_letter
    checks = []

    def add(label, state, detail):
        checks.append({"label": label, "state": state, "detail": detail})

    if not contract.pairs or len(wb.worksheets) != 1:
        add("Notas", "unknown", "Não foi possível identificar as notas sem ambiguidade.")
        return checks
    sheet = wb.worksheets[0]
    if not sheet.max_row or not sheet.max_column or sheet.max_row > 2000 or sheet.max_column > 100:
        add("Notas", "unknown", "Dimensões fora do limite de conferência.")
        return checks
    labels = dict(contract.pairs)
    found = {}
    for row in sheet.iter_rows():
        for index, cell in enumerate(row):
            if not isinstance(cell.value, str):
                continue
            label = fold(cell.value)
            if label in labels or (contract.mean and label == "media"):
                value = row[index + 1].value if index + 1 < len(row) else None
                found.setdefault(label, []).append((cell.row, index + 2, value))
    positions = []
    for ordinal, (name, grade) in enumerate(contract.pairs, 1):
        title = f"Nota {ordinal} do pedido"
        matches = found.get(name, [])
        if len(matches) != 1:
            add(title, "refuted", "Rótulo duplicado." if matches else "Rótulo ausente.")
            continue
        r, c, actual = matches[0]
        positions.append((r, c))
        match = type(actual) in (float, int) and Decimal(str(actual)) == grade
        add(title, "proved" if match else "refuted",
            f"Valor {'conferido' if match else 'divergente'} em {get_column_letter(c)}{r}.")
    if not contract.mean:
        return checks
    if len(found.get("media", [])) != 1:
        add("Média", "refuted", "Linha ausente ou duplicada.")
        return checks
    _, _, value = found["media"][0]
    if type(value) in (float, int) and not contract.formula:
        correct = abs(Decimal(str(value)) - sum(labels.values()) / len(labels)) <= Decimal("1e-10")
    elif len(positions) != len(labels):
        add("Média", "unknown", "Faltam referências únicas para conferir a fórmula.")
        return checks
    else:
        positions.sort()
        first, col = positions[0]
        letter = get_column_letter(col)
        pattern = rf"=AVERAGE\(\$?{letter}\$?{first}:\$?{letter}\$?{positions[-1][0]}\)"
        correct = (positions == [(first + i, col) for i in range(len(labels))]
                   and bool(re.fullmatch(pattern, str(value).upper())))
    add("Média", "proved" if correct else "refuted",
        "Cálculo conferido." if correct else "Valor ou intervalo da média incorreto.")
    return checks
