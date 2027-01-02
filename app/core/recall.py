"""Lembrança: o que o modelo local lê antes de agir, e o que o app aprende com cada tarefa.

Dois acervos, uma busca:
- exemplos: notas `tipo: exemplos-de-pedidos` do Cérebro (de fábrica e as que a pessoa escrever nas pastas Exemplos);
- experiências: tarefas que este computador já executou, com o caminho que deu certo ou falhou
  (app/memory/recall.json, fora do git).

Regras (código, não prompt):
- O histórico só entra no contexto de um modelo local: nunca segue sozinho para um provedor.
- Exemplo é norte, não ordem: o pedido atual vale, e o plano continua validado, confirmado e verificado.
- Repetir sem modelo (`replay`) só quando o pedido é o mesmo, nunca falhou e o caminho é seguro; conteúdo gerado
  (planilha, documento, projeto) só é repetido quando veio de um modelo escolhido pela pessoa (API, MCP ou CLI).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
import threading
import time
from collections import Counter
from pathlib import Path

STORE = Path(os.environ.get("CREATIVE_AIX_RECALL") or Path(__file__).resolve().parents[1] / "memory" / "recall.json")
KIND = "exemplos-de-pedidos"
MAX_ENTRIES = 5000                  # caminhos lembrados (~600 bytes cada)
MAX_STEPS_BYTES = 60_000
MAX_PLANS_BYTES = 4_000_000         # planos prontos para repetir; os mais antigos saem, o caminho fica
MIN_SCORE = 0.38
REDO_WINDOW_S = 600                 # o mesmo pedido logo em seguida é "faça de novo", não "repita"
# Ações que podem ser repetidas sem modelo: abrir, listar, navegar, criar (nunca apagar, mover, escrever ou clicar)
_SIMPLE = {"open_app", "open_path", "list_files", "find_files", "web_goto", "open_url", "create_folder",
           "wait", "focus_window"}           # o plano de abrir um programa traz a espera e o foco
_CONTENT = {"create_workbook", "create_document", "create_project"}

_STOP = set("o a os as um uma uns umas de do da dos das no na nos nas em e ou pra pro para mim meu minha meus minhas "
            "me ai aí por favor agora que pode quero preciso voce você rapidinho ne la lá aqui isso este esta esse essa "
            "com ao aos à às pelo pela se lhe".split())
_ARTICLES = {"o", "a", "os", "as", "um", "uma", "uns", "umas"}
_SYNONYMS = {
    "abrir": "abre abra abrir inicia inicie iniciar roda rode rodar executa execute executar liga ligue ligar lanca "
             "lance entra entre entrar acessa acesse acessar",
    "fechar": "fecha feche fechar encerra encerre encerrar",
    "criar": "cria crie criar faz faca fazer monta monte montar gera gere gerar desenvolve desenvolva desenvolver",
    "buscar": "pesquisa pesquise pesquisar pesquisada procura procure procurar procurada busca busque buscar buscada "
              "acha ache achar localiza encontra olhada",
    "escrever": "escreve escreva escrever digita digite digitar anota anote anotar bota coloca",
    "listar": "lista liste listar mostra mostre mostrar",
    "apagar": "apaga apague apagar deleta delete deletar exclui exclua excluir remove remova",
    "explicar": "explica explique explicar",
    "planilha": "planilha tabela excel",
    "site": "site pagina",
    "programa": "programa programinha script codigo",
    "pasta": "pasta diretorio",
}
_CANON = {word: key for key, words in _SYNONYMS.items() for word in words.split()}


def _norm(text: str) -> str:
    from core.lexicon import norm
    return norm(text)


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("oes"):
        return word[:-3] + "ao"
    if len(word) > 4 and word.endswith("ns"):
        return word[:-2] + "m"
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def tokens(text: str) -> list:
    words = (word.strip(".-+/") for word in _norm(text).split())
    return [_CANON.get(word) or _singular(word) for word in words if word and word not in _STOP]


def _grams(text: str) -> set:
    flat = " " + " ".join(tokens(text)) + " "
    return {flat[i:i + 3] for i in range(len(flat) - 2)}


class Index:
    """BM25 sobre palavras canônicas, desempatado por trigramas. Sem dependência nem modelo extra."""
    K1, B = 1.2, 0.75

    def __init__(self, rows: list):
        self.rows = rows
        self.docs = [tokens(row["said"]) for row in rows]
        self.average = (sum(map(len, self.docs)) / len(self.docs)) if self.docs else 1.0
        self._trigrams: dict = {}
        self.postings: dict = {}
        for position, doc in enumerate(self.docs):
            for token, count in Counter(doc).items():
                self.postings.setdefault(token, []).append((position, count))

    def _idf(self, token: str) -> float:
        found = len(self.postings.get(token, ()))
        return math.log(1 + (len(self.docs) - found + 0.5) / (found + 0.5))

    def _weight(self, count: int, length: int) -> float:
        return count * (self.K1 + 1) / (count + self.K1 * (1 - self.B + self.B * length / self.average))

    def search(self, query: str, limit: int = 40) -> list:
        """[(nota de 0 a 1, linha)] em ordem de parecença."""
        words = {word for word in tokens(query) if not word.replace(".", "").isdigit()}   # número não diz o assunto
        if not words or not self.docs:
            return []
        scores: dict = {}
        for token in words:
            idf = self._idf(token)
            for position, count in self.postings.get(token, ()):
                scores[position] = scores.get(position, 0.0) + idf * self._weight(count, len(self.docs[position]))
        # Palavra que o acervo não conhece (um nome, uma cidade) pesa menos: é o conteúdo, não o tipo de pedido
        ideal = sum(self._idf(token) * self._weight(1, len(words)) * (1.0 if token in self.postings else 0.4)
                    for token in words) or 1.0
        grams = _grams(query)
        found = []
        for position, score in sorted(scores.items(), key=lambda item: -item[1])[:limit * 2]:
            other = self._trigrams.get(position)
            if other is None:
                other = self._trigrams[position] = _grams(self.rows[position]["said"])
            dice = 2 * len(grams & other) / (len(grams) + len(other) or 1)
            found.append((0.65 * min(1.0, score / ideal) + 0.35 * dice, self.rows[position]))
        found.sort(key=lambda item: -item[0])
        return found[:limit]


# ── exemplos do Cérebro ──────────────────────────────────────────────────────────────────────

_cache: tuple = (None, None, 0.0)          # (assinatura, índice, quando conferiu as notas)
RECHECK_S = 10.0
_cache_lock = threading.Lock()


def _example_files(store) -> list:
    return [(rel, path) for folder in ("00 Maestro", "10 Agentes") for rel, path in store.files(folder)
            if "/Exemplos/" in rel]


def parse_examples(text: str) -> list:
    head = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.S)
    meta = dict(re.findall(r"(?m)^(\w+):\s*(.*?)\s*$", head.group(1))) if head else {}
    if meta.get("tipo") != KIND or meta.get("estado") in ("retirado", "planejado"):
        return []
    agent = meta.get("responde", "").upper()
    agent = "" if agent == "CONVERSA" else agent
    rows = []
    for line in text[head.end():].splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) == 4 and not cells[0] and cells[1] not in ("Pedido", "") and not cells[1].startswith("---"):
            rows.append({"said": cells[1], "path": cells[2], "agent": agent, "kind": "exemplo"})
    return rows


def examples_index() -> Index:
    """Índice dos exemplos, refeito quando uma nota muda."""
    global _cache
    if _cache[1] is not None and time.monotonic() - _cache[2] < RECHECK_S:
        return _cache[1]
    try:
        from core.brain import get_brain
        brain = get_brain()
        if not brain.enabled:
            return Index([])
        files = _example_files(brain.store)
        signature = tuple((rel, path.stat().st_mtime_ns, path.stat().st_size) for rel, path in files)
        with _cache_lock:
            if _cache[0] != signature:
                rows = []
                for rel, _ in files:
                    rows += parse_examples(brain.store.read_memory(rel, track=False) or "")
                _cache = (signature, Index(rows), time.monotonic())
            else:
                _cache = (signature, _cache[1], time.monotonic())
            return _cache[1]
    except Exception as error:
        print(f"  [Exemplos] índice indisponível: {type(error).__name__}")
        return Index([])


# ── experiência ──────────────────────────────────────────────────────────────────────────────

_lock = threading.Lock()


def _key(said: str) -> str:
    """Mesmo pedido, para repetir sem modelo: mais estrita que a busca, que descarta "a" e "e" (nomes de pasta).
    Só ignora cortesia, o artigo antes de uma palavra e a forma do primeiro verbo."""
    words = re.sub(r"\b(?:por favor|pra mim|para mim)\b", " ", _norm(said)).split()
    words = [word.strip(".-+/") for word in words]
    kept = [word for word, after in zip(words, [*words[1:], ""])
            if not (word in _ARTICLES and after and after not in _STOP)]
    if kept:
        kept[0] = _CANON.get(kept[0], kept[0])
    return hashlib.sha256(" ".join(kept).encode("utf-8")).hexdigest()[:20]


def _short(value) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= 48 else text[:45] + "..."


def _describe(action: str, params: dict) -> str:
    """Caminho legível de um passo, sem o conteúdo gerado."""
    manifest = params.get("manifest") if isinstance(params.get("manifest"), dict) else None
    if manifest and isinstance(manifest.get("sheets"), list):
        rows = (manifest["sheets"][0] or {}).get("rows") if manifest["sheets"] else []
        return f"{action} colunas={_short(', '.join(map(str, rows[0])) if rows else '')}"
    if manifest and isinstance(manifest.get("files"), list):
        return f"{action} arquivos={_short(', '.join(str(f.get('path', '')) for f in manifest['files']))}"
    if manifest:
        return f"{action} nome={_short(manifest.get('name', ''))}"
    return " ".join([action] + [f"{name}={_short(value)}" for name, value in params.items()
                                if isinstance(value, (str, int, float)) and name != "description"])


def _clean_step(step: dict) -> dict:
    action, params = str(step.get("action") or ""), dict(step.get("params") or {})
    if action == "app_search":                              # o mesmo executor, com o nome do catálogo
        action, params = "open_app", {"app_name": params.get("name") or params.get("app_name") or ""}
    return {"action": action, "params": params}


_loaded: tuple = (None, None, None)          # (assinatura do arquivo, dados, índice): lê e indexa só quando muda


def _load() -> dict:
    global _loaded
    try:
        info = STORE.stat()
        signature = (str(STORE), info.st_mtime_ns, info.st_size)
        if _loaded[0] != signature:
            data = json.loads(STORE.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("entries"), dict):
                return {"entries": {}}
            _loaded = (signature, data, None)
        return _loaded[1]
    except (OSError, ValueError):
        return {"entries": {}}


def _fell_short(said: str, path: str) -> bool:
    """O caminho só abriu o programa e o pedido queria mais. Um "feito" errado assim ficava decorado e era repetido
    sem modelo, mesmo depois de o agente aprender a fazer o resto."""
    actions = {step.split(" ", 1)[0] for step in path.split(" ; ")}
    if not actions <= {"open_app", "app_search", "focus_window", "wait"}:
        return False
    from agents.desktop_agent import asks_more_than_open
    return asks_more_than_open(said)


def _past_index() -> Index:
    """Índice das experiências (chamar com _lock). "Deu certo" é o que o último resultado diz."""
    global _loaded
    data = _load()
    if data is _loaded[1] and _loaded[2] is not None:
        return _loaded[2]
    index = Index([{"said": e["said"], "path": e["path"], "agent": e["agent"], "kind": "experiencia",
                    "worked": not e.get("fail", 0)} for e in data["entries"].values()
                   if e.get("said") and not _fell_short(e["said"], e["path"])])
    if data is _loaded[1]:
        _loaded = (_loaded[0], data, index)
    return index


def _save(data: dict) -> None:
    global _loaded
    from core.atomic_io import replace_file
    entries = data["entries"]
    if len(entries) > MAX_ENTRIES:
        keep = sorted(entries.items(), key=lambda kv: (kv[1].get("ok", 0), kv[1].get("last", 0)), reverse=True)
        data["entries"] = dict(keep[:MAX_ENTRIES])
    used = 0
    for entry in sorted(data["entries"].values(), key=lambda e: -e.get("last", 0)):
        if entry.get("plan"):
            used += len(json.dumps(entry["plan"], ensure_ascii=False).encode("utf-8"))
            if used > MAX_PLANS_BYTES:
                entry["plan"] = None
    STORE.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=str(STORE.parent), prefix=".recall_", suffix=".json")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False)
        replace_file(temporary, STORE)
        _loaded = (None, None, None)
    finally:
        Path(temporary).unlink(missing_ok=True)


def recording() -> bool:
    """Só o app aberto grava (ou quem apontar o arquivo pela variável): testes não sujam a memória da pessoa."""
    from core.ai_client import following_selector
    return following_selector() or bool(os.environ.get("CREATIVE_AIX_RECALL"))


def record(said: str, subtasks: list, success: bool, *, source: str = "platform") -> bool:
    """`subtasks` = [(agente, passos)]. Guarda o caminho; conteúdo pessoal detectado não é guardado para repetir."""
    subtasks = [(str(agent or "").upper(), [_clean_step(s) for s in steps or []]) for agent, steps in subtasks]
    if not tokens(said) or not subtasks or not all(steps for _, steps in subtasks):
        return False
    from core.memory_retrieval import prompt_value
    plain = [[agent, steps] for agent, steps in subtasks]
    safe = prompt_value(plain) == plain and prompt_value(said) == said
    path = " ; ".join(_describe(s["action"], s["params"]) for _, steps in subtasks for s in steps)
    if success and _fell_short(said, path):
        return False
    with _lock:
        data = _load()
        key = _key(said)
        entry = data["entries"].get(key) or {"ok": 0, "fail": 0}
        entry.update(said=prompt_value(said)[:300], path=prompt_value(path)[:400],
                     agent=subtasks[0][0], source=source, last=time.time())
        if success:
            entry["ok"], entry["fail"] = entry["ok"] + 1, 0      # vale o último resultado
        else:
            entry["fail"] += 1
        if success:
            stored = [{"agent": agent, "steps": steps} for agent, steps in subtasks]
            fits = safe and len(json.dumps(stored, ensure_ascii=False).encode("utf-8")) <= MAX_STEPS_BYTES
            entry["plan"] = stored if fits else None
        data["entries"][key] = entry
        _save(data)
    return True


def entries() -> list:
    with _lock:
        data = _load()["entries"]
    return [{"id": key, **{f: value.get(f) for f in ("said", "path", "agent", "source", "ok", "fail", "last")}}
            for key, value in sorted(data.items(), key=lambda kv: -kv[1].get("last", 0))]


def forget(entry_id: str) -> bool:
    with _lock:
        data = _load()
        if data["entries"].pop(entry_id, None) is None:
            return False
        _save(data)
        return True


def replay(said: str):
    """Plano pronto de um pedido idêntico que já deu certo, ou None."""
    with _lock:
        entry = _load()["entries"].get(_key(said)) if tokens(said) else None
    if not entry or not entry.get("ok") or entry.get("fail") or not entry.get("plan") \
            or _fell_short(said, entry.get("path", "")):
        return None
    actions = {step["action"] for sub in entry["plan"] for step in sub["steps"]}
    allowed = _SIMPLE | (_CONTENT if entry.get("source") != "platform" else set())
    if not actions <= allowed:
        return None
    if actions & _CONTENT and time.time() - entry.get("last", 0) < REDO_WINDOW_S:
        return None
    from core.external_plan import ExternalPlanError, build
    try:
        plan = build(said, "Caminho que já deu certo neste computador",
                     [{"agent": sub["agent"], "task": said, "steps": sub["steps"]} for sub in entry["plan"]])
    except ExternalPlanError:
        return None
    plan.update(fast_path="experiencia",
                analysis=f"Você já pediu isto e deu certo ({entry['ok']}x): repito o caminho, sem modelo.")
    return plan


# ── o que entra no contexto ──────────────────────────────────────────────────────────────────

def neighbors(said: str, limit: int = 4, agent: str | None = None) -> list:
    """Os pedidos mais parecidos (experiência primeiro em caso de empate), sem caminhos repetidos."""
    found = examples_index().search(said)
    with _lock:
        past = _past_index()
    found += [(score * 1.12, row) for score, row in past.search(said)]
    chosen, seen = [], set()
    for score, row in sorted(found, key=lambda item: -item[0]):
        if score < MIN_SCORE or agent is not None and row["agent"] != agent.upper():
            continue
        mark = (row["path"], row["agent"], row.get("worked", True))
        if mark in seen:
            continue
        seen.add(mark)
        chosen.append({**row, "score": round(min(score, 1.0), 3)})
        if len(chosen) == limit:
            break
    return chosen


def hint(said: str, agent: str) -> str:
    """Bloco para o prompt do agente; '' quando não há modelo local pensando ou nada parecido."""
    from core.ai_client import local_brain
    if not local_brain() or not said.strip():
        return ""
    # O que falhou não vai ao modelo pequeno: ele copiava o exemplo ruim ou trocava a ação. Falha só barra a repetição
    rows = [row for row in neighbors(said, agent=agent) if row.get("worked", True)]
    if not rows:
        return ""
    lines = []
    for row in rows:
        done = "(já deu certo aqui) " if row["kind"] == "experiencia" else ""
        lines.append(f'- {done}"{row["said"]}" -> {row["path"]}')
    from core.panorama import activity
    activity("memory", agent=agent, action="experience", status="completed", count=len(rows))
    return ("\n\nPEDIDOS PARECIDOS (um norte; use os nomes, textos, caminhos e valores do PEDIDO atual, nunca os "
            "destas linhas):\n" + "\n".join(lines))
