"""Critérios derivados do pedido, sem autoridade para conceder acesso."""
import os
import re
from dataclasses import dataclass
from pathlib import Path

from core.step_runtime import verified_success
from core.verification import classify, file_identity


@dataclass(frozen=True)
class Goal:
    original: str
    intent: str
    resource: str
    expected: str
    criteria: tuple[str, ...]
    roots: tuple[str, ...]
    constraints: tuple[str, ...] = ("policy", "approved_scope", "complete")
    sources: tuple[str, ...] = ()
    destination: str = ""

    def step_coverage_error(self, agent, steps):
        """Critério prévio apenas para o contrato de leitura explícita."""
        if self.intent == "file_selection":
            from core.file_objective import parse
            ops = parse(self.original).steps()
            return "" if agent == "FILE" and len(ops) == len(steps) and all(
                a["action"] == b.get("action") and a["params"] == b.get("params")
                for a, b in zip(ops, steps)) else "O plano diverge da seleção original."
        if self.intent == 'native_file':
            from core.native_workflows import compile_request
            request = compile_request(self.original)
            actual = [{'action': s.get('action'), 'params': s.get('params')} for s in steps if isinstance(s, dict)]
            return '' if request and agent == 'FILE' and actual == request['steps'] else 'O plano não cobre exatamente as operações de arquivo pedidas.'
        if self.intent == "deliver_artifact" and agent in ("CODE", "DATA"):
            from core.document_artifact import DOCUMENT_FORMATS, formats_of
            wanted = formats_of(self.expected)

            def produces(fmt):
                action = "create_workbook" if fmt == "xlsx" else "create_document" if fmt in DOCUMENT_FORMATS else ""
                return bool(action) and any((step.get("action") == action and (
                    action != "create_document" or ((step.get("params") or {}).get("format") or "pdf") == fmt)) or (
                    fmt in ("pdf", "docx") and step.get("action") == "create_source_report"
                    and ((step.get("params") or {}).get("format") or "pdf") == fmt) for step in steps)
            missing = [fmt for fmt in wanted if not produces(fmt)] if wanted else [self.expected or "?"]
            if missing:
                return "O plano não produz o formato solicitado: " + ", ".join(m.upper() for m in missing)
        if self.intent != "read_file" or Path(self.resource).suffix.lower() != ".txt":
            return ""
        substantive = [step for step in steps if step.get("action") != "wait"]
        if agent == "FILE" and len(substantive) == 1 and substantive[0].get("action") == "read_file":
            path = (substantive[0].get("params") or {}).get("path")
            if isinstance(path, str) and Path(path).is_absolute() and (
                    os.path.normcase(os.path.normpath(path)) == os.path.normcase(os.path.normpath(self.resource))):
                return ""
        return "O plano não cobre a leitura integral do arquivo indicado no pedido."

    @classmethod
    def parse(cls, task, roots=()):
        roots = tuple(map(str, roots))
        from core.journal import Journal
        if Journal.local_request(task):
            return cls(task, "diary_local", "", "", ("authorized_note", "stable_version"), roots)
        from core.web_research import cited_reference
        reference = cited_reference(task)
        if reference and (reference[3] or reference[1].casefold() == "leia"):
            return cls(task, "cited_read", "", reference[3] or "", ("source", "answer"), roots)
        from core.chat_targets import literal_notepad, replace_notepad
        replacement = replace_notepad(task)
        if replacement is not None:
            import hashlib
            return cls(task, "notepad_replace", "notepad", hashlib.sha256(replacement.encode()).hexdigest(),
                       ("same_document", "exact_text"), roots)
        literal = literal_notepad(task)
        if literal is not None:
            import hashlib
            return cls(task, "notepad_literal", "notepad", hashlib.sha256(literal.encode()).hexdigest(),
                       ("blank_document", "same_document", "exact_text"), roots)
        launch = re.fullmatch(r"(?:abra|abrir|inicie) (?:[ao] )?([\w ]+)[.!]?", task.strip(), re.I)
        if launch:
            from core.automation import _KNOWN_EXE, _norm_name
            exe = _KNOWN_EXE.get(_norm_name(launch[1]), "")
            if exe.endswith(".exe"):
                return cls(task, "launch_window", exe, "janela identificada", ("process", "window"), roots)
        read = re.fullmatch(r'(?:leia|ler)(?: integralmente)?(?: o arquivo)? "([^"\r\n]+)"[.]?', task.strip(), re.I)
        if read and Path(read[1]).is_absolute():
            return cls(task, "read_file", read[1], "texto UTF-8 integral",
                       ("same_resource", "stable_text", "eof"), roots)
        web = re.fullmatch(r'(?:leia|ler) a página "(https?://[^"\s]+)"[.]?', task.strip(), re.I)
        if web:
            return cls(task, "read_web", web[1], "texto da página aberta",
                       ("same_url", "observed_text"), roots)
        from core.research_proof import contract
        links = contract(task)
        if links:
            from core.web_read import literal_research_plan
            research = literal_research_plan(task)
            compound = research and research.get("fast_path") == "pesquisa_composta"
            return cls(task, "compound_research" if compound else "domain_links", links[1], str(links[2]),
                       ("browser", "domain", "content", "distinct_links") if compound else ("domain", "content", "distinct_links"), roots)
        from core.native_workflows import compile_request
        from core.file_objective import parse
        selection = parse(task)
        if selection:
            return cls(task, "file_selection", str(selection.root), "seleção local",
                       ("exact_steps", "no_overwrite", "preserved_contents"), roots,
                       destination=str(selection.target))
        native = compile_request(task)
        if native:
            return cls(task, 'native_file', native['bindings'][0], native['contract'],
                       ('exact_requested_steps', 'current_policy', 'independent_postconditions'), roots)
        from core.document_workbook import request
        document = request(task)
        if document:
            return cls(task, "document_workbook", document[0], "planilha de contagens",
                       ("stable_source", "line_count", "word_count", "reopened_cells"), roots)
        from core.document_artifact import requested_format
        artifact_format = requested_format(task)
        if not artifact_format and re.search(r"\bplanilha\b", task, re.I) and requested_folder(task):
            artifact_format = "xlsx"      # "crie uma planilha na pasta X": a entrega no destino também é pedida
        if artifact_format:
            sources, destination = quoted_roles(task)
            from core.artifact_export import requested_destination
            destination = requested_destination(task, destination)
            return cls(task, "deliver_artifact", "", artifact_format,
                       ("correct_format", "content_verified", "accessible_delivery"), roots,
                       sources=tuple(dict.fromkeys(sources)), destination=destination)
        from core.chat_targets import blank_document_request, continued_literal
        # Por último: "escreva um relatório em PDF" é entrega de arquivo, não digitação num editor
        if blank_document_request(task) is not None:
            return cls(task, "editor_blank", "notepad", "", ("blank_document",), roots)
        written = continued_literal(task)
        from core.document_artifact import requested_formats
        if written and not requested_formats(task) and not re.search(r"[a-z]:[\\/]", task, re.I):
            import hashlib
            return cls(task, "editor_literal", "notepad", hashlib.sha256(written.encode()).hexdigest(),
                       ("same_document", "exact_text"), roots)
        return cls(task, "open", "", task, (), roots)


