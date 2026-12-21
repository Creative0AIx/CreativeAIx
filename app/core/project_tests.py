"""Opt-in local Linux container for flat Python unittest projects.

No host mounts, implicit downloads or host interpreter fallback. Exit status
is a report from untrusted code, never an independent correctness proof.
"""
import hashlib
import json
from pathlib import Path
import re
import secrets
import subprocess
import tempfile

DOCKER = Path(r"C:\Program Files\Docker\Docker\resources\bin\docker.exe")
HOST = "npipe:////./pipe/docker_engine"
DRIVER = """
import sys,json,pathlib,unittest,os
for name,text in json.load(sys.stdin).items():
    with open(name,'x',encoding='utf8',newline='') as f:
        f.write(text)
sys.path.insert(0,os.getcwd())
suite=unittest.defaultTestLoader.discover('.',pattern='test*.py')
result=unittest.TextTestRunner().run(suite)
sys.exit(2 if not result.testsRun else 0 if result.wasSuccessful() and not result.skipped else 1)
"""


def required(task):
    if re.search(r"\b(?:não|nao|sem|evite|nunca)\b[^.;\n]{0,80}\b(?:rod\w*|execut\w*)\b", task, re.I):
        return False
    return bool(re.search(r"\b(?:rode|execute|rodar|executar)\s+(?:os\s+)?(?:testes|unittest)\b", task, re.I))


def _cleanup_container(cli, name, opts):
    """Confirm removal of precisely the container created by this invocation."""
    try:
        result = subprocess.run(cli + ["rm", "-f", name], timeout=5,
                                **{**opts, "stderr": subprocess.PIPE})
        if result.returncode == 0:
            return True
        detail = result.stderr if isinstance(result.stderr, bytes) else b""
        return detail.lower().strip().endswith(b"no such container: " + name.encode("ascii"))
    except (OSError, subprocess.SubprocessError):
        return False


def run_tests(manifest, image, authorize, cancelled):
    from core.artifact_builder import validate_project
    files = validate_project(manifest)["files"]
    source = {f["path"]: f["content"] for f in files if f["path"].endswith(".py")}
    if (any(not f["path"].endswith((".py", ".md")) for f in files)
            or len({f["path"].casefold() for f in files}) != len(files)
            or not any(n.startswith("test") for n in source)
            or any(not re.fullmatch(r"[a-zA-Z_]\w*\.py", n) for n in source)):
        return "unsupported"
    if not isinstance(image, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image) or not DOCKER.is_file():
        return "unavailable"
    payload = json.dumps(source, ensure_ascii=False, sort_keys=True).encode()
    digest = hashlib.sha256(payload).hexdigest()
    if cancelled() or authorize(f"Executar unittest em contêiner local sem rede? {len(source)} arquivos Python, "
                               f"versão {digest[:16]}, imagem {image[:23]}.") is not True:
        return "denied"
    if cancelled():
        return "cancelled"
    name = "aix-test-" + secrets.token_hex(16)
    with tempfile.TemporaryDirectory() as config:
        cli = [str(DOCKER), "--host", HOST, "--config", config]
        cmd = cli + ["run", "--pull=never", "--rm", "--name", name, "--network=none",
                     "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=65534:65534",
                     "--pids-limit=32", "--memory=256m", "--memory-swap=256m", "--cpus=1", "--log-driver=none",
                     "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=8m,mode=1777", "-w", "/tmp",
                     "--entrypoint=python", "-i", image, "-I", "-B", "-c", DRIVER]
        opts = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    env={"SystemRoot":r"C:\Windows"}, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            with tempfile.TemporaryFile() as stream:
                stream.write(payload)
                stream.seek(0)
                proc = subprocess.Popen(cmd, stdin=stream, **opts)
            with proc:
                try:
                    for _ in range(60):
                        if cancelled():
                            return "cancelled"
                        try:
                            proc.wait(timeout=.5)
                            status = {0:"reported_pass", 1:"reported_failure", 2:"empty"}.get(proc.returncode, "error")
                            if status == "error" and not _cleanup_container(cli, name, opts):
                                return "cleanup_unknown"
                            return status
                        except subprocess.TimeoutExpired:
                            continue
                    return "timeout"
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        if not _cleanup_container(cli, name, opts):
                            return "cleanup_unknown"
        except (OSError, subprocess.SubprocessError):
            return "error"


MESSAGES = {
    "unavailable":"Testes não executados. Faltam Docker local ou imagem autorizada por SHA-256.",
    "unsupported":"Testes não executados. Este executor exige módulos Python e testes unittest na raiz.",
    "denied":"Execução dos testes não autorizada.",
    "cancelled":"Execução cancelada.",
    "timeout":"O limite de tempo foi atingido.",
    "cleanup_unknown":"Não consegui confirmar o encerramento do contêiner.",
    "reported_pass":"O processo de testes retornou sucesso. Isso não comprova a correção do programa.",
    "reported_failure":"O processo de testes retornou falha ou testes ignorados.",
    "empty":"Nenhum teste executado.",
    "error":"Falha no executor isolado. Resultado dos testes desconhecido.",
}
