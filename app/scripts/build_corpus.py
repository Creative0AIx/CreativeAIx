"""Compõe os casos operacionais do Cérebro e confere o que foi gerado (sem modelo, sem custo).

As fontes em app/scripts/corpus/*.txt trazem, escritas à mão, as operações de cada agente (com a ferramenta real
que o app tem) e as situações em que elas acontecem. Cada caso é um par operação × situação: muda a situação, muda
a decisão. Não é execução: nenhum caso foi rodado por um modelo, e as notas dizem isso.

No app, a pessoa vê e pesquisa os casos no Cérebro; os agentes não os leem na busca normal. Um caso de decisão só
entra no contexto quando nenhuma nota curada responde (core/knowledge_context._example); os de teste, nunca.

    python app/scripts/build_corpus.py          # escreve as notas e o inventário, depois confere
    python app/scripts/build_corpus.py --check  # só confere; falha se as notas divergirem das fontes
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
VAULT = APP.parent / "vault"
SOURCES = APP / "scripts" / "corpus"
INVENTORY = APP.parent / "docs" / "corpus-inventory"
PER_NOTE = 100
MINIMUM = 500
REVIEWED = "2026-12-24"
KINDS = {"decisao": ("D", "Casos de decisão", "exemplo-sintetico"),
         "teste": ("T", "Casos de teste", "cenarios-de-teste")}      # o teste fica fora do contexto do executor
COLUMNS = ("ID", "Pedido", "Situação", "Categoria", "Ferramenta e parâmetros", "Como agir", "Por quê",
           "Perguntar quando", "Conferir", "Falha possível", "Recuperar")
# Ferramentas de leitura da conversa (core/chat_tools.py) e a resposta sem ferramenta
CHAT_TOOLS = {"listar_pasta", "ler_arquivo", "buscar_arquivos", "buscar_no_cerebro", "ler_nota_do_cerebro",
              "ler_pagina_web", "pesquisar_na_web", "abrir_no_computador", "ler_do_diario", "consultar_diario",
              "anotar_no_diario", "consultar_mcp", "consultar_fontes_web", "buscar_na_conversa", "conversa",
              "calcular", "somar_tabela", "info_do_computador"}


def app_actions() -> set[str]:
    """As ações que o executor sabe fazer, lidas da própria tabela do código (nada de ferramenta inventada)."""
    text = (APP / "core" / "automation.py").read_text(encoding="utf-8")
    table = re.search(r"\bMAP = \{(.*?)\n        \}", text, re.S)
    from core.tool_registry import fields
    return set(re.findall(r'"(\w+)":', table.group(1))) | set(fields()) | CHAT_TOOLS


def parse(path: Path) -> dict:
    head, sections, current = {}, {"operacoes": [], "decisao": [], "teste": []}, None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        if line.startswith("## "):
            current = line[3:].strip()
        elif current is None:
            key, _, value = line.partition(":")
            head[key.strip()] = value.strip()
        else:
            cells = [c.strip() for c in line.split("|")]
            if len(cells) != 8 or not all(cells):
                raise ValueError(f"{path.name}:{number}: esperava 8 campos preenchidos, veio {len(cells)}")
            sections[current].append(cells)
    return {**head, **sections}


def applies(marks: str, own: set[str]) -> bool:
    wanted = marks.split()
    banned = {m[1:] for m in wanted if m.startswith("!")}
    wanted = [m for m in wanted if not m.startswith("!")]
    return not banned & own and ("*" in wanted or bool(own & set(wanted)))


def entries(source: dict, kind: str) -> list[dict]:
    letter = KINDS[kind][0]
    rows = []
    for op_id, category, marks, request, tool, params, plan, check in source["operacoes"]:
        for sit_id, sit_marks, situation, act, why, ask, failure, recover in source[kind]:
            if not applies(sit_marks, set(marks.split())):
                continue
            rows.append({"ID": f"{source['agente']}-{letter}-{op_id}-{sit_id}", "Pedido": request,
                         "Situação": situation, "Categoria": category, "tool": tool,
                         "Ferramenta e parâmetros": f"`{tool}` {params}", "Como agir": f"Plano: {plan}. Aqui: {act}",
                         "Por quê": why, "Perguntar quando": ask, "Conferir": check, "Falha possível": failure,
                         "Recuperar": recover})
    return rows


def notes(source: dict) -> dict[str, str]:
    """caminho dentro do vault -> texto da nota."""
    out = {}
    for kind, (letter, title, tipo) in KINDS.items():
        rows = entries(source, kind)
        total = (len(rows) + PER_NOTE - 1) // PER_NOTE
        for part in range(total):
            name = f"{title} {part + 1:02d} - {source['nome']}"
            header = ["---", f"tipo: {tipo}", f"agente: {source['agente']}", "estado: exemplo", "verificado: nao",
                      "origem: composto de operação × situação (app/scripts/build_corpus.py)",
                      f"revisado_em: {REVIEWED}", f"tags: [casos, {source['agente'].lower()}]", "---",
                      f"# {name}", "",
                      f"Agente: [[{source['dono']}]] · Fontes: {source['fontes']}", "",
                      f"Parte {part + 1} de {total}. Casos sintéticos: descrevem como decidir, ainda não foram "
                      "executados. Nomes, pastas e dados são fictícios.", "",
                      "| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
            body = ["| " + " | ".join(row[c].replace("|", "/") for c in COLUMNS) + " |"
                    for row in rows[part * PER_NOTE:(part + 1) * PER_NOTE]]
            out[f"{source['pasta']}/{name}.md"] = "\n".join(header + body) + "\n"
    return out


def check(sources: list[dict]) -> tuple[dict, list[str]]:
    problems, seen_ids, seen_cases, collections, categories = [], set(), {}, Counter(), Counter()
    actions = app_actions()
    for source in sources:
        for kind in KINDS:
            if not source[kind]:
                continue
            rows = entries(source, kind)
            collections[f"{source['agente']}/{kind}"] = len(rows)
            for row in rows:
                categories[f"{source['agente']}/{row['Categoria']}"] += 1
                if row["tool"] not in actions:
                    problems.append(f"{row['ID']}: ferramenta inexistente {row['tool']}")
                if row["ID"] in seen_ids:
                    problems.append(f"{row['ID']}: ID repetido")
                seen_ids.add(row["ID"])
                case = " ".join(f"{row['Pedido']} {row['Situação']}".casefold().split())
                if case in seen_cases:
                    problems.append(f"{row['ID']}: mesmo pedido e situação de {seen_cases[case]}")
                seen_cases[case] = row["ID"]
    text = "\n".join(n for source in sources for n in notes(source).values())
    for label, pattern in (("e-mail real", r"[\w.+-]+@(?!exemplo\.)[\w-]+\.\w+"),
                           ("pasta de pessoa real", r"(?i)c:\\users\\"), ("nome do dono", r"(?i)\boggui\b|guilherme")):
        for found in sorted(set(re.findall(pattern, text)))[:5]:
            problems.append(f"dado não fictício ({label}): {found}")
    pending = {name: MINIMUM - count for name, count in collections.items() if count < MINIMUM}
    summary = {"reviewed": REVIEWED, "total": sum(collections.values()), "minimum_per_collection": MINIMUM,
               "collections": dict(sorted(collections.items())), "pending": pending,
               "categories": dict(sorted(categories.items())), "problems": len(problems),
               "validation": "estrutural (ferramenta real, ID, duplicata, dado fictício); não executado"}
    return summary, problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    sources = [parse(path) for path in sorted(SOURCES.glob("*.txt"))]
    expected = {rel: text for source in sources for rel, text in notes(source).items()}
    summary, problems = check(sources)
    if args.check:
        problems += [f"nota diferente das fontes: {rel}" for rel, text in expected.items()
                     if not (VAULT / rel).is_file() or (VAULT / rel).read_text(encoding="utf-8") != text]
    else:
        for rel, text in expected.items():
            (VAULT / rel).parent.mkdir(parents=True, exist_ok=True)
            (VAULT / rel).write_text(text, encoding="utf-8", newline="\n")
        INVENTORY.with_suffix(".json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
                                                  encoding="utf-8", newline="\n")
        table = io.StringIO()
        writer = csv.writer(table, lineterminator="\n")
        writer.writerow(("agente", "colecao", "entradas", "faltam"))
        for name, count in summary["collections"].items():
            writer.writerow((*name.split("/"), count, max(0, MINIMUM - count)))
        INVENTORY.with_suffix(".csv").write_text(table.getvalue(), encoding="utf-8", newline="\n")
    print(json.dumps({k: summary[k] for k in ("total", "collections", "pending")}, ensure_ascii=False))
    for problem in problems[:30]:
        print("  -", problem)
    print(f"{len(problems)} problema(s), {len(expected)} nota(s)")
    return 1 if problems or summary["pending"] else 0


if __name__ == "__main__":
    sys.exit(main())
