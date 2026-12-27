"""
FileAgent v13 — Sysadmin senior com skills + validacao + safety gates.

Skills (NOVO):
- _detect_operation(task) — classifica em organize, move, copy, rename,
  delete, find_duplicates, search, archive
- _categorize_extension(ext) — mapeia .pdf/.docx -> Documentos, etc
- _is_destructive(op) — flag para gates de seguranca

Safety gates (NOVO):
- Operacoes destrutivas (delete, rmtree) precisam de CONFIRMACAO EXPLICITA
  na tarefa ("confirma", "tenho certeza"). Sem isso, o codigo gerado deve
  apenas LISTAR o que seria afetado (dry-run).
- Bloqueia rmtree em paths sensiveis (root, /Windows, /Users)
- Validacao AST + 1 retry com feedback

Boas praticas (NOVO):
- Logging via BaseAgent
- Metricas via helper
- Detecta path sensivel ANTES de enviar pro LLM (defesa em profundidade)
"""

import json
import os
import re
import getpass
from typing import Optional

from agents.base_agent import BaseAgent
from core.file_contracts import FIELDS
from core.json_validator import PlanDecodeError, safe_parse


USERNAME = getpass.getuser()
BASE = f"C:/Users/{USERNAME}"


# ───────────────────────────────────────────────────────────────────
#  Skills: deteccao de operacao
# ───────────────────────────────────────────────────────────────────

OPERATIONS: dict[str, dict] = {
    # Operacoes mais especificas vem primeiro (find_duplicates antes de copy,
    # por exemplo) — sao consultadas em ordem e prioridade vai para a primeira
    # com maior score.
    "find_duplicates": {
        "keywords": ["duplicad", "duplicate", "repetid", "iguais"],
        "destructive": False,
    },
    "organize": {
        "keywords": ["organiz", "arrum", "agrupa", "categoriz", "separa por tipo",
                     "separa por extens"],
        "destructive": False,
    },
    "archive": {
        # word-boundary: "rar" sozinho matcharia "encontRAR", "compactar" etc.
        # Por isso usamos termos compostos e palavras completas.
        "keywords": ["zip", "compactar", "compacta", "arquivar", " rar ", ".rar"],
        "destructive": False,
    },
    "move": {
        # imperativo ("mova", "movam") e o jeito comum de pedir; antes so "mover"/"move" eram reconhecidos
        "keywords": ["mover ", "move ", "mova ", "movam ", "transferir", "transfira", "passar para",
                     "junte ", "juntar ", "reúna ", "reuna "],
        "destructive": False,
    },
    "copy": {
        # "duplicar" foi removido (ambiguo com find_duplicates).
        # "duplica" idem. Quem quer copiar usa copiar/copia/backup explicito.
        "keywords": ["copiar", "copia ", "copie ", "copiem ", "fazer copia", "backup"],
        "destructive": False,
    },
    "rename": {
        "keywords": ["renomear", "renomeia", "renomeie", "rename"],
        "destructive": False,
    },
    "delete": {
        # Imperativos tambem ("apague", "exclua", "remova", "limpe"): antes so
        # o infinitivo era reconhecido e "apague os arquivos" nao era destrutivo.
        "keywords": ["delete", "deletar", "remover ", "remove ", "remova", "apagar",
                     "apaga ", "apague", "excluir", "exclui", "exclua", "limpar",
                     "limpa ", "limpe", "jogue fora", "lixeira"],
        "destructive": True,
    },
    "search": {
        "keywords": ["procur", "buscar", "busca ", "encontrar", "encontre",
                     "localiz"],
        "destructive": False,
    },
}

# Paths sensiveis onde NUNCA deveriamos deletar em massa.
# IMPORTANTE: usar regex para distinguir "C:/Users" (raiz, sensivel) de
# "C:/Users/eu/Documents" (subpasta do usuario, OK).
# Lookbehind `(?<![\w/])` evita falso-positivo em paths que CONTEM esses
# tokens como subpath valido (ex: "/home/etc/conf" nao matcha /etc).
SENSITIVE_PATTERNS = [
    re.compile(r"c:[\\/]+windows",                  re.I),
    re.compile(r"c:[\\/]+program files",            re.I),
    re.compile(r"(?<![\w/])/etc(?:/|$|\s)",         re.I),
    re.compile(r"(?<![\w/])/var/(?:log|lib|spool)", re.I),
    re.compile(r"(?<![\w/])/usr/(?:bin|lib|local|share)", re.I),
    re.compile(r"(?<![\w/])/boot(?:/|$|\s)",        re.I),
    re.compile(r"system32",                         re.I),
    # Raiz de Users SEM subpath (C:/Users no fim, sem /algo)
    re.compile(r"c:[\\/]+users(?:[\\/]?$|[\\/]?\s|[\\/]?[^/\\\w\s])", re.I),
]

