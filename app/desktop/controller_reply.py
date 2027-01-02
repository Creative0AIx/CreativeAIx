"""Conversa e resposta do Controller (separadas de desktop/controller.py).

Gravar o pedido na conversa, escrever a resposta do assistente em segundo plano, a conversa com ferramentas
(ChatAgent) e o desfazer. O Controller herda ReplyMixin; o laço de execução continua em controller.py.
"""
from __future__ import annotations

import os
import re
from copy import deepcopy
import threading
import time
from typing import Optional

from core.action_result import plain_reason
from desktop.event_bus import bus


_ARTIFACT_CHECKS = {"workbook_reopen_requested_cells", "project_manifest_sha256"}


def _artifact_reply(action, result) -> str:
    """Entrega de arquivo dita em português: o que foi feito, onde e o que não foi conferido."""
    made = result.get("artifacts") or {}
    names = [os.path.basename(str(path)) for path in made.get("files") or []]
    if not names:
        return ""
    listed = ", ".join(names[:5]) + (f" e mais {len(names) - 5}" if len(names) > 5 else "")
    folder = os.path.basename(str(made.get("folder") or ""))
    place = f" na pasta {folder}" if folder else ""
    if action == "create_workbook":
        return f"Criei a planilha {listed} e conferi o conteúdo reabrindo o arquivo."
    if action == "create_project":
        return f"Criei {listed}{place} e conferi o conteúdo gravado. O programa não foi executado."
    if action == "edit_project":
        change = str((result.get("params") or {}).get("summary") or "").strip().rstrip(".")[:240]
        return ((f"{change}. " if change else "")
                + f"Alterei {listed}{place} e conferi o conteúdo gravado; a versão anterior foi guardada. "
                + "O programa não foi executado.")
    return ""


_FOLDER_NAMES = {"desktop": "Área de Trabalho", "documents": "Documentos", "pictures": "Imagens",
                 "videos": "Vídeos", "music": "Músicas"}


def _opened_path(path: str) -> str:
    if path.startswith("ms-settings:"):
        return "Abri as Configurações do Windows."
    if re.match(r"https?://", path):
        return f"Abri {path} no navegador."
    name = os.path.basename(path.rstrip("\\/")) or path
    if os.path.isdir(os.path.expandvars(os.path.expanduser(path))):
        return f"Abri a pasta {_FOLDER_NAMES.get(name.casefold(), name)}."
    return f"Abri {name}."


def _file_reply(action, result, params) -> str:
    """Operação de arquivo dita pelo que aconteceu; a conferência só descreve a si mesma ("listagem conferida")."""
    path = str(params.get("path") or "")
    name = os.path.basename(path.rstrip("\\/")) or path
    text = str(result.get("result") or "")
    if action == "create_text_file":
        return f"Criei o arquivo {name} em {os.path.dirname(path)}."
    if action == "create_folder":
        return f"Pasta {name} pronta em {os.path.dirname(path)}."
    if action == "delete_file" and result.get("verified"):
        return f"Mandei {name} para a Lixeira."
    if action in ("move_file", "copy_file") and result.get("verified"):
        source, target = str(params.get("source") or ""), str(params.get("destination") or "")
        old, new = os.path.basename(source), os.path.basename(target.rstrip("\\/"))
        same = os.path.normcase(os.path.dirname(os.path.normpath(source))) == \
            os.path.normcase(os.path.dirname(os.path.normpath(target)))
        if action == "move_file" and same:
            return f"Renomeei {old} para {new}."
        return f"{'Movi' if action == 'move_file' else 'Copiei'} {old} para {target}."
    from core import tool_registry
    if action in tool_registry.by_file_tools():          # a própria ação já diz o que aconteceu
        return text[:1500]
    if action == "read_file":
        return f"Conteúdo de {name}:\n{text[:1500]}" if text else f"{name} está vazio."
    if action == "list_files":
        return f"A pasta {name} está vazia." if text == "Vazio" else f"Em {name}:\n{text[:1500]}"
    return ""


def _all_deeds(turn, action, said) -> str:
    """Vários arquivos no mesmo pedido: a resposta conta todos, não só o último passo. Leitura não entra na lista."""
    from core.conventional_resume import READ_ONLY
    if action in READ_ONLY:
        return said
    deeds = turn.setdefault("_deeds", [])
    deeds.append(said)
    if len(deeds) == 1:
        return said
    return "\n".join(f"- {deed}" for deed in deeds[:12]) + (f"\n- e mais {len(deeds) - 12}" if len(deeds) > 12 else "")


