"""O que a pessoa procura nem sempre está nas notas: junta à busca do Cérebro o que já foi feito e o Diário.

As notas vêm da busca do Cérebro. Daqui saem as tarefas já executadas e, do Diário, só o aviso de que há algo
sobre o assunto: título e texto continuam saindo apenas por ler_do_diario, com a permissão da pessoa."""

from __future__ import annotations

from core.journal import tokens

_ROWS = 5


def _words(text: str) -> set[str]:
    return {word[:-1] if len(word) > 4 and word.endswith("s") else word for word in tokens(text)}


def _past_tasks(want: set[str]) -> list[str]:
    from desktop import history_store
    from mcp_server import task_row
    found = []
    for age, entry in enumerate(history_store.list_all(limit=None)):
        if entry.get("route") in ("conversa", "resposta"):
            continue                       # perguntas anteriores só devolveriam a própria pergunta
        have = _words(" ".join(str(entry.get(key) or "") for key in ("task", "input_task", "answer", "error", "result"))
                      + " " + str((entry.get("artifacts") or {}).get("folder") or ""))
        if want & have:
            found.append((-len(want & have), age, entry))
    return [task_row(entry, answer=True) for _, _, entry in sorted(found, key=lambda row: row[:2])[:_ROWS]]


def elsewhere(query: str, journal) -> str:
    """'' quando não há nada além das notas."""
    want = _words(query)
    if not want:
        return ""
    parts = []
    rows = _past_tasks(want)
    if rows:
        parts.append("Tarefas já feitas sobre isso:\n" + "\n".join(rows))
    diary = journal.about(query)
    if diary:
        parts.append(diary)
    return "\n\n".join(parts)
