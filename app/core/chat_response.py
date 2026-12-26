"""Escolha da resposta do chat, independente dos modelos e permissões dos executores.

MCP de entrada (Claude/ChatGPT chamando o app) não é um provedor de respostas.
Só um servidor de saída aprovado, com ferramenta de conversa compatível, pode responder aqui.
"""
import json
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
    if mode == "cli" and set(value) == {"mode", "tool"} and value.get("tool") in ("claude", "codex"):
        return {"mode": mode, "tool": value["tool"]}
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


def remote_call(chosen: dict):
    """Como pedir um plano à fonte marcada no seletor (modelo de API ou conexão MCP): texto entra, texto sai."""
    from core.brain_planner import RULES
    if chosen.get("mode") == "api":
        def call(prompt: str) -> str:
            from core.ai_client import get_client
            return get_client().message(model=chosen["model"], system=RULES, user_content=prompt, max_tokens=16000,
                                        agent="PLANNER")
        return call

    def call(prompt: str) -> str:
        from core.chat_tools import mask_secrets
        from core.egress import require_online
        from core.mcp_client import McpError, get_mcp_clients
        server, name = chosen["server"], chosen["tool"]
        require_online("planejamento por MCP externo")
        manager = get_mcp_clients()
        manager.revive()
        if not any(s["id"] == server and s.get("status") == "conectado" for s in manager.list_servers()):
            raise McpError("Conexão MCP indisponível. Conecte o servidor em Configurações › Conexões.")
        argument = prompt_argument(next((t for t in manager.tools(server)["tools"] if t["name"] == name), {}))
        if not argument:
            raise McpError("A ferramenta escolhida não oferece uma resposta de conversa autorizada e compatível.")
        result = manager.call(server, name, {argument: mask_secrets(RULES + "\n\n" + prompt)}).get("result") or {}
        if result.get("isError"):
            raise McpError("O servidor MCP informou um erro ao planejar.")
        structured = result.get("structuredContent")
        if isinstance(structured, dict) and "subtasks" in structured:
            return json.dumps(structured, ensure_ascii=False)
        return "\n\n".join(block["text"] for block in result.get("content", [])
                            if block.get("type") == "text" and isinstance(block.get("text"), str))
    return call


def selection() -> dict:
    from core.user_settings import load
    return load().get("chat_response", {"mode": "platform"})


def local_model(config) -> str:
    """Modelo local que pensa quando a pessoa não escolheu um modelo de API ("" = modo API, ou regra desligada).

    Regra do dono: em "Agentes da plataforma" quem pensa são os nossos agentes com o modelo local, sem API paga e
    sem Claude. Com MCP ou assinatura marcados, eles planejam e o que sobra (entender a fala, rotear) é local."""
    return platform_model(config) if selection().get("mode") in ("platform", "mcp", "cli") else ""


def platform_model(config) -> str:
    """O modelo local da plataforma ("" = regra desligada). Também roteia de graça quando a fonte é outra."""
    return str(config.get("chat.platform_model", "") or "") if config is not None else ""


def api_model() -> str:
    """Modelo de API marcado no seletor ("" = nenhum): ele faz tudo o que o pedido precisar."""
    chosen = selection()
    return chosen["model"] if chosen.get("mode") == "api" else ""
