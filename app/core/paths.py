"""
Resolucao de caminhos do usuario para a acao `open_path`.

Pastas conhecidas (Downloads, Documentos...) sao lidas do Windows
(SHGetKnownFolderPath), porque podem estar redirecionadas para o OneDrive
e `~/Documents` nem existir.
"""

from __future__ import annotations

import os
import re
import unicodedata
from typing import Optional

_KNOWN_GUIDS = {
    "Downloads": "{374DE290-123F-4565-9164-39C4925E467B}",
    "Documents": "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}",
    "Desktop": "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}",
    "Pictures": "{33E28130-4E1E-4676-835A-98395C3BC3BB}",
    "Videos": "{18989B1D-99B5-455B-841C-AB7C74E4DDFC}",
    "Music": "{4BD8D571-6D19-48D3-BE97-422220080E43}",
}
_ALIASES = {
    "downloads": "Downloads", "download": "Downloads",
    "documentos": "Documents", "documents": "Documents", "meus documentos": "Documents",
    "area de trabalho": "Desktop", "desktop": "Desktop",
    "imagens": "Pictures", "fotos": "Pictures", "pictures": "Pictures",
    "videos": "Videos", "musicas": "Music", "music": "Music",
    "pasta pessoal": "Home", "pasta do usuario": "Home",
}
# Abrir um desses com startfile EXECUTA o arquivo (ou instala/monta/roda codigo): open_path recusa.
EXECUTABLE_EXT = {".exe", ".bat", ".cmd", ".ps1", ".psm1", ".psd1", ".ps1xml", ".vbs", ".vbe", ".vb", ".js",
                  ".jse", ".wsf", ".wsh", ".ws", ".msi", ".msp", ".mst", ".scr", ".com", ".lnk", ".hta", ".reg",
                  ".pif", ".cpl", ".msc", ".jar", ".url", ".chm", ".inf", ".scf", ".gadget", ".application",
                  ".appref-ms", ".appx", ".appxbundle", ".msix", ".msixbundle", ".appinstaller",
                  ".settingcontent-ms", ".library-ms", ".search-ms", ".searchconnector-ms", ".diagcab",
                  ".iso", ".img", ".vhd", ".vhdx", ".sys", ".dll", ".ocx",
                  ".xll", ".wsc", ".sct", ".pyc", ".pyo",
                  # Sandbox com LogonCommand, conexão remota (envia credenciais), atalhos web e add-ins
                  ".wsb", ".rdp", ".website", ".xbap", ".vsto", ".psc1"}
# Scripts que o Windows EXECUTA com duplo clique quando o Python esta instalado. Abrir no editor e
# legitimo (open_in_editor); abrir pelo sistema (open_path / os.startfile) roda o script.
PYTHON_EXT = {".py", ".pyw", ".pyz", ".pyzw"}
OPEN_REFUSED_EXT = EXECUTABLE_EXT | PYTHON_EXT


_CITED_PATH = re.compile(r'"(?:[A-Za-z]:|~|%\w+%)[\\/][^"\r\n]*"'                        # entre aspas, com espaços
                         r'|[A-Za-z]:[\\/](?:[^\\/":\r\n]*[\\/])*[^\s"\\/]*'          # solto: espaço só antes de outra barra
                         r'|[\w.-]+(?:[\\/][\w.-]+)+')


def without_paths(text: str) -> str:
    """O pedido sem os caminhos citados; de cada um fica só a extensão. O nome de uma pasta não é ordem: "copia",
    "verificacao" e "zips" já foram lidos como copiar, verificar e compactar."""
    return _CITED_PATH.sub(lambda m: f" {os.path.splitext(m[0].strip(chr(34)))[1]} ", text or "")


def launch_extension(path: str) -> str:
    """Extensão que o Windows usa ao abrir o arquivo. O Win32 descarta ponto/espaço final e "::$DATA":
    "programa.exe." tinha extensão "." para o Python, passava pela lista e o sistema executava o .exe."""
    name = os.path.basename(os.path.realpath(path))
    name = name.split(":", 1)[0].rstrip(" .")
    return os.path.splitext(name)[1].lower()


