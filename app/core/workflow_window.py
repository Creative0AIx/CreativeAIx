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


def make_room(entries: dict, expired) -> bool:
    """Abre espaço removendo só registros vencidos (idade ou ambiente). Bloqueados e vigentes ficam.

    expired(key, entry) decide com a mesma regra da seleção. Remove o mais antigo primeiro.
    """
    if len(entries) < MAX_ENTRIES:
        return True
    stale = [(entry.get('verified_at') or 0, key) for key, entry in entries.items()
             if isinstance(entry, dict) and entry.get('status') != 'blocked' and expired(key, entry)]
    for _, key in sorted(stale)[:len(entries) - MAX_ENTRIES + 1]:
        entries.pop(key)
    return len(entries) < MAX_ENTRIES