def quoted_roles(task: str) -> tuple[list, str]:
    """Caminhos absolutos entre aspas no pedido: (origens a ler, pasta de entrega)."""
    from core.document_artifact import requested_formats
    sources, destination = [], ''
    for match in re.finditer(r'"([^"\r\n]+)"', task or ''):
        value = match[1]
        if not Path(value).is_absolute():
            continue
        before = task[:match.start()]
        if re.search(r'\b(?:salv\w*|grav\w*|destino|export\w*)[^"\r\n]{0,50}$', before, re.I):
            destination = value
        elif re.search(r'\b(?:na|em|para\s+a|pra|dentro\s+da|crie\s+a|cria\s+a)\s+pasta\s*$', before, re.I):
            # "crie X na pasta "C:\..."": pasta de entrega, não origem a ler. "da pasta" segue origem.
            destination = destination or value
        elif (Path(value).suffix.lower().lstrip('.') in requested_formats(before) and not Path(value).exists()
              and re.search(r'\b(?:em|como|para|pra)\s*$', before, re.I)):
            destination = destination or value          # 'cria um Word em "C:\...\ata.docx"': o arquivo a criar
        else:
            sources.append(value)
    return sources, destination


def requested_folder(task: str) -> str:
    """Pasta onde a pessoa pediu para criar algo; "" quando o pedido não cita uma."""
    from core.artifact_export import requested_destination
    return requested_destination(task, quoted_roles(task)[1])


