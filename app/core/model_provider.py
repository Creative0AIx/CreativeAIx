"""Contrato dos blocos que agentes consomem e transporte local do Ollama."""
from dataclasses import dataclass, field, replace
import json
import queue
import re
import threading
from uuid import uuid4

import httpx


def anthropic_models(api_key: str, timeout: float = 10) -> list[str]:
    """Modelos da Anthropic (gratuito). Fica aqui porque só o gateway abre conexão com provedor."""
    import anthropic
    try:
        page = anthropic.Anthropic(api_key=api_key, timeout=timeout, max_retries=0).models.list(limit=100)
    except anthropic.AnthropicError as error:
        from core.ai_client import api_error_reason
        raise ProviderError(api_error_reason(error)) from error
    return [m.id for m in page.data if m.id.startswith("claude")]


class ProviderError(RuntimeError):
    """Falha no transporte ou no protocolo, sem conteúdo do pedido."""


def _lines(client, url, payload, cancelled):
    """As linhas da resposta, atendendo o "para" mesmo com o Ollama mudo (carga, fila, leitura do pedido). A rede vai
    para outra thread e a conferência fica nesta: ela depende do estado da thread da tarefa."""
    rows = queue.Queue()

    def read():
        try:
            with client.stream("POST", url, json=payload) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    rows.put(line)
            rows.put(None)
        except Exception as error:                    # entregue a quem consome
            rows.put(error)

    threading.Thread(target=read, daemon=True, name="ollama-read").start()
    while True:
        try:
            row = rows.get(timeout=0.5)
        except queue.Empty:
            if cancelled():
                return                                # quem chamou fecha o cliente e o Ollama para de gerar
            continue
        if isinstance(row, Exception):
            raise row
        if row is None:
            return
        yield row


LOOP_SPAN, LOOP_PERIOD = 4000, 6000


def looping(text: str) -> int:
    """Quantos caracteres do fim são repetição inútil (0 = não está em laço).

    O modelo pequeno às vezes repete a mesma linha, ou o mesmo bloco de código, até o teto, por minutos. Só conta
    repetição exata: pelo menos três voltas seguidas e LOOP_SPAN caracteres. Listas e telas parecidas não chegam
    a isso. Os blocos vistos no modelo iam de uma linha a quase 5.000 caracteres."""
    size = len(text)
    if size < LOOP_SPAN:
        return 0
    end, limit = text[-64:], size - 1
    while True:
        # cada aparição anterior do mesmo final dá um tamanho de volta possível
        at = text.rfind(end, max(0, size - 64 - LOOP_PERIOD), limit)
        if at < 0:
            return 0
        period = size - 64 - at
        span = max(LOOP_SPAN, 3 * period)
        if size >= span and text[size - span + period:] == text[size - span:size - period]:
            return span - period
        limit = at + 63


@dataclass(frozen=True)
class ModelCapabilities:
    streaming: bool = True
    tools: bool = True
    structured: bool = True
    images: bool = True
    count_tokens: bool = False
    server_tools: bool = False


@dataclass(frozen=True)
class ModelUsage:
    input_tokens: int
    output_tokens: int
    known: bool = True


@dataclass(frozen=True)
class ModelBlock:
    type: str
    text: str = ""
    id: str = ""
    name: str = ""
    input: dict = field(default_factory=dict)
    # Campos do próprio provedor que precisam voltar no passo seguinte (raciocínio do DeepSeek, assinatura do
    # Gemini): sem eles o segundo passo com ferramenta é recusado (400). Opaco para os agentes.
    extra: dict = field(default_factory=dict)


@dataclass(frozen=True)
class ModelResponse:
    model: str
    content: list[ModelBlock]
    usage: ModelUsage
    stop_reason: str


def _field(block, key, default=None):
    return block.get(key, default) if isinstance(block, dict) else getattr(block, key, default)


