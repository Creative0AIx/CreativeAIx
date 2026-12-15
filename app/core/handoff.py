"""Handoff tipado Maestro → agente no runtime headless.

O host (não o modelo) monta um registro estrito por nó: objetivo, escopo, dependências, orçamento,
artefato esperado e evidência exigida. Ele entra no plano, então:
- `prepare` recusa um handoff forjado (escopo, pedido, agente ou dependências diferentes do que o host deriva);
- o checkpoint do ledger inclui o handoff no vínculo do grafo: retomar com escopo ou orçamento alterados é
  recusado ("Escopo, plano ou política diferentes do checkpoint"), e o cancelamento preserva o mesmo vínculo;
- o resultado da execução lista cada handoff com o estado verificado do nó.
O handoff não amplia nada: políticas, validação de passos e verificação independente continuam valendo.
"""
from __future__ import annotations

import hashlib
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

SCHEMA = 1
_READ_ONLY = frozenset({'read_file'})


class Budget(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    calls: int = Field(ge=0, le=10_000)
    usd_micros: int = Field(ge=0, le=5_000_000)


class Handoff(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    schema_version: Literal[1] = SCHEMA
    goal_sha: str = Field(pattern=r'^[a-f0-9]{16}$')
    agent: Literal['FILE', 'CODE', 'DATA']
    objective: str = Field(min_length=1, max_length=2000)
    roots: tuple[str, ...] = ()
    destination: str = Field(default='', max_length=1000)
    dependencies: tuple[int, ...] = ()
    budget: Budget
    artifact: str = Field(default='', max_length=40)
    evidence: Literal['independent_check', 'stable_text_excerpt']


def goal_sha(goal: str) -> str:
    return hashlib.sha256(goal.encode('utf-8')).hexdigest()[:16]


def _dependencies(node) -> tuple[int, ...]:
    primary = node.get('depends_on')
    extra = node.get('requires') or []
    return tuple(sorted(([] if primary is None else [primary]) + list(extra)))


def build(goal: str, contract, node: dict, budget) -> dict:
    """Registro do host para um nó já planejado (passos conhecidos)."""
    actions = {step.get('action') for step in node['steps'] if isinstance(step, dict)}
    artifact = ''
    if contract.intent == 'deliver_artifact' and node['agent'] in ('CODE', 'DATA'):
        artifact = (contract.expected or '')[:40]
    record = Handoff(goal_sha=goal_sha(goal), agent=node['agent'], objective=node['task'][:2000],
                     roots=tuple(contract.roots), destination=contract.destination or '',
                     dependencies=_dependencies(node),
                     budget=Budget(calls=int(budget.calls_limit), usd_micros=int(round(budget.usd * 1_000_000))),
                     artifact=artifact,
                     evidence='stable_text_excerpt' if actions and actions <= _READ_ONLY else 'independent_check')
    return record.model_dump(mode='json')


def check(goal: str, node: dict) -> Optional[str]:
    """Erro quando o handoff do nó não confere com o pedido e o próprio nó; None quando confere ou não há handoff."""
    raw = node.get('handoff')
    if raw is None:
        return None
    try:
        record = Handoff.model_validate({**raw, 'roots': tuple(raw.get('roots') or ()),
                                         'dependencies': tuple(raw.get('dependencies') or ())}
                                        if isinstance(raw, dict) else raw)
    except Exception:
        return 'Handoff inválido: campos fora do contrato tipado.'
    from core.goal import Goal
    contract = Goal.parse(goal)
    if record.goal_sha != goal_sha(goal):
        return 'Handoff de outro pedido.'
    if record.agent != node.get('agent') or record.objective != str(node.get('task', ''))[:2000]:
        return 'Handoff não corresponde ao agente ou ao objetivo do nó.'
    if record.roots != tuple(contract.roots) or record.destination != (contract.destination or ''):
        return 'Handoff amplia ou troca o escopo derivado do pedido.'
    if record.dependencies != _dependencies(node):
        return 'Handoff declara dependências diferentes das do nó.'
    actions = {step.get('action') for step in node.get('steps') or () if isinstance(step, dict)}
    wanted = 'stable_text_excerpt' if actions and actions <= _READ_ONLY else 'independent_check'
    if record.evidence != wanted:
        return 'Handoff exige evidência incompatível com os passos.'
    return None


def summary(nodes, values) -> list[dict]:
    """Handoffs do plano com o estado verificado de cada nó (para Panorama e relatório)."""
    rows = []
    for index, node in enumerate(nodes, 1):
        raw = node.get('handoff')
        if not raw:
            continue
        value = values.get(index) or {}
        rows.append({'node': index, 'agent': raw['agent'], 'artifact': raw['artifact'], 'evidence': raw['evidence'],
                     'dependencies': list(raw['dependencies']),
                     'verified': bool(value.get('verified') and value.get('success', True))})
    return rows
