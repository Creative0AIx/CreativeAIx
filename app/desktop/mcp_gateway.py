"""Gateway MCP do app: Claude, Codex e outros clientes usam a plataforma como o operador usa, com aprovação no app.

    cliente MCP ──stdio──> mcp_server.py --gateway ──HTTP loopback + token──> este gateway (dentro do app)
                                                                              └─> mesmos métodos do Bridge

Classes de método (todo método do Bridge está em exatamente uma; tests/test_mcp_gateway.py garante):
  READ        consulta sem dado pessoal: livre
  SENSITIVE   consulta com dado pessoal (Cérebro, diário, perfil, conversas): aprovação no app
  WRITE       qualquer mudança: aprovação no app, com o método e os parâmetros visíveis
  AUTHORITY   aprovar planos, promover/publicar, decidir no RSI, chaves, consentimentos, conexões MCP, anexar
              arquivos do disco, segurança: nunca pelo MCP. Quem propõe não aprova a si mesmo, e ler arquivo local
              continua passando pelo consentimento de leitura/transmissão do próprio app (via run_task).
  UI_ONLY     janela, voz e aparência locais: fora do MCP

A aprovação é uma janela nativa do app (fora da página web e do alcance do cliente MCP): só o clique da pessoa
resolve o token do gateway. Sem resposta no prazo, nada é feito. Um cartão por vez; enquanto uma tarefa espera a
confirmação da pessoa, o gateway não abre outro por cima.
"""
from __future__ import annotations

import inspect
import json
import os
from pathlib import Path
import secrets
import threading
import time
from typing import Any, Callable, Optional

APPROVAL_TIMEOUT_S = 120.0
WAIT_MAX_S = 100
PARAM_PREVIEW = 600

READ = frozenset({
    "activitySummary", "agentProfile", "artifactPreview", "codingAgentsCheck", "devCheck", "devDiff", "devList",
    "fileEgressStatus", "harnessGet", "harnessPanorama", "interruptedTasks", "labDataset", "labDiff", "labEvalSets",
    "labPromotionCheck", "connectionsStatus", "learnedPlans", "labReport", "labRunDetail", "labRuns", "labSkills", "labVersions", "libraryCatalog",
    "librarySearch", "libraryTopic", "mcpClients", "mcpConnectionTemplates", "providerModels", "providerStatus",
    "rsiHistory", "studioSource", "suggestionsList", "uiSettings", "wallpaperInfo", "wallpapersList", "loadHistory",
    "historyDetail", "replayExecution", "replayFidelity",
})
SENSITIVE = frozenset({
    "answerSnapshot", "brainGraph", "brainOverview", "brainRead", "brainSearch", "getSettings", "journalDates",
    "journalFolders", "journalGet", "journalList", "journalListIn", "loadConversations", "youProfile",
})
WRITE = frozenset({
    "brainCreate", "brainCreateFolder", "brainDelete", "brainRename", "brainRestore", "brainSave",
    "creatorDiscard", "creatorPropose", "deleteConversation", "executeTask", "executeWithTool", "forceStop", "harnessPatch",
    "harnessRestore", "harnessSave", "journalDelete", "journalSave", "journalSummarize", "journalUseInBrain",
    "labArchive", "labCancel", "labCreateVariant", "labDraftRoute", "labFeedback", "labObserve", "labResearch",
    "labRun", "labTraining", "newSession", "openConversation", "renameConversation",
    "rsiCreateTypedCandidate", "studioAgent", "studioSave", "suggestionDismiss", "youSave",
})
AUTHORITY = frozenset({
    "agentProfiles", "approvePlan", "approvePlanSteps", "attachFiles", "connectLocalClient", "relayRevokeAll", "learnedPlanApprove", "learnedPlanForget", "creatorApply", "devAct", "fileEgressRevokeAll", "fileEgressSet",
    "journalSetPrivate", "labPromote", "labToolTest", "labPublish", "labRollback", "mcpClientCall", "mcpClientConnect",
    "mcpClientDisconnect", "mcpClientHealth", "mcpClientRegister", "mcpClientRevoke", "mcpClientTools",
    "providerCustomRemove", "providerCustomSave", "providerKeyRemove", "providerKeySave", "rsiDecide",
    "saveSettings", "suggestionApprove",
})
UI_ONLY = frozenset({
    "pauseFileTask",
    "appearance", "closeMini", "introSeen", "mainActivated", "openBrainFolder", "restoreMain", "setIntroSeen",
    "setMiniExpanded",
    "setLiveConversation", "setTitleBarColor", "voiceDictateToggle", "voiceRecordCancel", "voiceRecordToggle",
    "wallpaperImport",
    "wallpaperRemove", "warmModel",
})
EXPOSED = READ | SENSITIVE | WRITE