# Desfechos que nao dizem nada sobre o plano: a pessoa parou ou recusou, faltou tempo ou orcamento, ou nao da
# para saber o que aconteceu. Ensinar "deu errado" com eles rebaixava um plano aprendido que nao teve culpa e
# enfileirava "licoes" sobre um cancelamento.
INCONCLUSIVE = frozenset({"partial", "uncertain", "cancelled", "paused", "policy_stop", "budget_limit",
                          "action_limit", "timeout"})


def teaches(outcome: str) -> bool:
    """Este desfecho pode virar aprendizado (sucesso ainda precisa da prova propria; falha, so falha de execucao)."""
    return str(outcome or "") not in INCONCLUSIVE


@dataclass(frozen=True)
class Outcome:
    success: bool
    verified: bool
    goal_verified: bool
    evidence_level: int
    outcome: str


def receipt(row):
    import hashlib
    import json
    fields = ("action", "success", "verified", "status", "evidence_level", "complete",
              "independent_check", "run_id", "outcome", "dry_run", "result", "artifacts", "web_sources")
    encoded = json.dumps([row.get(k) for k in fields], default=str, ensure_ascii=True)
    return hashlib.sha256(encoded.encode()).digest()


def project_delivery(run, outcome):
    """Resumo de criação simples. O recibo de bytes não comprova execução do programa."""
    if run.dry_run or not outcome.success:
        return ""
    rows = [r for r in run.evidence if r.get("action") != "wait"]
    if len(rows) != 1 or rows[0].get("action") != "create_project":
        return ""
    row = rows[0]
    proof = row.get("independent_check") or {}
    folder = (row.get("artifacts") or {}).get("folder")
    if not (outcome.verified and folder and proof.get("method") == "project_manifest_sha256"
            and proof.get("ok") is True):
        return "A criação foi reportada, mas a integridade da entrega ainda não foi comprovada."
    result = f"Projeto criado em {folder}. Conferi o conteúdo gravado dos arquivos."
    if re.search(r"\b(?:test\w*|unittest|pytest|rod\w*|execut\w*)\b", run.contract.original, re.I):
        result += " A execução do programa ou dos testes ainda não foi comprovada."
    return result


def project_preflight(task):
    """Recusa antecipada apenas quando a criação e a pasta são explícitas."""
    if not re.match(r"^\s*(?:crie|criar|gere|gerar|monte)\s+(?:um\s+|o\s+)?projeto\b", task, re.I):
        return ""
    folder = requested_folder(task)
    if folder:
        from core.artifact_builder import project_target
        try:
            project_target("projeto", folder)
        except (ValueError, OSError) as exc:
            return "Pasta do projeto recusada. " + str(exc)[:200]
    return ""


def normalize_numeric_reply(task, reply):
    if isinstance(reply, str) and reply.strip().endswith("."):
        value = reply.strip()[:-1]
        if check_numeric_reply(task, value) is True:
            return value
    return reply


def check_numeric_reply(task, reply):
    """None fora da gramática. Operação e formato são ambos obrigatórios."""
    from decimal import Decimal, localcontext
    num = r"-?[0-9]{1,12}(?:,[0-9]{1,8})?"
    match = re.fullmatch(
        rf"(?:quanto (?:é|e)|calcule) (?:mentalmente )?({num})\s*(% de|vezes|mais|menos|\+|-|×|\*)\s*({num})"
        r"(?:[?.! ]+((?:responda )?(?:só|somente|apenas) (?:o )?número[.!]?)|[?.!]?)", task.strip(), re.I)
    if not match:
        return None
    if not isinstance(reply, str) or not re.fullmatch(r"-?[0-9]{1,26}(?:[,.][0-9]{1,20})?", reply.strip()):
        return False if match[4] else None
    x, y = (Decimal(match[i].replace(",", ".")) for i in (1, 3))
    op = match[2].lower()
    with localcontext() as ctx:
        ctx.prec = 50
        value = (x*y/100 if op == "% de" else x+y if op in ("+", "mais")
                 else x-y if op in ("-", "menos") else x*y)
        return value == Decimal(reply.strip().replace(",", "."))