def _messages(system, messages):
    rows = [{"role": "system", "content": system}] if system else []
    names = {}
    for message in messages:
        content = message["content"]
        if isinstance(content, str):
            rows.append({"role": message["role"], "content": content})
            continue
        row = {"role": message["role"], "content": ""}
        results = []
        for block in content:
            kind = _field(block, "type")
            if kind == "text":
                row["content"] += _field(block, "text", "")
            elif kind == "image":
                source = _field(block, "source", {})
                if source.get("type") != "base64":
                    raise ProviderError("O adaptador local exige imagens incorporadas.")
                row.setdefault("images", []).append(source["data"])
            elif kind == "tool_use":
                name = _field(block, "name")
                names[_field(block, "id")] = name
                row.setdefault("tool_calls", []).append({"type": "function",
                    "function": {"name": name, "arguments": _field(block, "input", {})}})
            elif kind == "tool_result":
                name = names.get(_field(block, "tool_use_id"))
                value = _field(block, "content", "")
                if name is None or not isinstance(value, str):
                    raise ProviderError("Resultado de ferramenta local sem chamada ou texto associado.")
                results.append({"role": "tool", "tool_name": name, "content": value})
            elif kind != "thinking":
                raise ProviderError("Bloco incompatível com o modelo local.")
        if row["content"] or "images" in row or "tool_calls" in row or not results:
            rows.append(row)
        rows.extend(results)
    return rows