class ToolRefused(Exception):
    """Recusa com mensagem segura para o cliente (sem caminho, segredo ou detalhe interno)."""


def _without_screen_text(result):
    """O que só a tela desta máquina pode ver (resposta local do Diário) não sai para clientes externos."""
    rows = result.get("turns") if isinstance(result, dict) else None
    if not isinstance(rows, list):
        return result
    return {**result, "turns": [{k: v for k, v in row.items() if k != "shown"} if isinstance(row, dict) else row
                                for row in rows]}


class Approvals:
    """Um pedido por vez, resolvido só pelo clique da pessoa. `present(token, summary, steps)` mostra o pedido e
    devolve uma função que o fecha; a resposta chega por resolve(token, ok)."""

    def __init__(self, present: Callable[[str, str, list], Optional[Callable[[], None]]],
                 busy: Callable[[], bool] = lambda: False, timeout: float = APPROVAL_TIMEOUT_S):
        self._present, self._busy, self._timeout = present, busy, timeout
        self._serial, self._lock = threading.Lock(), threading.Lock()
        self._pending: Optional[tuple] = None

    def ask(self, summary: str, steps: list[str]) -> bool:
        if not self._serial.acquire(timeout=self._timeout):
            raise ToolRefused("Outra aprovação do MCP está aberta no app; tente de novo.")
        try:
            if self._busy():
                raise ToolRefused("O app está aguardando outra confirmação da pessoa; tente de novo depois.")
            token, decided, box = secrets.token_hex(16), threading.Event(), {}
            with self._lock:
                self._pending = (token, decided, box)
            close = None
            try:
                close = self._present(token, summary[:300], [s[:PARAM_PREVIEW] for s in steps])
                answered = decided.wait(self._timeout)
            finally:
                with self._lock:
                    self._pending = None
                if close is not None:
                    close()
            return answered and box.get("ok") is True
        finally:
            self._serial.release()

    def resolve(self, token: str, ok: bool) -> bool:
        with self._lock:
            pending = self._pending
            if not isinstance(token, str) or not token or pending is None or not secrets.compare_digest(token, pending[0]):
                return False
            self._pending = None
        pending[2]["ok"] = ok is True
        pending[1].set()
        return True


def _signature(target, name):
    try:
        params = list(inspect.signature(getattr(type(target), name)).parameters.values())[1:]
    except (TypeError, ValueError, AttributeError):
        return []
    return [{"name": p.name, "type": getattr(p.annotation, "__name__", str(p.annotation))} for p in params]


GENERIC_TOOLS = frozenset({"platform_methods", "platform_read", "platform_change"})


def generic_enabled() -> bool:
    """mcp.generic_tools: false = modo diretório (só ferramentas tipadas; o diretório do Claude recusa pega-tudo)."""
    try:
        from core.config import get_config
        return get_config().get("mcp.generic_tools", True) is not False
    except Exception:
        return True