# Marcadores de confirmacao explicita na task
CONFIRMATION_MARKERS = [
    "confirma", "confirmo", "tenho certeza", "pode apagar", "pode deletar",
    "yes delete", "force delete", "remover mesmo",
]


NO_FILE_OPERATION = ("Não há uma operação de arquivos para isso. O agente de arquivos abre, lista, procura e lê "
                     "arquivos, cria pastas, copia, move, organiza por tipo, compacta, extrai, acha repetidos, "
                     "acrescenta texto ou linhas e manda para a lixeira; diga a pasta e o que fazer nela.")


def _detect_operation(task: str) -> Optional[str]:
    """Detecta tipo de operacao na task. Retorna None se ambigua."""
    t = task.lower()
    best, best_score = None, 0
    for op, meta in OPERATIONS.items():
        score = sum(1 for kw in meta["keywords"] if kw in t)
        if score > best_score:
            best_score = score
            best = op
    return best if best_score > 0 else None


_INSPECT_ONLY = {"list_files", "find_files", "read_file", "find_duplicates"}
_ACTING_OPS = {"organize", "move", "copy", "rename"}
# O que de fato move, copia, renomeia ou compacta; criar pasta ou um texto que descreve a ação não cumpre
_FULFILLING = {"copy_file", "move_file", "organize_folder", "zip_files", "unzip_file"}
_OBSERVE_MAX = 3000
# Verbos de mudança no imperativo/infinitivo: com um deles no pedido, plano que só olha não é entrega
_CHANGE = re.compile(r"\b(?:cri[ae]r?|gere|gerar|grave|gravar|escreva|escrever|salve|salvar|apag(?:a|ar|ue)|"
                     r"exclu(?:i|a|ir)|delet(?:a|ar|e)|remov(?:a|e|er)|mud(?:a|e|ar)|alter(?:a|e|ar)|troc(?:a|ar)|troque|"
                     r"edit(?:a|e|ar)|acrescent(?:a|e|ar)|adicion(?:a|e|ar)|atualiz(?:a|e|ar)|corrij[ae]|corrige|"
                     r"organiz(?:a|e|ar)|arrum(?:a|e|ar)|mov(?:a|e|er)|copi(?:a|e|ar)|renome(?:ia|ie|ar)|"
                     # "extraia o texto" é leitura; extrair só muda algo quando é de um .zip
                     r"(?:des)?compact(?:a|e|ar)|zip(?:a|e|ar)|(?:faz|faça|fazer)\s+(?:um\s+)?\.?zip|"
                     r"extra(?:i|ia|ir)(?=.*zip))\b", re.I)
_NOT_DONE = "Só consultei a pasta; o que você pediu não foi feito e nada foi alterado."
_TEXT_NAME = re.compile(r"(?<![\w.\\/])[\w()-]+\.(?:txt|md|csv|json|log)\b", re.I)      # arquivo de texto citado
_READ = re.compile(r"\b(?:leia|ler|mostre? o (?:conte[uú]do|texto))\b", re.I)
_CITED = re.compile(r"\{ws\}|\b[A-Za-z]:[\\/]")                          # cada caminho escrito no pedido
_WHOLE_FOLDER = re.compile(r"\b(?:apag\w+|exclu\w+|delet\w+|remov\w+)\s+(?:(?:a|essa|esta|minha)\s+)?pasta\b", re.I)


_NOT_WHOLE_FOLDER = ("organize_folder move todos os arquivos soltos, para subpastas de nomes fixos; este pedido escolhe "
                     "os arquivos ou o destino. Use create_folder e move_file só para o que foi pedido.")


def _sorts_whole_folder(asked: str) -> bool:
    """O pedido é organizar a pasta inteira: nem mover arquivos escolhidos, nem um destino citado além dela."""
    return _detect_operation(asked) == "organize" and len(_CITED.findall(asked)) <= 1