class OllamaProvider:
    # Sem num_ctx o Ollama usa 4.096 e corta o prompt dos agentes em silêncio (planos inválidos)
    CONTEXT_TOKENS = 16384
    MAX_OUTPUT = 8000         # nenhuma resposta local útil passa disso; sem teto, uma já levou 3 a 5 minutos
    # Pensando sem chegar a lugar nenhum: o Qwen de 4B às vezes entra em volta e gastava 2 minutos até o teto de saída
    MAX_THOUGHT = 6000        # caracteres (~30 s); as respostas boas pensam bem menos que isso
    capabilities = ModelCapabilities()
    url = "http://127.0.0.1:11434/api/chat"

    def __init__(self, transport=None):
        self.transport = transport

    def generate(self, model, system, messages, **kwargs) -> ModelResponse | None:
        try:
            return self._generate(model, system, messages, **kwargs)
        except ProviderError as error:
            # Ollama fechado: o app liga o serviço e tenta uma vez
            from core.ollama_server import ensure
            if self.transport is None and isinstance(error.__cause__, httpx.ConnectError) and ensure():
                return self._generate(model, system, messages, **kwargs)
            raise

    def _generate(self, model, system, messages, *, max_tokens, tools=(), schema=None, timeout=60,
                  on_text=None, cancelled=lambda: False, context_limit=None, extra=None,
                  options=None) -> ModelResponse | None:
        tag = model.removeprefix("ollama:")
        if not re.fullmatch(r"[a-zA-Z0-9_.:-]+", tag) or "cloud" in tag.casefold():
            raise ProviderError("Informe uma tag local do Ollama.")
        # O ajuste de fábrica do Qwen3.5 (temperatura 1, presence_penalty 1,5) fez o modelo responder "Cancún" para a
        # capital da Austrália e inventar tabelas; com pouca aleatoriedade e sem a penalidade ele acerta
        payload = {"model": tag, "messages": _messages(system, messages), "stream": True, "think": False,
                   "options": {"num_predict": min(max_tokens, self.MAX_OUTPUT),
                               "num_ctx": context_limit or self.CONTEXT_TOKENS,
                               "temperature": 0.3, "presence_penalty": 0, "top_p": 0.9}}
        if schema is not None:
            payload["format"] = schema
            if max_tokens <= 4096:                    # decisão e plano curto: mesmo pedido, mesma resposta
                payload["options"]["temperature"] = 0  # (em texto longo, o modelo pequeno entra em repetição)
        payload["options"].update(options or {})
        payload.update(extra or {})                # "think" e "keep_alive" do ajudante local
        names = set()
        if tools:
            if any("input_schema" not in tool for tool in tools):
                raise ProviderError("O modelo local aceita somente ferramentas executadas pelo aplicativo.")
            payload["tools"] = [{"type": "function", "function": {
                "name": tool["name"], "description": tool.get("description", ""),
                "parameters": tool["input_schema"]}} for tool in tools]
            names = {tool["name"] for tool in tools}
        text, calls, size, checked, thought = [], {}, 0, 0, 0
        if cancelled():
            return None
        # o limite é o da chamada inteira: com 60 s, carga fria, fila ou placa ocupada viravam tarefa falha
        limit = httpx.Timeout(timeout, connect=min(10.0, timeout))
        try:
            with httpx.Client(transport=self.transport, timeout=limit, trust_env=False,
                              follow_redirects=False) as client:
                for line in _lines(client, self.url, payload, cancelled):
                    if cancelled():
                        return None
                    if not line:
                        continue
                    chunk = json.loads(line)
                    if chunk.get("error"):
                        raise ProviderError("O modelo local recusou a chamada.")
                    message = chunk.get("message", {})
                    thought += len(message.get("thinking") or "")
                    if thought > self.MAX_THOUGHT and not text and not calls:
                        return ModelResponse(model, [], ModelUsage(0, thought // 4), "max_tokens")
                    piece = message.get("content", "")
                    if piece:
                        text.append(piece)
                        size += len(piece)
                        if on_text is not None:
                            on_text(piece)
                        if size - checked >= 500:
                            checked, whole = size, "".join(text)
                            surplus = looping(whole)
                            if surplus:          # sair fecha a conexão e o Ollama para; conta como resposta cortada
                                return ModelResponse(model, [ModelBlock("text", text=whole[:-surplus])],
                                                     ModelUsage(0, len(text)), "max_tokens")
                    for i, tool in enumerate(message.get("tool_calls", ())):
                        fn = tool["function"]
                        if fn["name"] not in names or not isinstance(fn["arguments"], dict):
                            raise ProviderError("Chamada de ferramenta local incompatível com o contrato.")
                        index = fn.get("index")
                        key = index if type(index) is int else len(calls) + i
                        calls[key] = ModelBlock("tool_use", id=uuid4().hex,
                                                name=fn["name"], input=fn["arguments"])
                    if chunk.get("done") is True:
                        if chunk.get("done_reason") == "length":
                            calls.clear()
                        reason = ("max_tokens" if chunk.get("done_reason") == "length"
                                  else "tool_use" if calls else "end_turn")
                        blocks = ([ModelBlock("text", text="".join(text))] if text else []) + list(calls.values())
                        usage = ModelUsage(int(chunk["prompt_eval_count"]), int(chunk["eval_count"]))
                        return ModelResponse(model, blocks, usage, reason)
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as error:
            raise ProviderError(f"Falha no provedor local ({type(error).__name__}).") from error
        if cancelled():
            return None
        raise ProviderError("Fluxo local encerrado sem resultado final.")


# ── Provedores com chat compatível com OpenAI (DeepSeek, OpenAI, OpenRouter, Groq, LM Studio...) ──
def _openai_messages(system, messages, images: bool):
    """Mensagens no formato Anthropic (o que os agentes montam) -> formato chat/completions."""
    rows = [{"role": "system", "content": system}] if system else []
    for message in messages:
        content = message["content"]
        if isinstance(content, str):
            rows.append({"role": message["role"], "content": content})
            continue
        parts, calls, results, reasoning = [], [], [], ""
        for block in content:
            kind = _field(block, "type")
            extra = _field(block, "extra") or {}
            reasoning = extra.get("reasoning_content") or reasoning
            if kind == "text":
                parts.append({"type": "text", "text": _field(block, "text", "")})
            elif kind == "image":
                source = _field(block, "source", {})
                if not images:
                    raise ProviderError("Este modelo não aceita imagens; escolha um modelo com visão.")
                if source.get("type") != "base64":
                    raise ProviderError("O adaptador exige imagens incorporadas.")
                parts.append({"type": "image_url", "image_url": {
                    "url": f"data:{source.get('media_type', 'image/png')};base64,{source['data']}"}})
            elif kind == "tool_use":
                calls.append({"id": _field(block, "id"), "type": "function", "function": {
                    "name": _field(block, "name"),
                    "arguments": json.dumps(_field(block, "input", {}), ensure_ascii=False)},
                    **({"extra_content": extra["extra_content"]} if extra.get("extra_content") else {})})
            elif kind == "tool_result":
                value = _field(block, "content", "")
                if not isinstance(value, str):
                    value = "".join(_field(b, "text", "") for b in value if _field(b, "type") == "text")
                results.append({"role": "tool", "tool_call_id": _field(block, "tool_use_id"), "content": value})
            elif kind not in ("thinking", "redacted_thinking"):
                raise ProviderError("Bloco incompatível com este provedor (ferramenta do servidor da Anthropic).")
        if message["role"] == "assistant":
            row = {"role": "assistant", "content": "".join(p.get("text", "") for p in parts) or None}
            if calls:
                row["tool_calls"] = calls
            if reasoning:
                row["reasoning_content"] = reasoning
            rows.append(row)
        else:
            rows.extend(results)
            if parts:
                only_text = all(p["type"] == "text" for p in parts)
                rows.append({"role": "user", "content": "".join(p["text"] for p in parts) if only_text else parts})
    return rows


def _host(base_url: str) -> str:
    from urllib.parse import urlsplit
    try:
        return (urlsplit(base_url or "").hostname or "").lower()
    except ValueError:
        return ""


def _official_openai(base_url: str) -> bool:
    return _host(base_url) == "api.openai.com"


def _status_error(code: int, detail: str = "") -> str:
    """Motivo para a pessoa, por tipo de falha. `detail`: mensagem do provedor, já sem segredos."""
    if code in (401, 403):
        base = "Chave recusada pelo provedor (confira a chave e os créditos)."
    elif code == 402 or (code == 429 and "quota" in detail.lower()):
        base = "O provedor recusou por falta de créditos."
    elif code == 404:
        base = "Modelo ou endereço não encontrado nesse provedor."
    elif code == 429:
        base = "Limite de uso do provedor atingido; tente de novo em instantes."
    elif code in (400, 413, 422):
        base = "O provedor não aceitou o pedido."
    elif code >= 500:
        base = f"O provedor está com problema ({code}); tente de novo em instantes."
    else:
        return ""
    return f"{base} Resposta dele: {detail}" if detail else base


def _provider_message(response, api_key: str) -> str:
    """Trecho curto da mensagem de erro do provedor, sem a chave nem outros segredos."""
    from core.chat_tools import mask_secrets
    try:
        response.read()
        body = response.json()
        if isinstance(body, list) and body:          # o Gemini responde erros dentro de uma lista
            body = body[0]
        error = body.get("error", body) if isinstance(body, dict) else {}
        message = error if isinstance(error, str) else error.get("message", "")
        kind = "" if isinstance(error, str) else str(error.get("code") or error.get("type") or "")
    except (httpx.HTTPError, ValueError, AttributeError):
        return ""
    text = " ".join(f"{message} {'(' + kind + ')' if 'quota' in kind else ''}".split())
    if api_key:
        text = text.replace(api_key, "***")
    return mask_secrets(text)[:160]


def _transport_error(error: BaseException) -> str:
    if isinstance(error, httpx.TimeoutException):
        return "O provedor demorou demais para responder."
    if isinstance(error, httpx.ConnectError):
        return "Não foi possível conectar ao provedor (confira a internet e o endereço)."
    return f"Falha no provedor ({type(error).__name__})."


class OpenAICompatProvider:
    """Chat/completions em streaming (SSE) com ferramentas do app, JSON, uso de tokens e cancelamento.

    Ferramentas do servidor da Anthropic (busca na web) não existem aqui: quem chama precisa retirá-las.
    """

    def __init__(self, transport=None):
        self.transport = transport

    def _client(self, timeout):
        return httpx.Client(transport=self.transport, timeout=timeout, trust_env=False, follow_redirects=False)

    def generate(self, model, system, messages, *, base_url, api_key, capabilities, max_tokens, tools=(),
                 schema=None, timeout=60, on_text=None, cancelled=lambda: False) -> ModelResponse | None:
        rows = _openai_messages(system, messages, capabilities.images)
        if tools and _host(base_url) == "api.deepseek.com":
            # O DeepSeek pede o campo em toda resposta anterior quando há ferramentas, mesmo vazio.
            for row in rows:
                if row["role"] == "assistant":
                    row.setdefault("reasoning_content", "")
        # A API oficial da OpenAI recusa `max_tokens` nos modelos atuais (400); gateways compatíveis
        # (Ollama, vLLM, LM Studio) continuam recebendo o nome clássico.
        limit_field = "max_completion_tokens" if _official_openai(base_url) else "max_tokens"
        payload = {"model": model, "messages": rows, "stream": True, limit_field: max_tokens,
                   "stream_options": {"include_usage": True}}
        if schema is not None:
            if capabilities.structured:
                payload["response_format"] = {"type": "json_schema",
                                              "json_schema": {"name": "saida", "schema": schema}}
            else:
                payload["response_format"] = {"type": "json_object"}
                rows.insert(0, {"role": "system", "content":
                                "Responda somente com um objeto JSON válido neste esquema: " + json.dumps(schema)})
        names = set()
        if tools:
            if not capabilities.tools:
                raise ProviderError("Este modelo não aceita ferramentas; escolha outro para esta função.")
            if any("input_schema" not in tool for tool in tools):
                raise ProviderError("Este provedor aceita somente ferramentas executadas pelo aplicativo.")
            payload["tools"] = [{"type": "function", "function": {
                "name": tool["name"], "description": tool.get("description", ""),
                "parameters": tool["input_schema"]}} for tool in tools]
            names = {tool["name"] for tool in tools}
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        text, thought, calls, usage, finish = [], [], {}, None, ""
        completed = False
        if cancelled():
            return None
        try:
            with self._client(timeout) as client:
                with client.stream("POST", base_url.rstrip("/") + "/chat/completions", json=payload,
                                   headers=headers) as response:
                    if response.status_code >= 400:
                        known = _status_error(response.status_code, _provider_message(response, api_key))
                        if known:
                            raise ProviderError(known)
                    response.raise_for_status()
                    for line in response.iter_lines():
                        if cancelled():
                            return None
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            completed = True
                            break
                        chunk = json.loads(data)
                        if chunk.get("error"):
                            raise ProviderError("O provedor recusou a chamada.")
                        if chunk.get("usage"):
                            usage = chunk["usage"]
                        for choice in chunk.get("choices") or ():
                            delta = choice.get("delta") or {}
                            if isinstance(delta.get("reasoning_content"), str):
                                thought.append(delta["reasoning_content"])
                            piece = delta.get("content") or ""
                            if piece:
                                text.append(piece)
                                if on_text is not None:
                                    on_text(piece)
                            for call in delta.get("tool_calls") or ():
                                slot = calls.setdefault(call.get("index", len(calls)),
                                                        {"id": "", "name": "", "arguments": ""})
                                fn = call.get("function") or {}
                                slot["id"] = call.get("id") or slot["id"]
                                slot["name"] += fn.get("name") or ""
                                slot["arguments"] += fn.get("arguments") or ""
                                if isinstance(call.get("extra_content"), dict):
                                    slot["extra_content"] = call["extra_content"]
                            finish = choice.get("finish_reason") or finish
        except ProviderError:
            raise
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as error:
            raise ProviderError(_transport_error(error)) from error
        if not completed or finish not in ("stop", "tool_calls", "length", "content_filter"):
            raise ProviderError("Fluxo do provedor encerrado sem confirmação de conclusão.")
        if calls and finish not in ("tool_calls", "length"):
            raise ProviderError("Fluxo terminou sem confirmar a chamada de ferramenta.")
        if finish == "content_filter":
            return ModelResponse(model, [], ModelUsage(0, 0), "refusal")
        blocks = [ModelBlock("text", text="".join(text))] if text else []
        if finish != "length":                     # chamada cortada pelo limite nunca é executada
            for slot in calls.values():
                if slot["name"] not in names:
                    raise ProviderError("O modelo chamou uma ferramenta que não foi oferecida.")
                try:
                    arguments = json.loads(slot["arguments"] or "{}")
                except ValueError as error:
                    raise ProviderError("Argumentos de ferramenta inválidos vindos do modelo.") from error
                if not isinstance(arguments, dict):
                    raise ProviderError("Argumentos de ferramenta inválidos vindos do modelo.")
                blocks.append(ModelBlock("tool_use", id=slot["id"] or uuid4().hex, name=slot["name"],
                                         input=arguments, extra={"extra_content": slot["extra_content"]}
                                         if "extra_content" in slot else {}))
        if thought and blocks:
            blocks[0] = replace(blocks[0], extra={**blocks[0].extra, "reasoning_content": "".join(thought)})
        reason = ("max_tokens" if finish == "length" else "tool_use"
                  if any(b.type == "tool_use" for b in blocks) else "end_turn")
        usage = usage or {}
        counts = (usage.get("prompt_tokens"), usage.get("completion_tokens"))
        known = all(type(value) is int and value >= 0 for value in counts)
        totals = ModelUsage(*counts) if known else ModelUsage(0, 0, known=False)
        return ModelResponse(model, blocks, totals, reason)

    def list_models(self, *, base_url, api_key, timeout=15) -> list[str]:
        """GET /models (gratuito na maioria dos provedores): confirma a chave e lista os modelos."""
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        try:
            with self._client(timeout) as client:
                response = client.get(base_url.rstrip("/") + "/models", headers=headers)
                if response.status_code >= 400:
                    known = _status_error(response.status_code, _provider_message(response, api_key))
                    if known:
                        raise ProviderError(known)
                response.raise_for_status()
                rows = response.json().get("data") or []
        except ProviderError:
            raise
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise ProviderError(f"Não deu para falar com o provedor ({type(error).__name__}).") from error
        return sorted({str(r.get("id")) for r in rows if isinstance(r, dict) and r.get("id")})[:1000]