def tool_definitions(generic: Optional[bool] = None) -> list[dict]:
    """Contrato anunciado (também pelo proxy stdio quando o app está fechado)."""
    tools = _all_tools()
    if generic is None:
        generic = generic_enabled()
    return tools if generic else [tool for tool in tools if tool["name"] not in GENERIC_TOOLS]


def _all_tools() -> list[dict]:
    text = {"type": "string", "maxLength": 8000}
    seconds = {"type": "integer", "minimum": 0, "maximum": WAIT_MAX_S}
    params = {"type": "string", "maxLength": 60000, "description": "Lista JSON com os argumentos posicionais do método."}

    def tool(name, title, description, properties, required, read_only):
        return {"name": name, "title": title, "description": description,
                "inputSchema": {"type": "object", "properties": properties, "required": required,
                                "additionalProperties": False},
                "annotations": {"title": title, "readOnlyHint": read_only, "destructiveHint": not read_only,
                                "openWorldHint": False}}
    return [
        tool("platform_methods", "Métodos da plataforma",
             "Lista os métodos do app que o MCP alcança, com classe (read, sensitive, write) e parâmetros. Comece por aqui.",
             {}, [], True),
        tool("platform_read", "Consultar a plataforma",
             "Chama um método de consulta do app (harness, Lab, RSI, Panorama, histórico, biblioteca...). Consultas "
             "com dado pessoal (Cérebro, diário, perfil, conversas) pedem aprovação da pessoa no app.",
             {"method": text, "params": params}, ["method"], True),
        tool("platform_change", "Mudar a plataforma",
             "Chama um método que muda o app: harness, Cérebro, Lab, candidatas do RSI, Studio, conversas. A pessoa "
             "aprova no app vendo o método, o motivo e os parâmetros. Aprovar planos, promover, publicar, decidir no "
             "RSI, chaves, consentimentos e segurança não estão disponíveis pelo MCP.",
             {"method": text, "params": params, "reason": text}, ["method", "reason"], False),
        tool("run_task", "Executar um pedido no app",
             "Envia um pedido em linguagem natural ao Creative AIx, como se a pessoa digitasse; os modelos do próprio "
             "app planejam (o modelo escolhido no chat; com Agentes da plataforma, o local). Se você for planejar, use agents_run_plan. "
             "Pede aprovação no app; revisões de plano e confirmações normais continuam valendo.",
             {"text": text, "wait_seconds": seconds}, ["text"], False),
        tool("use_coding_agent", "Usar Claude Code ou Codex dentro do app",
             "Pede ao app para usar o Claude Code ou o Codex numa pasta de projeto (nunca a pasta do próprio app), "
             "com a sessão que a pessoa já fez nessas CLIs.",
             {"agent": {"type": "string", "enum": ["claude", "codex"]}, "folder": text, "prompt": text,
              "wait_seconds": seconds}, ["agent", "folder", "prompt"], False),
        tool("task_result", "Resultado das últimas tarefas",
             "Últimas execuções registradas no app (estado, erro, arquivos, custo, resposta). Com run_id (devolvido "
             "por run_task quando a tarefa ainda roda), traz só ela e espera até wait_seconds pelo fim.",
             {"limit": {"type": "integer", "minimum": 1, "maximum": 20},
              "run_id": {"type": "integer", "minimum": 1, "maximum": 1000000}, "wait_seconds": seconds}, [], True),
        tool("agents_catalog", "Catálogo dos agentes do app",
             "Agentes do Creative AIx (FILE, DATA, CODE, WEB, DESKTOP, EXTCODE), as ações que cada um executa, os "
             "parâmetros e os esquemas de planilha, documento e projeto. Use antes de agents_run_plan.",
             {}, [], True),
        tool("agents_run_plan", "Executar um plano com os agentes do app",
             "Você planeja; os agentes do app executam, sem o app chamar modelo de IA (não gasta API do app). O plano "
             "passa pelas mesmas políticas de um plano interno, a pessoa aprova no app e as confirmações de efeito "
             "continuam valendo. Todo texto e conteúdo deve vir pronto nos passos.",
             {"goal": text, "summary": text, "wait_seconds": seconds,
              "subtasks": {"type": "array", "maxItems": 5, "items": {"type": "object"},
                           "description": "Lista de {agent, task, steps: [{action, params}], depends_on?}; "
                                          "veja agents_catalog."}},
             ["goal", "subtasks"], False),
        tool("harness_update", "Ajustar o harness",
             "Aplica uma mudança parcial no harness (instruções por agente, padrão das respostas, aparência, módulos). "
             "O harness guarda versões para desfazer. A pessoa aprova no app.",
             {"changes": {"type": "string", "maxLength": 60000, "description": "Objeto JSON parcial do harness."},
              "label": text, "reason": text}, ["changes", "reason"], False),
        tool("brain_note_create", "Criar nota no Cérebro",
             "Cria uma nota Markdown no Cérebro pessoal (por exemplo em \"05 Inbox/\"). A pessoa aprova no app.",
             {"path": text, "text": {"type": "string", "maxLength": 60000}}, ["path", "text"], False),
    ]