def _guessed_sources(steps: list) -> bool:
    """Listou e já moveu no mesmo plano: uma origem que não existe é nome inventado ("{nome_arquivo}")."""
    if not any(step.get("action") in _INSPECT_ONLY for step in steps):
        return False
    made: list[str] = []
    for step in steps:
        params = step.get("params") or {}
        if step.get("action") in ("copy_file", "move_file"):
            source = str(params.get("source", ""))
            if not os.path.exists(os.path.expanduser(os.path.expandvars(source))) \
                    and not any(source.startswith(earlier) for earlier in made):
                return True
        made += [str(params[key]) for key in ("destination", "path") if key in params
                 and step.get("action") not in _INSPECT_ONLY]
    return False


def _missing_names(steps: list, asked: str) -> bool:
    """Pedido de mudança que cita um arquivo: o plano tem que mexer nele ("cria recados.txt" virava só a pasta)."""
    names = {name.lower() for name in _TEXT_NAME.findall(asked)} if _CHANGE.search(asked) else set()
    written = " ".join(str(value) for st in steps if st.get("action") not in _INSPECT_ONLY
                       for key, value in (st.get("params") or {}).items() if key != "content").lower()
    return any(name not in written for name in names)


def _observe(steps: list) -> str:
    """Roda os passos de LEITURA ja validados no escopo do pedido (sem tela, sem escrita). -> texto curto."""
    from core.automation import AutomationEngine
    engine = AutomationEngine.__new__(AutomationEngine)
    engine.dry_run = False
    out = []
    for st in steps[:5]:
        # During planning, collect directory metadata only. File contents must
        # pass the normal execution-time read and provider consent mechanisms.
        if st.get("action") == "read_file":
            continue
        fn = getattr(engine, "_" + st.get("action", ""), None)
        if fn is None or st.get("action") not in _INSPECT_ONLY:
            continue
        try:
            text = fn(st.get("params") or {})
            if isinstance(text, dict):              # leitura estruturada: o modelo vê só o texto
                text = text.get("result", "")
        except Exception as e:
            text = f"falhou: {type(e).__name__}"
        out.append(f"{st.get('action')} {json.dumps(st.get('params') or {}, ensure_ascii=False)}:\n{str(text)[:1500]}")
    return "\n".join(out)[:_OBSERVE_MAX]


def _folder_key(value) -> str:
    return os.path.normcase(os.path.normpath(value)) if isinstance(value, str) and value else ""


def _drop_blind_inspections(steps: list) -> list:
    """Tira a listagem, planejada antes da escrita, de uma pasta em que o próprio plano vai escrever.

    O modelo listava o destino que ainda não existia e o passo falhava ("Pasta ausente"), reprovando uma cópia
    que daria certo. O conflito de nomes continua coberto: mover e copiar recusam destino existente."""
    first = next((i for i, st in enumerate(steps) if st.get("action") in _FULFILLING), len(steps))
    targets = {_folder_key(os.path.dirname((st.get("params") or {}).get("destination") or ""))
               for st in steps if st.get("action") in _FULFILLING}
    sources = {_folder_key(os.path.dirname((st.get("params") or {}).get("source") or ""))
               for st in steps if st.get("action") in _FULFILLING}
    targets -= sources | {""}
    kept = [st for i, st in enumerate(steps) if not (
        i < first and st.get("action") in ("list_files", "find_files")
        and _folder_key((st.get("params") or {}).get("path")) in targets)]
    return [{**st, "step": i} for i, st in enumerate(kept, 1)] if len(kept) != len(steps) else steps


def _is_destructive(op: Optional[str]) -> bool:
    return bool(op and OPERATIONS.get(op, {}).get("destructive", False))


def _has_explicit_confirmation(task: str) -> bool:
    t = task.lower()
    if re.search(r"\b(n[aã]o|nunca|sem)\b", t):
        return False
    return any(m in t for m in CONFIRMATION_MARKERS)


def _mentions_sensitive_path(task: str) -> Optional[str]:
    """
    Retorna o path sensivel mencionado, ou None.
    Usa regex para nao dar falso-positivo em subpastas legitimas
    como C:/Users/eu/Documents (raiz do user e diferente de subpasta).
    """
    for pat in SENSITIVE_PATTERNS:
        m = pat.search(task)
        if m:
            return m.group(0)
    return None