def is_alternate_stream(path: str) -> bool:
    drive, rest = os.path.splitdrive(path or "")
    return ":" in rest


def is_network_path(path: str) -> bool:
    """Caminho de rede (\\\\servidor\\pasta, //servidor/pasta). So de TOCAR nele o Windows tenta
    autenticar no servidor e envia o hash da senha (NTLM): open_path recusa antes de qualquer acesso."""
    p = (path or "").strip().replace("/", "\\")
    return p.startswith("\\\\") or p.lower().startswith("file:")

_WIN_PATH = re.compile(r"([A-Za-z]:[\\/][^\"'<>|?*\n]*|%[A-Za-z_]+%[\\/]?[^\"'<>|?*\n]*|~[\\/][^\"'<>|?*\n]*)")


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def known_folder(key: str) -> str:
    """Caminho real de uma pasta conhecida ('Downloads', 'Documents'...)."""
    home = os.path.expanduser("~")
    if key == "Home":
        return home
    try:
        import ctypes
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("d1", wintypes.DWORD), ("d2", wintypes.WORD),
                        ("d3", wintypes.WORD), ("d4", ctypes.c_ubyte * 8)]
        guid = GUID()
        ctypes.oledll.ole32.CLSIDFromString(_KNOWN_GUIDS[key], ctypes.byref(guid))
        out = ctypes.c_wchar_p()
        ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(out))
        path = out.value
        ctypes.windll.ole32.CoTaskMemFree(out)
        if path:
            return path
    except Exception:
        pass
    return os.path.join(home, key)


