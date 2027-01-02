"""
Session — a conversa continua entre pedidos.

Antes cada pedido era uma execucao isolada: "agora abra esse segundo video"
chegava sem saber que "esse" era a lista do YouTube aberta no pedido
anterior. A sessao guarda, entre pedidos:

- turns:   o que foi dito, como foi entendido e o resultado (resumido)
- estado do mundo: o que ficou aberto e onde
    web     aba do navegador usada (janela, URL, titulo, itens visiveis)
    apps    janelas de app por chave (notepad, spotify...)
    code    pasta do ultimo projeto e seus arquivos
    folder  ultima pasta/arquivo de FILE
- focus:   qual desses e o "atual" (o alvo de "esse", "agora", "aquele")
- pending: pergunta de esclarecimento aguardando resposta

O estado serve para RESOLVER referencias. Antes de agir, o agente sempre
olha a tela de novo: o usuario pode ter mexido no PC entre um pedido e outro.
"""

from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional

MAX_TURNS = 200          # conversa inteira (o contexto do modelo usa so as ultimas)
from core.runtime_paths import state_path
SESSIONS_DIR = state_path("memory/sessions", Path(__file__).resolve().parent.parent / "memory" / "sessions")
# O que a pessoa manda valer daqui em diante, e não só nesta conversa
_LASTING = re.compile(r"\b(?:nunca|jamais|a partir de agora|de agora em diante|daqui (?:em diante|(?:pra|para a?) ?frente))\b",
                      re.I)
_LASTING_BYTES = (b"unca", b"amais", b"agora", b"diante", b"frente")   # filtro barato antes de abrir o JSON


def _alive(hwnd) -> bool:
    """A janela ainda existe? (fora do Windows ou sem handle: considera viva)."""
    if not hwnd:
        return True
    try:
        import ctypes
        return bool(ctypes.windll.user32.IsWindow(int(hwnd)))
    except Exception:
        return True

# Alvo de continuacao -> agente que sabe continuar nele
TARGET_AGENT = {"web": "WEB", "app": "DESKTOP", "code": "CODE", "folder": "FILE"}


CONTENT_MAX = 900     # conteudo literal guardado por pedido (mensagem, texto, busca)
# Resposta do assistente guardada por pedido. A conversa (agents/chat_agent.py) responde analises inteiras e
# usa o historico como contexto do proximo turno; com 600 letras "e o segundo ponto?" perdia o segundo ponto.
# context_block() continua cortando em 240 para o Maestro.
REPLY_MAX = 8000


