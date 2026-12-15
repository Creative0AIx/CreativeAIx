"""Digest integral das fontes distribuídas; nunca inclui estado pessoal ou credenciais."""
import hashlib
from pathlib import Path


def source_digest(root=None):
    repo = Path(root) if root is not None else Path(__file__).resolve().parents[2]
    app = repo / "app"
    digest = hashlib.sha256()
    for base in ('agents', 'core', 'desktop', 'scripts', 'tests'):
        for path in sorted((app / base).rglob('*')):
            if path.is_file() and path.suffix in ('.py', '.ps1'):
                digest.update(path.relative_to(app).as_posix().encode())
                digest.update(path.read_bytes())
    # Somente fontes versionadas do pacote memory; nunca os estados locais dessa pasta.
    for relative in ('memory/__init__.py', 'memory/workflow_store.py'):
        path = app / relative
        digest.update(relative.encode())
        digest.update(path.read_bytes())
    for path in sorted((repo / 'scripts').glob('*.ps1')):
        digest.update(path.relative_to(repo).as_posix().encode())
        digest.update(path.read_bytes())
    for path in sorted((repo / 'ui' / 'src').rglob('*')):
        if path.is_file() and path.suffix in ('.ts', '.tsx', '.css'):
            digest.update(path.relative_to(repo).as_posix().encode())
            digest.update(path.read_bytes())
    for path in (repo / 'config.yaml', app / 'main.py', app / 'mcp_server.py', app / 'requirements.txt',
                 app / 'requirements-windows-py311.lock.txt', app / 'requirements-browser.txt', repo / 'scripts' / 'setup.ps1',
                 repo / '.github' / 'workflows' / 'ci.yml'):
        digest.update(path.read_bytes())
    vault = repo / 'vault'
    for base in ('00 Maestro', '05 Inbox', '10 Agentes', '20 Politicas', '30 Skills',
                 '30 Tarefas de referencia', '60 Aprendizados', '70 Dicionario', '90 Sistema'):
        for path in sorted((vault / base).rglob('*.md')):
            digest.update(path.relative_to(repo).as_posix().encode())
            digest.update(path.read_bytes())
    curation = repo / 'docs' / 'research' / 'vault-curation.json'
    if curation.exists():
        digest.update(curation.read_bytes())
    return digest.hexdigest()



_REVISION = None


def current_revision():
    """Versão que produziu uma execução: id da distribuição instalada ou digest das fontes (16 hex), em cache."""
    global _REVISION
    if _REVISION is None:
        import os
        release = os.environ.get('CREATIVE_AIX_RELEASE_ID', '')
        try:
            _REVISION = ('release-' + release[:16]) if release else source_digest()[:16]
        except OSError:
            _REVISION = ''
    return _REVISION
