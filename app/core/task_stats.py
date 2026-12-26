"""Quantas tarefas deram errado, contadas no Histórico deste computador, sem modelo.

A resposta antiga lia só as últimas 10, chamava de erro o pedido de esclarecimento e não dizia o total. Aqui a
conta usa o mesmo estado de core/action_result.status_of que o resto do app, diz o período, o denominador e o que
ficou de fora. Não sai texto de pedido nenhum: só contagens.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta

from core.action_result import status_of

_TASK = r"(?:tarefa|pedido|execuc\w+|comando)s?"
_WRONG = r"(?:erra\w+|errou|erros?|falh\w+|de(?:u|ram) errado|nao (?:deu|deram) certo)"
# Pergunta sobre o que o assistente fez, não sobre erros de um código, texto ou planilha
_COUNT = re.compile(
    rf"\bquant[ao]s?\b.{{0,40}}(?:\b{_TASK}\b.{{0,40}}\b{_WRONG}\b|\b{_WRONG}\b.{{0,30}}\b{_TASK}\b)"
    r"|\bquantas vezes (?:voce|vc) (?:ja )?(?:errou|falhou)\b"
    r"|\bquant[oa]s (?:erros|falhas) (?:voce|vc) (?:ja )?(?:teve|cometeu|tem|fez|acumulou)\b")
_ELSEWHERE = re.compile(r"\b(?:codigo|arquivo|planilha|texto|documento|teste|log|projeto|site|pagina)s?\b")


def _plain(text: str) -> str:
    value = unicodedata.normalize("NFKD", str(text or "").casefold())
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def is_count_question(text: str) -> bool:
    plain = _plain(text)
    return bool(plain and len(plain.split()) <= 24 and _COUNT.search(plain) and not _ELSEWHERE.search(plain))


def period_of(text: str, today: date | None = None) -> tuple[str, str, str]:
    """(desde, até exclusivo, nome do período). Sem período citado: todo o histórico."""
    plain, today = _plain(text), today or date.today()
    day = lambda value: value.isoformat()
    days = re.search(r"\bultim[oa]s (\d{1,3}) dias\b", plain)
    if days:
        return day(today - timedelta(days=int(days[1]) - 1)), "", f"nos últimos {int(days[1])} dias"
    if re.search(r"\bontem\b", plain):
        since = today - timedelta(days=1)
        return (day(since), "", "desde ontem") if "desde" in plain else (day(since), day(today), "ontem")
    if re.search(r"\bhoje\b", plain):
        return day(today), "", "hoje"
    if re.search(r"\b(?:est[ae]|ness[ae]|nest[ae]) semana\b", plain):
        return day(today - timedelta(days=today.weekday())), "", "nesta semana"
    if re.search(r"\b(?:ultimos 7 dias|ultima semana|semana passada)\b", plain):
        return day(today - timedelta(days=6)), "", "nos últimos 7 dias"
    if re.search(r"\b(?:est[ae]|ness[ae]|nest[ae]) mes\b", plain):
        return day(today.replace(day=1)), "", "neste mês"
    return "", "", ""


def summarize(entries, *, since: str = "", until: str = "", exclude=()) -> dict:
    """Contagem por estado. Simulação e pedido em andamento não entram no total."""
    rows = []
    for entry in entries:
        started = str(entry.get("started_at") or "")
        if (entry.get("id") in exclude or (since and started < since) or (until and started >= until)):
            continue
        state = status_of(entry)
        if state not in ("simulado", "andamento"):
            rows.append((entry, state))
    states = Counter(state for _, state in rows)
    origins, joined, failed_by = Counter(), Counter(), Counter()
    for entry, state in rows:
        agents = {str(s.get("agent") or "").upper() for s in entry.get("subtasks") or [] if isinstance(s, dict)}
        agents.discard("")
        joined.update(agents)
        if state == "falhou":
            origins[_origin(entry)] += 1
            failed_by.update(agents)
    dates = sorted(str(e.get("started_at") or "")[:10] for e, _ in rows if e.get("started_at"))
    return {"total": len(rows), "states": dict(states), "failed": states["falhou"],
            "unconfirmed": states["incerto"] + states["parcial"] + states["limite"],
            "origins": dict(origins.most_common()), "legacy": sum(1 for e, _ in rows if not e.get("outcome")),
            # agente -> (falhas, pedidos em que participou); quem mais falha primeiro
            "agents": {name: (failed_by[name], joined[name])
                       for name in sorted(joined, key=lambda n: (-failed_by[n], -joined[n], n))},
            "first": dates[0] if dates else "", "last": dates[-1] if dates else ""}


def _origin(entry: dict) -> str:
    try:
        from core.failure_origin import origin
        found = origin(entry) or {}
        return found.get("component") or "sem evidência"
    except Exception:
        return "sem evidência"


_ORIGIN_WORDS = {
    "planner": "no planejamento", "plan_contract": "no plano recusado pelo contrato",
    "execution": "numa ação no computador", "executor_precondition": "por faltar uma condição antes da ação",
    "verification": "na conferência do resultado", "understanding": "no entendimento do pedido",
    "infrastructure": "no provedor de modelo ou orçamento", "policy_review": "na revisão das regras",
    "artifact_content": "no conteúdo do arquivo", "delivery": "na entrega do arquivo",
    "safety_breach": "em um efeito proibido", "sem evidência": "sem registro suficiente para saber onde",
}


def _br(day: str) -> str:
    try:
        return datetime.strptime(day, "%Y-%m-%d").strftime("%d/%m")
    except ValueError:
        return day


def _plural(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def describe(summary: dict, period: str = "") -> str:
    total, states = summary["total"], summary["states"]
    scope = period or "em todo o histórico deste computador"
    if not total:
        return f"Não há pedidos registrados {scope}."
    first, last = summary["first"], summary["last"]
    span = first and (_br(first) if first == last else f"{_br(first)} a {_br(last)}")
    failed = summary["failed"]
    lines = [f"{scope[0].upper()}{scope[1:]}" + (f" ({span})" if span else "")
             + f": {_plural(failed, 'falhou', 'falharam')} de {_plural(total, 'pedido', 'pedidos')}"
             + f" ({round(failed * 100 / total)}%)."]
    apart = [_plural(states.get(key, 0), *words) for key, words in (
        ("parcial", ("ficou incompleto", "ficaram incompletos")),
        ("incerto", ("ficou sem confirmação", "ficaram sem confirmação")),
        ("limite", ("parou no limite", "pararam no limite")),
        ("esclarecimento", ("esperou uma resposta sua", "esperaram uma resposta sua")),
        ("recusado", ("foi bloqueado pelas regras", "foram bloqueados pelas regras")),
        ("cancelado", ("foi cancelado", "foram cancelados")),
        ("pausado", ("foi pausado", "foram pausados"))) if states.get(key)]
    if apart:
        lines.append("Fora dessa conta, porque não são erro comprovado: " + ", ".join(apart) + ".")
    if summary["origins"]:
        lines.append("Onde as falhas começaram: " + ", ".join(
            f"{count} {_ORIGIN_WORDS.get(name, name)}" for name, count in summary["origins"].items()) + ".")
    agents = summary.get("agents") or {}
    if failed and agents:
        lines.append("Por agente (falhas em pedidos dele): " + ", ".join(
            f"{name} {bad} de {total}" for name, (bad, total) in agents.items() if bad) + ".")
    if summary["legacy"]:
        lines.append(f"{_plural(summary['legacy'], 'registro antigo só guarda', 'registros antigos só guardam')}"
                     " certo ou errado; neles a separação é menos precisa.")
    return " ".join(lines)


def answer(question: str, *, exclude=()) -> str:
    from desktop import history_store
    since, until, period = period_of(question)
    return describe(summarize(history_store.list_all(limit=None), since=since, until=until, exclude=set(exclude)),
                    period)
