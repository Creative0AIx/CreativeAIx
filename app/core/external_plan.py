"""Plano externo: um cérebro fora do app (Claude pelo MCP) planeja; os agentes do app executam.

O app não chama modelo nenhum nessa execução (desktop/controller.py liga core.ai_client.block_models na thread).
O plano proposto passa pelo mesmo contrato e pelas mesmas políticas de um plano do Maestro:
  forma (core/plan_schema.py) -> validate_plan (POL-*) -> por agente, validate_steps -> action_policy e portas de
  efeito na execução -> revisão do plano e confirmações da pessoa no app.
Nada aqui amplia permissão: ações que dependem de modelo dentro do app (piloto do navegador, tarefa em app,
geração de conteúdo do agente) ficam fora do catálogo, porque o cérebro é o cliente.
"""
from __future__ import annotations

import copy
import re
import unicodedata
from typing import Any

from core.tables import HOW

MAX_STEPS = 25
MAX_TEXT = 4000

# Ações que o cérebro externo pode pedir, por agente, com os parâmetros que o executor lê.
# Ficam de fora as que chamam modelo dentro do app (browser_task, app_task, vision_*, web_read resumido) e as
# desligadas no executor (run_python, run_command, pip_install).
CATALOG: dict[str, dict[str, dict[str, str]]] = {
    "FILE": {
        "list_files": {"path": "pasta"},
        "find_files": {"path": "pasta", "pattern": "padrão (ex.: *.pdf)"},
        "read_file": {"path": "arquivo de texto"},
        "create_folder": {"path": "pasta nova"},
        "create_text_file": {"path": "arquivo novo .txt, .md, .csv ou .json", "content": "texto do arquivo"},
        "copy_file": {"source": "origem", "destination": "destino"},
        "move_file": {"source": "origem", "destination": "destino"},
        "delete_file": {"path": "arquivo (vai para a lixeira; pede confirmação)"},
        "open_path": {"path": "arquivo ou pasta para abrir"},
        "append_text": {"path": "arquivo .txt, .md, .csv ou .log que já existe", "content": "texto para o fim"},
        "append_rows": {"path": "planilha .xlsx ou .csv que já existe (gera uma cópia nova)",
                        "content": "uma linha por linha, colunas separadas por ;"},
        "replace_text": {"path": "arquivo .txt, .md, .csv, .log ou .json", "find": "texto exato", "replace": "texto novo"},
        "set_cell": {"path": "planilha .xlsx ou .csv", "row": "texto que identifica a linha", "column": "nome da coluna",
                     "value": "valor novo"},
        "sum_table": {"path": "planilha .xlsx ou .csv", "column": "coluna com os números",
                      "by": "opcional: coluna para agrupar, ou mes", "how": "opcional: " + " | ".join(HOW)},
        "zip_files": {"source": "arquivo ou pasta", "destination": ".zip novo"},
        "unzip_file": {"source": "arquivo .zip", "destination": "pasta nova"},
        "find_duplicates": {"path": "pasta (só lista os repetidos, não apaga)"},
        "organize_folder": {"path": "pasta cujos arquivos soltos vão para subpastas por tipo"},
    },
    "DATA": {
        "create_workbook": {"manifest": "objeto no esquema manifests.workbook"},
        "create_document": {"format": "pdf | docx", "manifest": "objeto no esquema manifests.document"},
    },
    "CODE": {
        "create_document": {"format": "pdf | docx", "manifest": "objeto no esquema manifests.document"},
        "create_project": {"manifest": "objeto no esquema manifests.project"},
        "edit_project": {"folder": "pasta do projeto", "files": "lista de {path, content}",
                         "expected_hashes": "opcional: {path: sha256 atual}"},
        "revert_project": {"folder": "pasta do projeto"},
    },
    "WEB": {
        "open_url": {"url": "endereço https"},
        "web_goto": {"url": "endereço https"},
        "web_new_tab": {"url": "endereço https"},
        "web_click": {"target": "texto ou seletor do elemento", "description": "o que é"},
        "web_type": {"field": "campo", "text": "texto", "description": "o que é"},
        "web_key": {"key": "tecla (ex.: Enter)"},
        "web_screenshot": {},
    },
    "DESKTOP": {
        "open_app": {"app_name": "nome do programa"},
        "focus_window": {"title": "título da janela", "timeout": "segundos (opcional)"},
        "close_app": {"app_name": "nome do programa"},
        "type_text": {"text": "texto"},
        "hotkey": {"keys": "combinação (ex.: ctrl+s)"},
        "uia_click": {"app_name": "programa", "element": "nome do controle"},
        "uia_type": {"app_name": "programa", "field": "nome do campo", "text": "texto"},
        "wait_for_window": {"title": "título", "timeout": "segundos"},
        "wait": {"seconds": "segundos"},
        "screenshot": {},
    },
    "EXTCODE": {
        "ext_code_task": {"tool": "claude | codex", "folder": "pasta do projeto", "prompt": "o que fazer"},
    },
}