def failed_response_checks(run, rows):
    """Relatórios de core/response_constraints reprovados, da conversa ou de uma leitura."""
    checks = [getattr(run, "response_check", None)]
    checks += [(row.get("reading") or {}).get("response_check") for row in rows if isinstance(row, dict)]
    return [c for c in checks if isinstance(c, dict) and c.get("ok") is False]


def cited_source_delivered(run, rows):
    """A URL que o host resolveu a partir da lista apresentada foi a efetivamente lida.

    Comprova a fonte, não a explicação: o objetivo continua sem goal_verified."""
    url = getattr(run, "cited_url", None)
    if not url:
        return False
    from core.web_read import _same_page
    for row in rows:
        reading = row.get("reading") or {}
        read = [s.get("url") for s in row.get("web_sources") or () if isinstance(s, dict)]
        read.append(reading.get("observed_url"))
        if row.get("success") is True and (url in (reading.get("requested_urls") or ())
                                           or any(isinstance(u, str) and _same_page(url, u) for u in read)):
            return True
    return False


def assess(run, success, *, skipped=False, stop_reason=None):
    rows = run.evidence
    # Falha de nó substituído por GraphPatch aceito continua no registro e nos recibos, mas não decide o resultado
    superseded = getattr(run, "superseded", None) or set()
    live = [r for r in rows if r.get("graph_node") not in superseded] if superseded else rows
    meaningful = [r for r in live if r.get("action") != "wait"]
    ok = success is True and all(r.get("success") is True for r in live)
    delivery_missing = False
    projects = [row for row in meaningful if row.get("action") == "create_project" and row.get("success") is True]
    if projects and not run.dry_run:
        from core.project_tests import required
        if required(run.contract.original) and getattr(run, "test_status", None) != "reported_pass":
            delivery_missing = True
            ok = False
        if any((row.get("artifacts") or {}).get("pending") for row in projects):
            delivery_missing = True        # projeto em etapas com arquivo faltando ou import quebrado
            ok = False
        requested = requested_folder(run.contract.original)
        if requested:
            try:
                target = Path(requested).resolve()
                for row in projects:
                    folder = (row.get("artifacts") or {}).get("folder")
                    if not folder or not Path(folder).is_dir() or Path(folder).resolve() != target:
                        delivery_missing = True
                        break
            except (ValueError, OSError, RuntimeError):
                delivery_missing = True
            ok = ok and not delivery_missing
    if run.contract.intent == "deliver_artifact":
        from core.document_artifact import formats_of
        files = [path for row in live for path in (row.get("artifacts") or {}).get("files", [])]
        # Pedido com vários formatos ("PDF e Word"): cada um precisa de um arquivo presente
        delivery_missing = delivery_missing or not run.dry_run and not all(any(
            isinstance(path, str) and Path(path).suffix.lower() == "." + fmt and Path(path).is_file()
            for path in files) for fmt in formats_of(run.contract.expected) or [run.contract.expected])
        if not run.dry_run and run.contract.destination:
            from core.artifact_export import proven as exported
            delivery_missing = delivery_missing or not exported(run)
        if not run.dry_run and not delivery_missing and "xlsx" in formats_of(run.contract.expected):
            # Valores ditos no pedido precisam estar na planilha entregue, não só um arquivo íntegro (V08)
            from core.document_artifact import missing_pairs, requested_pairs
            pairs = requested_pairs(run.contract.original)
            try:
                delivery_missing = any(missing_pairs(path, pairs) for path in files
                                       if isinstance(path, str) and path.lower().endswith(".xlsx"))
            except Exception:
                delivery_missing = bool(pairs)     # sem conseguir reabrir, não há prova do conteúdo
        ok = ok and not delivery_missing
    if not run.dry_run and failed_response_checks(run, live):
        delivery_missing = True
        ok = False
    independent = ok and not (skipped or run.dry_run) and verified_success(live)
    independent = independent and run._receipts == [receipt(row) for row in rows]
    goal = run.contract
    proven = False
    if (ok and not rows and not run.dry_run and not skipped and goal.intent == "diary_local"
            and goal.original == run.goal and getattr(run, "diary_receipt", None)):
        verifier = getattr(run, "diary_verifier", None)
        if callable(verifier) and verifier(run.diary_receipt):
            proven = independent = True
        else:
            ok = False
    if (ok and not run.dry_run and not skipped and goal.intent == "notepad_literal"
            and goal.original == run.goal and run._receipts == [receipt(row) for row in rows]
            and [row.get("action") for row in meaningful] in (["app_search", "blank_document", "app_type"],
                                                              ["focus_window", "blank_document", "app_type"])):
        blank, typed = meaningful[-2:]
        a, b = blank.get("independent_check") or {}, typed.get("independent_check") or {}
        proven = bool(verified_success([blank, typed]) and a.get("method") == "blank_document_observed"
                      and b.get("method") == "bound_document_literal"
                      and a.get("resource") == b.get("resource")
                      and b.get("literal_sha256") == goal.expected)
        if proven:
            independent = True
    if (ok and not run.dry_run and not skipped and goal.intent in ("editor_blank", "editor_literal")
            and goal.original == run.goal and meaningful and run._receipts == [receipt(row) for row in rows]):
        # Voltar à janela não prova nada por si; quem prova é a releitura do documento no último passo
        *before, last = meaningful
        check = last.get("independent_check") or {}
        if all(row.get("action") == "focus_window" for row in before) and verified_success([last]):
            if goal.intent == "editor_blank":
                proven = (last.get("action") == "blank_document" and check.get("ok") is True
                          and check.get("method") == "blank_document_observed")
            else:
                proven = (last.get("action") == "app_type" and check.get("ok") is True
                          and check.get("method") == "bound_document_literal"
                          and check.get("literal_sha256") == goal.expected)
        if proven:
            independent = True
    if (ok and not rows and not skipped and not run.dry_run and goal.original == run.goal
            and getattr(run, "numeric_reply", None) is not None):
        verdict = check_numeric_reply(goal.original, run.numeric_reply)
        if verdict is not None:
            independent = proven = ok = verdict
    if goal.intent == "file_selection" and ok and not run.dry_run:
        selection = run.selection
        proven = (independent and goal.original == run.goal and selection is not None
                  and [r.get("action") for r in live] == [s["action"] for s in selection.steps()]
                  and selection.matches(run.selection_expected))
        ok = independent = proven
        delivery_missing = not proven
    if independent and goal.original == run.goal:
        if goal.intent == "notepad_replace" and len(meaningful) == 1:
            row = meaningful[0]
            proof = row.get("independent_check") or {}
            proven = (row.get("action") == "replace_document_literal" and proof.get("method") == "bound_document_literal"
                      and proof.get("ok") is True and proof.get("literal_sha256") == goal.expected)
        elif goal.intent == "launch_window" and len(meaningful) == 1:
            import hashlib
            proof = meaningful[0].get("independent_check") or {}
            proven = (meaningful[0].get("action") in ("app_search", "open_app")
                      and proof.get("method") == "window_process_and_target" and proof.get("ok") is True
                      and proof.get("resource") == hashlib.sha256(goal.resource.encode()).hexdigest())
        elif goal.intent == "compound_research" and len(meaningful) == 2:
            launch, reader = meaningful
            first, second = launch.get("independent_check") or {}, reader.get("independent_check") or {}
            proven = (launch.get("action") == "app_search" and first.get("method") == "default_browser_window"
                      and first.get("ok") is True and reader.get("action") == "browser_task"
                      and second.get("method") == "observed_domain_links" and second.get("ok") is True
                      and second.get("count", 0) >= int(goal.expected))
        elif goal.intent == "domain_links" and len(meaningful) == 1:
            proof = meaningful[0].get("independent_check") or {}
            proven = (proof.get("method") == "observed_domain_links" and proof.get("ok") is True
                      and proof.get("count", 0) >= int(goal.expected))
        elif goal.intent == "read_file" and len(meaningful) == 1:
            row = meaningful[0]
            check = row.get("independent_check") or {}
            proven = (row.get("action") == "read_file" and check.get("complete") is True
                      and check.get("identity") is not None
                      and check["identity"] == file_identity(goal.resource))
        elif goal.intent == "read_web" and len(meaningful) == 1:
            import hashlib
            row = meaningful[0]
            check = row.get("independent_check") or {}
            text = row.get("result")
            proven = (row.get("action") == "browser_read" and check.get("method") == "browser_bound_url_and_excerpt"
                      and check.get("complete") is True
                      and check.get("resource") == hashlib.sha256(goal.resource.encode("utf8")).hexdigest()
                      and isinstance(text, str)
                      and check.get("excerpt_sha256") == hashlib.sha256(text.encode("utf8")).hexdigest())
        elif goal.intent == "deliver_artifact" and len(run.exported) == 1:
            from core.inventory_plan import parse as inventory_request
            proof = run.exported[0]
            proven = (inventory_request(goal.original) is not None and bool(proof.get("sha256"))
                      and getattr(run, "inventory_receipt", None) == (run.task_id, proof["sha256"])
                      and Path(proof["path"]).parent == Path(goal.destination))
        elif goal.intent == "document_workbook":
            proven = run.document_goal == goal
        elif goal.intent == 'native_file':
            from core.native_workflows import proven_goal
            proven = proven_goal(run)
    unproven = ("domain_links", "compound_research", "notepad_literal", "notepad_replace")
    if not cited_source_delivered(run, meaningful):
        unproven += ("cited_read",)     # sem a fonte citada conferida, nem a ação está comprovada
    if goal.intent in unproven and ok and not run.dry_run and not proven:
        independent = ok = False
        delivery_missing = True
    if (ok and run.document_reconciled and goal.intent == "document_workbook"
            and run.document_goal == goal and not (skipped or run.dry_run)):
        independent = proven = True
    if ok and run.verified_read_batch and goal.intent != "file_selection" and not (skipped or run.dry_run):
        independent = proven = True
    level = min((r.get("evidence_level", 0) for r in meaningful), default=int(ok))
    statuses = {classify(r) for r in live}
    if not ok and stop_reason in {"policy_stop", "action_limit", "budget_limit", "timeout"}:
        statuses.add(stop_reason)
    state = ("uncertain" if "uncertain" in statuses else
             "partial" if skipped or delivery_missing or "partial" in statuses else
             "cancelled" if run.cancelled() else
             "timeout" if "timeout" in statuses else
             "policy_stop" if "policy_stop" in statuses else
             "budget_limit" if "budget_limit" in statuses else
             "action_limit" if "action_limit" in statuses else
             "failed" if not ok else "simulated" if run.dry_run else
             "objective" if proven else "verified" if independent else
             "observed" if level == 2 else "operational")
    return Outcome(ok, independent, proven, 4 if proven else 3 if independent else min(level, 2), state)


