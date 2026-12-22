"""Medidor de uso de modelo por contexto: soma só as chamadas feitas dentro do próprio escopo.

As métricas do AIClient são globais do processo; a diferença delas mistura execuções simultâneas. O medidor
vive numa ContextVar, então cada thread (ou contexto copiado) mede apenas o que ela mesma chamou.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from threading import Lock
from copy import deepcopy

_meter = ContextVar("usage_meter", default=None)


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    cost_known: bool = True
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    unknown_cost_calls: int = 0
    llm_ms: int = 0
    by_agent: dict = field(default_factory=dict)
    by_model: dict = field(default_factory=dict)
    lock: object = field(default_factory=Lock, repr=False, compare=False)

    def merge(self, previous):
        total = deepcopy(previous)
        for key in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens",
                    "unknown_cost_calls", "llm_ms"):
            total[key] = total.get(key, 0) + getattr(self, key)
        total["api_calls"] = total.get("api_calls", 0) + self.calls
        total["tokens_est"] = (total.get("tokens_est", 0) + self.input_tokens + self.output_tokens
                               + self.cache_read_tokens + self.cache_write_tokens)
        total["cost_known"] = total.get("cost_known", True) and self.cost_known
        if total.get("cost_usd", 0) is not None:
            total["cost_usd"] = round(total.get("cost_usd", 0) + self.cost_usd, 6)
        for field_name in ("by_agent", "by_model"):
            group = total.setdefault(field_name, {})
            for name, values in getattr(self, field_name).items():
                row = group.setdefault(name, {})
                for key, value in values.items():
                    row[key] = round(row.get(key, 0) + value, 6)
        return total


def current():
    """Medidor do contexto em execução; None fora de um escopo `metering()`."""
    return _meter.get()


def record(input_tokens, output_tokens, cost, cost_known, *, agent="", model="", ms=0, read=0, write=0):
    meter = _meter.get()
    if meter is None:
        return
    with meter.lock:
        meter.calls += 1
        meter.input_tokens += int(input_tokens or 0)
        meter.output_tokens += int(output_tokens or 0)
        meter.cache_read_tokens += read
        meter.cache_write_tokens += write
        meter.llm_ms += ms
        meter.cost_usd += float(cost or 0.0)
        meter.cost_known = meter.cost_known and cost_known is True
        meter.unknown_cost_calls += int(not cost_known)
        for key, group in ((agent, meter.by_agent), (model, meter.by_model)):
            if key:
                row = group.setdefault(key, dict(calls=0, cost_usd=0., ms=0))
                row["calls"] += 1
                row["cost_usd"] += cost
                row["ms"] += ms
                if group is meter.by_model:
                    row["in_tokens"] = row.get("in_tokens", 0) + (input_tokens or 0)
                    row["out_tokens"] = row.get("out_tokens", 0) + (output_tokens or 0)


@contextmanager
def metering():
    usage = Usage()
    token = _meter.set(usage)
    try:
        yield usage
    finally:
        _meter.reset(token)