# ───────────────────────────────────────────────────────────────────
#  Prompt
# ───────────────────────────────────────────────────────────────────

BASE_PROMPT = """Voce planeja operacoes de arquivo declarativas. Nunca gere Python ou shell.
Ferramentas: list_files(path), find_files(path,pattern), read_file(path), create_folder(path),
create_text_file(path,content), copy_file(source,destination), move_file(source,destination), delete_file(path),
append_text(path,content), append_rows(path,content), zip_files(source,destination), unzip_file(source,destination),
find_duplicates(path), organize_folder(path).
create_text_file cria um arquivo novo (.txt, .md, .csv, .json) com o texto pedido em content.
append_text acrescenta content no fim de um .txt, .md, .csv ou .log que ja existe.
append_rows acrescenta linhas numa planilha .xlsx ou .csv que ja existe: content com uma linha por linha e colunas
separadas por ";" (a linha "caderno 12" vira content "caderno;12"). zip_files compacta um arquivo ou pasta num .zip novo; unzip_file extrai um .zip numa pasta nova. Se o pedido não
disser o destino, use o mesmo lugar da origem, com o mesmo nome.
find_duplicates so lista arquivos identicos. organize_folder separa os arquivos soltos da pasta em subpastas por tipo
(Imagens, Documentos, Planilhas...): use-o para "organize por tipo", em vez de um move_file por arquivo. Ele move TUDO
o que está solto e escolhe os nomes das subpastas: se o pedido escolhe quais arquivos (só os .csv) ou a pasta de
destino, NAO o use; use create_folder e move_file apenas no que foi pedido.
Para CRIAR um arquivo ou uma pasta nova, planeje a criacao direto, sem listar antes.
Use apenas caminhos dentro das PASTAS RESOLVIDAS e do escopo do pedido.
Quando precisar escolher, para mover, copiar ou apagar, arquivos cujo nome o pedido nao diz, o plano e SO
um list_files da pasta: pare ai, os nomes reais chegam depois.
organize_folder, find_duplicates, zip_files, unzip_file, append_text e append_rows agem direto no caminho citado:
nunca liste antes deles. Nunca invente nomes de arquivos.
Nao sobrescreva destinos. Maximo 40 operacoes. Exclusao somente com confirmacao explicita.
Se a ferramenta necessaria nao existe, devolva steps vazio e error com a limitacao.
JSON: {"steps":[{"action":"NOME_DA_FERRAMENTA","params":{SOMENTE OS PARÂMETROS DELA},"description":"..."}]}
"""


# ───────────────────────────────────────────────────────────────────
#  Agent
# ───────────────────────────────────────────────────────────────────


