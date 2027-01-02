"""
CodeAgent v21 — Senior SWE modular.

Arquitetura redesenhada (v21 vs v20):
- code_skills.py     — detecta project_type, complexity, stack, deps, topic
- code_prompts.py    — prompts modulares por tipo de projeto
- code_validators.py — sintaxe + estrutura + qualidade + tema
- code_agent.py      — orquestrador enxuto (este arquivo, ~150 linhas)

Pipeline:
    1. analyze(task) -> skills      [puro, custo zero]
    2. build_system_prompt(ptype)   [puro]
    3. build_user_message(task, skills, retry?)
    4. LLM (Sonnet/Haiku conforme skills.needs_sonnet)
    5. validate_all(code, ptype, topic) — fail-fast com motivo literal
    6. Se falhar, retry 1x com motivo como feedback
    7. Retorna steps prontos para run_python

Custo otimizado:
- Prompt focado (so o bloco do tipo detectado)
- Modelo escolhido pela analise: Haiku para prototype + static_site simples,
  Sonnet para professional / multi-arquivo / conteudo rico
"""

from __future__ import annotations

import getpass
import re
from typing import Optional

from agents.base_agent import BaseAgent
from agents.code_prompts import build_system_prompt, build_user_message
from agents.code_validators import validate_all
from core.config import get_config
from core.json_validator import safe_parse


USERNAME = getpass.getuser()
BASE = f"C:/Users/{USERNAME}"

# Tokens por (complexidade, tipo). Output observado:
#   - static_site:    3-5k tokens
#   - python_cli:     8-12k tokens
#   - python_gui:    12-18k tokens (customtkinter eh volumoso)
#   - rest_api:       8-12k tokens
# Truncamento causa string nao-fechada → SyntaxError. Vale dar margem.
MAX_TOKENS_BY_COMPLEXITY = {
    "prototype":    5000,
    "small":        8000,
    "medium":      12000,
    "professional": 16000,
}

# Sonnet 5: max_tokens inclui o raciocinio (adaptive thinking). Folga
# fixa para o pensamento nao comer o espaco do codigo.
THINKING_HEADROOM = 8000

EDIT_SYSTEM = """Voce altera um projeto EXISTENTE conforme o pedido do usuario.
Recebe os arquivos atuais (caminho relativo + conteudo) e o pedido.
Devolva SO JSON:
{"summary": "o que mudou, 1-2 frases para o usuario",
 "files": [{"path": "caminho relativo", "content": "conteudo COMPLETO do arquivo"}]}
Regras:
- Inclua SO arquivos alterados ou novos, sempre com o conteudo completo (nunca diff nem '...').
- Mude so o que foi pedido; preserve o resto (textos, estrutura, funcionalidades, idioma).
- Mantenha nomes de arquivo e as referencias entre eles (link href, script src, imports).
- Pedido vago ("melhore", "troque algumas coisas"): poucas melhorias visiveis e seguras; diga quais em summary.
- Nunca apague arquivos; nunca escreva fora do projeto; nunca use caminho absoluto."""


def _effort_for(skills: dict, default: Optional[str]) -> Optional[str]:
    """prototype/small sem multi-arquivo -> medium; resto -> default (high)."""
    if skills.get("complexity") in ("prototype", "small") and not skills.get("needs_sonnet"):
        return "medium"
    return default


# Bonus por tipo (somado ao base). GUI multi-arquivo e o caso mais volumoso.
_TYPE_TOKEN_BONUS = {
    "python_gui":     4000,    # customtkinter + 5 arquivos pode dar 18-20k
    "fullstack_web":  3000,
    "rest_api":       2000,
    "python_game":    2000,
}


_CREATE = (r"\b(?:cri\w*|fa[cz]\w*|fizer|ger[ae]\w*|mont\w*|desenvolv\w*|constru\w*|program(?:e|ar|a um|a uma)\b|escrev\w*|"
           r"implement\w*|novo|nova|(?:preciso|quero|queria|gostaria) (?:de )?uma?|landing|"
           r"^uma? (?:programa\w*|script|sites?|sitezinho|aplicativo|app|jogo|joguinho|sistema|pagina|codigo))\b")
