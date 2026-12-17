"""Configuração e diagnóstico MCP. Rotas antigas recusadas sem iniciar processos."""

import glob
import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Callable, Optional

APP = Path(__file__).resolve().parents[1]
REPO = APP.parent
TOOLS = ("claude", "codex")
NAMES = {"claude": "Claude Code", "codex": "Codex"}
DEFAULT_TIMEOUT_S = 600
MAX_TIMEOUT_S = 1800
DEFAULT_BUDGET_USD = 2.0
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".mypy_cache", ".pytest_cache"}
SNAPSHOT_LIMIT = 20000          # pasta maior que isso: nao comparamos arquivo a arquivo
TOOL_WORD = re.compile(r"\b(?:claude(?:\s+code)?|codex)\b", re.I)
def executable(tool, config=None):
    return []

def tool_in(text: str) -> Optional[str]:
    """'com o claude', 'pelo codex' -> claude | codex. None quando nao cita nenhum."""
    m = TOOL_WORD.search(text or "")
    if not m:
        return None
    return "claude" if m.group(0).lower().startswith("claude") else "codex"


# ── Pasta de trabalho ─────────────────────────────────────────────────────────

def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (ValueError, OSError):
        return False


def is_app_repo(folder: str) -> bool:
    """A pasta do proprio Creative AIx (ou algo dentro dela)."""
    try:
        return _inside(Path(folder), REPO)
    except (TypeError, ValueError):
        return False


def folder_error(folder) -> str:
    """Por que esta pasta nao serve ('' = serve). Mesma regra no validador e no motor."""
    if not isinstance(folder, str) or not folder.strip():
        return "Pasta do projeto ausente."
    if not os.path.isdir(folder):
        return f"Pasta do projeto nao existe: {folder}"
    if is_app_repo(folder):
        return "O agente externo nao trabalha na pasta do proprio Creative AIx (use o modo Desenvolvedor)."
    return ""


def snapshot(folder: str) -> Optional[dict]:
    """{caminho relativo: (tamanho, mtime)} dos arquivos da pasta, ou None se for grande demais."""
    out = {}
    root = Path(folder)
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            p = Path(base) / name
            try:
                st = p.stat()
            except OSError:
                continue
            out[p.relative_to(root).as_posix()] = (st.st_size, st.st_mtime_ns)
            if len(out) > SNAPSHOT_LIMIT:
                return None
    return out


def changed_files(before: Optional[dict], after: Optional[dict]) -> Optional[dict]:
    if before is None or after is None:
        return None
    return {"added": sorted(set(after) - set(before)),
            "removed": sorted(set(before) - set(after)),
            "modified": sorted(k for k in before if k in after and before[k] != after[k])}


# ── Comando e eventos ─────────────────────────────────────────────────────────

MCP_NAME = "creative_aix"


def mcp_server_argv() -> list:
    """Como iniciar o servidor MCP de leitura do app (mcp_server.py) com o mesmo Python do app."""
    import sys
    return [sys.executable.replace("\\", "/"), str(APP / "mcp_server.py").replace("\\", "/")]


def mcp_connection_templates() -> dict:
    """Configurações revisáveis; não lê nem altera configurações de aplicações externas."""
    command, *args = mcp_server_argv()
    name = 'creative_aix'
    entry = {'command': command, 'args': args}
    return {'name': 'Creative AIx', 'transport': 'stdio',
            'claude_desktop': {'mcpServers': {name: entry}},
            'chatgpt': {'status': 'requires_external_connection',
                        'accepted': ['authenticated_https_endpoint', 'secure_mcp_tunnel'],
                        'stdio_is_sufficient': False},
            'changes_external_config': False, 'contains_credentials': False,
            'diagnostic': 'core.coding_agents.mcp_selftest()'}
def run(tool: str, prompt: str, folder: str, *, on_progress: Optional[Callable[[str], None]] = None,
        should_stop: Optional[Callable[[], bool]] = None, timeout: Optional[float] = None,
        config=None) -> dict:
    return {"success": False, "result": "Agentes externos removidos."}


def status(cfg=None):
    return {"tools": []}

def mcp_selftest(timeout: float = 30) -> dict:
    """Confere o protocolo e consulta o catálogo real em perfil descartável, sem ler histórico."""
    import subprocess
    import tempfile
    from core.config import get_config
    from core.process_runner import child_environment
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "platform_capabilities", "arguments": {}}}]
    try:
        model = get_config().get_model("chat")
        preferences = {"models": {"fast": model, "strong": model}}
        prefix = model.partition(":")[0]
        from core.provider_registry import PRESETS, providers
        if ":" in model and prefix not in PRESETS:
            provider = providers().get(prefix)
            if provider is not None:
                preferences["custom_providers"] = {prefix: {
                    "label": provider.label, "base_url": provider.base_url,
                    "images": provider.capabilities.images, "structured": provider.capabilities.structured,
                    "tools": provider.capabilities.tools}}
        with tempfile.TemporaryDirectory(prefix="creative-aix-mcp-check-") as folder:
            root = Path(folder)
            settings = root / "desktop" / "settings.json"
            settings.parent.mkdir()
            settings.write_text(json.dumps(preferences), encoding="utf-8")
            env = child_environment()
            env.update(CREATIVE_AIX_DATA_DIR=str(root), CREATIVE_AIX_RELEASE_ID="0" * 64)
            for key in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME"):
                profile = root / key.lower()
                profile.mkdir()
                env[key] = str(profile)
            p = subprocess.run(mcp_server_argv(), input="".join(json.dumps(m) + "\n" for m in msgs), capture_output=True,
                               text=True, encoding="utf-8", timeout=timeout, cwd=str(APP), env=env,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        replies = [json.loads(line) for line in p.stdout.splitlines() if line.strip().startswith("{")]
        tools = next((r["result"]["tools"] for r in replies if r.get("id") == 2 and "result" in r), [])
        result = next((r.get("result", {}) for r in replies if r.get("id") == 3), {})
        content = result.get("content") or []
        data = json.loads(content[0]["text"]) if content and not result.get("isError", True) else {}
        ready = (p.returncode == 0 and bool(tools) and data.get("trust") == "data"
                 and data.get("model") == model and isinstance(data.get("capabilities"), list)
                 and bool(data["capabilities"]))
        return {"ok": ready, "tools": [t["name"] for t in tools], "capabilities_ok": ready}
    except Exception as exc:
        return {"ok": False, "tools": [], "capabilities_ok": False,
                "error": f"Diagnóstico MCP indisponível ({type(exc).__name__})."}


def use_mcp(cfg: dict) -> bool:
    """Servidor MCP de leitura ligado? Configuracoes do app (tela) vencem o config.yaml."""
    try:
        from core.user_settings import load
        mine = load().get("coding_mcp")
        if isinstance(mine, bool):
            return mine
    except Exception:
        pass
    return cfg.get("mcp", True) is not False