def step_reply(turn, result, pilot_text):
    """A espera não substitui o efeito. Falhas nunca herdam a fala de sucesso."""
    action = result.get("action")
    if action == "wait" and result.get("success"):
        return
    turn["say"] = ""
    if turn.pop("_step_summary", False):
        turn["summary"] = ""
    if not result.get("success") or result.get("dry_run") or result.get("false_success"):
        # Recusa do host com fala pronta: sai igual, sem o modelo reescrever o motivo (nem custar outra chamada)
        if not result.get("success") and result.get("user_message"):
            turn["say"] = turn["summary"] = str(result["user_message"])
        return
    turn["say"] = pilot_text or ""
    if turn["say"]:
        return
    params = result.get("params") or {}
    name = params.get("name") or params.get("app_name")
    said_file = _file_reply(action, result, params) if result.get("success") else ""
    if said_file:
        turn["say"] = _all_deeds(turn, action, said_file)
    elif action in ("app_search", "open_app") and name:
        # "Pronto" só com a janela conferida: vale o estado do resultado, não como a frase dele começa
        turn["say"] = f"Pronto, {name} está aberto." if result.get("verified") \
            else f"Pedi para abrir {name}, mas não consegui confirmar a janela."
    elif action == "create_document" and result.get("verified"):
        turn["say"] = str(result.get("result") or "")[:350]      # "Criei X e reli": o observador só descreve o método dele
    elif action == "open_path" and params.get("path"):
        # O que foi aberto sai do próprio passo: um modelo redigindo a partir do pedido já afirmou ter aberto
        # outra coisa ("GitHub Desktop já está aberto", quando abriu a pasta Área de Trabalho).
        turn["say"] = _opened_path(str(params["path"]))
    elif result.get("verified") and (result.get("independent_check") or {}).get("observed"):
        check = result["independent_check"]
        # O observador local descreve o método ("Pós-condição local conferida"): a pessoa recebe o efeito
        made = _artifact_reply(action, result) if check.get("method") in _ARTIFACT_CHECKS else ""
        # A conferência de arquivo descreve a si mesma ("3/3 ... manifesto", o nome da aba): a pessoa recebe a entrega
        observed = str(check["observed"])
        # Frase fixa do observador, ou o estado relido do player ("parado"): vale o que a ação fez ("Pausei.")
        if check.get("version") == "effect-observer-v1" or check.get("method") == "media_playback_status":
            observed = plain_reason(result) or "Feito e conferido."
        turn["say"] = made or {"blank_document_observed": "Abri um documento em branco e conferi que está vazio.",
                               "bound_document_literal": "Escrevi o texto e reli o documento para conferir."}.get(
            check.get("method"), observed[:350])
    if turn["say"]:
        turn["summary"] = turn["say"]
        turn["_step_summary"] = True


def delivered_reply(turn, documents, proofs) -> None:
    """A entrega acontece depois da fala: o arquivo que a pessoa tem é o do lugar que ela pediu, com o nome que ela deu."""
    given = {proof.get("artifact_id"): str(proof.get("path") or "") for proof in proofs}

    def placed(text):
        for record in documents:
            path, name = given.get(record.get("artifact_id")), str(record.get("name") or "")
            if path and name and isinstance(text, str):
                text = text.replace(f"Criei {name}", f"Criei {os.path.basename(path)} em {os.path.dirname(path)}", 1)
        return text
    for key in ("say", "summary"):
        if turn.get(key):
            turn[key] = placed(turn[key])
    for index, (state, said, error) in (turn.get("_parts") or {}).items():
        turn["_parts"][index] = (state, placed(said), error)


def part_finished(turn, index, outcome, error="") -> None:
    """Fim de uma etapa de um pedido separado por agente: guarda o estado e a frase dela."""
    from core.composed_runtime import StageOutcome
    state = {None: "feito", StageOutcome.HALTED: "incerto"}.get(outcome, "falhou")
    turn.setdefault("_parts", {})[index] = (state, turn.get("say") or "", error)
    turn["say"] = ""
    turn.pop("_step_summary", None)
    turn.pop("_deeds", None)


