"""Computação adaptativa (evolução V2, mudança D): quanto raciocínio cada chamada de modelo recebe.

Antes o esforço era fixo por agente (config.yaml `agent_effort`): "abra o bloco de notas" e "crie um sistema de
estoque com relatórios" pagavam o mesmo raciocínio. Agora, por execução, o host estima a dificuldade do pedido com
sinais determinísticos e ajusta o esforço configurado em até um degrau; uma falha observada (plano ilegível,
replanejamento) sobe um degrau por tentativa. Tudo fica no host:

- teto em código: nunca acima de `high` sem que a pessoa tenha configurado mais; nunca abaixo de `low`;
- pedido com efeito (enviar, apagar, comprar...) nunca desce de degrau;
- sem escopo ativo (testes, scripts) o esforço configurado passa intacto;
- a decisão e o motivo vão para o histórico e aparecem no painel Desempenho.

A política é uma regra explícita, não aprendida: os dados de custo por sucesso ainda não sustentam uma política
treinada (docs/architecture/evolucao-v2-estado.md). Os sinais e degraus ficam aqui para a Onda 5 recalibrar.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
import re
import unicodedata
from typing import Optional

LEVELS = ("low", "medium", "high", "xhigh", "max")
CEILING = "high"                   # degrau máximo que a política alcança sozinha

_SIMPLE = re.compile(r"\b(abr[aei]r?|abre|fech[ae]r?|toca|pausa|aumenta|diminui|liga|desliga|quanto (?:e|da|custa)|"
                     r"que horas|lista[r]?|mostra[r]?|cria(?:r)? (?:uma|a) pasta|renomei[ae]|copi[ae]|move[r]?)\b")
_HARD = re.compile(r"\b(sistema|arquitetura|completo|completa|avancad[oa]|profissional|projeto|aplicativo|app|"
                   r"dashboard|relatorio|analis[ae]|compar[ae]|pesquis[ae]|otimiz|refator|depur|integra|"
                   r"multi|varias|varios|etapas|passo a passo|estrategia|planej)\w*")
_EFFECT = re.compile(r"\b(envi[ae]|mand[ae]|apag[ae]|exclu[ai]|delet[ae]|compr[ae]|pag[ae]|public[ae]|post[ae]|"
                     r"transfer)\w*")


@dataclass(frozen=True)
class Decision:
    difficulty: str                       # simples | normal | dificil
    shift: int                            # degraus em relação ao configurado (-1, 0, +1)
    reason: str
    escalations: int = 0
    signals: tuple = field(default_factory=tuple)

    def to_dict(self) -> dict:
        return {"difficulty": self.difficulty, "shift": self.shift, "escalations": self.escalations,
                "reason": self.reason, "signals": list(self.signals)}


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def assess(task: str) -> Decision:
    """Dificuldade do pedido por sinais do próprio texto (sem modelo)."""
    text = _fold(task)
    words = len(text.split())
    hard = sorted(set(m.group(1) for m in _HARD.finditer(text)))
    parts = 1 + len(re.findall(r",|;|\be (?:depois|tambem|ainda)\b|\be\s+(?=\w+[ae]r\b)", text))
    signals = [f"{words} palavras", f"{parts} parte(s)"] + [f"termo: {h}" for h in hard[:4]]
    effect = bool(_EFFECT.search(text))
    if effect:
        signals.append("tem efeito")
    if (len(hard) >= 2 or words > 60 or parts >= 4):
        return Decision("dificil", +1, "pedido com várias partes ou termos de projeto: um degrau a mais de raciocínio",
                        signals=tuple(signals))
    if words <= 12 and not hard and parts <= 2 and _SIMPLE.search(text) and not effect:
        return Decision("simples", -1, "pedido curto e operacional: um degrau a menos de raciocínio",
                        signals=tuple(signals))
    return Decision("normal", 0, "esforço configurado", signals=tuple(signals))


def adjust(configured: Optional[str], decision: Optional[Decision]) -> Optional[str]:
    """Esforço efetivo. None configurado (padrão da API) só muda quando a decisão pede mais raciocínio."""
    if decision is None:
        return configured
    level = str(configured or "").strip().lower()
    shift = decision.shift + decision.escalations
    if level not in LEVELS:
        if shift <= 0:
            return configured
        level = "medium"
        shift -= 1
    index = LEVELS.index(level)
    ceiling = max(index, LEVELS.index(CEILING))          # o que a pessoa configurou acima do teto é respeitado
    return LEVELS[max(0, min(ceiling, index + shift))]


_current: ContextVar[Optional[list]] = ContextVar("compute_policy", default=None)


@contextmanager
def scope(task: str):
    """Vale para a execução inteira; `escalate()` dentro dela sobe um degrau para as chamadas seguintes."""
    holder = [assess(task)]
    token = _current.set(holder)
    try:
        yield holder
    finally:
        _current.reset(token)


def current() -> Optional[Decision]:
    holder = _current.get()
    return holder[0] if holder else None


def escalate(reason: str) -> Optional[Decision]:
    """Falha observada (plano ilegível, replanejamento): próximas chamadas com um degrau a mais (máximo 2)."""
    holder = _current.get()
    if not holder:
        return None
    d = holder[0]
    if d.escalations >= 2:
        return d
    holder[0] = Decision(d.difficulty, d.shift, f"{d.reason}; escalado: {reason}", d.escalations + 1, d.signals)
    return holder[0]


def effective(configured: Optional[str]) -> Optional[str]:
    return adjust(configured, current())