class ExternalPlanError(ValueError):
    """Plano externo recusado, com motivo seguro para devolver ao cliente."""


def catalog() -> dict[str, Any]:
    from agents.artifact_planner import DOCUMENT_SCHEMA, PROJECT_SCHEMA, WORKBOOK_SCHEMA
    return {"agents": {agent: {"actions": copy.deepcopy(actions)} for agent, actions in CATALOG.items()},
            "manifests": {"workbook": WORKBOOK_SCHEMA, "document": DOCUMENT_SCHEMA, "project": PROJECT_SCHEMA},
            "limits": {"subtasks": 5, "steps_per_plan": MAX_STEPS},
            "notes": ["FILE só opera caminhos absolutos citados no pedido da pessoa. Ele acrescenta texto ou linhas "
                      "a um arquivo que já existe; para criar documento, planilha ou projeto use DATA ou CODE.",
                      "Excluir (delete_file) só quando a pessoa pediu explicitamente para excluir.",
                      "manifest.name é o nome do arquivo/pasta: ASCII curto com letras, números, _ e - (o app "
                      "converte nomes com espaço ou acento, ex.: \"Lista de Tarefas\" -> \"Lista_de_Tarefas\"). Não ponha "
                      "caminho no name: a pasta de entrega é a que a pessoa citou no pedido, e o app entrega lá.",
             "Planilha: charts[].column conta as colunas a partir de 1; a coluna 1 são os rótulos, então os valores "
             "começam na 2. Todas as linhas da aba precisam ter pelo menos essa coluna. Tipos: bar, line, pie. "
             "Uma última linha \"Total\" vira =SUM conferido pelo app e fica fora do gráfico.",
                      "Cada subtarefa tem agent, task (o que ela faz, em português) e steps [{action, params}].",
                      "O app valida a forma e as políticas, mostra o plano para a pessoa aprovar e executa.",
                      "O app não chama modelo nesta execução: todo texto e conteúdo vem pronto no plano."]}


def build(goal: str, summary: str, subtasks: Any) -> dict:
    """Plano do cérebro externo -> plano do app, validado como um do Maestro. Recusa com ExternalPlanError."""
    if not isinstance(goal, str) or not goal.strip():
        raise ExternalPlanError("Informe o objetivo (goal) do pedido.")
    if not isinstance(subtasks, list) or not 1 <= len(subtasks) <= 5:
        raise ExternalPlanError("O plano precisa de 1 a 5 subtarefas.")
    out, total = [], 0
    for index, sub in enumerate(subtasks, 1):
        if not isinstance(sub, dict) or set(sub) - {"agent", "task", "steps", "depends_on"}:
            raise ExternalPlanError(f"Subtarefa {index}: use só agent, task, steps e depends_on.")
        agent, task, steps = sub.get("agent"), sub.get("task"), sub.get("steps")
        if agent not in CATALOG:
            raise ExternalPlanError(f"Subtarefa {index}: agente desconhecido (use {', '.join(CATALOG)}).")
        if not isinstance(task, str) or not task.strip() or len(task) > MAX_TEXT:
            raise ExternalPlanError(f"Subtarefa {index}: descreva a tarefa em texto.")
        if not isinstance(steps, list) or not steps:
            raise ExternalPlanError(f"Subtarefa {index}: inclua os passos (steps).")
        total += len(steps)
        for number, step in enumerate(steps, 1):
            if not isinstance(step, dict) or not isinstance(step.get("params", {}), dict):
                raise ExternalPlanError(f"Subtarefa {index}, passo {number}: use {{action, params}}.")
            if step.get("action") not in CATALOG[agent]:
                raise ExternalPlanError(f"Subtarefa {index}, passo {number}: ação fora do catálogo de {agent}.")
        dep = sub.get("depends_on")
        if dep is not None and (type(dep) is not int or not 1 <= dep < index):
            raise ExternalPlanError(f"Subtarefa {index}: depends_on precisa apontar para uma subtarefa anterior.")
        item = {"agent": agent, "task": task.strip(), "params": {}, "original_task": goal.strip(),
                "steps": [{"action": s["action"], "params": _named(copy.deepcopy(s.get("params", {})))} for s in steps]}
        if dep is not None:
            item["depends_on"] = dep
        out.append(item)
    if total > MAX_STEPS:
        raise ExternalPlanError(f"Plano com mais de {MAX_STEPS} passos; divida em pedidos menores.")
    plan = {"analysis": (summary or "Plano do Claude")[:MAX_TEXT], "subtasks": out, "external": True,
            "fast_path": "claude"}
    from core.plan_validator import validate_plan, validate_steps
    check = validate_plan(goal.strip(), plan)
    if not check.approved:
        raise ExternalPlanError("Plano recusado pelas políticas: " + "; ".join(_reasons(check)))
    for index, sub in enumerate(out, 1):
        step_check = validate_steps(sub["agent"], sub, sub["steps"], goal.strip())
        if not step_check.approved:
            raise ExternalPlanError(f"Subtarefa {index} recusada pelas políticas: " + "; ".join(_reasons(step_check)))
    return plan


