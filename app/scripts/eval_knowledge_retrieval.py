"""Avalia a busca de conhecimento do cérebro contra casos rotulados (sem modelo, sem custo, só o vault do app).

Cada caso diz o agente, o pedido e a nota esperada (ou nenhuma). Mede top-1, Recall@3, abstenção correta,
notas proibidas que vazaram para um especialista e bytes de contexto. `--sem-escopo` desliga a regra que separa
as notas de orquestração, para comparar antes e depois no mesmo conjunto.

`--sem-parcial` volta a parar na primeira nota que tem todas as palavras. As duas opções juntas reproduzem o antes.

    python app/scripts/eval_knowledge_retrieval.py [--sem-escopo] [--sem-parcial] [--ajudante] [--json]

`--ajudante` liga o ajudante local (core/local_helper.py, Ollama deste computador, sem custo) e informa quantas
vezes ele foi chamado, o tempo gasto e a versão do modelo, para comparar com a busca sem ele.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from core import knowledge_context  # noqa: E402
from core.brain_store import BrainStore  # noqa: E402

A = "10 Agentes/"
CASES = (
    ("DATA", "como montar uma planilha de fluxo de caixa com saldo", "Data/Playbook - Fluxo de caixa"),
    ("DATA", "gráfico de barras das vendas por mês numa planilha", "Data/Playbook - Planilha com grafico"),
    ("DATA", "conferir se a taxa de entregas no prazo está certa", "Data/Playbook - Auditoria de indicadores"),
    ("FILE", "organizar a pasta downloads por tipo de arquivo", "File/Playbook - Organizar pasta por tipo"),
    ("FILE", "renomear em lote as fotos com a data", "File/Playbook - Renomear e limpar em lote"),
    ("WEB", "comparar passagens de voo para Recife", "Web/Playbook - Voos e passagens"),
    ("WEB", "resumir o texto de uma página", "Web/Playbook - Ler e resumir pagina"),
    ("WEB", "rota e tempo de carro entre duas cidades", "Web/Playbook - Mapas e rotas"),
    ("WEB", "preencher o formulário do site sem enviar", "Web/Playbook - Formularios em sites"),
    ("WEB", "procurar um e-mail com anexo no gmail", "Web/Playbook - Gmail"),
    ("DESKTOP", "ver o consumo de memória no gerenciador de tarefas", "Desktop/Playbook - Gerenciador de Tarefas"),
    ("DESKTOP", "redimensionar uma imagem no paint", "Desktop/Playbook - Paint"),
    ("DESKTOP", "mudar uma opção nas configurações do windows", "Desktop/Playbook - Configuracoes do Windows"),
    ("DESKTOP", "tocar a próxima música no spotify", "Desktop/Playbook - Spotify"),
    ("CODE", "criar um site estático com três páginas", "Code/Playbook - Site estatico"),
    ("CODE", "escrever um script python que soma valores de um csv", "Code/Playbook - Script Python"),
    ("CODE", "criar uma api rest de reservas", "Code/Playbook - API REST"),
    ("CODE", "o projeto python está dando ModuleNotFoundError", "Code/Noções de depuração"),
    ("CODE", "como proteger o login contra injeção de sql", "Code/Noções de segurança de aplicações"),
    ("CODE", "o react renderiza a lista toda vez, como melhorar o estado", "Code/Noções de React e TypeScript"),
    ("CODE", "arquitetura em camadas para um sistema de pedidos", "Code/Noções de arquitetura de software"),
    ("DESKTOP", "estou sem internet, o wifi não conecta", "Desktop/Noções de rede e internet no Windows"),
    ("DESKTOP", "o microfone não funciona no computador", "Desktop/Noções de áudio, vídeo e periféricos"),
    ("DESKTOP", "atualizar os programas com winget", "Desktop/Noções de instalação e atualização de apps"),
    ("FILE", "apaguei um arquivo sem querer, como recuperar", "File/Playbook - Recuperar arquivo apagado"),
    ("FILE", "o csv abre com acento errado", "File/Noções de texto e codificação"),
    ("FILE", "o que significa o ícone de nuvem no onedrive", "File/Noções de OneDrive e sincronização"),
    ("DATA", "qual a diferença entre margem e markup", "Data/Noções de finanças"),
    ("DATA", "calcular dias úteis entre duas datas na planilha", "Data/Noções de datas e horas em planilhas"),
    ("DATA", "média ou mediana para salários", "Data/Noções de estatística"),
    ("WEB", "recebi um link pedindo minha senha, é golpe?", "Web/Noções de privacidade e golpes na web"),
    ("WEB", "o site mostra erro 403", "Web/Noções de HTTP e navegação"),
    ("WEB", "essa notícia é confiável? verificar a fonte", "Web/Noções de avaliação de fontes"),
    ("MAESTRO", "o que eu anotei no diário sobre a reunião", "00"),
    ("DATA", "qual é a capital da Mongólia", ""),
    ("WEB", "receita de bolo de cenoura com cobertura", ""),
    ("FILE", "cotação do euro ontem", ""),
    ("DESKTOP", "história do império romano no ocidente", ""),
    ("CODE", "sintomas de gripe forte em criança", ""),
)


def forbidden(agent: str, source: str) -> bool:
    """Para um especialista: notas de orquestração e notas de outro agente."""
    if source.startswith(("00 Maestro/Persona", "00 Maestro/Roteamento", "00 Maestro/Mapa de roteamento",
                          "70 Dicionario/")):
        return True
    return source.startswith(A) and not source.casefold().startswith((A + agent + "/").casefold())


def evaluate(store: BrainStore) -> dict:
    rows = []
    for agent, query, expected in CASES:
        packet = knowledge_context.retrieve_knowledge(store, query, agent=agent)
        sources = [row["source"] for row in packet.evidence]
        want = (A + expected + ".md" if expected != "00" else
                "00 Maestro/Buscar informação no Creative AIx.md") if expected else ""
        rows.append({"agent": agent, "query": query, "expected": want, "sources": sources,
                     "top1": bool(want) and sources[:1] == [want], "recall3": bool(want) and want in sources[:3],
                     "abstained": not sources, "leaks": [s for s in sources if forbidden(agent, s)],
                     "bytes": len(packet.render().encode("utf-8"))})
    answerable = [r for r in rows if r["expected"]]
    silent = [r for r in rows if not r["expected"]]
    return {"cases": len(rows),
            "top1": round(sum(r["top1"] for r in answerable) / len(answerable), 3),
            "recall3": round(sum(r["recall3"] for r in answerable) / len(answerable), 3),
            "abstention": round(sum(r["abstained"] for r in silent) / len(silent), 3),
            "cases_with_leak": sum(bool(r["leaks"]) for r in rows),
            "leaked_notes": sum(len(r["leaks"]) for r in rows),
            "bytes": sum(r["bytes"] for r in rows), "rows": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--sem-escopo", action="store_true")
    parser.add_argument("--sem-parcial", action="store_true")
    parser.add_argument("--ajudante", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    helper = None
    if args.ajudante:
        from core import local_helper
        helper = local_helper._shared = local_helper.LocalHelper(
            config={"local_helper.enabled": True, "local_helper.roles": ["ordenacao"], "local_helper.timeout_s": 60})
        if not helper.digest():
            print(f"Modelo {local_helper.MODEL} não está no Ollama deste computador; nada foi medido.")
            return 2
    if args.sem_escopo:
        knowledge_context._ORCHESTRATION = ()
    if args.sem_parcial:
        ranked = BrainStore._query_index
        BrainStore._query_index = lambda self, db, query, limit, fts, partial=False: ranked(self, db, query, limit, fts)
    result = evaluate(BrainStore(APP.parent / "vault"))
    if helper:
        result["helper"] = {"digest": helper.digest()[:12], **helper.stats}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0
    print({key: value for key, value in result.items() if key != "rows"})
    for row in result["rows"]:
        ok = row["recall3"] if row["expected"] else row["abstained"]
        if not ok or row["leaks"]:
            print(f"  {row['agent']:8} {row['query'][:44]:44} -> {row['sources'][:3]} vazou={row['leaks'][:2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
