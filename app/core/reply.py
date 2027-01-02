"""
A resposta do assistente ao fim de cada pedido (texto na tela e, na voz, falada).

Como numa conversa com uma IA: em vez de so "Tarefa concluida", uma frase
natural que conta o que foi feito e o dado pedido ("O dolar ta R$ 5,12.").
- speak=True so quando acrescenta algo (dado lido ou falha): na voz a
  confirmacao ja foi dita na hora ("Beleza, abrindo o Excel"), nao repetir.
"""

from __future__ import annotations

import re
from typing import Callable, Optional

SYSTEM = """Você é o assistente de um agente que usa o PC do usuário. Escreva a resposta ao usuário
depois de um pedido executado. O tamanho é o do que foi pedido:
- Uma ação (abrir, criar, mudar): uma frase com o que foi feito.
- Saber algo: o DADO primeiro, completo e só o que está no resultado; depois, se houver, de onde veio.
- CONFERIDO: não quer dizer que a ação rodou e ninguém viu o efeito. Diga que fez e que não conseguiu conferir.
- Se falhou: diga o que deu errado em palavras simples (só o que está no RESULTADO — nunca invente
  causa, ex.: não diga "não está instalado" se o resultado não diz isso) e uma sugestão do que tentar.
- Se o resultado tem uma lista e a pessoa pediu a lista, dê os itens, um por linha. Se não pediu, diga quantos são.
- Não leia URLs, caminhos, ids nem nomes técnicos de passos.
JEITO DE FALAR:
{style}
Responda só a frase."""


def _clean(text: str, limit: int = 700) -> str:
    from core.voice.tts import clean_for_speech
    return clean_for_speech(text or "", limit)


def informative(summary: str, success: bool) -> bool:
    s = _clean(summary)
    return (not success) or bool(re.search(r"\d", s)) or len(s) > 70


def _default_llm(system: str, user: str) -> str:
    from core.ai_client import get_client
    from core.config import get_config
    cfg = get_config()
    return get_client().message(model=cfg.get_model("resolver"), system=system, user_content=user,
                                max_tokens=800, effort="low", agent="REPLY")


def failure_text(error: str, limit: int = 300, state: str = "falhou") -> str:
    """Sem prova não é o mesmo que falhar: a música já tinha parado e o app dizia "não consegui concluir".

    Quem diz se falhou é o estado do pedido (core/action_result.status_of), não as palavras do motivo."""
    said = re.sub(r"^[\W_]+(?=\w)", "", (error or "")).strip()[:limit]
    return f"Não consegui concluir. {said}".strip() if state == "falhou" or not said else said


def compose(said: str, task: str, summary: str, success: bool, error: str = "",
            recent: Optional[list] = None, llm: Optional[Callable[[str, str], str]] = None,
            state: str = "falhou") -> dict:
    """-> {"text": frase para a tela, "speak": falar em voz alta?}"""
    s = _clean(summary)
    from core.ai_client import local_brain
    if llm is None and not success and local_brain():
        # O modelo pequeno inventava a causa ("já fechei o navegador para você"): vale o erro registrado
        return {"text": failure_text(error or s, state=state), "speak": True}
    seen = "" if not success or state == "falhou" else f"CONFERIDO: {'não' if state == 'executado' else 'sim'}\n"
    user = (f"O USUÁRIO DISSE: {said}\nENTENDIDO COMO: {task}\nDEU CERTO: {'sim' if success else 'não'}\n{seen}"
            f"RESULTADO: {s or error or '(sem detalhes)'}\n"
            + ("FALAS RECENTES:\n" + "\n".join(f"- {r}" for r in (recent or [])[-4:]) + "\n" if recent else "")
            + "Responda só a frase.")
    try:
        from core.voice.persona import get_persona
        system = SYSTEM.replace("{style}", get_persona().style())
        from core.user_settings import instructions_block
        mine = instructions_block()
        if mine:
            system += "\n" + mine
        try:                                  # Harness > Padrao de resposta (so se o usuario mudou)
            from core.brain import get_brain
            style = get_brain().harness.response_style()
        except Exception:
            style = ""
        if style:
            system += "\nPadrão de resposta do usuário: " + style
        text = (llm or _default_llm)(system, user).strip().strip('"')
    except Exception:
        text = ""
    if not text:
        text = "Feito." if success else failure_text(error, 120, state)
    return {"text": text, "speak": informative(summary, success)}
