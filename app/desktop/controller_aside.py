"""Falar enquanto uma tarefa roda: parar, saber o andamento ou conversar. Nada aqui age no computador nem usa a vaga
de execução: a tarefa em andamento segue como está."""

from __future__ import annotations

import threading

from desktop.event_bus import bus

_BUSY_NOTE = ("Há outra tarefa em execução agora: \"{task}\". Você só pode responder e consultar. Se o pedido for uma "
              "ação, diga que ela pode pedir quando a tarefa terminar, ou dizer \"para\" para interromper.")
_LATER = "Não consigo responder isso enquanto a tarefa roda. Pergunte de novo quando ela terminar."
_SOON = "Já respondo; a tarefa continua rodando."          # o modelo local é um só: a resposta pode levar um minuto
_NOT_NOW = ("Não executei: estou no meio de outra tarefa. Peça de novo quando ela terminar, ou diga \"para\" para "
            "interromper.")


class AsideMixin:
    _aside_busy = False

    def _aside(self, said: str, source: str) -> bool:
        """True = a fala foi tratada. False = vale a resposta de sempre (já existe uma execução)."""
        from core.followup import is_cancel
        from core.task_status import describe, is_status_question
        if source not in ("text", "voice"):
            return False
        if is_cancel(said):
            self.force_stop()
            self._say_aside(said, "Parando a tarefa.")
            return True
        if source != "text" or self._cancel_event.is_set():
            return False
        if is_status_question(said):
            self._say_aside(said, describe())
            return True
        if not self._chat_enabled(False, False) or self._aside_busy:
            self._say_aside(said, _LATER)          # um erro aqui marcaria a tarefa em andamento como falha na tela
            return True
        self._aside_busy = True
        bus.emit("side_reply", {"said": said, "text": _SOON, "pending": True, "session_id": self.session.id})
        threading.Thread(target=self._chat_aside, args=(said, str(self.state.get("task") or "")),
                         name="creative-aix-aside", daemon=True).start()
        return True

    def _say_aside(self, said: str, text: str) -> None:
        turn = self.session.add_turn(said, said, "question", ["CHAT"], True, text[:400])
        turn.reply = text
        bus.emit("side_reply", {"said": said, "text": text, "session_id": self.session.id})

    def _chat_aside(self, said: str, running: str) -> None:
        from core.file_egress import scope as file_egress_scope
        from core.memory_types import access_scope
        from core.usage_meter import metering
        text = _LATER
        try:
            from core.ai_client import local_brain
            from core.local_helper import orders
            from core.user_settings import load
            selection = load().get("chat_response", {"mode": "platform"})
            if local_brain() and orders(said):   # o modelo pequeno, avisado de que não podia agir, inventava atalhos
                text = _NOT_NOW
            elif selection["mode"] != "mcp":               # a fonte escolhida pela pessoa nunca é trocada por outra
                from agents.chat_agent import ChatAgent
                from core.agent_profiles import model_of
                agent = ChatAgent(client=self._ai_client, config=self._config)
                agent.model = model_of(getattr(self.session, "agent_id", "")) or (
                    selection["model"] if selection["mode"] == "api" else self._config.get_model("chat"))
                allow = self._config.get("memory.allow_personal_retrieval", False) is True
                # Permissão para enviar arquivo ou Diário usa a mesma janela da tarefa: aqui fica negada
                with metering(), access_scope(self.session.id, allow_personal=allow), \
                        file_egress_scope(self.session, lambda _question: False):
                    result = agent.respond(said, self.session, allow_actions=False,
                                           note=_BUSY_NOTE.format(task=running))
                if result.kind == "answer" and result.text:
                    text = result.text
        except Exception as error:                          # a conversa paralela nunca derruba a tarefa
            self._log("WARN", "CHAT", f"Conversa durante a tarefa indisponível ({type(error).__name__}).")
        finally:
            self._aside_busy = False
        self._say_aside(said, text)
