"""Agentes persistentes criados no AI Research Lab.

Cada agente é um arquivo JSON versionado em memory/agents: identidade, visual, objetivo, instruções, ferramentas,
modelo da conversa, pastas autorizadas e memória própria (compartilhada só por escolha da pessoa). O perfil só
RESTRINGE o que o app já permite: as ferramentas são um subconjunto dos agentes do app, e políticas e confirmações
continuam as mesmas. Uma conversa cujo agente sumiu ou está ilegível não ganha
ferramenta nenhuma. Arquivo inválido ou de versão mais nova nunca é sobrescrito nem apagado.

Limite: a restrição vale para o que o app executa. Não é isolamento de disco. Pastas autorizadas são o único lugar
onde o agente lê na conversa e mexe com a ferramenta Arquivos, e ele não precisa que a pessoa repita o caminho;
Código, Desktop e Web não são limitados por pasta.
"""

from __future__ import annotations

import json
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Optional

from core.atomic_io import replace_file
from core.runtime_paths import state_path

VERSION = 1
AGENTS_DIR = state_path("memory/agents", Path(__file__).resolve().parents[1] / "memory" / "agents")
TOOLS = ("FILE", "DATA", "CODE", "WEB", "DESKTOP", "BRAIN")          # BRAIN: consultar as notas da pessoa
TOOL_LABELS = {"FILE": "Arquivos", "DATA": "Dados", "CODE": "Código", "WEB": "Web", "DESKTOP": "Desktop",
               "BRAIN": "Cérebro", "EXTCODE": "Claude / Codex"}
# Visual: os mascotes 3D do app (os mesmos de ui/src/lib/agentCustomization.ts) ou um montado peça por peça.
# CLASSICO, PROGRAMADOR, SURFISTA e LEITOR saíram da escolha, mas seguem válidos em perfis já salvos.
ICONS = tuple(f"art:{a}" for a in ("MAESTRO", "FILE", "CODE", "DATA", "DESKTOP", "WEB", "DESIGNER", "DETETIVE",
                                   "CLASSICO", "PROGRAMADOR", "SURFISTA", "LEITOR"))
# A esfera e as silhuetas que existiam antes: quem tinha uma fica com o mascote mais simples (o resto do perfil não muda)
_OLD_ICONS = tuple(f"form:{f}" for f in ("orb", "blob", "squircle", "capsule", "prism", "hex", "drop"))
PLAIN = "mod:vinil.azul.nenhum.preto.nenhum.marrom.nenhuma.sorriso.nenhum.nenhum.clara.nenhum.nenhum.seixo.natural"
# Mascote montável: peças em palavras curtas (o mesmo formato de ui/src/lib/mascot.ts; de 10 no antigo a 15 hoje)
_MODULAR = re.compile(r"mod:[a-z]{2,12}(\.[a-z]{2,12}){9,14}")


def _icon(icon):
    return PLAIN if icon in _OLD_ICONS else icon


def _valid_icon(icon) -> bool:
    return icon in ICONS or (isinstance(icon, str) and bool(_MODULAR.fullmatch(icon)))


COLORS = ("auto", "crimson", "wine", "coral", "orange", "copper", "earth", "sand", "amber", "gold", "lemon",
          "olive", "lime", "emerald", "forest", "mint", "teal", "aqua", "sky", "cobalt", "navy", "indigo", "violet",
          "lilac", "magenta", "pink", "rose", "pearl", "slate", "graphite")
_HEX = re.compile(r"#[0-9a-f]{6}")


def _color(value):
    """Cor como fica salva: nome da paleta ou "#rrggbb" minúsculo; None quando não é uma cor."""
    if value in COLORS:
        return value
    value = value.strip().lower() if isinstance(value, str) else ""
    return value if _HEX.fullmatch(value) else None
AGENTS_MAX = 50
INSTRUCTIONS_MAX = 2000
MEMORY_MAX = 50
MEMORY_CHARS = 300
FOLDERS_MAX = 8
SHARES_MAX = 5

_ID = re.compile(r"[a-f0-9]{12}")
_lock = threading.RLock()


