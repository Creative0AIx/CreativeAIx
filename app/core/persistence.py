"""Até onde um piloto de tela insiste.

Dentro do limite curto nada muda. Passado ele, o piloto só continua enquanto a janela mostra algo que ainda não
tinha mostrado, a pessoa não pegou o mouse, e até o teto. Parar, confirmação de efeito, efeito incerto e
ação repetida continuam valendo como antes: isto só decide quanto tempo uma tarefa que avança pode durar.
"""
from __future__ import annotations

from typing import Callable, Optional

STALL = 4            # ações seguidas sem nada novo na tela, depois do limite curto
TAKEOVER_PX = 80     # o mouse andou mais que isto entre duas ações do piloto: foi a pessoa
TAKEOVER_SAY = ("Você pegou o mouse, então parei para não disputar o controle. "
                "Quando quiser, peça para eu continuar.")


def _cursor() -> Optional[tuple]:
    try:
        import pyautogui
        point = pyautogui.position()
        return int(point[0]), int(point[1])
    except Exception:
        return None


class Persistence:
    """Uma por execução de piloto. Sem max_turns/max_seconds, o limite curto é o único."""

    def __init__(self, turns: int, seconds: float, max_turns: int = 0, max_seconds: float = 0,
                 cursor: Callable[[], Optional[tuple]] = _cursor):
        self.turns, self.seconds = turns, seconds
        self.max_turns = max(turns, max_turns)
        self.max_seconds = max(seconds, max_seconds)
        self._cursor = cursor
        self._seen: set = set()
        self._stale = 0
        self._left: Optional[tuple] = None

    def extended(self, turn: int, elapsed: float) -> bool:
        return turn > self.turns or elapsed > self.seconds

    def see(self, view) -> None:
        """Registra o que está na tela; conta as ações seguidas que só mostraram o que já foi visto."""
        key = hash(view)
        self._stale = self._stale + 1 if key in self._seen else 0
        self._seen.add(key)

    def stop_reason(self, turn: int, elapsed: float) -> str:
        """"" segue; texto = parar, e é o que a pessoa lê."""
        if turn > self.max_turns:
            return f"Limite de {self.max_turns} ações atingido sem concluir."
        if elapsed > self.max_seconds:
            return f"Passou de {int(self.max_seconds)} s sem concluir; parei para não travar a conversa."
        if self.extended(turn, elapsed) and self._stale >= STALL:
            return f"Parei: as últimas {self._stale} ações não mostraram nada novo na tela."
        return ""

    def acted(self) -> None:
        """Depois de cada ação do piloto: onde o mouse ficou."""
        self._left = self._cursor()

    def person_took_over(self, turn: int, elapsed: float) -> bool:
        if not self.extended(turn, elapsed) or self._left is None:
            return False
        now = self._cursor()
        return now is not None and abs(now[0] - self._left[0]) + abs(now[1] - self._left[1]) > TAKEOVER_PX


def configured(turns: int, seconds: float) -> Persistence:
    """Persistência dos pilotos conforme config.yaml > pilot (max_turns: 0 volta ao limite curto)."""
    from core.config import get_config
    config = get_config()
    max_turns = int(config.get("pilot.max_turns", 30) or 0)
    if not max_turns:
        return Persistence(turns, seconds)
    return Persistence(turns, seconds, max_turns, float(config.get("pilot.max_seconds", 240) or 0))