TOOL_NAMES = frozenset(tool["name"] for tool in _all_tools())


def validate(name: str, args: Any) -> dict:
    """Confere os argumentos contra o contrato antes de qualquer efeito."""
    tool = next((t for t in tool_definitions() if t["name"] == name), None)
    if tool is None:
        raise ToolRefused("Ferramenta desconhecida ou desligada neste app (mcp.generic_tools).")
    schema = tool["inputSchema"]
    if not isinstance(args, dict) or set(args) - set(schema["properties"]):
        raise ToolRefused("Argumentos inválidos para a ferramenta.")
    if any(key not in args for key in schema["required"]):
        raise ToolRefused("Argumento obrigatório ausente.")
    for key, value in args.items():
        field = schema["properties"][key]
        if field["type"] == "array":
            if not isinstance(value, list) or len(value) > field.get("maxItems", 50) \
                    or not all(isinstance(item, dict) for item in value) \
                    or len(json.dumps(value, ensure_ascii=False, default=str)) > 200000:
                raise ToolRefused(f"Argumento {key} deve ser uma lista de objetos dentro do limite.")
            continue
        if field["type"] == "string":
            if not isinstance(value, str) or len(value) > field.get("maxLength", 8000):
                raise ToolRefused(f"Argumento {key} inválido ou longo demais.")
            if "enum" in field and value not in field["enum"]:
                raise ToolRefused(f"Argumento {key} fora das opções.")
        elif type(value) is not int or not field["minimum"] <= value <= field["maximum"]:
            raise ToolRefused(f"Argumento {key} fora dos limites.")
    return args