def safe_name(name: Any) -> str:
    """Nome de artefato aceito pelo construtor (core/artifact_builder._name): o cérebro externo escreve nomes
    legíveis ("Lista de Tarefas"), e o plano passava na validação e falhava na execução."""
    text = re.split(r"[\\/]", str(name or "").strip().rstrip("\\/"))[-1]       # caminho no nome: fica o último trecho
    text = re.sub(r"\.(?:xlsx|docx|pdf|pptx|md|csv|json)$", "", text, flags=re.I)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^A-Za-z0-9_-]+", "_", text).strip("_-")[:64].rstrip("_-")
    return text if text and text[0].isalnum() else "artefato"


def _named(params: dict) -> dict:
    """Ajustes de forma que o construtor exige e o modelo erra com frequência (nunca mexe no conteúdo)."""
    manifest = params.get("manifest")
    if isinstance(manifest, dict) and "name" in manifest:
        manifest["name"] = safe_name(manifest["name"])
    if isinstance(manifest, dict) and isinstance(manifest.get("sheets"), list):
        for sheet in manifest["sheets"]:
            if isinstance(sheet, dict):
                _chart_columns(sheet)
    return params


def _chart_columns(sheet: dict) -> None:
    """Teste real com o Claude (15/12/2026): coluna do gráfico contada a partir de 0 ou 1 ("Coluna de gráfico
    inválida"). O construtor conta a partir de 1 e a coluna 1 é a dos rótulos: abaixo de 2 vira 2; além da menor
    linha, o gráfico sai (a planilha ainda é entregue, sem ele)."""
    rows, charts = sheet.get("rows"), sheet.get("charts")
    if not isinstance(rows, list) or not isinstance(charts, list) or not rows:
        return
    if not all(isinstance(row, list) and row for row in rows):
        return
    widest_common = min(len(row) for row in rows)
    kept = []
    for chart in charts:
        if not isinstance(chart, dict) or type(chart.get("column")) is not int:
            kept.append(chart)                      # forma errada: a validação recusa com a mensagem dela
            continue
        if chart["column"] < 2:
            chart["column"] = 2
        if chart["column"] <= widest_common:
            kept.append(chart)
    sheet["charts"] = kept


def _reasons(check) -> list[str]:
    reasons = []
    for violation in getattr(check, "violations", []) or []:
        if isinstance(violation, dict):
            text, policy = violation.get("msg") or violation.get("message") or str(violation), violation.get("policy")
        else:
            text = getattr(violation, "message", None) or getattr(violation, "reason", None) or str(violation)
            policy = getattr(violation, "policy", None) or getattr(violation, "id", None)
        reasons.append(f"{policy}: {text}" if policy else str(text))
    return [r[:300] for r in reasons[:5]] or ["motivo não informado"]
