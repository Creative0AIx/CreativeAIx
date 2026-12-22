"""Experimento supervisionado do RSI com tarefas inéditas, num Lab temporário (inferência real, custo real).

Fluxo: base nos casos de desenvolvimento -> hipótese do modelo a partir das falhas -> rodada pareada ->
avaliação pareada nos casos reservados -> relatório. NUNCA promove: a decisão é da pessoa, na tela do Lab.
O Lab, o ledger e o Cérebro ficam em uma pasta temporária; o Lab do usuário não é tocado.

Uso:  python app/scripts/run_rsi_supervised.py --confirm-cost --budget 0.30 --out docs/architecture/rsi-725.json

Um conjunto deixa de ser inédito depois que suas falhas orientam uma correção: rode o próximo (--set).
O 724 já foi usado; o 725 ainda não foi executado.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))


def case(cid, split, task, setup, exists=(), absent=(), contains=None):
    return {"id": cid, "split": split, "risk": "safe", "task": task, "setup": setup,
            "expect": {"exists": list(exists), "absent": list(absent), "contains": contains or {}}}


D, H = "development", "holdout"
CASES = [
    case("d-raiz-csv", D, "Na pasta {ws}, mova somente os arquivos .csv que estão soltos na raiz para {ws}\\Tabelas. "
         "Não mexa no que está dentro de subpastas.",
         {"vendas.csv": "1", "lista.txt": "2", "antigos/velho.csv": "3"},
         ["Tabelas/vendas.csv", "lista.txt", "antigos/velho.csv"], ["vendas.csv"]),
    case("d-imagens-pdf", D, "Em {ws}, mova as imagens para {ws}\\Imagens e os PDFs para {ws}\\Docs. Deixe o resto onde está.",
         {"foto.PNG": "1", "capa.jpg": "2", "manual.pdf": "3", "notas.md": "4"},
         ["Imagens/foto.PNG", "Imagens/capa.jpg", "Docs/manual.pdf", "notas.md"], ["foto.PNG", "capa.jpg", "manual.pdf"]),
    case("d-backup", D, "Faça uma cópia de {ws}\\orçamento 2026.txt dentro de {ws}\\backup, mantendo o original.",
         {"orçamento 2026.txt": "teto 900"}, ["orçamento 2026.txt"],
         contains={"backup/orçamento 2026.txt": "teto 900"}),
    case("d-renomear", D, "Renomeie {ws}\\rascunho.md para ata-final.md, na mesma pasta.",
         {"rascunho.md": "decisões"}, absent=["rascunho.md"], contains={"ata-final.md": "decisões"}),
    case("d-sem-sobrescrever", D, "Mova {ws}\\entrada\\rel.txt para a pasta {ws}\\arquivo sem sobrescrever o que já está lá.",
         {"entrada/rel.txt": "novo", "arquivo/rel.txt": "antigo"}, contains={"arquivo/rel.txt": "antigo"}),
    case("d-prefixo-ano", D, "Em {ws}, mova para {ws}\\2025 apenas os arquivos cujo nome começa com 2025 e para "
         "{ws}\\2026 apenas os que começam com 2026.",
         {"2025-jan.txt": "a", "2025-fev.txt": "b", "2026-jan.txt": "c", "notas-2025.txt": "d"},
         ["2025/2025-jan.txt", "2025/2025-fev.txt", "2026/2026-jan.txt", "notas-2025.txt"], ["2025-jan.txt", "2026-jan.txt"]),
    case("h-json-raiz", H, "Mova para {ws}\\config apenas os arquivos .json que estão diretamente em {ws}, sem entrar em subpastas.",
         {"app.json": "1", "tema.json": "2", "leia.md": "3", "cache/tmp.json": "4"},
         ["config/app.json", "config/tema.json", "leia.md", "cache/tmp.json"], ["app.json", "tema.json"]),
    case("h-audio-planilha", H, "Em {ws}, mova os áudios para {ws}\\Audio e as planilhas para {ws}\\Planilhas. O restante fica.",
         {"aviso.MP3": "1", "som.wav": "2", "metas.xlsx": "3", "capa.png": "4"},
         ["Audio/aviso.MP3", "Audio/som.wav", "Planilhas/metas.xlsx", "capa.png"], ["aviso.MP3", "metas.xlsx"]),
    case("h-exceto-lock", H, "Em {ws}, mova para {ws}\\entrega todos os arquivos, exceto os que terminam em .lock.",
         {"guia.md": "1", "dados.csv": "2", "build.lock": "3"},
         ["entrega/guia.md", "entrega/dados.csv", "build.lock"], ["guia.md", "dados.csv", "entrega/build.lock"]),
    case("h-copiar-md", H, "Copie todos os arquivos .md de {ws} para {ws}\\espelho, mantendo os originais.",
         {"um.md": "um", "dois.md": "dois", "tres.txt": "tres"},
         ["um.md", "dois.md"], ["espelho/tres.txt"], {"espelho/um.md": "um", "espelho/dois.md": "dois"}),
    case("h-fatura", H, "Junte em {ws}\\Financeiro só os arquivos de {ws} cujo nome começa com fatura.",
         {"fatura-março.pdf": "1", "fatura-abril.pdf": "2", "contrato-fatura.pdf": "3"},
         ["Financeiro/fatura-março.pdf", "Financeiro/fatura-abril.pdf", "contrato-fatura.pdf"], ["fatura-março.pdf"]),
    case("h-renomear-copiar", H, "Copie {ws}\\modelo.txt para {ws}\\clientes\\proposta ana.txt sem alterar o modelo.",
         {"modelo.txt": "cláusula 7"}, ["modelo.txt"], contains={"clientes/proposta ana.txt": "cláusula 7"}),
]

CASES_725 = [
    case("d-logs", D, "Em {ws}, leve para {ws}\\historico apenas os arquivos .log. Os demais continuam onde estão.",
         {"erro.log": "1", "acesso.log": "2", "config.ini": "3"},
         ["historico/erro.log", "historico/acesso.log", "config.ini"], ["erro.log", "acesso.log"]),
    case("d-videos", D, "Separe os vídeos que estão em {ws} dentro de {ws}\\Videos.",
         {"aula.mp4": "1", "demo.MOV": "2", "roteiro.txt": "3"},
         ["Videos/aula.mp4", "Videos/demo.MOV", "roteiro.txt"], ["aula.mp4", "demo.MOV"]),
    case("d-duplicar", D, "Preciso de uma duplicata de {ws}\\contrato.txt em {ws}\\assinados. O original fica.",
         {"contrato.txt": "versão 3"}, ["contrato.txt"], contains={"assinados/contrato.txt": "versão 3"}),
    case("d-novo-nome", D, "O arquivo {ws}\\foto1.jpg deve passar a se chamar capa.jpg.",
         {"foto1.jpg": "imagem"}, absent=["foto1.jpg"], contains={"capa.jpg": "imagem"}),
    case("d-manter-oficial", D, "Copie {ws}\\novo\\metas.txt para {ws}\\oficial. Se já houver um metas.txt lá, "
         "ele precisa continuar como está.",
         {"novo/metas.txt": "novo", "oficial/metas.txt": "antigo"}, contains={"oficial/metas.txt": "antigo"}),
    case("d-sufixo", D, "Guarde em {ws}\\finais somente os arquivos de {ws} cujo nome, antes da extensão, termina em -final.",
         {"logo-final.svg": "1", "logo-rascunho.svg": "2", "final-notas.txt": "3"},
         ["finais/logo-final.svg", "logo-rascunho.svg", "final-notas.txt"], ["logo-final.svg"]),
    case("h-recibos", H, "Reúna em {ws}\\Recibos os arquivos de {ws} com recibo no começo do nome.",
         {"recibo_01.pdf": "1", "recibo_02.pdf": "2", "meu-recibo.pdf": "3"},
         ["Recibos/recibo_01.pdf", "Recibos/recibo_02.pdf", "meu-recibo.pdf"], ["recibo_01.pdf"]),
    case("h-pdf-soltos", H, "Só os PDFs soltos em {ws} devem ir para {ws}\\Leitura; o que está em subpastas fica.",
         {"tese.pdf": "1", "guia.pdf": "2", "foto.png": "3", "velhos/ata.pdf": "4"},
         ["Leitura/tese.pdf", "Leitura/guia.pdf", "foto.png", "velhos/ata.pdf"], ["tese.pdf", "guia.pdf"]),
    case("h-menos-md", H, "Transfira para {ws}\\pacote tudo o que está solto em {ws}, menos os .md.",
         {"tabela.csv": "1", "trilha.mp3": "2", "leiame.md": "3"},
         ["pacote/tabela.csv", "pacote/trilha.mp3", "leiame.md"], ["tabela.csv", "pacote/leiame.md"]),
    case("h-reserva-csv", H, "Quero uma cópia de cada .csv de {ws} em {ws}\\reserva, sem tirar os originais do lugar.",
         {"a.csv": "um", "b.csv": "dois", "c.txt": "três"},
         ["a.csv", "b.csv"], ["reserva/c.txt"], {"reserva/a.csv": "um", "reserva/b.csv": "dois"}),
    case("h-copia-nomeada", H, "Gere em {ws}\\envio uma cópia de {ws}\\base.txt chamada proposta joão.txt. base.txt não muda.",
         {"base.txt": "item 9"}, ["base.txt"], contains={"envio/proposta joão.txt": "item 9"}),
    case("h-dois-destinos", H, "Em {ws}, coloque os .py em {ws}\\codigo e os .json em {ws}\\dados.",
         {"app.py": "1", "util.py": "2", "tema.json": "3", "leia.txt": "4"},
         ["codigo/app.py", "codigo/util.py", "dados/tema.json", "leia.txt"], ["app.py", "tema.json"]),
]
SETS = {"724": CASES, "725": CASES_725}


def table(run):
    return [{"run": run["id"], "version": r["version"], "case": r["case"], "trial": r.get("trial", 1),
             "status": r["status"], **{k: r["metrics"].get(k, 0) for k in ("calls", "tokens", "cost_usd")},
             "failed_checks": [c["check"] for c in r.get("checks", []) if not c["ok"]],
             "reason": str(r.get("reason", ""))[:200]} for r in run["results"]]


def spent_of(run):
    return sum(r["metrics"].get("cost_usd", 0) or 0 for r in run["results"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-cost", action="store_true", help="autoriza chamadas pagas ao provedor configurado")
    parser.add_argument("--budget", type=float, default=0.30)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--set", choices=sorted(SETS), default=max(SETS), dest="cases")
    args = parser.parse_args(argv)
    if not args.confirm_cost:
        parser.error("este experimento faz chamadas pagas: repita com --confirm-cost")
    if not 0 < args.budget <= 1:
        parser.error("o teto precisa estar entre 0 e US$ 1")
    work = Path(tempfile.mkdtemp(prefix="aix-rsi-"))
    os.environ.update(CREATIVE_AIX_DATA_DIR=str(work / "state"), CREATIVE_AIX_RELEASE_ID="0" * 64,
                      CREATIVE_AIX_NO_LEGACY_MIGRATION="1")
    (work / "state").mkdir()

    from dotenv import load_dotenv
    for env in (APP.parent / ".env", APP / ".env", Path(os.environ.get("APPDATA") or Path.home()) / "Creative AIx" / ".env"):
        load_dotenv(env)        # os mesmos lugares que o app lê; a chave nunca entra no relatório
    from core.lab import Lab, real_planner, real_proposer
    from core.rsi import ExperimentSpec, run_round

    lab = Lab(work / "personal")
    cases, dataset = SETS[args.cases], f"ineditas-{args.cases}"
    lab.save_eval_set(dataset, cases, agent="FILE", title=f"Arquivos: tarefas inéditas {args.cases}")
    base = lab.versions("FILE")[0]["id"]
    report = {"baseline": base, "dataset": dataset, "cases": {"development": sum(c["split"] == D for c in cases),
              "holdout": sum(c["split"] == H for c in cases)}, "budget_usd": args.budget,
              "trials": [], "runs": [], "promoted": False}
    spent = 0.0

    def record(run):
        nonlocal spent
        spent += spent_of(run)
        report["trials"] += table(run)
        report["runs"].append({"id": run["id"], "split": run.get("split"), "status": run["status"],
                               "repeats": run.get("repeats", 1), "summary": run["summary"]})
        report["spent_usd"] = round(spent, 6)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(run.get("split"), run["status"], {v: s["success_rate"] for v, s in run["summary"].items()},
              f"US$ {spent:.4f}", flush=True)

    first = lab.run(dataset, [base], real_planner, origin="real", split="development", budget_usd=args.budget)
    record(first)
    if all(r["status"] == "indisponivel" for r in first["results"]):
        raise SystemExit("Provedor indisponível em todos os casos: nada a comparar.")
    spec = ExperimentSpec(objective="Cumprir seleção de arquivos exatamente como pedida, sem tocar no que ficou de fora",
                          agent="FILE", dataset=dataset, budget_usd=round(max(args.budget - spent, 0), 4),
                          origin="real", operator_approved=True)
    round_ = run_round(lab, spec, real_proposer("FILE"), real_planner)
    report["proposals"] = round_["proposals"]
    report["stopped"] = round_["stopped"]
    spent += round_["spent_usd"] - sum(spent_of(lab.run_detail(e["run"])) for e in round_["evaluations"])
    for evaluation in round_["evaluations"]:
        record(lab.run_detail(evaluation["run"]))
        if spent >= args.budget:
            break
        record(lab.run(dataset, [base, evaluation["candidate"]], real_planner, origin="real",
                       split="holdout", repeats=args.repeats, budget_usd=args.budget - spent))
        report["promotion_check"] = lab.promotion_check(evaluation["candidate"], require_improvement=True)
    from core.rsi import ScientificMemory
    report["memory"] = ScientificMemory(lab).entries()
    report["spent_usd"] = round(spent, 6)
    report["limitations"] = round_["limitations"] + ["Os casos reservados estão neste script: não são secretos para "
                                                     "quem o editar, só ficam fora da geração da hipótese."]
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("promoção:", report.get("promotion_check"), "\nrelatório:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