def _write_json(path: Path, data: dict) -> None:
    """Escrita atomica com arquivo temporario proprio: duas gravacoes da mesma conversa (resposta em segundo
    plano + fim do pedido seguinte) nao disputam o mesmo .tmp."""
    from core.atomic_io import replace_file
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.stem}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        replace_file(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


@dataclass
class Turn:
    said: str
    resolved: str
    kind: str                     # new | continue | question | undo | clarify
    agents: list = field(default_factory=list)
    success: Optional[bool] = None
    summary: str = ""
    ts: float = field(default_factory=time.time)
    reply: str = ""               # o que o assistente respondeu (texto/voz)
    # Conteudo LITERAL que o pedido carregou (mensagem, texto ditado, busca, destinatario...).
    # "manda a mesma mensagem" depende disto: antes o contexto cortava o pedido em 160 letras.
    content: str = ""
    artifacts: dict = field(default_factory=dict)
    state: str = ""               # core/action_result.status_of: "falhou" é diferente de "não confirmado"
    session_id: Optional[str] = None  # proprietário atribuído pelo host; legado usa o contêiner Session
    valid_until: Optional[str] = None
    superseded_by: Optional[str] = None
    # Só para a tela desta máquina: o que foi dito e respondido quando o texto não pode ir a um modelo
    # (consulta local ao Diário). Nunca entra em prompt_turns nem em respostas para clientes externos.
    shown: dict = field(default_factory=dict)


class Session:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.id = uuid.uuid4().hex[:8]
        self.started_at = time.time()
        self.agent_id = ""                # agente do Lab dono desta conversa ("" = conversa comum)
        self.turns: list[Turn] = []
        self.web: Optional[dict] = None
        self.browser: str = ""          # navegador que a pessoa escolheu nesta conversa (core/user_browser)
        self.apps: dict[str, dict] = {}
        self.code: Optional[dict] = None
        self.folder: Optional[str] = None
        self.files: list[str] = []      # arquivos que o assistente criou nesta conversa (mais recente por ultimo)
        self.undo: list = []            # como desfazer os arquivos do último pedido (core/undo_files)
        self.local_file_sources: dict[str, list[str]] = {}
        self.web_sources: list[dict] = []
        self.diary_reference: list[dict] = []
        self.legacy_file_history: bool = False
        self.custom_title: Optional[str] = None   # nome dado pelo usuario (Renomear)
        self.focus: Optional[str] = None      # "web" | "app:<key>" | "code" | "folder"
        self.pending: Optional[dict] = None   # {"question", "task"}

    @property
    def empty(self) -> bool:
        return not self.turns and not self.pending

    # ── estado do mundo ───────────────────────────────────────────
    def remember_web(self, hwnd: int, url: str, title: str, visible: list[str]) -> None:
        self.web = {"hwnd": hwnd, "url": url, "title": title,
                    "visible": visible[:25], "ts": time.time()}
        self.focus = "web"

    def remember_app(self, key: str, hwnd: int, title: str, last_text: str = "") -> None:
        key = (key or "app").lower()
        self.apps[key] = {"hwnd": hwnd, "title": title, "last_text": last_text[:300],
                          "ts": time.time()}
        self.focus = f"app:{key}"

    def remember_code(self, folder: str, files: list[str]) -> None:
        from core.chat_targets import project
        self.code = {**project(folder, files), "files": files[:40], "ts": time.time()}
        self.focus = "code"

    def remember_files(self, paths: list[str]) -> None:
        """Arquivos criados (planilha, site, script): "resume a planilha" le o arquivo, nao a tela."""
        for p in paths or []:
            if p and p not in self.files:
                self.files.append(p)
        self.files = self.files[-12:]

    def remember_folder(self, path: str) -> None:
        self.folder = path
        self.focus = "folder"

    # ── esclarecimento pendente ───────────────────────────────────
    def set_pending(self, question: str, task: str, target: Optional[str] = None, kind: str = "clarify") -> None:
        """target: alvo em que o pedido continuava (a resposta continua nele).
        kind: "clarify" (falta um detalhe) ou "confirm" (efeito externo esperando "confirmo").
        `at` faz a pergunta expirar: uma pendencia velha nao captura pedidos novos."""
        import time as _time
        self.pending = {"question": question, "task": task, "target": target, "kind": kind, "at": _time.time()}

    def clear_pending(self) -> None:
        self.pending = None

    # ── conversa ──────────────────────────────────────────────────
    def add_turn(self, said: str, resolved: str, kind: str, agents: list = None,
                 success: Optional[bool] = None, summary: str = "", content: str = "") -> Turn:
        turn = Turn(said, resolved, kind, list(agents or []), success,
                    (summary or "")[:400], content=(content or "")[:CONTENT_MAX], session_id=self.id)
        self.turns.append(turn)
        self.turns = self.turns[-MAX_TURNS:]
        return turn

    # ── alvos ─────────────────────────────────────────────────────
    def targets(self) -> dict[str, dict]:
        """Alvos de continuacao disponiveis: {"web": {...}, "app:notepad": {...}, ...}.
        Janelas que o usuario ja fechou saem da lista (nunca continuar no vazio)."""
        out = {}
        if self.web and _alive(self.web.get("hwnd")):
            out["web"] = {"type": "web", **self.web}
        for k, v in self.apps.items():
            if _alive(v.get("hwnd")):
                out[f"app:{k}"] = {"type": "app", "key": k, **v}
        if self.code:
            out["code"] = {"type": "code", **self.code}
        if self.folder:
            out["folder"] = {"type": "folder", "path": self.folder}
        return out

    def target(self, name: Optional[str]) -> Optional[dict]:
        if not name:
            return None
        return self.targets().get(name)

    @staticmethod
    def agent_for(target_name: Optional[str]) -> Optional[str]:
        if not target_name:
            return None
        return TARGET_AGENT.get(target_name.split(":")[0])

    # ── contexto para o modelo ────────────────────────────────────
    DONE_LOG_CHARS = 1400            # memoria da conversa inteira (alem dos pedidos detalhados)

    def _prompt_allowed(self) -> bool:
        from core.memory_retrieval import record_eligible
        return record_eligible({}, kind='trabalho', source=f'session:{self.id}',
                               origin_session=self.id, session_fallback=self.id)

    def prompt_turns(self) -> list[Turn]:
        """Cópias elegíveis e mascaradas; não são prova independente de execução.

        O histórico bruto continua disponível para edição/persistência. Consumidores
        de prompts devem usar esta interface, sem trocar o escopo ativo do host.
        """
        from core.memory_retrieval import record_eligible, prompt_value
        if not self._prompt_allowed():
            return []
        out = []
        for index, turn in enumerate(self.turns):
            row = asdict(turn)
            row.pop('shown', None)
            owner = row.pop('session_id')
            if record_eligible(row, kind='episodica', source=f'session:{self.id}/turn:{index}',
                               origin_session=owner if owner is not None else self.id, session_fallback=self.id):
                out.append(Turn(**prompt_value(row), session_id=owner))
        return out

    def done_log(self, skip_last: int = 6, max_chars: int = DONE_LOG_CHARS) -> str:
        """O que foi FEITO na conversa inteira, uma linha por pedido executado (memoria episodica).

        Os ultimos pedidos ja vao detalhados no contexto; aqui ficam os anteriores, curtos, para uma
        conversa de horas nao "esquecer" o que o assistente fez (antes o modelo so via os 6 ultimos).
        Deterministico, sem modelo: so o que o registro da conversa garante. Corta pelos mais antigos."""
        if not self._prompt_allowed() or max_chars <= 0:
            return ''
        turns = self.prompt_turns()
        older = turns[:-skip_last] if skip_last else turns
        lines = []
        for t in older:
            if not t.agents and t.kind not in ("question",):
                continue                                  # papo nao e acao
            mark = "ok" if t.success else ("falhou" if t.success is False else "?")
            hora = time.strftime("%H:%M", time.localtime(t.ts)) if t.ts else "--:--"
            what = (t.resolved or t.said or "").strip().replace("\n", " ")
            res = (t.summary or "").strip().replace("\n", " ")
            line = f"- {hora} [{mark}] {what[:110]}" + (f" -> {res[:90]}" if res else "")
            lines.append(line)
        if not lines:
            return ""
        omitted = 0
        while lines and len("\n".join(lines)) > max_chars:
            lines.pop(0)
            omitted += 1
        head = f"FEITO NESTA CONVERSA ANTES (histórico declarado, não prova verificada; mais antigo -> mais recente{f'; {omitted} mais antigos omitidos' if omitted else ''}):"
        return "\n".join([head] + lines)

    def context_block(self, max_chars: int = 3200) -> str:
        """O agente dono da conversa (se houver) e o resumo dela. O bloco do agente não é cortado pelo histórico."""
        if not self.agent_id:
            return self._conversation_block(max_chars)
        from core.agent_profiles import prompt_block
        agent = prompt_block(self.agent_id, budget=1400)
        body = self._conversation_block(max(1200, max_chars - len(agent)))
        return "\n".join(part for part in (agent, body) if part)

    def open_lines(self, targets: Optional[dict] = None) -> list[str]:
        """O que está aberto e pode receber a próxima ação: título, endereço, itens visíveis e último texto."""
        from core.memory_retrieval import prompt_value
        if targets is None:
            targets = prompt_value(self.targets()) if self._prompt_allowed() else {}
        lines = ["ABERTO AGORA (alvos de continuacao):"] if targets else []
        for name, v in targets.items():
            mark = "  <- FOCO" if name == self.focus else ""
            if v["type"] == "web":
                lines.append(f"- web: aba \"{v['title'][:80]}\" {v['url'][:120]}{mark}")
                lines.extend(f"    {item[:110]}" for item in v.get("visible", [])[:15])
            elif v["type"] == "app":
                extra = f" | ultimo texto: \"{v['last_text'][:80]}\"" if v.get("last_text") else ""
                lines.append(f"- {name}: janela \"{v['title'][:80]}\"{extra}{mark}")
            elif v["type"] == "code":
                files = ", ".join(f.split("/")[-1].split("\\")[-1] for f in v.get("files", [])[:12])
                lines.append(f"- code: projeto {v['folder']} ({files}){mark}")
            elif v["type"] == "folder":
                lines.append(f"- folder: {v['path']}{mark}")
        return lines

    def _conversation_block(self, max_chars: int) -> str:
        """Resumo da conversa + o que esta aberto (para resolver, voz e Maestro).
        Os pedidos recentes vao inteiros (com o conteudo literal); se passar do limite,
        saem os pedidos MAIS ANTIGOS — nunca o ultimo, o que esta aberto ou a pergunta pendente."""
        from core.memory_retrieval import prompt_text, prompt_value
        if not self._prompt_allowed() or max_chars <= 0:
            return ''
        turns = []
        recent = self.prompt_turns()[-6:]
        for i, t in enumerate(recent, 1):
            fresh = i > len(recent) - 3          # os 3 ultimos pedidos: sem cortar o essencial
            ok = "" if t.success is None else (" [ok]" if t.success else " [falhou]")
            g = [f"{i}. usuario: \"{t.said[:500 if fresh else 160]}\""]
            if t.resolved and t.resolved != t.said:
                g.append(f"   entendido: {t.resolved[:500 if fresh else 200]}")
            if t.content:
                g.append(f"   conteudo: {t.content[:CONTENT_MAX if fresh else 200]}")
            if t.agents:
                g.append(f"   agentes: {', '.join(t.agents)}{ok}")
            if t.summary:
                g.append(f"   resultado: {t.summary[:300]}")
            did = t.artifacts.get("did") if isinstance(t.artifacts, dict) else None
            if did:
                g.append("   feito: " + "; ".join(map(str, did))[:500 if fresh else 200])
            if t.reply:
                # o que o assistente disse (ofertas como "quer que eu toque o primeiro?"
                # tornam o "pode" seguinte entendivel)
                g.append(f"   assistente: \"{t.reply[:240 if fresh else 160]}\"")
            turns.append("\n".join(g))
        tg = prompt_value(self.targets())
        lines = self.open_lines(tg)
        lines.extend(self._past_references(tg))
        if self.pending:
            pending = prompt_value(self.pending)
            lines.append(f"PERGUNTA PENDENTE: \"{pending['question']}\" "
                         f"(pedido original: \"{pending['task'][:400]}\")")
        tail = "\n".join(lines)
        log = self.done_log()
        head = ([log] if log else []) + ["CONVERSA (histórico declarado, não prova verificada; mais antigo -> mais recente):"]
        while turns:
            text = prompt_text("\n".join(head + turns + ([tail] if tail else [])))
            if len(text) <= max_chars or len(turns) == 1:
                return text[:max_chars] if len(turns) > 1 else text[-max_chars:]
            turns.pop(0)                         # sai o pedido mais antigo
        return prompt_text(tail)[:max_chars]

    def work_messages(self, limit: int = 8, max_chars: int = 6000, request: str = "") -> list[dict]:
        """A conversa como mensagens para o agente que trabalha em arquivos, com o que foi FEITO em cada pedido
        (caminhos exatos, do registro do app). Só a frase solta não diz o que é "ela" em "agora renomeia ela".
        Com `request`, voltam também as falas mais antigas que tratam do mesmo assunto: um "nunca mexa no contrato"
        dito dez pedidos antes saía da janela e era desobedecido."""
        rows, size = [], 0
        turns = self.prompt_turns()
        older = []
        if request and len(turns) > limit:
            from core.context_engine import ConversationIndex, RememberedTurn
            index = ConversationIndex([RememberedTurn(i, t.said, t.reply or t.summary or "")
                                       for i, t in enumerate(turns[:-limit])])
            older = [turns[found.turn] for found in sorted(index.select(request, limit=2, budget_bytes=2000),
                                                           key=lambda found: found.turn)]
        for turn in [*reversed(turns[-limit:]), *reversed(older)]:
            did = (turn.artifacts or {}).get("did") or []
            answer = (turn.reply or turn.summary or ("feito" if turn.success else "não consegui")).strip()[:700]
            if did:
                answer += "\n[feito: " + "; ".join(str(item) for item in did)[:900] + "]"
            size += len(turn.said) + len(answer)
            if rows and size > max_chars:
                break
            rows += [{"role": "assistant", "content": answer}, {"role": "user", "content": turn.said[:1500]}]
        rows.reverse()
        return rows

    def route_turns(self, limit: int = 3) -> tuple:
        """Os últimos pedidos e quem fez cada um, para escolher o agente da próxima fala."""
        return tuple((turn.said[:300], (turn.agents or ["conversa"])[-1]) for turn in self.prompt_turns()[-limit:])

    def _past_references(self, open_targets: dict) -> list[str]:
        """Referências exatas que não são alvos abertos: o site cuja janela fechou (ou o app reiniciou) e os
        arquivos desta conversa. Sem elas "continue naquele site" chegava sem endereço, e o endereço que o
        resolvedor devolvia era descartado por não estar no contexto."""
        from core.memory_retrieval import prompt_value
        lines = []
        if "web" not in open_targets:
            site = self.web or next(({"url": t.artifacts["url"]} for t in reversed(self.prompt_turns())
                                     if isinstance(t.artifacts, dict) and t.artifacts.get("url")), None)
            if site and site.get("url"):
                site = prompt_value(site)
                lines.append("SITE VISITADO ANTES (não está aberto; para voltar, abrir o endereço): "
                             f"\"{str(site.get('title') or '')[:80]}\" {str(site['url'])[:200]}")
        files = prompt_value([f for f in self.files if os.path.isfile(f)][-5:])
        if files:
            lines.append("ARQUIVOS DESTA CONVERSA (caminho exato): " + "; ".join(files))
        return lines

    def set_last_reply(self, reply: str) -> None:
        if self.turns:
            self.turns[-1].reply = (reply or "")[:REPLY_MAX]

    def set_reply(self, turn: Turn, reply: str) -> bool:
        """Resposta de UM pedido especifico. False se esse pedido nao esta nesta conversa (a pessoa trocou de
        conversa ou ja mandou outro pedido enquanto a resposta era escrita): nunca cai no pedido errado."""
        if not any(t is turn for t in self.turns):
            return False
        turn.reply = (reply or "")[:REPLY_MAX]
        return True

    @property
    def title(self) -> str:
        if self.custom_title:
            return self.custom_title
        first = next((t.shown.get("said") or t.said for t in self.turns if t.said), "")
        return first[:80] or "Conversa"

    def to_dict(self) -> dict:
        return {"id": self.id, "title": self.title, "started_at": self.started_at, "agent_id": self.agent_id,
                "updated_at": time.time(), "focus": self.focus,
                "turns": [asdict(t) for t in self.turns],
                "web": self.web, "browser": self.browser, "apps": self.apps, "code": self.code, "folder": self.folder,
                "files": self.files, "pending": self.pending, "custom_title": self.custom_title,
                "local_file_sources": self.local_file_sources, 'legacy_file_history': self.legacy_file_history,
                "web_sources": self.web_sources, "diary_reference": self.diary_reference, "undo": self.undo}

    # ── conversas salvas (barra lateral) ──────────────────────────
    @staticmethod
    def remember_active(sid: str) -> None:
        path = SESSIONS_DIR / "_active" / "conversation.json"
        try:
            _write_json(path, {"id": sid})
        except OSError:
            return  # A conversa continua utilizável mesmo sem gravar a seleção.

    def restore_active(self) -> None:
        path = SESSIONS_DIR / "_active" / "conversation.json"
        try:
            try:
                selected = json.loads(path.read_text(encoding="utf-8"))
                sid = selected.get("id") if isinstance(selected, dict) else ""
            except FileNotFoundError:
                # Perfis anteriores guardavam o histórico sem a seleção da barra lateral.
                latest = self.list_saved(limit=1)
                sid = latest[0]["id"] if latest else ""
            data = self.read_saved(sid) if isinstance(sid, str) else None
            if data and data.get("turns"):
                self.load(data)
        except (OSError, ValueError, AttributeError, TypeError):
            self.reset()

    def save(self, base: Optional[Path] = None) -> None:
        """Grava a conversa (so se tiver algum pedido). Escrita atomica."""
        base = base or SESSIONS_DIR      # lido na hora: testes trocam a pasta
        if not self.turns:
            return
        _write_json(base / f"{self.id}.json", self.to_dict())

    def load(self, data: dict) -> None:
        """Retoma uma conversa salva. Janelas antigas so valem se ainda existirem
        (targets() descarta as fechadas)."""
        self.reset()
        self.id = data.get("id") or self.id
        self.started_at = data.get("started_at") or self.started_at
        # Valor estranho é mantido (curto): o agente não é achado e a conversa fica sem ferramentas, nunca liberada
        self.agent_id = str(data.get("agent_id") or "")[:40]
        fields = Turn.__dataclass_fields__
        self.turns = [Turn(**{k: v for k, v in t.items() if k in fields}) for t in data.get("turns", [])]
        for turn in self.turns:
            if not isinstance(turn.shown, dict):
                turn.shown = {}
        self.web, self.apps = data.get("web"), data.get("apps") or {}
        from core.user_browser import BROWSERS
        self.browser = data.get("browser") if data.get("browser") in BROWSERS else ""
        self.code, self.folder = data.get("code"), data.get("folder")
        self.focus, self.pending = data.get("focus"), data.get("pending")
        self.files = list(data.get("files") or [])
        self.undo = [op for op in data.get("undo") or [] if isinstance(op, dict)][:60]
        from core.web_research import remember_sources
        remember_sources(self, data.get("web_sources", []) if isinstance(data.get("web_sources"), list) else [])
        refs = data.get("diary_reference", [])
        if isinstance(refs, list) and len(refs) <= 1 and all(
                isinstance(r, dict) and re.fullmatch(r"[a-f0-9]{12}", str(r.get("id", "")))
                and type(r.get("version")) is int and r["version"] > 0
                and re.fullmatch(r"[a-f0-9]{64}", str(r.get("digest", ""))) for r in refs):
            self.diary_reference = refs
        sources = data.get('local_file_sources', {})
        # Estado legado sem inventário não concede autorização; concessões nunca são persistidas.
        self.local_file_sources = sources if isinstance(sources, dict) and len(sources) <= 1000 else {'invalid': ['invalid']}
        self.legacy_file_history = data.get('legacy_file_history') is True or (
            'local_file_sources' not in data and (bool(self.files) or any(
                (t.content and 'FILE' in t.agents) or re.search(r'[A-Za-z]:[\\/]|\\\\', t.said or '')
                for t in self.turns)))
        self.custom_title = data.get("custom_title")

    @staticmethod
    def list_saved(limit: int = 60, base: Optional[Path] = None) -> list[dict]:
        base = base or SESSIONS_DIR      # lido na hora: testes trocam a pasta
        out = []
        if not base.is_dir():
            return out
        for f in base.glob("*.json"):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(d, dict) or not isinstance(d.get("turns"), list):
                continue
            if not f.stem.isalnum() or d.get("id", f.stem) != f.stem:
                continue
            updated = d.get("updated_at")
            if not isinstance(updated, (int, float)) or isinstance(updated, bool):
                updated = f.stat().st_mtime
            title = d.get("title")
            out.append({"id": f.stem, "title": title[:80] if isinstance(title, str) else "Conversa",
                        "updated_at": updated,
                        "turns": len(d.get("turns", [])), "agent_id": str(d.get("agent_id") or "")[:40]})
        out.sort(key=lambda x: x["updated_at"], reverse=True)
        return out[:limit]

    @staticmethod
    def rename_saved(sid: str, title: str, base: Optional[Path] = None) -> bool:
        base = base or SESSIONS_DIR      # lido na hora: testes trocam a pasta
        data = Session.read_saved(sid, base)
        title = " ".join((title or "").split())[:80]
        if not data or not title:
            return False
        data["custom_title"] = data["title"] = title
        _write_json(base / f"{sid}.json", data)
        return True

    @staticmethod
    def set_saved_reply(sid: str, turn: Turn, reply: str, base: Optional[Path] = None) -> bool:
        """Resposta de um pedido de uma conversa que ja nao esta aberta: grava direto no arquivo dela,
        achando o pedido pelo instante e pelo texto (nunca pela posicao)."""
        base = base or SESSIONS_DIR      # lido na hora: testes trocam a pasta
        data = Session.read_saved(sid, base)
        if not data:
            return False
        for saved in reversed(data.get("turns") or []):
            if saved.get("ts") == turn.ts and saved.get("said") == turn.said:
                saved["reply"] = (reply or "")[:REPLY_MAX]
                _write_json(base / f"{sid}.json", data)
                return True
        return False

    @staticmethod
    def lasting_orders(skip: str, base: Optional[Path] = None) -> list[str]:
        """Falas de outras conversas com uma ordem que continua valendo, da mais antiga à mais nova: a conversa
        respondia "a partir de agora não farei" e a conversa seguinte mexia no arquivo. Apagar a conversa apaga a ordem."""
        found = []
        for path in (base or SESSIONS_DIR).glob("*.json"):
            try:
                raw = path.read_bytes()
            except OSError:
                continue
            low = raw.lower()
            if path.stem == skip or not any(mark in low for mark in _LASTING_BYTES):
                continue
            data = Session.read_saved(path.stem, base)
            if data:
                found += [(turn.get("at") or data.get("started_at") or 0, turn["said"])
                          for turn in data["turns"] if _LASTING.search(turn["said"])]
        return [said for _, said in sorted(found, key=lambda row: row[0])][-40:]

    @staticmethod
    def delete_saved(sid: str, base: Optional[Path] = None) -> bool:
        """Tira da lista e move para memory/sessions/_excluidas (recuperavel, nunca apaga)."""
        base = base or SESSIONS_DIR      # lido na hora: testes trocam a pasta
        if not sid or not all(c.isalnum() for c in sid):
            return False
        f = base / f"{sid}.json"
        if not f.is_file():
            return False
        trash = base / "_excluidas"
        trash.mkdir(parents=True, exist_ok=True)
        os.replace(f, trash / f.name)
        return True

    @staticmethod
    def read_saved(sid: str, base: Optional[Path] = None) -> Optional[dict]:
        base = base or SESSIONS_DIR      # lido na hora: testes trocam a pasta
        if not sid or not all(c.isalnum() for c in sid):
            return None
        f = base / f"{sid}.json"
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("id") != sid or not isinstance(data.get("turns"), list):
                return None
            if any(not isinstance(turn, dict) or any(not isinstance(turn.get(key), str) for key in ("said", "resolved", "kind"))
                   for turn in data["turns"]):
                return None
            return data
        except (OSError, ValueError):
            return None