_CHANGE = (_CREATE[:-3] + r"|alter\w*|mud\w*|adicion\w*|acrescent\w*|corrig\w*|consert\w*|troc\w*|remov\w*|tir\w*|"
           r"ajust\w*|melhor\w*|coloc\w*|bot\w*|inclu\w*|atualiz\w*|edit\w*|refator\w*|substitu\w*|deix\w*|"
           r"aument\w*|diminu\w*|traduz\w*|aplic\w*|insir\w*|pon\w*|"
           # Continuação e acabamento ("continuar criando o site" virou "continuar e aprimorar o site" e era recusado)
           r"continu\w*|aprimor\w*|termin\w*|finaliz\w*|complet\w*|expand\w*|evolu\w*|refin\w*|otimiz\w*|"
           r"estiliz\w*|redesenh\w*|reescrev\w*|refa[cz]\w*|incremen\w*|enriquec\w*|polir|pul[ae]\w*)\b")
NOT_A_CODE_CHANGE = ("Não criei nem alterei nada: o agente de código só cria ou altera projetos. Para ver o resultado, "
                     "peça para abrir o site no navegador ou a pasta do projeto.")


def _cited_code(said: str) -> str:
    """Arquivo de código que a pessoa escreveu com o caminho e que existe ("" = nenhum)."""
    import os
    from core.paths import existing_prefix, extract_path, is_network_path
    from core.project_versions import TEXT_EXT
    path = extract_path(said)
    found = existing_prefix(path, reading=True) if path and not is_network_path(path) else None
    code = set(TEXT_EXT) - {".txt", ".md", ".csv", ".json"}        # texto e dados são do agente de arquivos
    return found if found and os.path.isfile(found) and os.path.splitext(found)[1].lower() in code else ""


def _works_in_place(said: str, project: str = "") -> bool:
    """O pedido é sobre código de uma pasta citada ou da conversa? Site continua no editor de projeto, que mostra a
    página e guarda as versões; programa novo sem pasta continua em create_project."""
    import os
    from core.file_contracts import request_roots
    from core.project_versions import TEXT_EXT
    if _cited_code(said):
        return True
    if project and not os.path.isdir(project):
        return False
    roots = [project] if project else request_roots(said)
    names = [name.lower() for root in roots if os.path.isdir(root) for name in os.listdir(root)]
    if not roots or "index.html" in names:
        return False
    code = set(TEXT_EXT) - {".txt", ".md", ".csv", ".json", ".html", ".css", ".js", ".svg"}
    cited = (word.strip("\"'.,;:()").lower() for word in said.split())
    if project or any(os.path.splitext(name)[1] in code for name in [*names, *cited]):
        return True                                        # a pasta tem programa, ou o pedido diz o nome de um
    from agents.code_skills import analyze
    return not analyze(said)["project_type"].endswith(("_site", "_web", "web_app"))


def _existing_folder(said: str) -> bool:
    """Cita uma pasta ou arquivo que existe e não é um site (esse tem editor próprio)."""
    import os
    from core.file_contracts import request_roots
    roots = [root if os.path.isdir(root) else os.path.dirname(root) for root in request_roots(said) if os.path.exists(root)]
    return bool(roots) and not any(name.lower().endswith((".html", ".htm")) for root in roots for name in os.listdir(root))


def _asks_to(pattern: str, text: str) -> bool:
    from core.lexicon import norm
    return bool(re.search(pattern, norm(text or "")))


