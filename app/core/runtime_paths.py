"""Dados mutáveis da distribuição ficam na geração selecionada; checkout conserva seus caminhos."""
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess


# Perfil da pessoa antes do redirecionamento da instalação gerenciada ({} quando não há redirecionamento)
_PERSON_ENV: dict = {}


def person_popen() -> dict:
    """Argumentos extras para abrir um programa que a pessoa usa (navegador, editor, aplicativo).
    Na instalação gerenciada o processo do app tem o perfil redirecionado, e o programa aberto subiria com um
    perfil vazio, sem logins nem preferências. Fora dela não muda nada."""
    if not _PERSON_ENV:
        return {}
    env = {k: v for k, v in os.environ.items() if not k.startswith('CREATIVE_AIX_')}
    for name, value in _PERSON_ENV.items():
        env.pop(name, None)
        if value is not None:
            env[name] = value
    return {'env': env}


def open_as_person(target: str, program: str = 'explorer.exe') -> bool:
    """Na instalação gerenciada abre no perfil da pessoa e devolve True; fora dela devolve False e quem chamou
    segue com os.startfile/webbrowser. Endereços pedem o executável do navegador: o Explorer lê mal '&' e ','."""
    if not _PERSON_ENV:
        return False
    # os.startfile não aceita ambiente; o Explorer repassa arquivos ao shell, que já roda com o da pessoa
    subprocess.Popen([program, target], **person_popen())
    return True


def managed_root():
    value = os.environ.get('CREATIVE_AIX_DATA_DIR', '')
    release = os.environ.get('CREATIVE_AIX_RELEASE_ID', '')
    if not value and not release:
        return None
    if not value or not re.fullmatch('[a-f0-9]{64}', release):
        raise ValueError('Distribuição sem identidade e geração de dados válidas.')
    if value.replace('/', '\\').startswith('\\\\'):
        raise ValueError('Geração de dados deve ser local.')
    root = Path(value)
    if not root.is_absolute():
        raise ValueError('Geração de dados deve ter caminho absoluto.')
    for parent in (*reversed(root.parents), root):
        try:
            info = parent.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Geração de dados redirecionada.')
    if not root.is_dir():
        raise ValueError('Geração de dados ausente.')
    return root


def state_path(relative, legacy):
    root = managed_root()
    if root is None:
        return Path(legacy)
    relative = relative.replace('\\', '/')
    parts = PurePosixPath(relative).parts
    if not parts or PurePosixPath(relative).is_absolute() or any(p in ('.', '..') or ':' in p for p in parts):
        raise ValueError('Caminho interno de estado inválido.')
    target = root.joinpath(*parts)
    parent = root
    for part in parts:
        parent = parent / part
        try:
            info = parent.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Estado interno redirecionado.')
    return target


def configure_managed_environment():
    root = managed_root()
    if root is None:
        return False
    redirects = (('APPDATA', 'profile/roaming'), ('LOCALAPPDATA', 'profile/local'),
                 ('USERPROFILE', 'profile/home'), ('HOME', 'profile/home'))
    if not _PERSON_ENV:
        _PERSON_ENV.update({name: os.environ.get(name) for name, _ in redirects})
    for name, relative in redirects:
        folder = state_path(relative, root)
        folder.mkdir(parents=True, exist_ok=True)
        os.environ[name] = str(folder)
    os.environ['CREATIVE_AIX_LEARNED_PLANS'] = str(state_path('memory/learned_plans.json', root))
    os.environ['CREATIVE_AIX_ACTION_LOG'] = str(state_path('logs/actions.jsonl', root))
    work = state_path('work', root)
    work.mkdir(exist_ok=True)
    os.chdir(work)
    return True
