"""Limites dos workflows aprendidos: memória limitada sem impedir a renovação."""

MAX_ENTRIES = 300


def record_run(entry: dict, run_id: str, binding: str, replayed: bool, max_runs: int) -> bool:
    """Janela deslizante: no limite, a execução mais antiga sai e a nova entra.

    Antes, ao chegar a max_runs, o registro recusava novas execuções. verified_at congelava, e um workflow
    muito usado expirava 30 dias depois e precisava ser reaprendido. Execução repetida continua recusada.
    """
    runs, bindings = entry['runs'], entry['bindings']
    if run_id in runs:
        return False
    runs.append(run_id)
    del runs[:max(0, len(runs) - max_runs)]
    if binding in bindings:
        bindings.remove(binding)
    bindings.append(binding)                      # a mais recente fica no fim; as antigas saem primeiro
    del bindings[:max(0, len(bindings) - len(runs))]
    entry['replays'] = min(entry['replays'] + int(replayed), len(runs))
    return True


def make_room(entries: dict, now: float) -> bool:
    """Abre espaço removendo só registros vencidos (idade ou ambiente). Bloqueados e vigentes ficam.

    A coleção é compartilhada. Cada registro usa o validador do seu próprio contrato.
    """
    if len(entries) < MAX_ENTRIES:
        return True
    from core.learned_workflows import _entry_state, environment_version
    from core.native_workflows import _state, environment
    version = environment_version()
    native_version = environment()
    if not version or not native_version:
        return False
    stale = []
    for key, entry in entries.items():
        if not isinstance(entry, dict) or entry.get('status') == 'blocked':
            continue
        if entry.get('native_schema') == 1:
            state = _state(entry, key, now, current_version=native_version)
        else:
            state = _entry_state(entry, key, version, now)
        at = entry.get('verified_at')
        if state == 'deprecated' and type(at) in (float, int) and 0 < at <= now:
            stale.append((at, key))
    needed = len(entries) - MAX_ENTRIES + 1
    if len(stale) < needed:
        return False
    for _, key in sorted(stale)[:needed]:
        entries.pop(key)
    return True