def admit(task, subtasks, run):
    """Rotas completas exigem prova da execução atual. Flags históricas não bastam."""
    if (run is None or not run.task_id or run.interrupted() or task != run.contract.original
            or not run.schedule or not run.schedule.complete or not run.schedule.matches(subtasks)
            or any(r.get("run_id") != run.task_id for r in run.evidence)):
        return False
    agents = tuple(s.get("agent") for s in subtasks)
    expected = {"read_file": ("FILE",), "read_web": ("WEB",), "document_workbook": ("FILE", "DATA"), 'native_file': ('FILE',)}
    return agents == expected.get(run.contract.intent) and assess(run, True).goal_verified


def check_json_shape(task, answer):
    """Contrato de formato apenas. Não certifica os valores calculados."""
    import json
    m = re.search(r"\b(?:retorne|responda|devolva)\s+(?:apenas |somente )?json puro com "
                  r"(\w+(?:(?:,\s*| e )\w+)+)[.!]?$", task.strip(), re.I)
    if not m:
        return None
    keys = set(re.split(r",\s*| e ", m[1], flags=re.I))

    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError
        return dict(pairs)

    def invalid(_):
        raise ValueError

    try:
        data = json.loads(answer, object_pairs_hook=unique, parse_constant=invalid)
        return isinstance(data, dict) and keys <= data.keys()
    except (TypeError, ValueError, RecursionError):
        return False
