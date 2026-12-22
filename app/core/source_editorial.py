"""Avaliação semântica e editorial das fontes lidas, sem chamada extra ao modelo.

O julgamento (relevância, tipo de fonte) vem junto da síntese e é DECLARAÇÃO do modelo. O host confere o que dá
para conferir: o trecho citado existe na página, o domínio é o pedido ou é público/acadêmico, há data declarada.
Sem trecho conferido, a relevância fica "não comprovada". Nada aqui atesta que a fonte está certa.
"""
from __future__ import annotations

import json
import re
import unicodedata
from urllib.parse import urlsplit

MARK = "<<<FONTES>>>"
RELEVANCE = ("alta", "media", "baixa", "nenhuma")
KINDS = ("oficial", "primaria", "imprensa", "comercial", "comunidade", "opiniao")
_LABELS = {"media": "média", "primaria": "primária", "opiniao": "opinião"}
_PUBLIC = re.compile(r"\.(?:gov|edu|jus|leg|mil)(?:\.[a-z]{2})?$")

INSTRUCTION = f"""
Depois da resposta, escreva em uma linha separada {MARK} e, em seguida, um array JSON com um item por fonte:
{{"id":"P1","relevancia":"alta|media|baixa|nenhuma","tipo":"{'|'.join(KINDS)}","trecho":"..."}}
"trecho" é uma cópia LITERAL, de 20 a 200 caracteres, do texto da fonte que responde ao pedido; sem um trecho que
responda, use relevancia "nenhuma" e trecho vazio. O bloco é metadado: não o mencione na resposta."""


def _plain(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text or "").casefold().split())


def split(answer: str) -> tuple[str, list]:
    """Separa a resposta do bloco de avaliação. Bloco ausente ou ilegível devolve a lista vazia."""
    if not isinstance(answer, str) or MARK not in answer:
        return answer, []
    body, _, tail = answer.partition(MARK)
    body = re.sub(r"\n\s*```(?:json)?\s*$", "", body.rstrip()).rstrip()
    found = re.search(r"\[.*\]", tail, re.S)
    try:
        rows = json.loads(found[0]) if found else []
    except (ValueError, RecursionError):
        rows = []
    return body, rows if isinstance(rows, list) else []


def assess(documents: list, rows: list, domain: str = "") -> dict:
    """{id da fonte: avaliação}. Toda fonte lida recebe os sinais do host, com ou sem julgamento do modelo."""
    declared = {r.get("id"): r for r in rows if isinstance(r, dict)}
    result = {}
    for doc in documents:
        row = declared.get(doc["id"]) or {}
        host = (urlsplit(doc["url"]).hostname or "").rstrip(".")
        relevance = str(row.get("relevancia", "")).lower().replace("é", "e")
        kind = unicodedata.normalize("NFKD", str(row.get("tipo", "")).lower()).encode("ascii", "ignore").decode()
        quote = row.get("trecho") if isinstance(row.get("trecho"), str) else ""
        confirmed = len(quote.strip()) >= 20 and _plain(quote) in _plain(doc["text"])
        result[doc["id"]] = {
            "relevance": relevance if relevance in RELEVANCE else "",
            "kind": kind if kind in KINDS else "",
            "quote": quote.strip()[:200] if confirmed else "",
            "quote_confirmed": confirmed,
            "requested_domain": bool(domain) and (host == domain or host.endswith("." + domain)),
            "public_domain": bool(_PUBLIC.search(host)),
            "dated": bool(doc.get("date_claims")),
        }
    return result


def describe(value: dict) -> str:
    """Uma linha para o relatório de cobertura, separando o que foi conferido do que o modelo declarou."""
    checked = []
    if value["requested_domain"]:
        checked.append("domínio pedido")
    elif value["public_domain"]:
        checked.append("domínio governamental ou acadêmico")
    checked.append("data declarada pela página" if value["dated"] else "sem data declarada")
    if not value["relevance"]:
        return "Avaliação: " + ", ".join(checked) + ". Relevância não avaliada."
    name = _LABELS.get(value["relevance"], value["relevance"])
    if value["relevance"] != "nenhuma" and not value["quote_confirmed"]:
        name = "não comprovada (o trecho citado pelo modelo não está na página)"
    elif value["quote_confirmed"]:
        checked.append("trecho conferido na página")
    kind = f", fonte {_LABELS.get(value['kind'], value['kind'])}" if value["kind"] else ""
    return f"Avaliação: relevância {name}{kind} (julgamento do modelo); " + ", ".join(checked) + "."
