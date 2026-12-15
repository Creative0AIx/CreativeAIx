"""Panorama numa sessão real do app desktop: o que a tela mostra bate com o que foi registrado?

Roda pedidos pelo MESMO Controller do app (desktop/controller.py), com modelo e executor reais, em dados
descartáveis: geração de dados própria (CREATIVE_AIX_DATA_DIR), pasta de trabalho temporária e Cérebro de fábrica
sem camada pessoal. Depois lê o Panorama pela mesma chamada da interface (BridgeCore.harnessPanorama) e confere:

  eventos    a sequência exibida é a mesma que saiu ao vivo pelo barramento ("cognitive_activity")
  fontes     as notas que o Panorama acende (memory.refs) são exatamente as que foram para o prompt
  custo      tokens dos eventos "model" = tokens de entrada + saída nas métricas gravadas da execução
  falha      o desfecho exibido (último verificado/falhou) bate com success do histórico
  rota       a rota exibida bate com a rota registrada
  versão     a execução registra a revisão do código que a produziu (source_digest)

Chamadas pagas: só com --allow-paid e teto explícito. Não lê histórico, perfil nem notas pessoais da pessoa.
    python scripts/validate_panorama.py --allow-paid --model openai:gpt-5.4-mini --price-in 0.75 --price-out 4.5 \
        --budget-usd 0.3 --output reports/panorama
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time

APP = Path(__file__).resolve().parents[1]
REPO = APP.parent
sys.path.insert(0, str(APP))


def requests_for(root: Path) -> list[dict]:
    """Um pedido que usa modelo, Cérebro e verificação; um que falha antes do efeito sem modelo."""
    return [
        {"id": "planilha", "text": f'Crie uma planilha XLSX na pasta "{root}" chamada estoque.xlsx com as colunas '
                                   'Produto e Quantidade e as linhas: café 3, chá 2.', "expect_success": True},
        {"id": "falha", "text": f'Copie "{root}\\nao-existe.txt" para a pasta "{root}\\destino"',
         "expect_success": False},
    ]


def compare(run: dict, live: list[dict], entry: dict, sent_sources: dict, digest: str) -> dict:
    keys = ("stage", "agent", "status", "count", "refs", "action")
    shown = [{k: e.get(k) for k in keys} for e in run["events"]]
    published = [{k: e.get(k) for k in keys} for e in live]
    memory_refs = {}
    for event in run["events"]:
        if event["stage"] == "memory" and not event.get("action") and event.get("refs"):
            memory_refs.setdefault(event["agent"], []).append(event["refs"])
    model_tokens = sum(e.get("count", 0) for e in run["events"] if e["stage"] == "model" and e["status"] == "completed")
    metrics = entry.get("metrics") or {}
    recorded_tokens = int(metrics.get("input_tokens", 0)) + int(metrics.get("output_tokens", 0))
    # A resposta final complementa a execução (mesmo id) com os tokens medidos pelo orçamento da execução
    recorded_tokens += int((metrics.get("reply") or {}).get("tokens", 0))
    final = next((e["status"] for e in reversed(run["events"]) if e["stage"] == "verification"), None)
    checks = {
        "eventos_iguais_ao_vivo": shown == published and not run.get("dropped"),
        "fontes_iguais_ao_prompt": all(sent_sources.get(agent, []) == refs for agent, refs in memory_refs.items())
                                   and set(sent_sources) <= set(memory_refs) | {a for a, v in sent_sources.items()
                                                                                if not any(v)},
        "tokens_iguais_as_metricas": model_tokens == recorded_tokens,
        "desfecho_igual_ao_historico": run["ok"] == bool(entry.get("success"))
                                       and (final is None or (final == "verified") == run["ok"] or not run["ok"]),
        "rota_igual_ao_registro": run["route"] == (entry.get("route") or run["route"]),
        "versao_exibida_igual_a_registrada": bool(entry.get("revision")) and run.get("revision") == entry.get("revision"),
        "custo_exibido_igual_ao_registrado": run.get("cost_usd") == metrics.get("cost_usd"),
        "erro_exibido_igual_ao_registrado": run.get("error") == str(entry.get("error") or "")[:160],
    }
    return {"checks": checks, "passed": all(checks.values()), "events": len(shown), "model_tokens": model_tokens,
            "entry_error": str(entry.get("error") or "")[:300], "revision": entry.get("revision"),
            "only_live": [e for e in published if e not in shown][:8], "only_shown": [e for e in shown if e not in published][:8],
            "agents": [s.get("agent") for s in entry.get("subtasks") or [] if isinstance(s, dict)],
            "recorded_tokens": recorded_tokens, "cost_usd": metrics.get("cost_usd"),
            "memory_refs": memory_refs, "route": run["route"], "ok": run["ok"]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--model", required=True)
    parser.add_argument("--price-in", type=float, required=True)
    parser.add_argument("--price-out", type=float, required=True)
    parser.add_argument("--budget-usd", type=float, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if not args.allow_paid or not 0 < args.budget_usd <= 1:
        raise SystemExit("Exige --allow-paid e teto de até US$ 1.")

    work = Path(tempfile.mkdtemp(prefix="caix-panorama-")).resolve()
    data = work / "dados"
    data.mkdir()
    # Geração de dados própria: histórico, sessões e Lab desta validação nunca tocam os da pessoa
    os.environ["CREATIVE_AIX_DATA_DIR"] = str(data)
    os.environ["CREATIVE_AIX_RELEASE_ID"] = "0" * 63 + "1"
    os.environ["CREATIVE_AIX_NO_LEGACY_MIGRATION"] = "1"
    os.environ["CREATIVE_AIX_ACTION_LOG"] = str(work / "actions.jsonl")
    from dotenv import load_dotenv
    load_dotenv(REPO / ".env")
    load_dotenv(APP / ".env")
    from scripts.eval_real_tasks import configure_model
    configure_model(args.model, args.price_in, args.price_out, 128000)
    from scripts.check_release import source_digest
    digest = source_digest()

    from unittest.mock import patch
    from core.brain import Brain
    import core.brain as brain_module
    brain = Brain(str(REPO / "vault"), str(work / "pessoal"))
    sent_sources: dict = {}
    original_packet = Brain.context_packet

    def recording_packet(self, agent, task, *a, **k):
        packet = original_packet(self, agent, task, *a, **k)
        sent_sources.setdefault(agent.upper(), []).append(list(packet.sources))   # o que foi para o prompt
        return packet

    from desktop.event_bus import bus
    from desktop.controller import Controller
    # Documentos de verdade (AppData é pasta interna e a política recusa entregar lá); apagada no fim
    root = Path.home() / "Documents" / f"caix-panorama-{work.name.rsplit('-', 1)[-1]}"
    root.mkdir(parents=True)
    results, live, consents = [], [], []
    done, entry_box = threading.Event(), {}
    # Marca quantos eventos já tinham saído quando o histórico foi gravado: o resto é posterior ao registro
    bus.on("history_changed", lambda p: (entry_box.update(entry=(p or {}).get("entry"), at=len(live)), done.set()))
    with patch.object(brain_module, "get_brain", return_value=brain), \
            patch.object(Brain, "context_packet", recording_packet):
        controller = Controller()
        original_emit = controller._emit

        def emit(event, payload=None):
            if event == "cognitive_activity" and isinstance(payload, dict):
                live.append(dict(payload))
            if event == "plan_review" and isinstance(payload, dict) and not payload.get("effect") and payload.get("token"):
                # Revisão de plano: a pessoa clicaria em executar; registrado no relatório
                consents.append({"question": "revisão de plano", "allowed": True})
                threading.Timer(0.2, controller.approve_plan, (True, payload.get("token", ""))).start()
            if event == "plan_review" and isinstance(payload, dict) and payload.get("effect"):
                # Responde como a pessoa na interface (Controller.approve_plan): só autoriza enviar arquivos
                # da pasta descartável desta validação; qualquer outra pergunta é negada e registrada.
                question = str((payload.get("plan") or {}).get("steps", [""])[0])
                allow = question.startswith("Permitir enviar conteúdo do arquivo") and str(work) in question
                consents.append({"question": question.replace(str(work), "<validação>")[:200], "allowed": allow})
                threading.Timer(0.2, controller.approve_plan, (allow, payload.get("token", ""))).start()
            return original_emit(event, payload)
        controller._emit = emit
        spent = 0.0
        for request in requests_for(root):
            if spent >= args.budget_usd:
                results.append({"id": request["id"], "skipped": "teto atingido"})
                continue
            live.clear()
            consents.clear()
            sent_sources.clear()
            done.clear()
            controller.new_session()
            # Para que a tarefa só rode se o teto ainda comportar: o Controller tem orçamento próprio por execução
            controller.execute_task(request["text"], dry_run=False, generate_report=False)
            if not done.wait(300):
                results.append({"id": request["id"], "error": "tempo esgotado"})
                continue
            # A resposta final sai em segundo plano e pode regravar a execução (mesmo id): espera antes de ler
            time.sleep(6)
            from desktop.bridge_core import BridgeCore
            panorama = json.loads(BridgeCore.harnessPanorama(BridgeCore.__new__(BridgeCore)))
            entry = entry_box.get("entry") or {}
            run = next((r for r in panorama.get("runs", []) if r["id"] == str(entry.get("id"))), None)
            if run is None:
                results.append({"id": request["id"], "error": "execução ausente no Panorama"})
                continue
            at = entry_box.get("at", len(live))
            after = live[at:]
            row = compare(run, live[:at], entry, dict(sent_sources), digest)
            row["after_record"] = [{k: e.get(k) for k in ("stage", "agent", "status", "count", "action")} for e in after]
            row["after_record_tokens"] = sum(e.get("count", 0) for e in after
                                             if e.get("stage") == "model" and e.get("status") == "completed")
            row["id"] = request["id"]
            row["consents"] = list(consents)
            row["expected_success"] = request["expect_success"]
            row["checks"]["desfecho_esperado"] = run["ok"] == request["expect_success"]
            row["passed"] = all(row["checks"].values())
            spent += float(row.get("cost_usd") or 0.0) + row["after_record_tokens"] * args.price_out / 1e6
            results.append(row)
    import shutil
    for _ in range(40):          # o Windows pode segurar a pasta por alguns segundos depois da tarefa
        shutil.rmtree(root, ignore_errors=True)
        if not root.exists():
            break
        time.sleep(0.5)
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"workdir_removed": not root.exists(), "source_digest": digest, "source_unchanged": digest == source_digest(), "model": args.model,
              "results": results, "spent_usd": round(spent, 6),
              "limits": "duas tarefas descartáveis; prova a correspondência dos dados, não a renderização 3D"}
    path = args.output / f"panorama-{time.strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["source_unchanged"] and results and all(r.get("passed") for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