class FileAgent(BaseAgent):
    """Agente sysadmin com skills + safety gates + validacao."""

    max_tokens = 8000

    def __init__(self):
        super().__init__(name="FILE", system_prompt=BASE_PROMPT)

    def plan(self, task, context=None):
        task_text = self._extract_task_text(task)
        from core.file_contracts import request_roots
        original = self._extract_original_task(task)
        self._asked = original
        self._allowed_roots = request_roots(original)
        self._allow_delete = _has_explicit_confirmation(original)

        # Subagentes: PathResolver (pastas reais / sensiveis) e
        # OperationPlanner (operacao + modo executar/simular). O
        # SafetyAuditor confere o codigo gerado em _call_and_validate.
        from agents.subagents import PathResolver, OperationPlanner
        paths = PathResolver().run(task_text)
        sensitive = paths.data["sensitive"]
        opplan = OperationPlanner().run(original, sensitive)
        self._traces = [paths, opplan]
        op = opplan.data["op"]
        destructive = opplan.data["destructive"]
        has_confirm = opplan.data.get("confirmed", False)
        self._mode = opplan.data["mode"]
        self.logger.info(f"Subagentes: {paths.summary} | {opplan.summary}")

        # Gate de path sensivel: rejeita imediatamente sem chamar LLM
        if not opplan.ok:
            self.logger.error(opplan.summary)
            self._metrics["total_plans"] += 1
            self._metrics["failed_plans"] += 1
            return {
                "steps": [],
                "error": (f"Operacao destrutiva em path sensivel ({sensitive}) "
                          "foi bloqueada por seguranca. Especifique uma subpasta."),
                "agent": "FILE",
                "subagents": self._traces,
            }

        # So abrir uma pasta/arquivo nao precisa de LLM nem de script
        from core.paths import is_open_folder_request, extract_path
        if is_open_folder_request(task_text):
            path = extract_path(task_text)
            self.logger.info(f"Abrir caminho direto: {path}")
            self._metrics["total_plans"] += 1
            self._metrics["successful_plans"] += 1
            return {"steps": [{"step": 1, "action": "open_path", "params": {"path": path},
                               "description": f"Abrir {path}"}],
                    "agent": "FILE", "subagents": self._traces}

        # Uma operação com caminhos absolutos citados (criar pasta, copiar, mover): passos fixos, sem modelo
        from core.file_contracts import explicit_steps
        direct = explicit_steps(task_text)
        if not direct:
            from core.native_workflows import compile_request
            native = compile_request(task_text)
            direct = native['steps'] if native else None
        if direct:
            self.logger.info(f"Operação direta sem modelo: {direct[0]['action']}")
            self._metrics["total_plans"] += 1
            self._metrics["successful_plans"] += 1
            return {"steps": direct, "agent": "FILE", "subagents": self._traces}

        # Sem confirmação (ou numa pasta inteira) o plano só podia listar, e a tela mostrava "feito e conferido"
        refusal = ""
        if op == "delete" and _WHOLE_FOLDER.search(original):
            refusal = ("Não apago uma pasta inteira por pedido; nada foi apagado. Apague pelo Explorador de Arquivos "
                       "ou peça para eu apagar arquivos específicos de dentro dela.")
        elif op == "delete" and not has_confirm:
            refusal = ("Apagar precisa da sua confirmação; nada foi apagado. "
                       f"Para confirmar, peça de novo começando com \"confirmo\": confirmo {original.strip()}")
        # Ler um arquivo citado não precisa de modelo; se ele não existe, a resposta é essa, não uma listagem
        names = _TEXT_NAME.findall(original)
        reading = bool(names and _READ.search(original) and not _CHANGE.search(original))
        found = [os.path.join(root, name) for name in names for root in self._allowed_roots
                 if os.path.isfile(os.path.join(root, name))] if reading else []
        if reading and not found and self._allowed_roots:
            refusal = f"Não encontrei {', '.join(names)} em {self._allowed_roots[-1]}; nada foi lido."
        if refusal:
            self._metrics["total_plans"] += 1
            self._metrics["failed_plans"] += 1
            # "final": é a resposta do pedido, não um limite do modelo (o app não sugere um modelo pago para isso)
            return {"steps": [], "agent": "FILE", "subagents": self._traces, "error": refusal, "final": True}
        if found:
            self._metrics["total_plans"] += 1
            self._metrics["successful_plans"] += 1
            return {"steps": [{"step": i, "action": "read_file", "params": {"path": path},
                               "description": f"Ler {os.path.basename(path)}"} for i, path in enumerate(found, 1)],
                    "agent": "FILE", "subagents": self._traces}

        ctx = ""
        if context:
            ctx = "\nCONTEXTO: " + json.dumps(context)

        hints = "\nEscopo autorizado: " + json.dumps(self._allowed_roots)
        # A pasta em que a conversa está (posta pelo app, nunca pelo modelo): sem ela o "nela" do pedido chegava
        # aqui só como uma lista de pastas liberadas.
        target = (task.get("params") or {}).get("continue") if isinstance(task, dict) else None
        if isinstance(target, dict) and target.get("type") == "folder" and target.get("path"):
            hints += "\nPASTA DA CONVERSA (é a \"nela\"/\"nessa pasta\" do pedido): " + json.dumps(target["path"])
        if paths.data["folders"]:
            hints += "\nPASTAS RESOLVIDAS (use estes caminhos): " + ", ".join(paths.data["folders"])

        result = self._call_and_validate(task_text + ctx + hints,
                                         retry_feedback=None)
        if result["ok"]:
            steps = self._act_after_looking(op, result["steps"], task_text + ctx + hints, asked=original)
            return self._wrap_steps([] if _missing_names(steps, original) else steps)

        first_failure = result.get("planning_failure")
        self.logger.warning(f"Retry com feedback: {result['reason']}")
        result = self._call_and_validate(task_text + ctx + hints,
                                         retry_feedback=result["reason"])
        if result["ok"]:
            steps = self._act_after_looking(op, result["steps"], task_text + ctx + hints, asked=original)
            return self._wrap_steps([] if _missing_names(steps, original) else steps)

        self.logger.error(f"Falhou apos 2 tentativas: {result['reason']}")
        self._metrics["total_plans"] += 1
        self._metrics["failed_plans"] += 1
        from agents.subagents import SafetyAuditor
        return {"steps": [], "error": result["reason"], "agent": "FILE",
                "planning_failure": first_failure if first_failure == result.get("planning_failure") else None,
                "subagents": getattr(self, "_traces", []) + [SafetyAuditor().trace(False, result["reason"][:120])]}

    # ── Internos ──────────────────────────────────────────────────

    def plan_lab(self, task, workspace, instructions="", context=""):
        """Usa o planejador FILE apenas com o contexto sintético e a raiz do caso."""
        self._allowed_roots = [str(workspace)]
        self._allow_delete = False
        self._asked = task
        if instructions:
            self.system_prompt += "\n\nInstruções da variante:\n" + instructions[:700]
        prompt = (task + "\nUse {ws} como raiz literal em todos os caminhos. "
                  "Use apenas os nomes da tarefa e da fixture.")
        if context:
            prompt += "\nReferência sintética do caso:\n" + context
        result = self._call_and_validate(prompt, None, lab_root=workspace)
        if not result["ok"] and not result["reason"].startswith("chamada LLM"):
            result = self._call_and_validate(prompt, result["reason"], lab_root=workspace)
        if result["ok"]:
            steps = self._act_after_looking(_detect_operation(task), result["steps"], prompt, lab_root=workspace)
            return {"steps": steps, "error": "" if steps else "Inspeção sem operação final."}
        return {"steps": result.get("steps", []), "error": result["reason"]}

    def _call_and_validate(self, user_input: str,
                           retry_feedback: Optional[str], *, lab_root=None) -> dict:
        from agents.base_agent import brain_guide, with_procedure
        guide = brain_guide("FILE", user_input) if lab_root is None else ""
        message = f"TAREFA: {user_input}{guide}\nJSON puro."
        if retry_feedback:
            message = (
                f"TAREFA: {user_input}\n\n"
                f"⚠️ TENTATIVA ANTERIOR FALHOU. MOTIVO:\n{retry_feedback}\n"
                "Corrija isso AGORA. JSON puro."
            )

        try:
            raw = self._client.message(
                model=self.model,
                system=with_procedure(self.system_prompt, "FILE") if lab_root is None else self.system_prompt,
                user_content=message,
                max_tokens=self.max_tokens,
                effort=self.effort,
                agent=self.name,
            )
            plan = safe_parse(raw, self.model)
        except PlanDecodeError:
            return {"ok": False, "reason": "Resposta do planejador ilegível.", "planning_failure": "decode"}
        except Exception as e:
            reason = str(e) if lab_root is None else type(e).__name__
            return {"ok": False, "reason": f"chamada LLM falhou: {reason}"}

        steps_raw = plan.get("steps", []) if isinstance(plan, dict) else []
        if not steps_raw:
            return {"ok": False, "reason": NO_FILE_OPERATION}

        from core.file_contracts import validate
        from core.file_tools import beside
        for step in steps_raw if isinstance(steps_raw, list) else []:
            params = step.get("params") if isinstance(step, dict) else None
            if isinstance(params, dict) and step.get("action") in ("zip_files", "unzip_file") \
                    and isinstance(params.get("source"), str) and not params.get("destination"):
                params["destination"] = beside(step["action"], params["source"])
        if lab_root is not None and isinstance(steps_raw, list):
            for step in steps_raw:
                params = step.get("params") if isinstance(step, dict) else None
                if not isinstance(params, dict):
                    continue
                for key in ("path", "source", "destination"):
                    value = params.get(key)
                    if isinstance(value, str) and (value == "{ws}" or value.startswith(("{ws}/", "{ws}\\"))):
                        params[key] = str(lab_root) + value[4:]
        error = validate(steps_raw, self._allowed_roots, self._allow_delete)
        if lab_root is not None and error:
            error = error.replace(str(lab_root), "{ws}")
            if "fora do escopo" in error:
                error = "O plano tentou usar um caminho fora de {ws}."
        asked = getattr(self, "_asked", "")
        if not error and asked and any(step["action"] == "organize_folder" for step in steps_raw) \
                and not _sorts_whole_folder(asked):
            error = _NOT_WHOLE_FOLDER
        if error:
            return {"ok": False, "reason": error}
        steps = [{**step, "step": i, "agent": "FILE"} for i, step in enumerate(steps_raw, 1)]

        return {"ok": True, "steps": steps, "reason": ""}

    def _act_after_looking(self, op: Optional[str], steps: list, prompt: str, *, lab_root=None,
                           asked: str = "") -> list:
        """O prompt manda listar e parar quando nao conhece a pasta. Num pedido de ACAO isso terminava a tarefa
        sem mover/copiar nada (achado no AI Research Lab, conferido no disco). Aqui a leitura ja validada no
        escopo roda localmente (so leitura) e o modelo planeja de novo com os nomes reais. Uma rodada, no maximo.

        Vale tambem para "listar + criar a pasta de destino" sem a operacao (RSI de 21/12/2026: as duas versoes
        criavam 2025/ e 2026/ e nao moviam nada)."""
        acting = op in _ACTING_OPS
        if not steps or not (acting or _CHANGE.search(asked)):
            return steps
        # o que cumpre o pedido; compactar e extrair, como mover e copiar, não se cumprem com um arquivo novo
        done = _FULFILLING if acting or op == "archive" else set(FIELDS) - _INSPECT_ONLY
        guessed = acting and _guessed_sources(steps)
        if acting and not guessed and any(st.get("action") in done for st in steps):
            return _drop_blind_inspections(steps)
        reads = [st for st in steps if st.get("action") in _INSPECT_ONLY]
        if not reads:
            return steps
        only_reads = len(reads) == len(steps)
        if not acting and not only_reads:
            return steps
        seen = _observe(reads)
        if not seen:
            return [] if only_reads else steps
        if lab_root is not None:
            seen = seen.replace(str(lab_root), "{ws}")
        looked = (prompt + "\n\nO QUE HA NA PASTA (leitura real, ja feita):\n" + seen
                  + "\nAgora planeje o passo que EXECUTA o que foi pedido, com a ferramenta feita para isso. Nao liste de "
                    "novo e nao crie um arquivo que so descreve a operacao."
                  + (" Para organizar a pasta inteira por tipo use organize_folder." if op == "organize" else "")
                  + (" Para mover ou copiar, um passo por arquivo pedido, com os nomes reais (criar a pasta nao basta)."
                     if acting else ""))
        second = self._call_and_validate(looked, retry_feedback=None, lab_root=lab_root)
        if not second["ok"] and not second["reason"].startswith("chamada LLM"):
            # o mesmo que na primeira rodada: o motivo volta ao modelo uma vez (parâmetro a mais, caminho errado)
            second = self._call_and_validate(looked, retry_feedback=second["reason"], lab_root=lab_root)
        if second["ok"] and any(st.get("action") in done for st in second["steps"]):
            self.logger.info("Segunda rodada: acao planejada depois de inspecionar a pasta")
            return _drop_blind_inspections(second["steps"])
        # Sem a operacao: plano so de leitura nao e entrega (nem o de nomes inventados); um plano que tambem escrevia
        # segue como veio.
        return [] if only_reads or guessed else steps

    def _wrap_steps(self, steps: list) -> dict:
        if not steps:
            self._metrics["total_plans"] += 1
            self._metrics["failed_plans"] += 1
            return {"steps": [], "agent": "FILE", "error": _NOT_DONE}
        self._metrics["total_plans"] += 1
        self._metrics["successful_plans"] += 1
        self.logger.info(f"Plano declarativo: {len(steps)} operacoes")
        return {"steps": steps, "agent": "FILE", "subagents": list(getattr(self, "_traces", []))}

def verify_inventory_files(spec):
    """Observe only local names requested by the user, never enumerate the directory."""
    from core.resumable_reads import _plain_source
    from core.verification import file_identity, bounded_content

    for name in spec.names:
        source = spec.root / name
        if not _plain_source(source):
            return False
        if not spec.target:
            if not source.is_dir():
                return False
            continue
        target = spec.root / spec.target / name
        if not _plain_source(target):
            return False
        before = file_identity(str(source))
        digest = bounded_content(str(source))
        if (not digest or digest != bounded_content(str(target))
                or before != file_identity(str(source))):
            return False
    return True