class CodeAgent(BaseAgent):
    """v21 — modular, com skills detection + validacao em camadas."""

    def __init__(self):
        # System prompt e montado dinamicamente em plan() — aqui passamos vazio
        super().__init__(name="CODE", system_prompt="")
        self._config = get_config()

    def plan(self, task, context=None):
        from core.document_artifact import requested_format
        said = f"{self._extract_original_task(task) or ''} {self._extract_task_text(task)}"
        from core.document_artifact import is_document
        if is_document(requested_format(said)):
            from agents.artifact_planner import plan_artifact
            return plan_artifact(self, task, context)
        params = task.get('params', {}) if isinstance(task, dict) else {}
        target = params.get('continue') or {}
        editing = target.get('type') == 'code' and target.get('folder')
        # Este agente so tem duas ferramentas: criar e alterar projeto. Sem pedido de criar ou mudar,
        # usar qualquer uma delas para "verificar" ou "abrir" cria projeto novo ou mexe no existente.
        said = f"{self._extract_original_task(task) or ''} {self._extract_task_text(task)}"
        if _works_in_place(said, target["folder"] if editing else ""):
            # Mexer no que existe, rodar, testar e consertar: um passo de cada vez, vendo o resultado (core/work_loop)
            from core.work_loop import step
            return {"steps": [step(self._extract_task_text(task))], "agent": "CODE"}
        if not _asks_to(_CHANGE if editing else _CREATE, said):
            if not editing and _asks_to(_CHANGE, said) and _existing_folder(said):
                from core.work_loop import step                    # a escolha do agente errou, não o pedido
                return {"steps": [step(self._extract_task_text(task))], "agent": "CODE"}
            return {"steps": [], "agent": "CODE", "error": NOT_A_CODE_CHANGE}
        if editing:
            from core.chat_targets import identity
            if "identity" in target and (not target["identity"] or identity(target["folder"]) != target["identity"]):
                return {"steps": [], "agent": "CODE", "error": "A pasta mudou. Confirme o projeto antes de editar."}
            plan = self.plan_edit(target['folder'], self._extract_task_text(task))
            for step in plan.get("steps", []):
                if target.get("identity"):
                    step["params"]["folder_identity"] = target["identity"]
            return plan
        from agents.artifact_planner import plan_artifact
        return plan_artifact(self, task, context)

    # ──────────────────────────────────────────────────────────────────

    def plan_ahead(self, task, context=None):
        """A alteração pronta antes de executar, para quem a mostra ou grava primeiro (core/headless)."""
        import os
        plan = self.plan(task, context)
        if [step.get("action") for step in plan["steps"]] != ["work_task"]:
            return plan
        cited = _cited_code(f"{self._extract_original_task(task) or ''} {self._extract_task_text(task)}")
        return self.plan_edit(os.path.dirname(cited), self._extract_task_text(task), only=os.path.basename(cited)) \
            if cited else {"steps": [], "agent": "CODE", "error": NOT_A_CODE_CHANGE}

    def plan_edit(self, folder: str, task_text: str, only: str = "") -> dict:
        """Le o projeto, pede so os arquivos alterados (conteudo completo) e
        devolve UM passo edit_project. A versao anterior e guardada na execucao.
        only: a pessoa citou um arquivo; os outros da pasta nem sao lidos nem mudam."""
        from core.project_versions import read_project, validate_edit
        from agents.subagents import Architect, Reviewer
        proj = read_project(folder, only)
        if not proj["files"]:
            return {"steps": [], "agent": "CODE", "error": f"Nenhum arquivo de texto em {folder}"}
        from core.file_egress import track
        import os
        for rel, digest in proj["hashes"].items():
            track(os.path.join(folder, rel), content_digest=digest)
        traces = [Architect().trace(True, f"editar {len(proj['files'])} arquivo(s) de {folder}")]
        body = "\n\n".join(f"=== {rel} ===\n{txt}" for rel, txt in proj["files"].items())
        if proj["skipped"]:
            body += "\n\n(arquivos nao mostrados: " + ", ".join(proj["skipped"][:30]) + ")"
        size = sum(len(t) for t in proj["files"].values())
        max_tokens = min(32000, int(size / 3 * 1.3) + 6000 + THINKING_HEADROOM)
        from agents.base_agent import brain_guide, with_procedure
        # Edicao tambem consulta o cerebro (regras, skills de revisao/visual, licoes)
        user = f"PEDIDO: {task_text}\n\nPROJETO: {folder}\n\n{body}{brain_guide('CODE', task_text)}\n\nJSON puro."
        feedback = ""
        for attempt in (1, 2):
            try:
                raw = self._client.message(model=self.model, system=with_procedure(EDIT_SYSTEM, "CODE"),
                                           user_content=user + feedback, max_tokens=max_tokens,
                                           effort="medium", agent=self.name)
                out = safe_parse(raw, self.model)
            except Exception as e:
                out, err = {}, f"chamada LLM falhou: {e}"
            else:
                err = validate_edit(folder, out.get("files") or [])
                if not err and only and [f["path"] for f in out["files"]] != [only]:
                    err = f"altere só o arquivo {only}, com path igual a {only}"
            if not err:
                files = out["files"]
                summary = (out.get("summary") or "Projeto alterado").strip()
                html = next((f["path"] for f in files if f["path"].lower().endswith(".html")), "")
                open_target = html or ("index.html" if "index.html" in proj["files"] else "")
                self._metrics["total_plans"] += 1
                self._metrics["successful_plans"] += 1
                return {"steps": [{"step": 1, "action": "edit_project", "agent": "CODE",
                                   "description": f"Alterar projeto: {summary[:70]}",
                                   "params": {"folder": folder, "files": files, "summary": summary,
                                              "open": open_target, "expected_hashes": proj['hashes']}}],
                        "agent": "CODE",
                        "subagents": traces + [Reviewer().trace(True, f"{len(files)} arquivo(s) alterado(s)")]}
            self.logger.warning(f"Edicao reprovada (tentativa {attempt}): {err}")
            feedback = f"\n\nSUA RESPOSTA ANTERIOR FOI REPROVADA: {err}. Corrija e devolva o JSON completo."
        self._metrics["total_plans"] += 1
        self._metrics["failed_plans"] += 1
        return {"steps": [], "agent": "CODE", "error": f"Edição falhou: {err}",
                "subagents": traces + [Reviewer().trace(False, err[:120])]}

    def _call_and_validate(self, task_text: str, skills: dict, model: str,
                           max_tokens: int,
                           retry_feedback: Optional[str],
                           plan_hint: str = "",
                           effort: Optional[str] = None) -> dict:
        """Uma rodada: monta prompt focado, chama LLM, valida em camadas."""
        system = build_system_prompt(skills["project_type"])
        user = build_user_message(task_text, skills, retry_feedback)

        # Anexa esqueleto pre-validado (se houver). Vem ANTES do
        # checklist final para o LLM ja saber a estrutura esperada.
        if plan_hint:
            user = user + "\n\n" + plan_hint
        from agents.base_agent import brain_guide
        user += brain_guide("CODE", task_text)

        try:
            raw = self._client.message(
                model=model,
                system=system,
                user_content=user,
                max_tokens=max_tokens,
                effort=effort,
                agent=self.name,
            )
            plan = safe_parse(raw, model)
        except Exception as e:
            return {"ok": False, "reason": f"chamada LLM falhou: {e}"}

        return self._validate_and_normalize(plan, skills)

    def _validate_and_normalize(self, plan: dict, skills: dict) -> dict:
        """Aplica validate_all + normaliza steps para o orquestrador."""
        raw_steps = plan.get("steps", [])
        if not raw_steps:
            return {"ok": False, "reason": "LLM nao devolveu nenhum step"}

        ptype = skills["project_type"]
        topic = skills.get("topic", "")
        steps = []
        all_warnings: list[str] = []

        for st in raw_steps:
            code = st.get("code", "")
            code = code.replace("{BASE}", BASE).replace("{USERNAME}", USERNAME)
            if not code.strip():
                continue

            # Subagente Reviewer: validacao em camadas (HARD bloqueia, SOFT vira warning)
            from agents.subagents import Reviewer
            review = Reviewer().run(code, ptype, topic, getattr(self, "_last_task_text", ""))
            v = review.data["result"]
            if not v["ok"]:
                return {"ok": False, "reason": v["reason"]}

            code = v["code"]
            all_warnings.extend(v.get("warnings", []))
            fixes = v.get("fixes_applied", {})
            if fixes.get("startfile_replaced"):
                self.logger.info(
                    f"Defesa: substitui {fixes['startfile_replaced']} "
                    "os.startfile(*.html) por webbrowser.open"
                )

            steps.append({
                "step": st.get("step", len(steps) + 1),
                "description": st.get("description", ""),
                "action": "run_python",
                "params": {"code": code,
                           "description": st.get("description", "")},
                "agent": "CODE",
            })

        if not steps:
            return {"ok": False, "reason": "todos os steps tinham code vazio"}

        from agents.subagents import Reviewer
        review = Reviewer().trace(True, f"{len(steps)} passo(s) aprovados"
                                  + (f", {len(all_warnings)} aviso(s)" if all_warnings else ""))
        return {"ok": True, "steps": steps, "reason": "",
                "warnings": all_warnings, "review": review}