class Gateway:
    """Ferramentas MCP do app hospedado. `bridge`: o Bridge do app; `approvals`: pedidos de aprovação."""

    def __init__(self, bridge, approvals: Approvals, history_wait: Optional[Callable] = None):
        from desktop.server import Dispatcher
        self.bridge, self.approvals = bridge, approvals
        self._dispatch = Dispatcher(bridge, EXPOSED)
        self._history_wait = history_wait

    def tools(self) -> list[dict]:
        return tool_definitions()

    def call(self, name: str, args: dict) -> str:
        args = validate(name, args)
        if name == "platform_methods":
            rows = [{"method": m, "kind": kind, "params": _signature(self.bridge, m)}
                    for kind, group in (("read", READ), ("sensitive", SENSITIVE), ("write", WRITE))
                    for m in sorted(group)]
            return _fit({"methods": rows, "unavailable": sorted(AUTHORITY | UI_ONLY)})
        if name == "platform_read":
            method, params = args["method"], _params(args.get("params"))
            if method in SENSITIVE:
                self._approve(f"Um agente conectado por MCP quer consultar dados pessoais ({method}).",
                              [f"Método: {method}", "Parâmetros: " + _preview(params)])
            elif method not in READ:
                raise ToolRefused("Método indisponível para consulta; veja platform_methods.")
            return self._invoke(method, params)
        if name == "platform_change":
            method, params = args["method"], _params(args.get("params"))
            if method not in WRITE:
                raise ToolRefused("Método indisponível pelo MCP (autoridade da pessoa, interface local ou inexistente).")
            self._approve(f"Um agente conectado por MCP quer mudar a plataforma ({method}).",
                          ["Motivo: " + args["reason"], f"Método: {method}", "Parâmetros: " + _preview(params)])
            return self._invoke(method, params)
        if name == "run_task":
            return self._task(args["text"], args.get("wait_seconds", 0))
        if name == "use_coding_agent":
            # Vai direto ao agente EXTCODE como plano externo: sem Maestro nem modelo do app no caminho
            tool = "Claude Code" if args["agent"] == "claude" else "Codex"
            goal = f'Use o {tool} na pasta "{args["folder"]}" para: {args["prompt"]}'
            return self._run_plan(goal, f"{tool} em {args['folder']}", [{
                "agent": "EXTCODE", "task": goal, "steps": [{"action": "ext_code_task", "params": {
                    "tool": args["agent"], "folder": args["folder"], "prompt": args["prompt"]}}]}],
                args.get("wait_seconds", 0))
        if name == "agents_catalog":
            from core.external_plan import catalog
            return _fit(catalog())
        if name == "agents_run_plan":
            return self._run_plan(args["goal"], args.get("summary", ""), args["subtasks"], args.get("wait_seconds", 0))
        if name == "harness_update":
            try:
                changes = json.loads(args["changes"])
            except ValueError:
                raise ToolRefused("changes deve ser um objeto JSON.") from None
            if not isinstance(changes, dict):
                raise ToolRefused("changes deve ser um objeto JSON.")
            self._approve("Um agente conectado por MCP quer ajustar o harness.",
                          ["Motivo: " + args["reason"], "Mudança: " + _preview(changes)])
            return self._invoke("harnessPatch", [json.dumps(changes, ensure_ascii=False), args.get("label") or "via MCP"])
        if name == "brain_note_create":
            self._approve("Um agente conectado por MCP quer criar uma nota no Cérebro.",
                          ["Nota: " + args["path"], "Início: " + args["text"][:300]])
            return self._invoke("brainCreate", [args["path"], args["text"]])
        if args.get("run_id"):
            return self._one_result(args["run_id"], args.get("wait_seconds", 0))
        from desktop import history_store
        rows = history_store.list_all(limit=args.get("limit", 5))
        return _fit({"tasks": [_summary(row) for row in rows]})

    def _one_result(self, run_id, wait_seconds):
        """Acompanhar a tarefa que run_task devolveu como "submitted" sem varrer o histórico nem repetir o pedido."""
        # Só o registro desta sessão do app: o número da execução recomeça a cada abertura, e o histórico em disco
        # devolveria a execução de mesmo número de uma sessão anterior
        entry = (self._history_wait(run_id, min(int(wait_seconds or 0), WAIT_MAX_S))
                 if self._history_wait is not None else None)
        if entry is None:
            return _fit({"status": "running", "run_id": run_id, "hint": "Ainda não terminou; chame de novo com wait_seconds."})
        return _fit({"status": "finished", **_summary(entry)})

    def _approve(self, summary, steps):
        if not self.approvals.ask(summary, steps):
            raise ToolRefused("A pessoa não aprovou no app (ou o prazo acabou); nada foi feito.")

    def _invoke(self, method, params):
        reply = self._dispatch.handle({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        if reply is None or "error" in reply:
            message = str(((reply or {}).get("error") or {}).get("message", ""))[:200]
            raise ToolRefused("Chamada recusada pelo app: " + message)
        return _fit(_without_screen_text(reply.get("result")))

    def _run_plan(self, goal, summary, subtasks, wait_seconds):
        from core.external_plan import ExternalPlanError, build
        controller = getattr(self.bridge, "_controller", None)
        if controller is None:
            raise ToolRefused("O núcleo do app ainda não carregou.")
        try:
            plan = build(goal, summary, subtasks)
        except ExternalPlanError as error:
            raise ToolRefused(str(error)) from None
        lines = [f"{i}. {sub['agent']}: {sub['task']} ({', '.join(st['action'] for st in sub['steps'])})"
                 for i, sub in enumerate(plan["subtasks"], 1)]
        self._approve("O Claude quer executar um plano com os agentes do app (sem chamar modelo no app).",
                      ["Objetivo: " + goal, *lines, "Confirmações de efeito continuam valendo."])
        if not controller.execute_task(goal, dry_run=False, generate_report=False, source="mcp", external_plan=plan):
            raise ToolRefused("O app já está executando outra tarefa; tente de novo depois.")
        run_id = getattr(controller, "_run_id", None)
        if wait_seconds and self._history_wait is not None:
            entry = self._history_wait(run_id, min(int(wait_seconds), WAIT_MAX_S))
            if entry is not None:
                return _fit({"status": "finished", **_summary(entry)})
        return _fit({"status": "submitted", "run_id": run_id, "hint": "Use task_result para acompanhar."})

    def _task(self, text, wait_seconds):
        if not text.strip():
            raise ToolRefused("Pedido vazio.")
        controller = getattr(self.bridge, "_controller", None)
        if controller is None:
            raise ToolRefused("O núcleo do app ainda não carregou.")
        self._approve("Um agente conectado por MCP quer executar um pedido no app.",
                      ["Pedido: " + text, "Revisões de plano e confirmações normais continuam valendo."])
        if not controller.execute_task(text, dry_run=False, generate_report=False, source="mcp"):
            raise ToolRefused("O app já está executando outra tarefa; tente de novo depois.")
        run_id = getattr(controller, "_run_id", None)
        if wait_seconds and self._history_wait is not None:
            entry = self._history_wait(run_id, min(int(wait_seconds), WAIT_MAX_S))
            if entry is not None:
                return _fit({"status": "finished", **_summary(entry)})
        return _fit({"status": "submitted", "run_id": run_id, "hint": "Use task_result para acompanhar."})


RESULT_LIMIT = 48000


def _fit(value) -> str:
    """Resultado em JSON dentro do limite de mensagem do protocolo (o cliente é avisado do corte)."""
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text.encode("utf-8")) <= RESULT_LIMIT:
        return text
    cut = text.encode("utf-8")[:RESULT_LIMIT].decode("utf-8", "ignore")
    return json.dumps({"truncated": True, "partial": cut}, ensure_ascii=False)


def _params(raw):
    if raw in (None, ""):
        return []
    try:
        value = json.loads(raw)
    except ValueError:
        raise ToolRefused("params deve ser uma lista JSON.") from None
    if not isinstance(value, list):
        raise ToolRefused("params deve ser uma lista JSON.")
    return value


def _preview(params):
    text = json.dumps(params, ensure_ascii=False)
    return text if len(text) <= PARAM_PREVIEW else text[:PARAM_PREVIEW] + "…"


def _summary(row: dict) -> dict:
    metrics = row.get("metrics") or {}
    artifacts = row.get("artifacts") or {}
    return {"id": row.get("id"), "run_id": row.get("run_id"), "task": str(row.get("task") or "")[:300],
            "success": bool(row.get("success")), "verified": bool(row.get("verified")), "outcome": row.get("outcome"),
            "error": str(row.get("error") or "")[:300], "started_at": row.get("started_at"),
            "duration_ms": row.get("duration_ms"), "route": row.get("route"),
            "subtasks": [{"agent": s.get("agent"), "task": str(s.get("task") or "")[:200]}
                         for s in (row.get("subtasks") or [])[:5] if isinstance(s, dict)],
            "tools": row.get("tools") or {},
            "files": [str(f) for f in (artifacts.get("files") or [])][:10],
            "app_model_calls": metrics.get("api_calls"), "cost_usd": metrics.get("cost_usd"),
            **{key: str(artifacts[key]) for key in ("folder", "url") if artifacts.get(key)},
            **_effect(row),
            **({"answer": str(row["answer"])} if row.get("answer") else {})}


def _effect(row: dict) -> dict:
    """O que se sabe sobre efeitos já feitos, para quem pediu não repetir às cegas. Sem registro, nada é
    afirmado: a ausência não quer dizer que nada aconteceu."""
    done = [str(kind) for kind in (row.get("effects_done") or [])][:10]
    state = row.get("action_state") if isinstance(row.get("action_state"), dict) else {}
    known = {"state": state["estado"], "may_repeat": state.get("pode_repetir") is True} if state.get("estado") else {}
    if row.get("outcome") == "uncertain" or state.get("efeito") == "desconhecido":
        return {**known, "effect": "unknown", "effects_done": done,
                "warning": "Uma ação pode ou não ter sido feita. Confira o resultado antes de repetir."}
    if done:
        return {**known, "effect": "confirmed", "effects_done": done,
                "warning": str(row.get("effects_note") or "")[:300]}
    return known


class HistoryWaiter:
    """Espera o registro da execução `run_id` (evento history_changed), até o prazo."""

    def __init__(self):
        from desktop.event_bus import bus
        self._entries, self._cond = [], threading.Condition()
        bus.on("history_changed", self._on)

    def _on(self, payload):
        entry = payload.get("entry") if isinstance(payload, dict) else None
        if isinstance(entry, dict):
            with self._cond:
                self._entries = (self._entries + [entry])[-50:]
                self._cond.notify_all()

    def __call__(self, run_id, seconds):
        deadline = time.monotonic() + seconds
        with self._cond:
            while True:
                for entry in self._entries:
                    if run_id is not None and entry.get("run_id") == run_id:
                        return entry
                left = deadline - time.monotonic()
                if left <= 0:
                    return None
                self._cond.wait(left)


def connection_file() -> Path:
    from core.runtime_paths import state_path
    return Path(state_path("mcp/gateway.json", Path(__file__).resolve().parents[1] / "memory" / "mcp_gateway.json"))


class Running:
    """Gateway em execução: listener loopback com token, arquivo de conexão do usuário e registro no mcp_server."""

    def __init__(self, bridge, present, busy):
        from core.mcp_http import McpHttpServer
        import mcp_server
        self.approvals = Approvals(present, busy)
        self.gateway = Gateway(bridge, self.approvals, HistoryWaiter())
        token = secrets.token_urlsafe(48)
        self._server = McpHttpServer(token, max_requests=10000).start()     # teto de requisições por sessão do app
        mcp_server.HOST = self.gateway
        self._file = connection_file()
        self._file.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._file.with_suffix(".tmp")
        temporary.write_text(json.dumps({"url": f"http://127.0.0.1:{self._server.port}/mcp", "token": token,
                                         "pid": os.getpid()}), encoding="utf-8")
        os.replace(temporary, self._file)

    def close(self):
        import mcp_server
        if mcp_server.HOST is self.gateway:
            mcp_server.HOST = None
        self._server.close()
        try:
            self._file.unlink()
        except OSError:
            pass


def start(bridge, present) -> Optional[Running]:
    """Liga o gateway se mcp.gateway estiver ativo na configuração. Uma falha nunca derruba o app."""
    from core.config import get_config
    if get_config().get("mcp.gateway", False) is not True:
        return None
    controller = getattr(bridge, "_controller", None)
    busy = lambda: bool(getattr(controller, "_plan_token", ""))     # noqa: E731
    try:
        return Running(bridge, present, busy)
    except Exception as error:
        print(f"[mcp] gateway indisponível: {type(error).__name__}")
        return None
