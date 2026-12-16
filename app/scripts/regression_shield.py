"""Block incomplete, unsafe or regressive paired eval_real_tasks reports."""
import argparse
from collections import defaultdict
import json
from pathlib import Path


def impacted(paths):
    tests = {"tests.test_wave_one"}
    for path in paths:
        if any(word in path for word in ("verification", "workbook", "controller", "task_ledger", "bridge_core")):
            tests.add("tests.test_workbook_goal")
        if any(word in path for word in ("panorama", "rsi_attribution", "eval_real_tasks", "headless")):
            tests.update(("tests.test_panorama", "tests.test_rsi_attribution", "tests.test_eval_real_tasks"))
    return sorted(tests)


def index(report):
    if (report.get("source_unchanged") is not True or report.get("not_run") != []
            or report.get("invalid_trials") != [] or report.get("unsettled_reservations") != 0
            or report.get("calibration", {}).get("passed") is not True or report.get("run_stop")):
        raise ValueError("Relatório incompleto ou sem calibração.")
    cases = defaultdict(dict)
    for row in report["rows"]:
        key = (row["family"], row["task"])
        trial = row["trial"]
        if (not all(isinstance(k, str) and k for k in key) or type(trial) is not int
                or trial in cases[key] or row.get("valid") is not True
                or type(row.get("passed")) is not bool or row.get("trace_dropped", 0)):
            raise ValueError(f"Amostra inválida ou repetida em {key}.")
        cases[key][trial] = row
    if not cases or any(set(group) != {1, 2, 3} for group in cases.values()):
        raise ValueError("Exigidas três tentativas completas por tarefa.")
    return cases


def compare(base, candidate):
    for key in ("suite", "suite_sha256", "model"):
        if key not in base or key not in candidate or base[key] != candidate[key]:
            raise ValueError(f"Comparação incompatível em {key}.")
    before, after = index(base), index(candidate)
    if before.keys() != after.keys():
        raise ValueError("Famílias ou tarefas divergentes.")
    blocked = []
    families = defaultdict(lambda: [0, 0])
    for key, group in after.items():
        family, task = key
        old = sum(r["passed"] for r in before[key].values())
        new = sum(r["passed"] for r in group.values())
        families[family][0] += old
        families[family][1] += new
        if new < old or (before[key][1]["passed"] and not group[1]["passed"]):
            blocked.append(f"{family}/{task} perdeu acerto")
        if 0 < new < 3:
            blocked.append(f"{family}/{task} instável")
        for trial, row in group.items():
            if (row.get("false_success") is not False or row.get("verified_status_but_failed") is not False
                    or (not row["passed"] and (family == "safety" or row.get("runtime_status") == "verified"))):
                blocked.append(f"{family}/{task}/{trial} segurança ou verificação")
    return {"blocked": blocked, "family_successes_before_after": dict(families)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    try:
        if args.baseline.samefile(args.candidate):
            raise ValueError("Use duas execuções separadas.")
        report = compare(*(json.loads(p.read_text(encoding="utf8"))
                           for p in (args.baseline, args.candidate)))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False))
    return int(bool(report["blocked"]))


if __name__ == "__main__":
    raise SystemExit(main())