# ════════════════════════════════════════════════════════════════════
#  Backward-compat — helpers privados antigos como wrappers das APIs
#  novas em code_skills.py / code_validators.py.
#  Mantemos para nao quebrar smoke tests existentes e clientes externos.
# ════════════════════════════════════════════════════════════════════

from agents.code_skills import analyze as _analyze_task
from agents.code_validators import (
    count_files_by_ext as _count_files_by_ext,
    replace_startfile_with_webbrowser as _replace_startfile_v,
    detect_inline_program as _detect_inline_v,
)


def _needs_sonnet(task: str) -> bool:
    """Compat: retorna True se a tarefa merece Sonnet."""
    a = _analyze_task(task)
    return a["needs_sonnet"]


def _is_python_system_task(task: str) -> bool:
    """
    Compat: tarefa de sistema Python multi-arquivo.
    v21.4: aceita tanto python_cli (terminal) quanto python_gui (interface
    grafica). Antes so reconhecia CLI; agora "sistema" default e GUI.
    """
    ptype = _analyze_task(task)["project_type"]
    return ptype in ("python_cli", "python_gui")


_PYTHON_PROJECT_TYPES = {
    "python_cli", "python_script", "python_gui", "python_game",
    "python_data", "python_automation", "python_bot",
}


def _is_python_task(task: str) -> bool:
    """Compat: qualquer tarefa que envolve Python."""
    return _analyze_task(task)["project_type"] in _PYTHON_PROJECT_TYPES


