"""Medidor de uso de modelo por contexto: soma só as chamadas feitas dentro do próprio escopo.

As métricas do AIClient são globais do processo; a diferença delas mistura execuções simultâneas. O medidor
vive numa ContextVar, então cada thread (ou contexto copiado) mede apenas o que ela mesma chamou.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

_meter = ContextVar("usage_meter", default=None)


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    cost_known: bool = True


def record(input_tokens, output_tokens, cost, cost_known):
    meter = _meter.get()
    if meter is None:
        return
    meter.calls += 1
    meter.input_tokens += int(input_tokens or 0)
    meter.output_tokens += int(output_tokens or 0)
    meter.cost_usd += float(cost or 0.0)
    meter.cost_known = meter.cost_known and cost_known is True


@contextmanager
def metering():
    usage = Usage()
    token = _meter.set(usage)
    try:
        yield usage
    finally:
        _meter.reset(token)
