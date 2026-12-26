"""O modo "Agentes da plataforma" depende do Ollama. Se ele está fechado, o app liga o serviço (sem janela e sem
nada do ambiente com cara de segredo); se não der, diz à pessoa o que falta."""
import logging
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import httpx

URL = "http://127.0.0.1:11434"
START_WAIT_S = 90.0            # a primeira subida depois de muito tempo parado passou de 50 s; as seguintes, 7 s
RETRY_S = 60.0                 # não sobe de novo a cada chamada quando acabou de falhar
_lock = threading.Lock()
_failed_at = None


def installed_models() -> list[str] | None:
    """Modelos instalados; None = o serviço não respondeu."""
    try:
        with httpx.Client(timeout=1.0, trust_env=False) as client:
            rows = client.get(URL + "/api/tags").raise_for_status().json()["models"]
        return [str(row.get("name", "")) for row in rows]
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        return None


def _listening() -> bool:
    """A porta já tem dono: o serviço está subindo (ou ocupado), então é só esperar, sem abrir outro."""
    try:
        with httpx.Client(timeout=1.0, trust_env=False) as client:
            client.get(URL + "/api/version")
    except (httpx.ConnectError, httpx.ConnectTimeout):
        # No Windows a recusa de uma porta vazia leva ~2 s: com limite de 1 s ela chega como tempo esgotado, o app
        # concluía que o serviço "estava subindo" e nunca o ligava
        return False
    except httpx.HTTPError:
        return True
    return True


def _executable() -> str | None:
    base = os.environ.get("LOCALAPPDATA", "")
    path = Path(base) / "Programs" / "Ollama" / "ollama.exe"
    return str(path) if base and path.is_file() else shutil.which("ollama")


def _environment() -> dict:
    from core.process_runner import child_environment
    extra = {k: v for k, v in os.environ.items() if k.upper().startswith(("OLLAMA_", "CUDA_"))}
    return {**child_environment(), **extra}


def ensure(wait: float = START_WAIT_S) -> bool:
    """True = o serviço responde (já respondia, ou acabou de ser ligado aqui)."""
    global _failed_at
    if installed_models() is not None:
        return True
    with _lock:
        if installed_models() is not None:
            return True
        if _failed_at is not None and time.monotonic() - _failed_at < RETRY_S:
            return False
        starting = _listening()
        program = None if starting else _executable()
        if program:
            try:
                subprocess.Popen([program, "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, env=_environment(),
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                starting = True
                logging.getLogger(__name__).info("Ligando o serviço do Ollama")
            except OSError as error:
                logging.getLogger(__name__).warning("Ollama não abriu (%s)", type(error).__name__)
        deadline = time.monotonic() + wait
        while starting and time.monotonic() < deadline:
            if installed_models() is not None:
                return True
            time.sleep(0.5)
        _failed_at = time.monotonic()
        return False


def warm() -> None:
    """Ao abrir o app, liga o serviço em segundo plano para o primeiro pedido não esperar a subida."""
    from core.config import get_config
    if str(get_config().get("chat.platform_model", "") or "").startswith("ollama:"):
        threading.Thread(target=ensure, name="ollama", daemon=True).start()


def load(model: str) -> None:
    """A pessoa começou a escrever: o modelo carrega enquanto ela termina (a carga fria leva perto de 30 s). Não
    prende a placa de quem não vai pedir nada; já carregado, o Ollama responde na hora."""
    tag = model.removeprefix("ollama:")
    if tag == model or not tag or not ensure():
        return
    from core.model_provider import OllamaProvider          # o mesmo contexto dos agentes, senão carrega de novo
    try:
        with httpx.Client(timeout=START_WAIT_S, trust_env=False) as client:
            client.post(URL + "/api/generate", json={"model": tag, "options": {"num_ctx": OllamaProvider.CONTEXT_TOKENS}})
    except httpx.HTTPError as error:
        logging.getLogger(__name__).info("Modelo local não carregou antes da hora (%s)", type(error).__name__)


def problem(model: str) -> str:
    """"" = o serviço responde e o modelo está instalado; senão, o que a pessoa precisa fazer."""
    tag = model.removeprefix("ollama:")
    if not tag:
        return ""
    names = installed_models()
    if names is None:
        return ("O Ollama, que roda o modelo local, está fechado e não consegui ligá-lo. "
                "Abra o Ollama (ou instale por ollama.com) e peça de novo.")
    if tag not in names:
        return f"O modelo local {tag} não está instalado. No terminal, rode: ollama pull {tag}"
    return ""
