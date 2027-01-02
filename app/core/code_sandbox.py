"""Roda um programa Python numa CÓPIA da pasta do pedido e devolve o que ele imprimiu e o que mudou.

Sem isto o agente escrevia código sem nunca ver se funciona. Rodar direto na pasta, com o acesso da pessoa, era o risco
que mantinha a execução desligada. Aqui:
- o processo tem nível de integridade baixo: o próprio Windows recusa qualquer gravação fora da cópia;
- core/sandbox_guard barra rede, outros programas e a leitura de arquivos da pessoa fora da cópia. Essa parte é do
  Python, não do sistema: segura engano de programa, não um programa feito para escapar dela;
- o processo morre no fim do tempo, com o app, ou ao passar do limite de memória.
Nada volta para a pasta sozinho: quem chama recebe os arquivos mudados e decide (com desfazer).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAX_FILES = 2000
MAX_BYTES = 100 * 1024 ** 2
MAX_CHANGED_BYTES = 20 * 1024 ** 2
TIMEOUT_S = 30
SKIP = {".git", ".venv", "venv", "env", "node_modules", "__pycache__", ".ai_versions", ".idea", ".vscode"}
_LOW = "S-1-16-4096"
_NO_WRITE_UP, _INHERIT, _LABEL_INFORMATION, _INTEGRITY = 1, 3, 0x10, 0x20


class SandboxError(Exception):
    """O programa não chegou a rodar; a frase diz por quê."""


def _low_label(path: str) -> None:
    """A cópia aceita gravação do processo de integridade baixa; o resto do disco não."""
    import win32security as security
    acl = security.ACL()
    acl.AddMandatoryAce(security.ACL_REVISION_DS, _INHERIT, _NO_WRITE_UP, security.ConvertStringSidToSid(_LOW))
    security.SetNamedSecurityInfo(path, security.SE_FILE_OBJECT, _LABEL_INFORMATION, None, None, None, acl)


def _lower(process) -> None:
    import win32con
    import win32security as security
    token = security.OpenProcessToken(int(process._handle), win32con.TOKEN_ADJUST_DEFAULT | win32con.TOKEN_QUERY)
    security.SetTokenInformation(token, security.TokenIntegrityLevel, (security.ConvertStringSidToSid(_LOW), _INTEGRITY))


def _copy(folder: str, work: str) -> None:
    from core.chat_tools import _SECRET_FILE
    from core.file_tools import _is_link
    files = size = 0
    for root, folders, names in os.walk(folder):
        folders[:] = [d for d in folders if d.lower() not in SKIP and not _is_link(os.path.join(root, d))]
        target = os.path.join(work, os.path.relpath(root, folder))
        os.makedirs(target, exist_ok=True)
        for name in names:
            source = os.path.join(root, name)
            if _is_link(source) or _SECRET_FILE.match(name):          # chave e senha não entram na cópia
                continue
            files, size = files + 1, size + os.path.getsize(source)
            if files > MAX_FILES or size > MAX_BYTES:
                raise SandboxError("A pasta é grande demais para eu copiar e rodar um programa nela; escolha uma subpasta.")
            shutil.copyfile(source, os.path.join(target, name))
            when = os.stat(source)                                    # "parado há mais de um ano" depende da data de verdade
            os.utime(os.path.join(target, name), ns=(when.st_atime_ns, when.st_mtime_ns))


def _spellings(path: str) -> list:
    """O mesmo caminho como aparece num código: com \\, com / e com \\\\."""
    plain = os.path.normpath(path)
    return [plain.replace("\\", "\\\\"), plain, plain.replace("\\", "/")]


def _swap(text: str, old: str, new: str) -> str:
    for before, after in zip(_spellings(old), _spellings(new)):
        text = text.replace(before, after)
    return text


def _snapshot(work: str) -> dict:
    """{caminho relativo: conteúdo}, para saber depois o que o programa mudou."""
    return {os.path.relpath(p, work).replace("\\", "/"): p.read_bytes()
            for p in Path(work).rglob("*") if p.is_file()}


def run(folder: str, *, code: str = "", script: str = "", args=(), should_stop=None, timeout: float = TIMEOUT_S) -> dict:
    """-> {"ok", "output", "changed": {relativo: bytes}, "removed": [relativo]}. Informe `code` ou `script` da pasta."""
    if os.name != "nt":
        raise SandboxError("A execução isolada só existe no Windows.")
    from core.process_runner import _attach_job, _Output, child_environment
    stop = should_stop or (lambda: False)
    base = os.path.realpath(tempfile.mkdtemp(prefix="creative-aix-roda-"))
    work, process, job = os.path.join(base, "pasta"), None, None
    try:
        os.makedirs(work)
        _low_label(work)
        _copy(folder, work)
        if code:
            script = "_passo.py"
            Path(work, script).write_text(code, encoding="utf-8")
        target = os.path.realpath(os.path.join(work, script))
        if not target.startswith(work + os.sep) or not os.path.isfile(target):
            raise SandboxError(f"Não encontrei o programa {script} nessa pasta.")
        # Caminho completo escrito no código aponta para a pasta da pessoa; na cópia, vale o mesmo lugar dela
        moved = {}
        for path in Path(work).rglob("*.py"):
            text = path.read_bytes().decode("utf-8", errors="replace")
            swapped = _swap(text, folder, work)
            if swapped != text:
                moved[path.relative_to(work).as_posix()] = path.read_bytes()
                path.write_text(swapped, encoding="utf-8", newline="")
        before = _snapshot(work)
        temporary = os.path.join(work, ".tmp")
        os.makedirs(temporary)
        environment = {**child_environment(), "TEMP": temporary, "TMP": temporary}
        process = subprocess.Popen(
            [sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__).with_name("sandbox_guard.py")), work, script,
             *[_swap(str(a), folder, work) for a in args]],
            cwd=work, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW | 0x4)          # 0x4: parado até baixar a integridade
        _lower(process)
        output = _Output(process.stdout)
        job = _attach_job(process, max_processes=4)
        deadline, note = time.monotonic() + timeout, ""
        while process.poll() is None:
            if stop():
                note = "[parado a pedido]"
            elif time.monotonic() > deadline:
                note = f"[passou de {timeout:.0f} s e foi parado]"
            elif output.overflow.is_set():
                note = "[imprimiu demais e foi parado]"
            if note:
                break
            time.sleep(0.02)
        job.Close()                                                    # encerra também o que ele deixou rodando
        job = None
        process.wait(timeout=10)
        text = _swap(output.finish(), work, folder)
        shutil.rmtree(temporary, ignore_errors=True)
        after = _snapshot(work)
        for scratch in ("_passo.py",) if code else ():
            before.pop(scratch, None)
            after.pop(scratch, None)
        changed = {name: data for name, data in after.items() if before.get(name) != data}
        if sum(map(len, changed.values())) > MAX_CHANGED_BYTES:
            raise SandboxError("O programa gerou arquivos demais; nada foi trazido para a pasta.")
        inside = work.encode("utf-8")
        for name, data in changed.items():                             # o caminho da cópia não vaza para o resultado
            if inside in data or inside.replace(b"\\", b"/") in data:
                changed[name] = _swap(data.decode("utf-8", errors="surrogateescape"), work, folder).encode(
                    "utf-8", errors="surrogateescape")
        return {"ok": process.returncode == 0 and not note, "output": (text.strip() + ("\n" + note if note else "")).strip(),
                "changed": changed, "removed": sorted(set(before) - set(after))}
    except SandboxError:
        raise
    except Exception as error:
        raise SandboxError(f"Não consegui preparar a execução isolada ({type(error).__name__}).") from error
    finally:
        if job is not None:
            job.Close()
        if process is not None and process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        shutil.rmtree(base, ignore_errors=True)
