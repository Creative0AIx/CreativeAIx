"""Recibo efêmero do leitor público. Só comprova entrega de links em consulta delimitada."""
from contextvars import ContextVar
from contextlib import contextmanager
import hashlib
import re
from urllib.parse import urlsplit

_observed = ContextVar("observed_sources", default=None)


@contextmanager
def observe():
    records = {}
    token = _observed.set(records)
    try:
        yield records
    finally:
        _observed.reset(token)


def remember(doc):
    records = _observed.get()
    if records is not None:
        records[doc["url"]] = hashlib.sha256(doc["text"].encode()).hexdigest()


def contract(task):
    from core.web_read import literal_research_plan
    plan = literal_research_plan(task)
    if plan and plan.get("fast_path") == "pesquisa_composta":
        task = plan["subtasks"][-1]["task"]
    m = re.fullmatch(
        r"(?:pesquise|busque|procure) (?:sobre )?([\w +\-]{2,80}) no (?:site|domínio) "
        r"([a-z0-9-]+(?:\.[a-z0-9-]+)+) e (?:cite|liste|traga) (dois|duas|três|[2-6]) "
        r"(?:links|fontes)(?: oficiais)?[.!]?", task.strip(), re.I)
    if not m or re.search(r"\b(?:e|ou|sem|não|compare|resuma|explique|analise|atuais|recentes)\b", m[1], re.I):
        return None
    count = int(m[3]) if m[3].isdigit() else 3 if m[3].lower() == "três" else 2
    return m[1], m[2].lower(), count


def matching_passage(text, terms, numbers):
    from core.web_research import topic_terms
    # Overlap adjacent text to preserve paragraphs around page-section boundaries.
    if not terms:
        return None
    for start in range(0, len(text), 800):
        passage = text[start:start+2000]
        if terms <= topic_terms(passage) and numbers <= set(re.findall(r"\b\d+\b", passage)):
            return hashlib.sha256(passage.encode()).hexdigest()
    return None


def verify(task, row, observed):
    from core.web_research import matches_domain, topic_terms
    spec = contract(task)
    if not spec:
        return None
    topic, domain, count = spec
    terms = topic_terms(topic) - {"para", "uma"}
    urls = set()
    passages = []
    result = row.get("result") or ""
    if not isinstance(result, str):
        return None
    numbers = set(re.findall(r"\b\d+\b", topic))
    for source in row.get("web_sources") or ():
        if not isinstance(source, dict):
            return None
        url, text = source.get("url"), source.get("text")
        if not isinstance(url, str) or not isinstance(text, str) or source.get("origin") != "public_browser":
            return None
        try:
            parts = urlsplit(url)
        except ValueError:
            return None
        digest = hashlib.sha256(text.encode()).hexdigest()
        if (parts.scheme != "https" or parts.username is not None or not matches_domain(url, domain)
                or not text.strip() or digest != observed.get(url) or source.get("sha256") != digest
                or not re.search(r"(?:^|[\s(<])" + re.escape(url) + r"(?=\s|$|\))", result)):
            return None
        passage = matching_passage(text, terms, numbers)
        if passage:
            key = (parts.hostname, parts.path.rstrip("/"), parts.query)
            if key not in urls:
                urls.add(key)
                passages.append({"url": url, "passage_sha256": passage})
    if len(urls) < count:
        return None
    return dict(action="browser_task", method="observed_domain_links", ok=True, count=len(urls),
                observed=f"{len(urls)} páginas distintas do domínio pedido, com texto e links conferidos.",
                passages=passages,
                scope="links e trechos por correspondência de termos; qualidade editorial não atestada")
