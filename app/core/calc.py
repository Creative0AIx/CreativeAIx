"""Conta feita pelo código: o modelo pequeno erra aritmética. A conta direta nem passa por modelo; na que vem dentro
de um problema ("juros de 2% ao mês por 1 ano"), ele só escreve a expressão (ferramenta calcular da conversa)."""
from __future__ import annotations

import ast
import re
from decimal import Decimal, DivisionByZero, InvalidOperation, localcontext

_ASK = re.compile(r"^(?:quanto\s+(?:é|e|dá|da|fica|seria|são|sao)|calcule|calcula|me\s+(?:diz|diga|fala)\s+quanto\s+"
                  r"(?:é|e|dá|da)|qual\s+(?:é|e)\s+o\s+resultado\s+de)\s+(?P<expr>.+?)\s*[?.!]*$", re.I)
_ONLY_NUMBER = re.compile(r"[?.!,\s]+(?:responda\s+)?(?:só|somente|apenas)\s+(?:o\s+)?número[.!]?$", re.I)
_AVERAGE = re.compile(r"^(?:a\s+)?média\s+(?:de|entre|dos\s+números)\s+(.+)$", re.I)
_WORDS = (
    (r"r\$\s*", ""), (r"(?<=\d)\.(?=\d{3}(?!\d))", ""), (r"(?<=\d),(?=\d)", "."),
    (r"\s*(?:por cento|%)\s+de\s+", "*0.01*"), (r"\bdividido\s+por\b", "/"), (r"\bvezes\b", "*"), (r"×|(?<=\d)\s*x\s*(?=\d)", "*"),
    (r"÷", "/"), (r"\bmais\b", "+"), (r"\bmenos\b", "-"), (r"\s+ao\s+quadrado\b", "**2"),
)
_ALLOWED = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)


def _value(node, source: str) -> Decimal:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return Decimal(ast.get_source_segment(source, node))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_value(node.operand, source)
    if isinstance(node, ast.BinOp) and isinstance(node.op, _ALLOWED):
        left, right = _value(node.left, source), _value(node.right, source)
        if isinstance(node.op, ast.Pow):
            if abs(right) > 1200 or abs(left) > 10 ** 6 or abs(right) > 12 and abs(left) > 100:
                raise ValueError("potência grande demais")
            return left ** (int(right) if right == right.to_integral_value() else right)
        return {ast.Add: lambda: left + right, ast.Sub: lambda: left - right, ast.Mult: lambda: left * right,
                ast.Div: lambda: left / right}[type(node.op)]()
    raise ValueError("fora da conta")


def compute(expression: str) -> str:
    """Resultado de uma expressão com + - * / ** e parênteses. ValueError com o que corrigir."""
    text = " ".join(str(expression or "").split()).replace("^", "**")
    if not re.fullmatch(r"[\d\s.+\-*/()]{1,300}", text):
        raise ValueError("use só números com ponto decimal, + - * / ** e parênteses")
    try:
        with localcontext() as context:
            context.prec = 28
            value = _value(ast.parse(text, mode="eval").body, text)
            if not value.is_finite() or abs(value) > Decimal(10) ** 30:
                raise ValueError("resultado grande demais")
            return f"{value.quantize(Decimal('0.000001')).normalize():f}".replace(".", ",")
    except (DivisionByZero, ZeroDivisionError):
        raise ValueError("não dá para dividir por zero") from None
    except (SyntaxError, InvalidOperation, TypeError, RecursionError):
        raise ValueError("a expressão não está completa") from None


def answer(said: str) -> str:
    """Resposta pronta para uma conta feita em palavras ou símbolos; "" quando não é só uma conta."""
    text = " ".join(str(said or "").split())
    bare = bool(_ONLY_NUMBER.search(text))
    match = _ASK.match(_ONLY_NUMBER.sub("", text))
    if not match or len(text) > 200:
        return ""
    asked = match["expr"].strip()
    average = _AVERAGE.match(asked)
    if average:
        parts = [p for p in re.split(r",\s+|\s+e\s+", average[1]) if p]
        if len(parts) < 2 or not all(re.fullmatch(r"-?\d+(?:,\d+)?", p) for p in parts):
            return ""
        expression = "(" + "+".join(p.replace(",", ".") for p in parts) + f")/{len(parts)}"
    else:
        expression = asked.lower()
        for pattern, new in _WORDS:
            expression = re.sub(pattern, new, expression)
    if not re.fullmatch(r"[\d\s.+\-*/()]+", expression) or not re.search(r"\d\s*(?:\*\*|[+\-*/])", expression.replace(")", "")):
        return ""
    try:
        with localcontext() as context:
            context.prec = 28
            value = _value(ast.parse(expression.strip(), mode="eval").body, expression.strip())
            if not value.is_finite() or abs(value) > Decimal(10) ** 18:
                return ""
            rounded = value.quantize(Decimal("0.000001")).normalize()
    except (DivisionByZero, ZeroDivisionError):
        return "Não dá para dividir por zero."
    except (SyntaxError, ValueError, InvalidOperation, TypeError, RecursionError):
        return ""
    shown = f"{rounded:f}".replace(".", ",")
    return shown if bare else f"{asked[:1].upper() + asked[1:]} = {shown}"
