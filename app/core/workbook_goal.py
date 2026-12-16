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
    """Only adjacent label/value pairs. Never evaluate arbitrary Excel expressions."""
    from openpyxl.utils import get_column_letter
    if not contract.pairs or len(wb.worksheets) != 1:
        return False, "Não foi possível identificar as notas sem ambiguidade."
    sheet = wb.worksheets[0]
    if (sheet.max_row or 0) > 2000 or (sheet.max_column or 0) > 100:
        return False, "A planilha excede o limite da conferência de notas."
    labels = dict(contract.pairs)
    found = {}
    for row in sheet.iter_rows(max_row=sheet.max_row or 2000,
                               max_col=sheet.max_column or 100):
        for index, cell in enumerate(row):
            if not isinstance(cell.value, str):
                continue
            label = fold(cell.value)
            if label not in labels and not (contract.mean and label == "media"):
                continue
            if label in found or index + 1 == len(row):
                return False, "Rótulo duplicado ou valor ausente em " + cell.coordinate
            found[label] = (cell.row, index + 2, row[index + 1].value)
    for ordinal, (name, grade) in enumerate(contract.pairs, 1):
        if name not in found:
            return False, f"Nota {ordinal} do pedido ausente."
        r, c, actual = found[name]
        if type(actual) not in (float, int) or Decimal(str(actual)) != grade:
            return False, f"Nota divergente em {get_column_letter(c)}{r}."
    if contract.mean:
        if "media" not in found:
            return False, "Linha de média ausente."
        _, _, value = found["media"]
        positions = sorted(found[name][:2] for name in labels)
        first, col = positions[0]
        letter = get_column_letter(col)
        if type(value) in (float, int) and not contract.formula:
            if abs(Decimal(str(value)) - sum(labels.values()) / len(labels)) > Decimal("1e-10"):
                return False, "Média diferente da calculada a partir do pedido."
        elif (positions != [(first + i, col) for i in range(len(labels))]
              or not re.fullmatch(rf"=AVERAGE\(\$?{letter}\$?{first}:\$?{letter}\$?{positions[-1][0]}\)", str(value).upper())):
            return False, "Fórmula da média ausente ou intervalo incorreto."
    return True, "Notas solicitadas conferidas" + (" e média conferida." if contract.mean else ".")
