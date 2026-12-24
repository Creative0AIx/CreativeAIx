"""Escolha da resposta do chat, independente dos modelos e permissões dos executores.

MCP de entrada (Claude/ChatGPT chamando o app) não é um provedor de respostas.
Só um servidor de saída aprovado, com ferramenta de conversa compatível, pode responder aqui.
"""
import re


def validate_selection(value):
    if not isinstance(value, dict):
        raise ValueError("Escolha de resposta inválida.")
    mode = value.get("mode")
    if mode == "platform" and set(value) == {"mode"}:
        return {"mode": mode}
    if mode == "api" and set(value) == {"mode", "model"}:
        from core.provider_registry import valid_model
        model = value.get("model")
        if isinstance(model, str) and model and valid_model(model):
            return {"mode": mode, "model": model}
    if mode == "mcp" and set(value) == {"mode", "server", "tool"}:
        if all(isinstance(value.get(k), str) and re.fullmatch(r"[A-Za-z0-9_-]{1,100}", value[k])
               for k in ("server", "tool")):
            return {"mode": mode, "server": value["server"], "tool": value["tool"]}
    raise ValueError("Escolha de resposta inválida ou incompleta.")


def prompt_argument(tool):
    """Contrato mínimo explícito: conversa, texto, sem outro argumento obrigatório ou recurso local."""
    if not tool.get("permitted") or tool.get("resources"):
        return ""
    if not re.search(r"chat|ask|respond|answer|complete|completion|generate|message", tool.get("name", ""), re.I):
        return ""
    schema = tool.get("inputSchema") or {}
    if schema.get("type") != "object":
        return ""
    props = schema.get("properties") or {}
    for key in ("prompt", "message", "question", "text", "query"):
        if props.get(key, {}).get("type") == "string" and set(schema.get("required", [])) <= {key}:
            return key
    return ""


def respond_mcp(selection, said, *, should_stop=None, on_text=None, on_tool=None, allow_actions=False):
    """Envia só a mensagem atual. Sem histórico, conteúdo dos anexos, modelo intermediário ou execução."""
    from agents.chat_agent import ChatResult
    from core.egress import require_online
    from core.mcp_client import McpError, get_mcp_clients
    selection = validate_selection(selection)
    server, name = selection["server"], selection["tool"]
    label = f"Resposta por MCP · {server}/{name}"
    if should_stop and should_stop():
        return ChatResult("cancelled", "Cancelado.")
    try:
        require_online("resposta por MCP externo")
        manager = get_mcp_clients()
        manager.revive()
        if not any(s["id"] == server and s.get("status") == "conectado" for s in manager.list_servers()):
            raise McpError("Conexão MCP indisponível. Conecte o servidor em Configurações › Conexões.")
        tool = next((t for t in manager.tools(server)["tools"] if t["name"] == name), {})
        argument = prompt_argument(tool)
        if not argument:
            raise McpError("A ferramenta escolhida não oferece uma resposta de conversa autorizada e compatível.")
        if on_tool:
            on_tool("mcp_reply", label, None, "")
        from core.chat_tools import mask_secrets
        result = manager.call(server, name, {argument: mask_secrets(said)}).get("result") or {}
        if should_stop and should_stop():
            return ChatResult("cancelled", "Cancelado.")
        if result.get("isError"):
            raise McpError("O servidor MCP informou um erro ao responder.")
        structured = result.get("structuredContent") or {}
        if isinstance(structured, dict) and "plan" in structured:
            if not allow_actions:
                raise McpError("A conexão propôs uma ação, mas este pedido permite somente uma resposta.")
            from agents.maestro import normalize_plan_shape
            from core.plan_validator import validate_plan
            plan = normalize_plan_shape(structured["plan"])
            validation = validate_plan(said, plan)
            if not validation.approved:
                raise McpError("Plano MCP recusado: " + validation.summary())
            if on_tool:
                on_tool("mcp_reply", label, True, "Plano recebido e validado; execução pelos agentes da plataforma.")
            return ChatResult("act", task=said, plan=plan, tools_used=["mcp_reply"])
        answer = "\n\n".join(block["text"] for block in result.get("content", [])
                             if block.get("type") == "text" and isinstance(block.get("text"), str)).strip()
        if not answer:
            raise McpError("O servidor MCP não devolveu uma resposta de texto.")
        if on_tool:
            on_tool("mcp_reply", label, True, "Resposta recebida; custo externo não medido pelo app.")
        if on_text:
            on_text(answer)
        return ChatResult("answer", answer, tools_used=["mcp_reply"])
    except McpError as error:
        if on_tool:
            on_tool("mcp_reply", label, False, str(error))
        return ChatResult("failed", str(error))


def selected_planner(maestro):
    """API escolhida pensa o plano; a instância original e os agentes executores conservam seus modelos."""
    from core.user_settings import load
    selection = load().get("chat_response", {"mode": "platform"})
    if selection["mode"] != "api":
        return maestro
    from copy import copy
    planner = copy(maestro)
    planner.model = selection["model"]
    return planner
