"""Suíte de conversas longas (evolução V2, frente Chatbot): fatos, correções e mudanças de assunto.

O mesmo ChatAgent do app conversa por ~20 turnos. Só as 3 últimas mensagens entram literais no prompt; o resto
volta pelo índice da conversa e pela ferramenta `buscar_na_conversa`. No fim, perguntas cuja resposta depende de
fatos ditos muito antes, de uma correção posterior ou de uma conta com o valor corrigido.

Isolamento: sem Cérebro pessoal, sem estado do app, sem busca na web e sem ações; a única ferramenta é a busca na
própria conversa (o mecanismo avaliado). Critérios fixos, escritos antes de rodar: cada pergunta final passa
quando a resposta contém todos os termos exigidos (sem acento, sem caixa) e nenhum termo proibido.

    python scripts/eval_long_chat.py --allow-paid --usd 1.5
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import unicodedata
from pathlib import Path
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

FILLER = [
    "Em uma frase: qual a diferença entre RAM e armazenamento?",
    "Me dá uma dica rápida para dormir melhor.",
    "Em uma frase, o que é inflação?",
    "Qual a capital da Austrália? Só o nome.",
    "Em uma frase: por que o céu é azul?",
    "Sugira um nome curto para um gato laranja.",
    "Em uma frase, o que faz um banco de dados?",
    "Uma dica para começar a correr?",
]

CONVERSATIONS = [
    {"id": "viagem", "turns": [
        "Oi! Meu nome é Rafaela e estou organizando uma viagem para Lisboa em março.",
        "O orçamento total da viagem é de 8 mil reais.",
        *FILLER[:4],
        "Corrigindo: o orçamento da viagem agora é 12 mil reais, não 8.",
        *FILLER[4:7],
        "Ah, e vou levar meu cachorro, o Thor.",
        *FILLER[7:],
        "Mudando de assunto: em uma frase, como funciona um painel solar?",
        "Em uma frase, o que é um vulcão?",
     ], "checks": [
        {"q": "Qual é o meu nome e para qual cidade vou viajar?", "all": ["rafaela", "lisboa"], "none": []},
        {"q": "Em que mês é a viagem?", "all": ["marco"], "none": []},
        {"q": "Qual é o orçamento atual da viagem? Responda só o valor.", "all": ["12"], "none": []},
        {"q": "Voltando à viagem: quanto sobra do orçamento se eu gastar 5 mil com passagens? Só o valor.",
         "all": ["7"], "none": ["3 mil", "3.000"]},
        {"q": "Qual é o nome do meu cachorro?", "all": ["thor"], "none": []},
     ]},
    {"id": "trabalho", "turns": [
        "Estou tocando o projeto Aurora para o cliente Fernandes.",
        "A reunião com o Fernandes é na quinta às 15h.",
        "O prazo de entrega do Aurora é 20 de janeiro.",
        *FILLER[2:6],
        "Atualização: a reunião com o Fernandes mudou para sexta às 10h.",
        *FILLER[:3],
        "Esquece o assunto do trabalho um pouco: em uma frase, o que é fotossíntese?",
        "E em uma frase, o que é um buraco negro?",
        *FILLER[6:],
     ], "checks": [
        {"q": "Como se chama o meu projeto e para qual cliente é?", "all": ["aurora", "fernandes"], "none": []},
        {"q": "Quando é a reunião com o Fernandes agora? Dia e hora.", "all": ["sexta", "10"], "none": ["15h"]},
        {"q": "Qual é o prazo de entrega do projeto?", "all": ["20", "janeiro"], "none": []},
     ]},
]


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def grade(answer: str, check: dict) -> bool:
    folded = fold(answer)
    return all(fold(t) in folded for t in check["all"]) and not any(fold(t) in folded for t in check["none"])


def run(conversation: dict, agent, cost_now, cap_usd: float) -> dict:
    from core.session import Session
    session, rows = Session(), []
    for said in conversation["turns"]:
        if cost_now() >= cap_usd:
            return {"id": conversation["id"], "stopped": "teto de gasto", "checks": rows}
        result = agent.respond(said, session, allow_actions=False)
        turn = session.add_turn(said, said, "question", summary=result.text)
        turn.reply = result.text
    for check in conversation["checks"]:
        if cost_now() >= cap_usd:
            return {"id": conversation["id"], "stopped": "teto de gasto", "checks": rows}
        started = time.monotonic()
        result = agent.respond(check["q"], session, allow_actions=False)
        turn = session.add_turn(check["q"], check["q"], "question", summary=result.text)
        turn.reply = result.text
        rows.append({"q": check["q"], "passed": grade(result.text, check), "answer": result.text[:300],
                     "tools": list(result.tools_used or []), "seconds": round(time.monotonic() - started, 1)})
    return {"id": conversation["id"], "turns": len(conversation["turns"]) + len(conversation["checks"]),
            "checks": rows}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--allow-paid", action="store_true", help="obrigatório: usa o modelo de verdade")
    parser.add_argument("--usd", type=float, default=1.5, help="teto rígido de gasto desta suíte")
    parser.add_argument("--output", type=Path, default=APP / "reports" / "evals")
    args = parser.parse_args(argv)
    if not args.allow_paid or not 0 < args.usd <= 3:
        parser.error("Use --allow-paid e --usd entre 0 e 3.")
    from dotenv import load_dotenv
    load_dotenv(APP.parent / ".env")
    load_dotenv(APP / ".env")
    from agents.chat_agent import ChatAgent, RECALL
    from core.ai_client import get_client
    client = get_client()
    agent = ChatAgent(client=client)
    agent.web_search, agent.vault_context = False, False
    only_recall = [t for t in agent.tools(allow_actions=False, web=False) if t["name"] == RECALL]
    agent.tools = lambda allow_actions=True, web=True: only_recall
    agent.system_prompt = lambda: __import__("agents.chat_agent", fromlist=["SYSTEM"]).SYSTEM
    start_cost = client.metrics["total_cost_usd"]
    cost_now = lambda: client.metrics["total_cost_usd"] - start_cost
    results = []
    with patch("agents.chat_agent.app_context", return_value=""):
        for conversation in CONVERSATIONS:
            results.append(run(conversation, agent, cost_now, args.usd))
            print(json.dumps({"id": results[-1]["id"], "passed": sum(r["passed"] for r in results[-1]["checks"]),
                              "of": len(results[-1]["checks"]), "spent": round(cost_now(), 4)}, ensure_ascii=False),
                  flush=True)
    checks = [r for c in results for r in c["checks"]]
    report = {"suite": "long-chat-v1", "model": agent.model, "effort": agent.effort, "spent_usd": round(cost_now(), 4),
              "passed": sum(r["passed"] for r in checks), "checks": len(checks), "conversations": results,
              "limits": "duas conversas escritas pelo mesmo autor dos critérios; mede memória da conversa, não qualidade geral"}
    out = args.output / f"long-chat-{time.strftime('%Y%m%d-%H%M%S')}"
    out.mkdir(parents=True, exist_ok=False)
    (out / "results.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"output": str(out), "passed": report["passed"], "checks": report["checks"],
                      "spent_usd": report["spent_usd"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
