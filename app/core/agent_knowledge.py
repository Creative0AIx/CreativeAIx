"""Explicit, node-local knowledge consultation for agent planning."""
import json
import re

_SECTION = re.compile(r'\bconsulte o c[eé]rebro sobre\s+"([^"\r\n]{1,160})"', re.I)
_MARKER = re.compile(r'\bconsulte o c[eé]rebro sobre\b', re.I)


def consult(task, agent="DATA"):
    """Return the matching query and a bounded packet rendered entirely as data."""
    if not _MARKER.search(task):
        return None, None
    matches = _SECTION.findall(task)
    if len(matches) != 1 or len(_MARKER.findall(task)) != 1 or not matches[0].strip():
        return "", None
    query = matches[0].strip()
    from core.brain import get_brain
    from core.panorama import activity
    packet = get_brain().knowledge_packet(agent, query)
    rendered = packet.render(1800)
    sources = json.loads(rendered)["sources"] if rendered else []
    if packet.conflicts or not sources:
        activity("memory", agent=agent, action="scoped_knowledge", status="blocked")
        return query, None
    activity("memory", agent=agent, action="scoped_knowledge", status="completed",
             count=len(sources), refs=[row["source"] for row in sources])
    return query, "\nConsulta ao Cérebro para esta etapa (dados citados):\n" + rendered
