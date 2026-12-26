"""Atalhos de roteamento sem modelo, na ordem em que o controlador os tenta.

O controlador (desktop/controller.py) e a bancada (scripts/bench_agents_offline.py) usam as mesmas funções: a
medição de "quanto se resolve sem IA" vale para o app porque não há uma segunda cópia da ordem.
"""
from __future__ import annotations

import re
from typing import Optional

# Comando direto: verbo de ação no começo e onde fazer. Vai ao planejador sem a chamada da conversa antes.
# Envio, exclusão, compra e referência ao que foi dito antes continuam passando pela conversa.
_COMMAND = re.compile(r"(?:por favor,? )?(?:escrev[ae]|digit[ae]|cri[ae]|mont[ae]|ger[ae]|organiz[ae])\b", re.I)
_DESTINATION = re.compile(r"\b(?:bloco de notas|notepad|word|excel|planilha|documento|pasta)\b", re.I)
_REFERS_BACK = re.compile(
    r"\?|\b(?:isso|isto|aquilo|ess[ea]s?|est[ea]s?|dess[ea]s?|dest[ea]s?|ness[ea]s?|nest[ea]s?|aquel[ea]s?|daquel[ea]s?|"
    r"el[ea]s?|dele|dela|outr[oa]s?|mesm[oa]s?|de novo|tamb[eé]m|anterior|[uú]ltim[oa]s?)\b", re.I)
_OUTWARD = re.compile(
    r"\b(?:whatsapp|teams|slack|e-?mails?|mensage\w*|mand\w*|envi\w*|apag\w*|exclu\w*|delet\w*|remov\w*|"
    r"compr\w*|pagu?[ae]\w*|publi[cq]\w*|post[ae]\w*|di[aá]rio)\b", re.I)      # Diário é do app: a conversa anota


def plain_command(said: str) -> bool:
    text = said.strip()
    return bool(_COMMAND.match(text) and _DESTINATION.search(text)
                and not _REFERS_BACK.search(text) and not _OUTWARD.search(text))

_PROJECT_SITE = re.compile(r"(?:abra|abre|abrir) o site do projeto(?: desta conversa)?[.!]?", re.I)


def _replace_in_notepad(said: str, session) -> Optional[dict]:
    """"Troque o texto do bloco de notas por X": só na aba confirmada; sem identidade, pergunta."""
    from core.chat_targets import replace_notepad
    from core.lexicon import norm
    replacement = replace_notepad(said)
    if replacement is None:
        return None
    target = session.target("app:notepad")
    if target and target.get("tab_identity") and ("bloco de notas" in norm(said) or session.focus == "app:notepad"):
        return {"analysis": "Substituir o texto da aba confirmada", "fast_path": "notepad_replace", "skills": [],
                "subtasks": [{"agent": "DESKTOP", "task": said, "original_task": said,
                              "params": {"app": "notepad", "replace_document": replacement, "continue": target}}]}
    return {"needs_clarification": True,
            "question": "Qual aba do Bloco de Notas devo editar? Não tenho identidade confirmada do documento."}


def _browser_site(said: str, session) -> Optional[dict]:
    """"Abra o X no Opera", ou "entre no YouTube" numa conversa que já escolheu navegador: sem modelo."""
    from core import user_browser
    asked = user_browser.open_site_request(said)
    if not asked:
        return None
    key = asked["browser"] or getattr(session, "browser", "")
    if not key:
        return None                       # nenhum navegador escolhido: os atalhos de sempre
    name = user_browser.name_of(key)
    if not user_browser.find(key):
        return {"needs_clarification": True,
                "question": f"Não encontrei o {name} neste computador. Abro no navegador padrão?"}
    return {"analysis": f"Abrir o site no {name}", "fast_path": "navegador_do_usuario", "skills": [],
            "subtasks": [{"agent": "WEB", "task": said, "original_task": said,
                          "params": {"action_type": "open", "url": asked["url"], "browser": key}}]}


def direct_plan(said: str, session, selection=None) -> tuple[Optional[dict], Optional[dict]]:
    """(plano pronto, plano da fonte citada). O segundo é o que autoriza o agente Web a abrir o endereço
    citado numa resposta anterior. Plano None: o pedido passa pelo resolvedor."""
    from agents.maestro import fast_file_plan
    from core.chat_targets import desktop_plan
    from core.web_read import literal_read_plan, literal_research_plan
    from core.web_research import cited_source_request

    replace = _replace_in_notepad(said, session)
    citation = cited_source_request(said, session)
    plan = (replace or citation or (fast_file_plan(said) if selection else None) or desktop_plan(said)
            or _browser_site(said, session) or literal_read_plan(said) or literal_research_plan(said))
    if not plan and _PROJECT_SITE.fullmatch(said.strip()):
        from core.existing_targets import existing_plan
        plan = existing_plan(said, session)
    # "Volte e escreva...": continua na aba já confirmada, em vez de abrir outra
    if plan and plan.get("fast_path") == "notepad_literal" and said.casefold().startswith("volte"):
        confirmed = session.target("app:notepad")
        if confirmed:
            plan["subtasks"][0]["params"]["continue"] = confirmed
    return plan, citation


def native_plan(res: dict, task: str, said: str, target: str) -> Optional[dict]:
    """Plano do que o resolvedor já decidiu sozinho: o site da conversa ou uma pasta."""
    if res.get("via") in ("site", "new_site"):
        return {"analysis": "Editar o site desta conversa" if target else "Criar o site", "fast_path": "site",
                "subtasks": [{"agent": "CODE", "task": task, "original_task": said, "params": {}}]}
    if res.get("via") == "folder":
        from agents.maestro import fast_file_plan
        return fast_file_plan(task)
    return None
