"""Depois de agir, a conversa confere o resultado e continua (core/action_result.py).

Só vale para pedido digitado no app que a própria conversa mandou executar. Voz e MCP já devolvem o resultado a quem
conversa; atalhos determinísticos não chamam modelo. Não há segundo executor: cada ação seguinte é uma execução
normal, com as mesmas políticas e aprovações, na mesma thread e no mesmo pedido. A tela fica ocupada até o fim.
"""
from __future__ import annotations

from typing import Optional

from desktop.event_bus import bus


class FollowMixin:
    def _follow_next(self):
        """ChatResult "act" da próxima ação desta mensagem (None na primeira)."""
        chain = getattr(self._tls, "chain", None)
        return chain.get("next") if chain else None

    def _follow_enabled(self) -> bool:
        from core.user_settings import load
        return load().get("follow_through", True) is True

    def _follow_after_leg(self, run, entry: dict, turn: dict, said: str, reply_target: tuple, *,
                          chat_result, executed: bool) -> bool:
        """Chamado ao fim de cada ação, antes da resposta. True = a conversa ainda vai falar sobre este pedido:
        a execução não responde nem libera o app agora."""
        from core import action_result
        chain = getattr(self._tls, "chain", None)
        planner = getattr(self._tls, "planner", None)        # plano de API ou MCP: falhou, ele corrige uma vez
        if planner and chain is None:
            if not executed or run.dry_run or planner["repaired"] or entry.get("success") or not self._alive():
                return False
        elif chain is None:
            if chat_result is None or not executed or getattr(self._tls, "source", None) != "text" \
                    or run.dry_run or not self._follow_enabled():
                return False
        result = action_result.build(
            run.contract.original, {**entry, "artifact_delivery_summary":
                                    entry.get("artifact_delivery_summary") or turn.get("say")},
            run.evidence, denied=getattr(self, "_denied_run", None) == self._tls.run_id)
        asked = bool(chat_result is not None and chat_result.follow)
        if chain is None:
            if planner and not result["pode_repetir"]:      # com efeito feito ou desconhecido, não refaz sozinho
                return False
            if not planner and not action_result.should_follow(result, asked=asked, leg=1):
                return False
            session_id, recorded = reply_target
            chain = self._tls.chain = {"said": said, "session_id": session_id or self.session.id,
                                       "recorded": recorded, "results": [], "external": False, "first": entry.get("id"),
                                       "planner": planner}
            follow = True
        else:
            self._follow_artifacts(chain, entry)
            follow = not chain.get("planner") and executed \
                and action_result.should_follow(result, asked=asked, leg=len(chain["results"]) + 1)
        result["artefato"] = any(str(s.get("agent", "")).upper() in ("CODE", "DATA")
                                 for s in entry.get("subtasks") or [] if isinstance(s, dict))
        chain["results"].append(result)
        chain["external"] = chain["external"] or action_result.external_content(run.evidence)
        chain.update(entry=entry, follow=follow, executed=executed, next=None)
        return True

    def _follow_artifacts(self, chain: dict, entry: dict) -> None:
        """O que as ações seguintes criaram fica no mesmo turno da conversa ("coloque o relatório nela")."""
        recorded, new = chain.get("recorded"), entry.get("artifacts") or {}
        if recorded is None or not new:
            return
        with self._session_lock:
            if self.session.id != chain["session_id"]:
                return
            merged = dict(recorded.artifacts or {})
            for key, value in new.items():
                if isinstance(value, list):
                    old = merged.get(key) or []
                    merged[key] = old + [item for item in value if item not in old]
                elif value:
                    merged[key] = value
            recorded.artifacts = merged
            recorded.success = entry.get("success")

    def _follow_step(self, budget) -> Optional[str]:
        """Entre uma ação e outra: a conversa lê o resultado. Devolve o próximo pedido de ação ou None (encerrado).
        Falha aqui nunca apaga o que a ação fez: a pessoa recebe o resultado sem o comentário do modelo."""
        chain = getattr(self._tls, "chain", None)
        if chain is None or not chain.get("results"):
            return None
        try:
            return self._follow_decide(chain, budget)
        except Exception as error:
            from core import action_result
            self._log("WARN", "CHAT", f"Não consegui conferir o resultado ({type(error).__name__}).")
            self._follow_reply(chain, action_result.fallback_text(chain["results"][-1]))
            return None

    def _follow_decide(self, chain: dict, budget) -> Optional[str]:
        from core import action_result
        result = chain["results"][-1]
        if not self._alive():
            return None
        if not chain["follow"]:
            # Negado, cancelado ou parado antes de executar: a tela já mostra o motivo; sem outra chamada a modelo
            if chain["executed"] and result["estado"] != "cancelado":
                done = (chain.get("planner") or {}).get("done")
                self._follow_reply(chain, done if done and result["estado"] in ("verificado", "executado")
                                   else action_result.fallback_text(result))
            elif chain.get("recorded") is not None:
                self._store_reply(chain["session_id"], chain["recorded"], action_result.fallback_text(result))
            return None
        if chain.get("planner"):
            return self._repair_plan(chain, result, budget)
        self._emit("phase", {"phase": "follow_up", "msg": "Conferindo o resultado...", "run_id": self._tls.run_id})
        answer = self._follow_ask(chain, result, budget)
        if not self._alive() or (answer is not None and answer.kind == "cancelled"):
            self._emit("cancelled", {"msg": "Cancelado."})
            return None
        if answer is not None and answer.kind == "act":
            task = answer.task
            if chain["external"] and not self._wait_effect(
                    "A ação anterior leu páginas ou arquivos. Continuar com este pedido? " + task, False):
                self._follow_reply(chain, "Parei antes do próximo passo: " + task)
                return None
            chain["next"] = answer
            self._log("INFO", "CHAT", f"Próxima ação: {task[:160]}")
            return task
        if answer is not None and answer.stop_reason == "file_egress_denied":
            # A recusa protege o conteúdo; não pode apagar o relato do que o app fez e conferiu no computador
            text = (action_result.fallback_text(result)
                    + " Não enviei o conteúdo dos arquivos ao provedor, então a conferência foi só local.")
        elif answer is not None and answer.kind == "answer" and answer.text.strip():
            text = answer.text.strip()
        else:
            text = action_result.fallback_text(result)
        note = str(chain["entry"].get("effects_note") or "")
        self._follow_reply(chain, f"{text} {note}".strip() if note and note not in text else text)
        return None

    def _repair_plan(self, chain: dict, result: dict, budget) -> Optional[str]:
        """A execução de um plano de API/MCP falhou: o mesmo planejador recebe o erro e manda o plano corrigido."""
        from agents.chat_agent import ChatResult
        from core import action_result
        from core.ai_client import block_models
        from core.lab_budget import budget_scope
        planner = chain["planner"]
        planner["repaired"] = True
        block_models(False)
        self._emit("phase", {"phase": "follow_up", "msg": "Não deu certo; pedindo a correção...",
                             "run_id": self._tls.run_id})
        with budget_scope(budget):
            plan = self._remote_plan(planner["task"], chain["entry"], {}, failure=action_result.to_text(result))
        if plan and self._alive():
            chain["next"] = ChatResult("act", task=planner["task"], plan=plan)
            chain["follow"] = False
            return planner["task"]
        if plan != {}:                       # {} = o planejador já respondeu à pessoa
            self._follow_reply(chain, action_result.fallback_text(result))
        return None

    def _follow_ask(self, chain: dict, result: dict, budget):
        from core import action_result
        from core.compute_policy import scope as compute_scope
        from core.file_egress import scope as file_egress_scope
        from core.lab_budget import budget_scope
        from core.usage_meter import metering
        done = chain["results"]
        with file_egress_scope(self.session, lambda question: self._wait_effect(question, False)), \
                budget_scope(budget), compute_scope(chain["said"]), metering() as usage:
            answer = self._run_chat(chain["said"], chain["said"], {}, followup=action_result.to_text(result),
                                    allow_actions=len(done) < action_result.MAX_ACTIONS,
                                    check_action=lambda wanted: action_result.repeat_error(wanted, done))
        self._record_reply_usage(chain["entry"], usage)
        return answer

    def _follow_partial(self, chain: dict, text: str) -> str:
        """Só parte do pedido original saiu: o cartão, o Histórico e a conversa dizem "Incompleto"."""
        from core import action_result
        if not action_result.reduced_delivery(chain["results"]):
            return text
        entry = chain["entry"]
        warning = "Entreguei só parte do pedido original: a primeira tentativa falhou e continuei com um escopo menor."
        entry.update(result_state="parcial", error=warning)
        try:
            from desktop import history_store
            history_store.append(entry)
            self._emit("history_changed", {"entry": entry})
        except Exception as error:
            self._log("WARN", "CHAT", f"Não gravei o estado incompleto ({type(error).__name__}).")
        if chain.get("recorded") is not None:
            chain["recorded"].success = False
        return f"{warning}\n\n{text}"

    def _follow_reply(self, chain: dict, text: str) -> None:
        success = chain["results"][-1]["estado"] in ("verificado", "executado")
        partial = self._follow_partial(chain, text)
        success, text = success and partial == text, partial
        self._emit("answer", {"msg": text, "run_id": self._tls.run_id})
        bus.emit("assistant_message", {"said": chain["said"], "text": text, "speak": False, "success": success,
                                       "run_id": self._tls.run_id, "session_id": chain["session_id"],
                                       "source": "follow_up"})
        if chain.get("recorded") is not None:
            self._store_reply(chain["session_id"], chain["recorded"], text)
        bus.emit("conversations_changed", {"id": chain["session_id"]})