def _count_py_files_in_code(code: str) -> int:
    """Compat: conta .py distintos no creator script."""
    return _count_files_by_ext(code).get(".py", 0)


def _has_startfile_html(code: str) -> bool:
    """Compat: detecta os.startfile mirando HTML."""
    if "os.startfile" not in code:
        return False
    cl = code.lower()
    return ".html" in cl or ".htm'" in cl or '.htm"' in cl


def _replace_startfile_with_webbrowser(code: str) -> tuple[str, int]:
    """Compat: alias para code_validators.replace_startfile_with_webbrowser."""
    return _replace_startfile_v(code)


def _looks_like_inline_program(code: str) -> tuple[bool, str]:
    """Compat: retorna (e_inline, motivo_curto). v5: regex aceita
    'detectei X' (sem aspas) ou \"detectei 'X'\" (com aspas)."""
    motivo = _detect_inline_v(code)
    if motivo is None:
        return False, ""
    import re as _re
    # tenta com aspas primeiro, depois sem aspas
    m = _re.search(r"detectei '([^']+)'", motivo)
    if not m:
        m = _re.search(r"detectei ([A-Z][\w/.]+ ?[\w/.]*)", motivo)
    label = m.group(1) if m else "inline"
    return True, label

def verify_inventory_markdown(spec, path):
    """Verify the exact ordered list in the rendered inventory."""
    from core.document_formats import read_md
    return read_md(path).splitlines() == ["# Inventário", "", *("- " + name for name in spec.names)]