def whole_reply(turn, asked) -> str:
    """O pedido inteiro, uma linha por etapa na ordem em que foi dito: o que saiu, o que não saiu e o que não começou.
    Só a frase da última etapa escondia as outras."""
    from core.reply import failure_text
    lines = []
    for index, said in enumerate(asked):
        state, sentence, error = turn.get("_parts", {}).get(index, ("não começou", "", ""))
        if state == "não começou":
            lines.append(f"Não cheguei a fazer: {said}.")
        elif state == "feito":
            lines.append(sentence or f"Feito: {said}.")
        else:
            why = failure_text(sentence or error, state=state) or "Não consegui confirmar."
            lines.append(f"{said[:1].upper()}{said[1:]}: {why[:1].lower()}{why[1:]}")
    if any("\n" in line for line in lines):
        return "\n\n".join(lines)
    return "\n".join(f"- {line}" for line in lines)


class ReplyMixin:
    """Conversa e resposta; usa self.session, self._emit e self._session_lock do Controller."""

    def _record_turn(self, said: str, task: str, turn: dict, entry: dict):
        """O pedido entra na conversa e a conversa e gravada JA, antes da resposta (que leva segundos):
        trocar de conversa nesse meio tempo nao pode apagar o pedido. Devolve (id da conversa, Turn)."""
        if entry.get("success") is False and turn.pop("_step_summary", False):
            turn["summary"] = turn["say"] = entry.get("error") or "Não consegui comprovar o objetivo completo."
        if turn.get("_parts"):
            turn["summary"] = turn["say"] = whole_reply(turn, turn["_asked"])
        summary = turn["summary"] or entry.get("error") or ""
        if (entry.get("action_state") or {}).get("efeito") == "desconhecido":
            # A conversa lembra que o efeito pode ter acontecido: "faça de novo" não repete às cegas
            summary = "[efeito não confirmado: conferir antes de repetir] " + summary
        with self._session_lock:
            recorded = self.session.add_turn(said, task, turn["kind"], turn["agents"], entry.get("success"),
                                             summary, turn.get("content", ""))
            recorded.artifacts = deepcopy(entry.get("artifacts") or {})
            if turn.get("agents") and turn["kind"] != "question":
                from core.action_result import status_of
                recorded.state = status_of(entry)
            session_id = self.session.id
            try:
                self.session.save()
                if len(self.session.turns) == 1:
                    self.session.remember_active(session_id)
            except Exception as e:
                print(f"  [Sessao] nao gravou: {type(e).__name__}: {e}")
        return session_id, recorded

    def _store_reply(self, session_id: str, recorded, reply: str) -> None:
        """Grava a resposta no pedido que a originou: na conversa aberta se ainda for a dele, senao direto no
        arquivo da conversa dele. Nunca em outra conversa nem em outro pedido."""
        from core.session import Session
        with self._session_lock:
            if self.session.id == session_id and self.session.set_reply(recorded, reply):
                self.session.save()
                return
        Session.set_saved_reply(session_id, recorded, reply)

    def _after_turn(self, said: str, task: str, turn: dict, entry: dict,
                    session_id: Optional[str] = None, recorded=None) -> None:
        """Depois de cada pedido: a resposta do assistente (natural, como numa conversa). Em segundo plano:
        nao atrasa o proximo pedido. O pedido ja foi gravado (_record_turn); aqui so entra a resposta."""
        err = str(entry.get("error") or "")
        kind = turn.get("kind")
        note = str(entry.get("effects_note") or "")

        def noted(text: str) -> str:
            # Deterministico: o aviso de efeito ja feito nunca depende do modelo que escreve a resposta
            return f"{text} {note}".strip() if note and note not in text else text
        reply_run_id = getattr(getattr(self, '_tls', None), 'run_id', getattr(self, '_run_id', None))
        reply_session_id = session_id or getattr(self.session, 'id', None)

        def work():
            reply, speak = "", False
            try:
                if entry.get("artifact_delivery_error") or entry.get("artifact_delivery_summary"):
                    reply = entry.get("artifact_delivery_error") or entry["artifact_delivery_summary"]
                    bus.emit("assistant_message", {"said": said, "text": reply, "speak": bool(turn.get("voice")),
                             "success": bool(entry.get("success")), "run_id": reply_run_id,
                             "session_id": reply_session_id, "source": "artifact_outcome"})
                elif kind == "question":
                    reply = turn.get("summary", "")
                elif err.startswith("clarification"):
                    with self._session_lock:
                        reply = (self.session.pending or {}).get("question", "") \
                            if self.session.id == reply_session_id else ""
                elif err.startswith("limitation"):
                    reply = err.split(":", 1)[-1].strip()
                elif turn.get("external") and kind != "cancel":
                    # Plano do Claude pelo MCP: resposta determinística, sem outra chamada a modelo
                    brain = turn.get("brain_reply") if entry.get("success") else ""    # /claude: a frase do Claude
                    reply = noted(str(turn.get("say") or brain or turn.get("summary") or err or "Execução concluída."))
                    bus.emit("assistant_message", {"said": said, "text": reply, "speak": bool(turn.get("voice")),
                             "success": bool(entry.get("success")), "verified": bool(entry.get("verified")),
                             "run_id": reply_run_id, "session_id": reply_session_id, "source": "external_plan"})
                elif turn.get("voice") and kind != "cancel":
                    # O GPT-Live já conversa e formula a fala: recebe o resultado diretamente,
                    # sem outra chamada ao modelo apenas para reescrever a mesma informação.
                    reply = noted(str((err if not entry.get("success") and not turn.get("_parts") else "") or turn.get("say")
                                      or turn.get("summary") or err or "Não consegui confirmar o resultado da ação."))
                    bus.emit("assistant_message", {"said": said, "text": reply, "speak": True,
                             "success": bool(entry.get("success")), "verified": bool(entry.get("verified")),
                             "run_id": reply_run_id, "session_id": reply_session_id, "source": "executor"})
                elif kind != "cancel" and turn.get("say"):
                    # O piloto ja escreveu a frase para o usuario no ultimo turno: sai na hora,
                    # sem mais uma chamada de IA (~1,5 s antes da resposta falada)
                    from core.reply import informative
                    reply = noted(turn["say"])
                    speak = informative(turn.get("summary", "") or reply, bool(entry.get("success"))) or bool(note)
                    bus.emit("assistant_message", {"said": said, "text": reply, "speak": speak,
                                                   "success": bool(entry.get("success")),
                                                   "run_id": reply_run_id, "session_id": reply_session_id})
                elif kind != "cancel":
                    from core.reply import compose
                    with self._session_lock:
                        recent = [t.reply for t in self.session.turns[-4:] if t.reply]
                    from core.usage_meter import metering
                    with metering() as usage:           # mede só as chamadas desta resposta
                        from core.action_result import status_of
                        r = compose(said, task, turn.get("summary", ""), bool(entry.get("success")), err, recent,
                                    state=status_of(entry))
                    reply, speak = noted(r["text"]), r["speak"] or bool(note)
                    self._record_reply_usage(entry, usage)
                    bus.emit("assistant_message", {"said": said, "text": reply, "speak": speak,
                                                   "success": bool(entry.get("success")),
                                                   "run_id": reply_run_id, "session_id": reply_session_id})
                if reply and recorded is not None and reply_session_id:
                    self._store_reply(reply_session_id, recorded, reply)
            except Exception as e:
                print(f"  [Resposta] falhou: {type(e).__name__}: {e}")
            finally:
                bus.emit("conversations_changed", {"id": reply_session_id})
        from contextvars import copy_context
        reply_context = copy_context()
        threading.Thread(target=lambda: reply_context.run(work), daemon=True, name="assistant-reply").start()

    @staticmethod
    def _record_reply_usage(entry: dict, usage) -> None:
        """A resposta sai depois do registro da execução. Se ela chamou o modelo, regrava a mesma entrada (mesmo id:
        a leitura do histórico fica com a última) com custo e tokens medidos só no escopo da resposta e com o
        trace completo, para o Histórico e o Panorama não omitirem essa chamada."""
        if usage is None or usage.calls <= 0 or not entry.get("id"):
            return
        try:
            from core.panorama import _trace
            from desktop import history_store
            metrics = dict(entry.get("metrics") or {})
            reply = {"calls": usage.calls, "tokens": usage.input_tokens + usage.output_tokens,
                     "input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens,
                     "cost_usd": round(usage.cost_usd, 6)}
            from core.usage_meter import Usage
            measured = usage if isinstance(usage, Usage) else Usage(
                usage.calls, usage.input_tokens, usage.output_tokens, usage.cost_usd, usage.cost_known)
            metrics = measured.merge(metrics)
            metrics["reply"] = reply
            updated = {**entry, "metrics": metrics}
            trace = _trace.get()
            if trace is not None:
                updated["cognitive"] = list(trace.events)
                updated["cognitive_dropped"] = trace.dropped
            history_store.append(updated)
            bus.emit("history_changed", {"entry": updated})
        except Exception as error:          # o complemento nunca derruba a resposta já entregue
            print(f"  [Historico] complemento da resposta falhou: {type(error).__name__}")

    def _chat_enabled(self, dry_run: bool, from_voice: bool = False) -> bool:
        """Conversa para pedidos de verdade, digitados ou falados (a fala recebe resposta curta, para ser lida
        em voz alta). Simular nao le nada: nenhum handler roda em simulacao. chat.voice: false devolve a voz ao
        fluxo antigo."""
        if dry_run:
            return False
        config = getattr(self, "_config", None)
        if config is None or not config.get("chat.enabled", True):
            return False
        return bool(config.get("chat.voice", True)) if from_voice else True

    def _enforce_response(self, run, entry: dict, answer: str) -> str:
        """Confere formato, extensão e termos pedidos; reprovou, faz uma reescrita pelo mesmo modelo do chat.
        Resposta vinda de MCP não é reenviada a outro modelo: só é conferida."""
        from core.response_constraints import enforce
        selection = entry.get("chat_response") or {}
        rewrite = None
        if selection.get("mode") != "mcp":
            model = selection.get("model") if selection.get("mode") == "api" else self._config.get_model("chat")

            def rewrite(system, payload):
                return self._ai_client.message(model=model, system=system, user_content=payload,
                                               max_tokens=6000, agent="CHAT")
        answer, checked = enforce(run.contract.original, answer, rewrite, should_stop=lambda: not self._alive())
        if checked:
            run.response_check = entry["response_check"] = checked
            if checked["attempts"]:
                self._emit_usage()
        return answer

    def _run_chat(self, said: str, task: str, entry: dict, spoken: bool = False, allow_actions: bool = True,
                  followup: str = "", check_action=None):
        """Uma volta da conversa (agents/chat_agent.py) com texto em streaming e cada leitura como passo na tela.
        Falha do modelo nunca derruba o pedido: devolve None e o pedido segue pelo Maestro."""
        from agents.chat_agent import ChatAgent
        run_id = self._tls.run_id
        self._emit("phase", {"phase": "agent", "msg": "Pensando na resposta...", "run_id": run_id})
        pending: list[str] = []
        sent: list[str] = []
        offset, seq, last = 0, 0, 0.0
        streamed = getattr(self._tls, "stream_seq", None)      # (run_id, próximo seq): a tela só aceita seq crescente
        if streamed and streamed[0] == run_id:
            seq = streamed[1]
        first_seq = seq
        steps = {"n": 0, "open": {}}

        def emit_stream(op: str, text: str) -> None:
            nonlocal seq, last, offset
            self._emit("answer_delta", {"v": 1, "run_id": run_id, "seq": seq, "op": op,
                                        "offset": offset, "text": text})
            seq += 1
            self._tls.stream_seq = (run_id, seq)
            last = time.monotonic()
            length = len(text.encode("utf-16-le", errors="surrogatepass")) // 2
            offset = offset + length if op == "append" else length

        def on_reset(text: str) -> None:
            pending.clear()
            sent[:] = [text]
            emit_stream("replace", text)

        def on_text(piece: str) -> None:
            pending.append(piece)
            now = time.monotonic()
            if now - last >= 0.06:  # ~16 eventos/s, com checkpoints esparsos para reparar lacunas.
                batch = "".join(pending)
                pending.clear()
                sent.append(batch)
                if seq % 32 == 0:
                    emit_stream("replace", "".join(sent))
                else:
                    emit_stream("append", batch)

        def on_tool(name: str, label: str, ok, result: str) -> None:
            if ok is None:
                steps["n"] += 1
                steps["open"][name] = steps["n"]
                self._emit("step_start", {"step": steps["n"], "total": steps["n"], "desc": f"[CHAT] {label}",
                                          "action": name, "progress": 0})
                return
            n = steps["open"].pop(name, steps["n"])
            self._emit("step_done", {"step": n, "total": steps["n"], "ok": bool(ok), "result": result,
                                     "desc": f"[CHAT] {label}", "action": name, "progress": 0})
            self._log("INFO" if ok else "WARN", "CHAT", f"{label}: {'ok' if ok else result}")

        from agents.chat_agent import ChatResult
        from core.ai_client import LLMCancelled
        from core.egress import EgressDenied
        agent = getattr(self, "chat", None)
        selection = {}                       # o except abaixo depende de saber se a fonte foi escolhida pela pessoa
        try:
            from core.user_settings import load
            selection = load().get("chat_response", {"mode": "platform"})
            entry["chat_response"] = selection
            if selection["mode"] == "mcp":
                if followup:
                    return None          # a fonte MCP só recebe a mensagem da pessoa; fica o resultado direto
                from core.chat_response import respond_mcp
                result = respond_mcp(selection, said, on_text=on_text, on_tool=on_tool,
                                     should_stop=lambda: not self._alive(), allow_actions=allow_actions)
            else:
                if agent is None:
                    agent = self.chat = ChatAgent(client=self._ai_client, config=self._config)
                from core.agent_profiles import model_of
                own = model_of(getattr(self.session, "agent_id", ""))      # modelo escolhido para este agente
                agent.model = own or (selection["model"] if selection["mode"] == "api"
                                      else self._config.get_model("chat"))
                result = agent.respond(said, self.session, task=task, on_text=on_text, on_tool=on_tool,
                                       should_stop=lambda: not self._alive(), spoken=spoken,
                                       allow_actions=allow_actions, on_reset=on_reset,
                                       **({"followup": followup, "check_action": check_action} if followup else {}))
        except EgressDenied as error:
            if seq > first_seq:
                on_reset('')
            return ChatResult('answer', str(error), stop_reason='file_egress_denied')
        except LLMCancelled as error:
            if seq > first_seq:
                on_reset("")
            # Prazo da chamada estourado: parar e avisar. Cair no Maestro seria uma segunda espera longa.
            self._log("WARN", "CHAT", str(error))
            return ChatResult("failed", str(error))
        except Exception as error:
            if seq > first_seq:
                on_reset("")
            if getattr(error, "status_code", None) == 401 or type(error).__name__ == "AuthenticationError":
                return ChatResult("failed", "O modelo configurado recusou a autenticação. Confira Modelos e chaves em Configurações.")
            if selection.get("mode") in ("api", "mcp"):
                self._log("WARN", "CHAT", f"Fonte escolhida indisponível ({type(error).__name__}).")
                return ChatResult("failed", "A fonte escolhida não conseguiu responder. Confira a conexão ou escolha outra fonte no chat.")
            self._log("WARN", "CHAT", f"Conversa indisponível ({type(error).__name__}); seguindo sem ela.")
            return None
        finally:
            self._emit_usage()
        if result.kind == "answer":
            emit_stream("final", result.text)
        elif seq > first_seq:
            on_reset("")
        used = sorted(set(result.tools_used) - {"executar_no_computador", "abrir_no_computador"})
        entry["subtasks"] = [{"agent": "CHAT", "task": "conversa" + (f" ({', '.join(used)})" if used else "")}]
        return result

    def _undo_files(self, entry: dict, turn: dict, dry_run: bool) -> None:
        """Desfaz os arquivos do último pedido: só o que o app fez e continua igual (core/undo_files)."""
        from core import undo_files
        denied = self._agent_refusal(["FILE"])
        if denied:
            entry["error"] = denied
            self._emit("error", {"msg": denied})
            return
        if dry_run:
            message, entry["success"] = "[SIM] Desfaria o que o último pedido fez.", True
        else:
            done, kept = undo_files.apply(self.session.undo)
            self.session.undo = []
            message, entry["success"] = undo_files.describe(done, kept), bool(done)
        entry["subtasks"] = [{"agent": "FILE", "task": "desfazer o último pedido"}]
        turn["kind"], turn["summary"] = "question", message
        self._emit("answer", {"msg": message, "run_id": self._tls.run_id})

    def _answer_without_running(self, res: dict, said: str, task: str, target, entry: dict, turn: dict,
                                ledger, task_id: str, dry_run: bool, from_voice: bool, chat_on: bool) -> bool:
        """Pedidos que se resolvem sem executar nada no computador: olhar a tela, cancelar sem tarefa, pergunta
        respondida pelo resolvedor, esclarecimento, desfazer, status das tarefas e pergunta sobre um arquivo que o
        assistente criou. True = respondido (o _run_inner encerra); False = segue para planejar e executar."""
        kind = res["kind"]
        if kind == "look":
            denied = self._agent_refusal(["DESKTOP"])
            if denied:
                self._emit("error", {"msg": denied})
                entry["error"] = denied
                return True
            # Camada de harness: o Vision so olha a tela e responde; nenhuma acao no computador
            self._emit("phase", {"phase": "maestro", "msg": "Olhando a tela..."})
            from core.screen_question import answer as look_answer
            seen = look_answer(said, getattr(self.engine, "vision", None))
            self._emit_usage()
            self._emit("answer", {"msg": seen["answer"], "observation": seen,
                                  "run_id": self._tls.run_id, "session_id": self.session.id})
            entry["subtasks"] = [{"agent": "VISION", "task": "olhar a tela e responder"}]
            turn["kind"] = "question"
            turn["summary"] = seen["answer"]
            entry["success"] = bool(seen["ok"])
            if not seen["ok"]:
                entry["error"] = "leitura da tela sem resposta"
            return True
        if kind == "cancel":
            self._emit("answer", {"msg": "Nada em execução para parar."})
            entry["success"] = True
            turn["recorded"] = True     # nao entra na conversa
            return True
        # Comentario/papo ("legal, ficou bom", "valeu") digitado tambem vai para a conversa: resposta natural,
        # com a conversa inteira, em vez de frase pronta. So responde (sem ferramentas de acao). Na voz, a
        # resposta curta do entendimento fica (latencia).
        chat_reply = chat_on and kind == "question" and (
            res.get("via") == "llm" or (res.get("via") in ("chat", "papo") and not from_voice))
        if kind == "question" and not chat_reply:
            self._emit("answer", {"msg": res["answer"], "run_id": self._tls.run_id})
            turn["summary"] = res["answer"]
            entry["success"] = True
            return True
        if kind == "clarify":
            self.session.set_pending(res["question"], task, target)
            self._emit("error", {"msg": res["question"], "kind": "clarification"})
            entry["error"] = "clarification_required"
            turn["recorded"] = True     # a resposta continua o pedido (pending)
            return True
        # "Como esta o site?" / "verificar o estado e informar o status": responde com o
        # registro de tarefas e nao executa nada (antes criava um projeto novo)
        from core.task_status import describe, is_status_question
        if res.get("via") != "pending" and (is_status_question(said) or is_status_question(task)):
            ans = describe(ledger, exclude=task_id)
            self._emit("answer", {"msg": ans})
            turn["kind"] = "question"
            turn["summary"] = ans
            entry["success"] = True
            return True

        # Pergunta sobre algo que o assistente CRIOU ("resume a planilha que voce gerou"):
        # le o arquivo e responde numa chamada (antes: piloto lendo a tela, 2 min e falha)
        from core import artifact_qa
        last = self.session.turns[-1] if self.session.turns else None
        just_created = bool(last and last.success and set(last.agents) & {"DATA", "CODE"})
        art = artifact_qa.wants_answer(task, getattr(self.session, "files", []), just_created,
                                       folder=getattr(self.session, "folder", None))
        if art and not dry_run:
            self._emit("phase", {"phase": "maestro", "msg": "Lendo o arquivo..."})
            try:
                if art not in getattr(self.session, "files", []):
                    from core.file_egress import track
                    track(art)       # arquivo da pessoa: um modelo de API so o recebe com autorização
                ans = artifact_qa.answer(task, art)
            except Exception as qa_err:
                ans = ""
                self._log("WARN", "MAESTRO", f"Leitura do arquivo falhou: {qa_err}")
            self._emit_usage()
            entry["subtasks"] = [{"agent": "READER", "task": f"ler {os.path.basename(art)}"}]
            turn["kind"] = "question"
            if ans:
                self._log("INFO", "MAESTRO", f"Respondido lendo {os.path.basename(art)}")
                self._emit("answer", {"msg": ans})
                turn["summary"] = ans
                entry["success"] = True
                return True
            # Ler a TELA nao resolve (a grade do Excel nao expoe os valores): avisa em vez de
            # cair no piloto, que gastava 30 s e falhava do mesmo jeito
            msg = (f"Abri o arquivo {os.path.basename(art)}, mas não consegui montar a resposta agora. "
                   "Quer que eu tente de novo?")
            self._emit("answer", {"msg": msg})
            turn["summary"] = msg
            entry["success"] = False
            entry["error"] = "leitura do arquivo sem resposta"
            return True
        return False
