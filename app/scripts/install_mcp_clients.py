"""Liga o Creative AIx como servidor MCP nos clientes locais (Claude Desktop, Claude Code, Codex).

    python app/scripts/install_mcp_clients.py                 # só mostra o que seria configurado
    python app/scripts/install_mcp_clients.py --write claude-desktop,codex
    python app/scripts/install_mcp_clients.py --remove claude-desktop,codex

O cliente inicia `mcp_server.py --gateway` (stdio). As ferramentas de leitura funcionam sempre; as da plataforma
precisam do app aberto com mcp.gateway ligado, e toda mudança pede aprovação numa janela do app.
--write e --remove guardam uma cópia (.bak) do arquivo do cliente antes de mudar. Claude Code: o script mostra o
comando `claude mcp add`, que é o jeito suportado de registrar no Claude Code.
Nenhuma chave, token ou segredo é gravado nos arquivos dos clientes.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys

NAME = "creative-aix"
REPO = Path(__file__).resolve().parents[2]
SERVER = REPO / "app" / "mcp_server.py"
TOOL_TIMEOUT_S = 300                 # aprovação no app (até 120 s) + espera opcional da tarefa (até 100 s)


def python_exe() -> Path:
    venv = REPO / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return venv if venv.exists() else Path(sys.executable)


def claude_desktop_configs() -> list[Path]:
    """Instalação comum e a da Microsoft Store (pasta virtualizada do pacote)."""
    found = []
    appdata, local = os.environ.get("APPDATA"), os.environ.get("LOCALAPPDATA")
    if appdata:
        found.append(Path(appdata) / "Claude" / "claude_desktop_config.json")
    if local:
        packages = Path(local) / "Packages"
        if packages.is_dir():
            for package in packages.glob("Claude_*"):
                found.append(package / "LocalCache" / "Roaming" / "Claude" / "claude_desktop_config.json")
    return [path for path in found if path.parent.is_dir()] or found[:1]


def codex_config() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"


def entry() -> dict:
    return {"command": str(python_exe()), "args": [str(SERVER), "--gateway"]}


def codex_block() -> str:
    command = json.dumps(str(python_exe()))
    args = json.dumps([str(SERVER), "--gateway"])
    return (f"\n[mcp_servers.{NAME}]\ncommand = {command}\nargs = {args}\n"
            f"startup_timeout_sec = 30\ntool_timeout_sec = {TOOL_TIMEOUT_S}\n")


def _backup(path: Path) -> None:
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".bak"))


def write_claude_desktop(path: Path, remove: bool = False) -> str:
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8") or "{}")
        except ValueError:
            return f"{path}: JSON inválido; nada foi mudado (corrija o arquivo e rode de novo)."
    if not isinstance(data, dict):
        return f"{path}: formato inesperado; nada foi mudado."
    servers = data.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        return f"{path}: mcpServers inesperado; nada foi mudado."
    if remove:
        if servers.pop(NAME, None) is None:
            return f"{path}: {NAME} não estava configurado."
    else:
        servers[NAME] = entry()
    _backup(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return f"{path}: {'removido' if remove else 'configurado'} (reinicie o Claude Desktop)."


def write_codex(path: Path, remove: bool = False) -> str:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    header = f"[mcp_servers.{NAME}]"
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if line.strip() == header), None)
    if start is not None:                     # tira o bloco antigo (até a próxima tabela)
        end = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
        lines = lines[:start] + lines[end:]
    elif remove:
        return f"{path}: {NAME} não estava configurado."
    body = "".join(lines).rstrip("\n")
    body = (body + "\n" if body else "") + ("" if remove else codex_block())
    _backup(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return f"{path}: {'removido' if remove else 'configurado'} (abra uma sessão nova do Codex)."


def claude_code_command() -> str:
    return f'claude mcp add --scope user {NAME} -- "{python_exe()}" "{SERVER}" --gateway'


def _claude_code_config() -> Path:
    return Path.home() / ".claude.json"


def local_status() -> list[dict]:
    """Se cada cliente desta máquina já tem o creative-aix (só nomes, nada do conteúdo dos arquivos)."""
    def has_server(path: Path) -> bool:
        try:
            data = json.loads(path.read_text(encoding="utf-8") or "{}")
        except (OSError, ValueError):
            return False
        return isinstance(data, dict) and isinstance(data.get("mcpServers"), dict) and NAME in data["mcpServers"]
    desktop = [path for path in claude_desktop_configs() if path.parent.exists()]
    try:
        codex = f"[mcp_servers.{NAME}]" in codex_config().read_text(encoding="utf-8")
    except OSError:
        codex = False
    return [{"client": "claude-desktop", "name": "Claude Desktop", "installed": bool(desktop),
             "connected": any(has_server(path) for path in desktop), "how": "Reinicie o Claude Desktop depois de ligar."},
            {"client": "claude-code", "name": "Claude Code", "installed": True,
             "connected": has_server(_claude_code_config()), "how": claude_code_command()},
            {"client": "codex", "name": "Codex", "installed": codex_config().parent.exists(),
             "connected": codex, "how": "Abra uma sessão nova do Codex depois de ligar."}]


def apply(client: str, remove: bool = False) -> str:
    """Liga/desliga um cliente; Claude Code pelo comando oficial (claude mcp add/remove)."""
    if client == "claude-desktop":
        paths = [path for path in claude_desktop_configs() if path.parent.exists()]
        if not paths:
            raise ValueError("Claude Desktop não encontrado nesta máquina.")
        return " ".join(write_claude_desktop(path, remove=remove) for path in paths)
    if client == "codex":
        return write_codex(codex_config(), remove=remove)
    if client == "claude-code":
        import subprocess
        from core.coding_agents import executable
        exe = executable("claude")
        if not exe:
            raise ValueError("Claude Code não está instalado.")
        args = ["mcp", "remove", "--scope", "user", NAME] if remove else \
            ["mcp", "add", "--scope", "user", NAME, "--", str(python_exe()), str(SERVER), "--gateway"]
        done = subprocess.run([*exe, *args], capture_output=True, text=True, timeout=60,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if done.returncode != 0:
            raise ValueError("Claude Code recusou: " + (done.stderr or done.stdout or "sem detalhe").strip()[:300])
        return f"Claude Code: {'removido' if remove else 'configurado'} (abra uma sessão nova)."
    raise ValueError("Cliente desconhecido.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", default="", help="clientes separados por vírgula: claude-desktop, codex")
    group.add_argument("--remove", default="", help="clientes separados por vírgula: claude-desktop, codex")
    options = parser.parse_args(argv)
    chosen = {name.strip() for name in (options.write or options.remove).split(",") if name.strip()}
    unknown = chosen - {"claude-desktop", "codex"}
    if unknown:
        parser.error("cliente desconhecido: " + ", ".join(sorted(unknown)))
    if not SERVER.exists():
        print(f"Servidor MCP não encontrado em {SERVER}.")
        return 1
    if not chosen:
        print("Claude Desktop (" + ", ".join(map(str, claude_desktop_configs())) + "):")
        print(json.dumps({"mcpServers": {NAME: entry()}}, ensure_ascii=False, indent=2))
        print(f"\nCodex ({codex_config()}):{codex_block()}")
        print("Claude Code (terminal):\n  " + claude_code_command())
        print("\nPara gravar: --write claude-desktop,codex")
        return 0
    remove = bool(options.remove)
    if "claude-desktop" in chosen:
        for path in claude_desktop_configs():
            print(write_claude_desktop(path, remove))
    if "codex" in chosen:
        print(write_codex(codex_config(), remove))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
