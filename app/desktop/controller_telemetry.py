"""Telemetria do Controller (separada de desktop/controller.py): log estruturado, uso e custo do modelo por
execução e o andamento enquanto o modelo escreve."""
from __future__ import annotations

import sys
from datetime import datetime
from typing import Any, Dict, Optional


def _keep_locally(payload: dict) -> None:
    """A tela diz que "o detalhe técnico ficou no registro local": aqui ele fica (logs/app.log), sem segredos.
    Antes o traceback só ia para a tela e sumia ao fechar o app."""
    from core.chat_tools import mask_secrets
    trace = str((payload.get("extra") or {}).get("trace") or "")
    try:
        print(mask_secrets(f"{payload['ts']} [ERRO] {payload['agent']}: {payload['msg']}\n{trace}").rstrip(),
              file=sys.stderr, flush=True)
    except (OSError, ValueError, AttributeError):    # sem console e sem arquivo: não derruba a tarefa
        pass


class TelemetryMixin:
    """Log, custo e andamento; usa self._emit, self.state e self._ai_client."""

    # Rotulo do andamento enquanto o modelo escreve (tarefas longas)
    _PROGRESS_LABEL = {
        "MAESTRO": "Planejando", "CODE": "Escrevendo o código", "DATA": "Montando a planilha",
        "WEB": "Planejando a navegação", "DESKTOP": "Planejando os passos", "FILE": "Organizando",
        "APP_PILOT": "Operando o app", "VISION": "Lendo a tela", "NARRATOR": "Escrevendo o relatório",
        "READER": "Lendo o arquivo",
    }

    def _on_llm_progress(self, agent: str, stage: str, chars: int) -> None:
        """Mostra o modelo trabalhando ("Montando a planilha · 2.400 caracteres") em vez de
        um texto parado por 30-70 s. So durante uma tarefa (a resposta final e a voz rodam
        fora dela e nao podem reabrir o estado de execucao)."""
        label = self._PROGRESS_LABEL.get((agent or "").upper())
        if not label or not self.state.get("running"):
            return
        # Em plano por etapas o contador acompanha a etapa; sozinho ele zerava a cada lote e escondia o quanto faltava
        step_agent, step = getattr(self, "_plan_step", ("", ""))
        if step_agent == agent.upper():
            label = step
        if stage == "thinking" or not chars:
            msg = f"{label} · pensando"
        else:
            msg = f"{label} · {chars:,} caracteres".replace(",", ".")
        self._emit("phase", {"phase": "agent", "msg": msg, "progress": True})

    def _planning_progress(self, agent: str, message: str) -> None:
        """Etapa de um plano longo ("Escrevendo os arquivos 4-6 de 12"): mostra na tela e conta como avanço."""
        self._touch()
        self._log("INFO", agent, message)
        self._plan_step = (agent.upper(), message)
        self._emit("phase", {"phase": "agent", "msg": message, "progress": True})

    def _log(self, level: str, agent: str, msg: str,
             extra: Optional[Dict[str, Any]] = None) -> None:
        """Helper para emitir logs estruturados."""
        payload = {
            "ts": datetime.now().isoformat(timespec="milliseconds"),
            "level": level,
            "agent": agent,
            "msg": msg,
        }
        if extra:
            payload["extra"] = extra
        self._emit("log", payload)
        if level == "ERROR":
            _keep_locally(payload)

    def _emit_usage(self) -> None:
        """Emite o uso DESTA execução, identificado pelo run_id.

        Os totais do AIClient são do processo inteiro: a tela subtraía o último total visto e, até o próximo
        evento, o que o pedido anterior (resposta em segundo plano) gastou aparecia como deste."""
        from core.usage_meter import current
        meter = current()
        if meter is None:
            return
        with meter.lock:
            used = meter.merge({})
        self._emit("api_usage", {
            "run_id": getattr(self._tls, "run_id", None),
            "calls": used["api_calls"],
            "tokens_est": used["tokens_est"],
            "input_tokens": used["input_tokens"],
            "output_tokens": used["output_tokens"],
            "cache_read_tokens": used["cache_read_tokens"],
            "cost_usd": round(used["cost_usd"], 5),
            "unknown_cost_calls": used["unknown_cost_calls"],
            "by_model": used["by_model"],
        })

    @staticmethod
    def _metrics_delta(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
        """
        Uso de UMA execucao. O AIClient acumula desde a abertura do app;
        gravar o acumulado no historico fazia o total somar custos repetidos.
        """
        def d(key):
            return after.get(key, 0) - before.get(key, 0)

        by_agent = {}
        for agent, cur in after.get("calls_by_agent", {}).items():
            prev = before.get("calls_by_agent", {}).get(agent, {})
            calls = cur["calls"] - prev.get("calls", 0)
            if calls:
                by_agent[agent] = {
                    "calls": calls,
                    "cost_usd": round(cur["cost_usd"] - prev.get("cost_usd", 0.0), 6),
                    "ms": cur.get("ms", 0) - prev.get("ms", 0),
                }
        by_model = {}
        for model, cur in after.get("calls_by_model", {}).items():
            prev = before.get("calls_by_model", {}).get(model, {})
            calls = cur["calls"] - prev.get("calls", 0)
            if calls:
                by_model[model] = {
                    "calls": calls,
                    "in_tokens": cur.get("in_tokens", 0) - prev.get("in_tokens", 0),
                    "out_tokens": cur.get("out_tokens", 0) - prev.get("out_tokens", 0),
                    "cost_usd": round(cur["cost_usd"] - prev.get("cost_usd", 0.0), 6),
                    "ms": cur.get("ms", 0) - prev.get("ms", 0),
                }
        return {
            "api_calls": d("total_calls"),
            "tokens_est": (d("total_input_tokens") + d("total_output_tokens")
                           + d("total_cache_read_tokens") + d("total_cache_write_tokens")),
            "input_tokens": d("total_input_tokens"),
            "output_tokens": d("total_output_tokens"),
            "cache_read_tokens": d("total_cache_read_tokens"),
            "cache_write_tokens": d("total_cache_write_tokens"),
            "cost_usd": round(d("total_cost_usd"), 6),
            "unknown_cost_calls": d("unknown_cost_calls"),
            "cost_known": d("unknown_cost_calls") == 0,
            "llm_ms": d("total_llm_ms"),
            "by_agent": by_agent,
            "by_model": by_model,
            "truncated": d("truncated"),
        }