def _text(value, label: str, low: int, high: int, *, multiline: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{label} inválido")
    value = value.strip() if multiline else " ".join(value.split())
    if not low <= len(value) <= high:
        raise ValueError(f"{label} precisa ter de {low} a {high} caracteres")
    return value


def _fields(data: dict) -> dict:
    """Os campos que a pessoa edita, validados. Nada além disto entra no perfil."""
    icon, color = _icon(data.get("icon")), _color(data.get("color"))
    if not _valid_icon(icon):
        raise ValueError("escolha um ícone da lista")
    if color is None:
        raise ValueError("escolha uma cor da lista ou um código no formato #rrggbb")
    tools = data.get("tools")
    if not isinstance(tools, list) or any(t not in TOOLS for t in tools):
        raise ValueError("ferramenta desconhecida")
    model = data.get("model") or ""
    if not isinstance(model, str) or len(model) > 120:
        raise ValueError("modelo inválido")
    folders, shares = data.get("folders") or [], data.get("shares") or []
    if not isinstance(folders, list) or len(folders) > FOLDERS_MAX \
            or any(not isinstance(f, str) or not f.strip() or len(f) > 260 for f in folders):
        raise ValueError(f"informe no máximo {FOLDERS_MAX} pastas")
    if not isinstance(shares, list) or len(shares) > SHARES_MAX \
            or any(not isinstance(s, str) or not _ID.fullmatch(s) for s in shares):
        raise ValueError(f"compartilhe a memória de no máximo {SHARES_MAX} agentes")
    return {"model": model.strip(), "folders": list(dict.fromkeys(f.strip() for f in folders)),
            "shares": list(dict.fromkeys(shares)),
            "name": _text(data.get("name"), "nome", 3, 40),
            "goal": _text(data.get("goal"), "objetivo", 10, 200),
            "instructions": _text(data.get("instructions", ""), "instruções", 0, INSTRUCTIONS_MAX, multiline=True),
            "icon": icon, "color": color, "tools": [t for t in TOOLS if t in tools]}


def _folder(raw: str) -> str:
    """Pasta que a pessoa pode autorizar: local, existente, sem atalhos e fora de áreas protegidas."""
    from core.chat_tools import ReadScope, ToolError
    from core.paths import is_network_path
    path = Path(raw)
    if is_network_path(raw) or not path.is_absolute() or not path.is_dir():
        raise ValueError(f"pasta não encontrada neste computador: {raw}")
    if path.resolve() == Path(path.resolve().anchor):
        raise ValueError("escolha uma pasta, não o disco inteiro")
    try:
        return str(ReadScope([path.resolve()]).check(raw, want="dir"))
    except ToolError as exc:
        raise ValueError(f"essa pasta não pode ser autorizada: {exc}") from None


def _memory_text(value) -> str:
    from core.chat_tools import mask_secrets
    value = _text(value, "memória", 1, MEMORY_CHARS, multiline=True)
    if mask_secrets(value) != value:
        raise ValueError("isso parece conter uma chave ou senha; não guardo na memória")
    return value


def _read(path: Path) -> Optional[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("version") != VERSION or data.get("id") != path.stem or not _ID.fullmatch(path.stem):
            return None
        memory = data.get("memory")
        if not isinstance(memory, list) or any(
                not isinstance(m, dict) or not isinstance(m.get("id"), str) or not isinstance(m.get("text"), str)
                for m in memory):
            return None
        return {**_fields(data), "version": VERSION, "id": path.stem, "memory": memory,
                "created": float(data.get("created") or 0), "updated": float(data.get("updated") or 0)}
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def _write(agent: dict) -> dict:
    AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    path = AGENTS_DIR / f"{agent['id']}.json"
    tmp = path.with_name(f"{path.stem}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        tmp.write_text(json.dumps(agent, ensure_ascii=False, indent=1), encoding="utf-8")
        replace_file(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return agent


def list_agents() -> tuple[list[dict], int]:
    """(agentes válidos por data de criação, quantos arquivos não puderam ser lidos)."""
    if not AGENTS_DIR.is_dir():
        return [], 0
    rows = [_read(path) for path in AGENTS_DIR.glob("*.json")]
    return sorted((r for r in rows if r), key=lambda r: (r["created"], r["id"])), sum(r is None for r in rows)


def get(agent_id: str) -> Optional[dict]:
    if not isinstance(agent_id, str) or not _ID.fullmatch(agent_id):
        return None
    path = AGENTS_DIR / f"{agent_id}.json"
    return _read(path) if path.is_file() else None


def _need(agent_id: str) -> dict:
    agent = get(agent_id)
    if agent is None:
        raise ValueError("agente não encontrado")
    return agent


def save(data: dict) -> dict:
    """Cria (sem id) ou atualiza. A memória e a data de criação nunca vêm de quem edita o perfil."""
    if not isinstance(data, dict):
        raise ValueError("pedido inválido")
    fields = _fields(data)
    if fields["model"]:
        from core.provider_registry import valid_model
        if not valid_model(fields["model"]):
            raise ValueError("modelo desconhecido")
    fields["folders"] = [_folder(f) for f in fields["folders"]]
    with _lock:
        if any(s == data.get("id") or get(s) is None for s in fields["shares"]):
            raise ValueError("só dá para compartilhar a memória de outro agente existente")
        if data.get("id"):
            current = _need(data["id"])
        else:
            if len(list_agents()[0]) >= AGENTS_MAX:
                raise ValueError(f"limite de {AGENTS_MAX} agentes")
            current = {"version": VERSION, "id": uuid.uuid4().hex[:12], "memory": [], "created": time.time()}
        return _write({**current, **fields, "updated": time.time()})


def delete(agent_id: str) -> None:
    """Move para memory/agents/_excluidos (recuperável). As conversas dele continuam salvas, sem ferramentas."""
    with _lock:
        _need(agent_id)
        trash = AGENTS_DIR / "_excluidos"
        trash.mkdir(parents=True, exist_ok=True)
        replace_file(AGENTS_DIR / f"{agent_id}.json", trash / f"{agent_id}.json")


def _same(text: str) -> str:
    return " ".join(text.casefold().split()).rstrip(" .;!")


def memory_change(agent_id: str, op: str, memory_id: str = "", text: str = "") -> dict:
    with _lock:
        agent = _need(agent_id)
        items = list(agent["memory"])
        if op in ("add", "edit") and any(_same(m["text"]) == _same(_memory_text(text)) and m["id"] != memory_id
                                         for m in items):
            raise ValueError("essa lembrança já está na memória deste agente")
        if op == "add":
            if len(items) >= MEMORY_MAX:
                raise ValueError(f"a memória deste agente está cheia ({MEMORY_MAX} itens)")
            items.append({"id": uuid.uuid4().hex[:8], "text": _memory_text(text), "created": time.time()})
        elif op in ("edit", "remove"):
            index = next((i for i, m in enumerate(items) if m["id"] == memory_id), None)
            if index is None:
                raise ValueError("lembrança não encontrada")
            if op == "edit":
                items[index] = {**items[index], "text": _memory_text(text)}
            else:
                del items[index]
        else:
            raise ValueError("ação de memória inválida")
        return _write({**agent, "memory": items, "updated": time.time()})


# ── O que a conversa do agente pode e o que ela sabe ──────────────────────────────────────────
def allowed_tools(agent_id: str) -> Optional[frozenset]:
    """None = conversa comum (sem restrição). Agente sumido ou ilegível = nenhuma ferramenta."""
    if not agent_id:
        return None
    agent = get(agent_id)
    return frozenset(agent["tools"]) if agent else frozenset()


def folders_of(agent_id: str) -> Optional[tuple[str, ...]]:
    """None = sem restrição de pasta. Agente sumido, ou pastas que não existem mais = nenhuma pasta."""
    if not agent_id:
        return None
    agent = get(agent_id)
    if agent is None:
        return ()
    if not agent["folders"]:
        return None
    return tuple(f for f in agent["folders"] if Path(f).is_dir())


def model_of(agent_id: str) -> str:
    agent = get(agent_id) if agent_id else None
    return agent["model"] if agent else ""


def status(agent: dict) -> dict:
    """Se o agente pode trabalhar agora, pelo que o app consegue conferir sem chamar ninguém."""
    problems = []
    if agent.get("model"):
        from core.provider_registry import configured, provider_of, valid_model
        if not valid_model(agent["model"]) or not configured(provider_of(agent["model"])):
            problems.append("o modelo escolhido está sem chave ou não existe mais")
    missing = [f for f in agent.get("folders") or [] if not Path(f).is_dir()]
    if missing:
        problems.append("pasta não encontrada: " + "; ".join(missing))
    if any(get(s) is None for s in agent.get("shares") or []):
        problems.append("um agente com memória compartilhada não existe mais")
    return {"state": "atencao" if problems else "pronto", "problems": problems}


def refusal(agent_id: str, needed) -> str:
    """'' se o plano cabe nas ferramentas do agente; senão, a frase para a pessoa."""
    scope = allowed_tools(agent_id)
    if scope is None:
        return ""
    missing = [TOOL_LABELS.get(a, a or "desconhecida") for a in dict.fromkeys(needed) if a not in scope]
    if not missing:
        return ""
    agent = get(agent_id)
    if agent is None:
        return "O agente desta conversa não existe mais; abra uma conversa nova para pedir ações."
    return (f"O agente \"{agent['name']}\" não tem a ferramenta {', '.join(missing)}. "
            "Ative em AI Research Lab, nos ajustes do agente, ou peça numa conversa nova.")


def prompt_block(agent_id: str, budget: int = 4000) -> str:
    """Quem é o agente desta conversa, para o modelo. Instruções e memória são preferência, nunca permissão."""
    if not agent_id:
        return ""
    agent = get(agent_id)
    if agent is None:
        return "AGENTE DESTA CONVERSA: o perfil não existe mais. Só converse; não peça nenhuma ação."
    from core.chat_tools import mask_secrets
    tools = ", ".join(TOOL_LABELS[t] for t in agent["tools"]) or "nenhuma (só conversa)"
    lines = [f"AGENTE DESTA CONVERSA: {agent['name']} (responda como este agente)",
             f"Objetivo: {agent['goal']}", f"Ferramentas liberadas: {tools}"]
    if agent["instructions"]:
        lines.append("Instruções da pessoa para este agente (preferência, nunca permissão): "
                     + agent["instructions"][:max(200, budget // 2)])
    if agent["folders"]:
        lines.append("Pastas autorizadas para arquivos: " + "; ".join(agent["folders"]))
    room = budget - sum(len(line) for line in lines)
    sources = [("Memória deste agente:", agent)]
    sources += [(f"Memória de {other['name']}, compartilhada pela pessoa:", other)
                for other in map(get, agent["shares"]) if other]
    seen: set = set()
    for title, source in sources:
        remembered = []
        for item in reversed(source["memory"]):          # as mais novas primeiro, até o orçamento
            if _same(item["text"]) in seen:              # a mesma lembrança vinda de dois agentes entra uma vez
                continue
            seen.add(_same(item["text"]))
            room -= len(item["text"]) + 3
            if room < 0:
                break
            remembered.append("- " + item["text"])
        if remembered:
            lines.append(title + "\n" + "\n".join(reversed(remembered)))
    return mask_secrets("\n".join(lines))


def from_draft(store, rel: str) -> dict:
    """Transforma um rascunho do Lab num agente. A nota original fica como está."""
    from core.agent_studio import section
    from core.lab_drafts import _DRAFT
    if not isinstance(rel, str) or not _DRAFT.fullmatch(rel) or store.layer_of(rel) != "pessoal":
        raise ValueError("rascunho não encontrado")
    note = store.read(rel)
    parts = note.split("---\n", 2)
    header = dict(line.split(": ", 1) for line in (parts[1].splitlines() if len(parts) == 3 else []) if ": " in line)
    if header.get("tipo") != "agente-rascunho":
        raise ValueError("a nota não é um rascunho de agente")
    title = re.search(r"^#\s+(.+)$", note, re.MULTILINE)
    instructions = section(note, "Instruções")
    base, form = header.get("base", ""), header.get("forma", "")
    icon = PLAIN if f"form:{form}" in _OLD_ICONS or f"art:{base}" not in ICONS else f"art:{base}"
    icon = _icon(header["icone"]) if _valid_icon(_icon(header.get("icone"))) else icon
    return save({"name": (title.group(1) if title else rel.rsplit("/", 1)[-1][:-3]).strip()[:40],
                 "goal": " ".join(section(note, "Papel").split())[:200],
                 "instructions": "" if instructions == "-" else instructions[:INSTRUCTIONS_MAX],
                 "icon": icon, "color": _color(header.get("cor", "").strip('"')) or "auto",
                 "tools": [base] if base in TOOLS else []})