def extract_path(text: str) -> Optional[str]:
    """Caminho citado no pedido: explicito (C:\\..., %VAR%, ~/) ou pasta conhecida
    (com subpasta opcional: 'pasta projetos dentro de documentos')."""
    t = re.sub(r"\bhttps?://[^\s]+", " ", text or "", flags=re.I)
    m = _WIN_PATH.search(t)
    if m:
        return m.group(1).strip().rstrip(".,;")
    n = _norm(t)
    for alias in sorted(_ALIASES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", n):
            base = known_folder(_ALIASES[alias])
            sub = re.search(rf"pasta\s+([\w\-. ]{{2,40}}?)\s+(?:dentro\s+)?(?:de|da|do|em|na|no)\s+(?:minha\s+|meus\s+)?{re.escape(alias)}\b", n)
            if sub and sub.group(1).strip() not in _ALIASES:
                return os.path.join(base, sub.group(1).strip())
            return base
    return None


# Palavras que comecam a CONTINUACAO da frase depois de um caminho ("C:\x\proj no navegador", "C:\x\proj e
# depois abre"). So elas podem ser cortadas do fim do caminho citado; qualquer outra coisa ("(2)", "Final", "v2")
# pode ser parte do nome da pasta, e cortar faria cair numa pasta vizinha (incidente de 2026-11-17: "Nova pasta (2)"
# virou "Nova pasta" e o app abriu outro site).
_CONTINUATION = frozenset({
    "no", "na", "nos", "nas", "num", "numa", "e", "com", "pelo", "pela", "para", "pra", "usando", "via", "em",
    "depois", "que", "a", "o", "as", "os", "do", "da", "dos", "das", "de", "dentro", "agora", "por", "ai", "aí",
    "quando", "se", "mas", "ou", "ele", "ela", "isso", "lá", "la", "aqui", "abre", "abra", "abrir", "rode", "roda",
    "execute", "mostre", "mostra", "crie", "faça", "faca", "pode", "mesma", "mesmo", "novamente", "denovo",
})


_GERUND = re.compile(r"\w{2,}(?:ando|endo|indo)")


def _clean_tail(text: str) -> str:
    """Tira pontuacao de fim de frase; o ')' so sai se estiver sobrando (o de "(2)" e parte do nome)."""
    t = text.strip().strip("\"'“”").rstrip(".,;:!?")
    while t.endswith(")") and t.count(")") > t.count("("):
        t = t[:-1].rstrip(".,;:!?")
    return t


_NAME_PARTS = frozenset({"de", "da", "do", "das", "dos", "dentro"})            # ficam no nome: "Fotos de Viagem"
_RESUMES = (_CONTINUATION - _NAME_PARTS) | {"um", "uma", "uns", "umas"}


def unquoted_path(rest: str) -> str:
    """Nome inteiro de um caminho escrito sem aspas, onde a pessoa quer criar ou gravar: "…\\site teste claude" não
    vira "…\\site". O que existe no disco vence; senão o nome acaba onde a frase retoma ("…\\site e abre")."""
    words = re.split(r"\.(?=\s|$)", rest.strip(), maxsplit=1)[0].split(" ")
    separators = max((i for i, word in enumerate(words) if "\\" in word or "/" in word), default=0)
    resumes = next((i for i in range(separators + 1, len(words)) if words[i] in _RESUMES or _GERUND.fullmatch(words[i])),
                   len(words))
    for end in range(len(words), separators, -1):
        follower = words[end] if end < len(words) else ""
        candidate = _clean_tail(" ".join(words[:end]))
        if (not follower or follower in _RESUMES | _NAME_PARTS) and os.path.exists(candidate):
            return candidate
    return _clean_tail(" ".join(words[:resumes]))


def split_cited(cited: str) -> tuple:
    """(caminho que existe, palavras da frase que vieram grudadas depois dele)."""
    found, words = existing_prefix(cited, reading=True), (cited or "").split(" ")
    for i in range(len(words), 0, -1):
        if found and resolve_path(_clean_tail(" ".join(words[:i]))) == found:
            return found, words[i:]
    return None, []


def existing_prefix(cited: str, *, reading: bool = False) -> Optional[str]:
    """O caminho citado que existe no disco. O texto citado pode seguir a frase depois do caminho; so palavras de
    continuacao sao cortadas do fim. None = o caminho citado nao existe (quem chama pergunta, nunca troca de
    pasta por conta propria).

    reading (so para LER): tambem aceita a frase que segue em minusculas ("...\\obra aparece a palavra x"),
    desde que nada ao lado tenha um nome maior comecando igual. Abrir, mover e gravar seguem estritos."""
    words = (cited or "").split(" ")
    for i in range(len(words), 0, -1):
        follower = _clean_tail(words[i]) if i < len(words) else ""
        sentence = i < len(words) and follower.lower() not in _CONTINUATION
        # "…\fotos separando por tipo": um gerúndio em minúsculas é a frase seguindo; nome vizinho maior ainda barra
        if sentence and not ((reading or _GERUND.fullmatch(follower)) and follower[:1].islower()):
            continue                  # o corte aqui deixaria um pedaco do nome de fora
        candidate = resolve_path(_clean_tail(" ".join(words[:i])))
        if candidate and os.path.exists(candidate) and not (sentence and _could_be_longer(candidate)):
            return candidate
    return None


_DRIVE_START = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]")


def other_cited(text: str) -> list:
    """Do segundo caminho em diante, os que existem: "move X para Y" e "o que mudou de X pro Y" citam dois lugares, e
    só o primeiro entrava no escopo."""
    text = text or ""
    starts = [m.start() for m in _DRIVE_START.finditer(text)]
    pieces = [re.split(r'["\n“”]', text[a:b])[0] for a, b in zip(starts[1:], [*starts[2:], len(text)])]
    return [found for found in (existing_prefix(piece, reading=True) for piece in pieces) if found]


def _could_be_longer(path: str) -> bool:
    """Ha ao lado um nome que comeca com este e um espaco (a frase pode ser parte dele)? Raiz de disco conta."""
    parent, name = os.path.split(path.rstrip("\\/"))
    if not name:
        return True
    try:
        with os.scandir(parent or ".") as entries:
            return any(entry.name.lower().startswith(name.lower() + " ") for entry in entries)
    except OSError:
        return True


def resolve_path(raw: str) -> str:
    """Normaliza: tira aspas, expande %VAR% e ~, traduz pasta conhecida."""
    p = (raw or "").strip().strip("\"'")
    if not p:
        return ""
    if _norm(p) in _ALIASES:
        return known_folder(_ALIASES[_norm(p)])
    p = os.path.expanduser(os.path.expandvars(p))
    return os.path.normpath(p)


# O que pode vir antes e depois de um nome de pasta conhecida para ele ser a pasta. "GitHub Desktop", "Docker
# Desktop" ou "Google Fotos" têm a palavra no meio do nome de um programa e não são pasta.
_BEFORE_FOLDER = frozenset({"", "o", "a", "os", "as", "meu", "meus", "minha", "minhas", "na", "no", "nas", "nos",
                            "da", "do", "das", "dos", "em", "para", "pra", "de", "dentro", "ate", "ai"})
_AFTER_FOLDER = frozenset({"", "e", "no", "na", "do", "da", "de", "em", "com", "para", "pra", "por", "agora", "ai",
                           "aqui", "entao", "depois", "como", "chamado", "chamada", "que", "recentes", "hoje", "dentro"})
_FOLDER_VERB = re.compile(r"(?:abr|mostr|acess|entr)\w*|ir|vai|va|ver|veja")


def names_known_folder(n: str, only: str = "") -> bool:
    """O texto usa uma pasta conhecida como pasta? `only`: só esse nome."""
    n = _norm(n)
    for alias in [_norm(only)] if only else sorted(_ALIASES, key=len, reverse=True):
        for found in re.finditer(rf"\b{re.escape(alias)}\b", n):
            before, after = n[:found.start()].split(), n[found.end():].split()
            previous = before[-1] if before else ""
            if before and re.search(r"\b(?:pasta|diretorio)(?: (?:de|do|da|dos|das))?$", " ".join(before)):
                return True
            if previous not in _BEFORE_FOLDER and not _FOLDER_VERB.fullmatch(previous):
                continue
            if previous in ("de", "do", "da") and len(before) > 1 and before[-2] in ("app", "aplicativo", "programa"):
                continue
            following = after[0].strip(".,;:!?") if after else ""
            if following in _AFTER_FOLDER:
                return True
    return False


# Entre "abra" e o caminho escrito só cabem estas palavras; qualquer outra é o que a pessoa quer saber ou fazer
_JUST_OPEN = _BEFORE_FOLDER | frozenset(
    "abra abre abrir abri mostra mostre mostrar acesse acessa acessar entre entra entrar va vai ir me mim pode voce por "
    "favor agora esse essa este esta pasta diretorio caminho explorador arquivo arquivos conteudo documento projeto "
    "planilha foto fotos imagem video site pagina windows que esta fica quero queria preciso eu la dela nela".split())


def is_open_folder_request(task: str) -> bool:
    """'abra a pasta downloads', 'abrir C:\\projetos', 'mostre meus documentos'."""
    n = _norm(task)
    if not re.search(r"\b(abr\w*|mostr\w*|acess\w*|v[aá] para|ir para|entr\w*)\b", n):
        return False
    if re.search(r"\b(organiz|apag|exclu|delet|remov|mov|copi|renome|compact|duplicad|procur|encontr|busc"
                 r"|cri|escrev|digit|salv|cole|envi|mand|list|cont)", n):
        return False
    if re.search(r"https?://|www\.|\b(site|google|gmail|youtube|navegador|pesquis|baix)", n):
        return False
    written = _WIN_PATH.search(task)
    if written and set(re.findall(r"\w+", _norm(task[:written.start()]))[1:]) - _JUST_OPEN:
        return False                  # "me mostra o total por vendedor do C:\\x\\vendas.csv" não é abrir o arquivo
    if written and set(re.findall(r"\w+", _norm(" ".join(split_cited(written.group(1))[1])))) - _JUST_OPEN - _CONTINUATION:
        return False                  # "abre o arquivo C:\\x\\a.py, acha o erro e corrige" também não
    return bool(extract_path(task)) and bool(re.search(r"\b(pasta|diretorio|caminho|explorador|[a-z]:[\\/])", n)
                                              or names_known_folder(n))
