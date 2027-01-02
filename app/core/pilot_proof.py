"""O "done" do piloto é a opinião do modelo. Aqui o pedido da pessoa é conferido contra o que a tela mostrou.

O pedido é cobrado parte por parte ("abre o Gmail e clica no e-mail do banco" são duas). A prova é de identidade:
de onde o clique saiu, em que tipo de elemento foi e em que endereço a página parou. O nome aparecer na tela não
basta: ele está na lista antes de a mensagem abrir, no marcador, no título da busca e no endereço da própria conta.

Onde não há o que reler ("o segundo vídeo", "pesquise X") o resultado fica sem conferência; e quando a parte pedia
um efeito e o piloto não agiu, ela não foi feita, diga o modelo o que disser.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import date as Day, timedelta
from typing import Optional
from urllib.parse import unquote, urlsplit

PROVEN, MISSING, UNKNOWN = "proven", "missing", "unknown"

_OPEN = frozenset("abre abra abrir abri clica clique clicar entra entre entrar acessa acesse acessar".split())
_CLICK = frozenset("clica clique clicar".split())
_READ = frozenset("le leia ler diz diga dizer fala fale resume resuma".split())
_WRITE = frozenset("escreve escreva escrever digita digite digitar responde responda responder preenche preencha "
                   "preencher".split())
_SEARCH = frozenset("pesquisa pesquise pesquisar busca busque buscar procura procure procurar".split())
# Outra tarefa no mesmo pedido: abrir não a prova
_OTHER = _READ | _WRITE | _SEARCH | frozenset((
    "envia envie enviar manda mande mandar compra compre comprar paga pague pagar apaga apague apagar exclui "
    "exclua excluir baixa baixe baixar toca toque tocar pausa pause salva salve salvar fecha feche fechar").split())
# Posição, apontamento ou tipo genérico: o nome na tela não diz se é o item certo
_UNNAMED = frozenset((
    "primeiro primeira segundo segunda terceiro terceira quarto quinto ultimo ultima recente qualquer proximo "
    "proxima anterior ele ela nele nela dele dela esse essa este esta isso aquele aquela video videos foto fotos "
    "musica musicas artigo noticia produto resultado canal playlist comentario perfil").split())
_FILLER = frozenset((
    "o a os as um uma de do da dos das no na nos nas em pra para pro mim me meu minha meus minhas e que por favor "
    "com ai aqui agora la dia mail email emails mensagem navegador site pagina aba guia janela link botao item "
    "caixa entrada inbox chrome edge opera firefox brave padrao recebido recebida sobre "
    # como se aponta uma mensagem: "o e-mail enviado por X, com o assunto Y"; não é parte do nome
    "enviado enviada mandado mandada mandou enviou remetente assunto titulo intitulado").split())
_MAIL = frozenset("mail email emails mensagem".split())
_WEBMAIL_NAMES = frozenset(("gmail", "outlook"))
# Registro de uma lista: clicar nele abre o que ele descreve. Botão, menu e aba têm nome, mas não são a mensagem
RECORDS = frozenset(("linha", "item", "opcao"))
_SEARCH_HOSTS = ("google.", "bing.com", "duckduckgo.com", "search.yahoo")

_MONTHS = {name: n for n, names in enumerate((
    "janeiro jan january", "fevereiro fev february feb", "marco mar march", "abril abr april apr", "maio mai may",
    "junho jun june", "julho jul july", "agosto ago august aug", "setembro set september sep",
    "outubro out october oct", "novembro nov november", "dezembro dez december dec"), 1) for name in names.split()}
_MONTH = "|".join(sorted(_MONTHS, key=len, reverse=True))
# Depois da data vem o ano ou a hora: é a data do registro, não uma citada no assunto ("vence 30/12")
_STAMP = r"(?P<stamp>(?: de)? 20\d\d| \d{1,2} \d{2}\b)?"
_DATES = (re.compile(rf"(?<![\w/])(?P<d>\d{{1,2}}) (?:de )?(?P<m>{_MONTH})\b\.?{_STAMP}"),
          re.compile(rf"\b(?P<m>{_MONTH})\.? (?P<d>\d{{1,2}})\b{_STAMP}"),
          re.compile(r"(?<![\w/])(?P<d>\d{1,2})/(?P<m>\d{1,2})(?P<stamp>/\d{2,4})?(?![\w/])"))
_DAY_ONLY = re.compile(r"\bdia (\d{1,2})\b")
_RELATIVE = {"hoje": 0, "ontem": 1, "anteontem": 2}
_HEADER = 14             # textos do alto da página: assunto, remetente e data vêm antes do corpo


@dataclass(frozen=True)
class Page:
    """O que uma tela mostrou num turno."""
    title: str = ""
    url: str = ""
    texts: tuple = ()


@dataclass(frozen=True)
class Act:
    """O que o piloto fez e de qual tela saiu. `moved`: trocou de página ou janela; False = só o conteúdo mudou."""
    kind: str
    role: str = ""
    name: str = ""
    page: int = 0
    moved: bool = False


@dataclass(frozen=True)
class Part:
    """Uma das coisas pedidas. Sem `checkable`, não há o que reler na tela."""
    text: str
    verb: str = ""
    terms: tuple = ()
    day: Optional[tuple] = None        # (dia, mês); mês None = qualquer
    site: str = ""
    site_name: str = ""
    mail: bool = False
    checkable: bool = False

    @property
    def label(self) -> str:
        if not self.checkable:
            return self.text
        label = " ".join(self.terms) or self.site_name
        if self.day:
            label += f" de {self.day[0]:02d}/{self.day[1]:02d}" if self.day[1] else f" do dia {self.day[0]}"
        return label.strip()


def _norm(text: str) -> str:
    from core.lexicon import norm
    return norm(str(text or ""))


def _words(text: str) -> list:
    return re.findall(r"[a-z0-9]+", _norm(text))


def _sites() -> dict:
    from agents.web_agent import SITES
    return {name: _host(url) for name, url in SITES.items()}


def _host(url: str) -> str:
    try:
        return (urlsplit(url or "").hostname or "").removeprefix("www.")
    except ValueError:
        return ""


# ── O pedido, parte por parte ─────────────────────────────────────────────────────────────────────

_JOIN = re.compile(r"\"[^\"]*\"|“[^”]*”|'[^'\n]*'"
                   r"|(?P<strong>[;\n]|[.!?]\s+|,?\s+(?:e\s+)?(?:depois|ent[aã]o|em seguida)\b)|(?P<weak>,|\s+e\s+)", re.I)


def _verb(text: str, within: int = 0) -> str:
    """A ordem dita no trecho. "entre" no meio da frase é preposição ("a diferença entre X e Y")."""
    said = [w for w in _words(text) if w not in _FILLER]
    return next((w for n, w in enumerate(said[:within] if within else said)
                 if w in _OPEN | _OTHER and (w != "entre" or n < 2)), "")


def _clauses(request: str) -> list:
    """Corta onde começa outra ordem. "casa e vídeo" e "leite, ovos" não têm verbo depois: seguem inteiros."""
    text = str(request or "").strip()
    pieces, start, strong = [], 0, True
    for cut in _JOIN.finditer(text):
        if cut["strong"] is None and cut["weak"] is None:
            continue                     # trecho entre aspas é nome ou texto a escrever
        pieces.append((strong, text[start:cut.start()], cut[0]))
        start, strong = cut.end(), cut["strong"] is not None
    pieces.append((strong, text[start:], ""))
    out, glue = [], ""
    for strong, piece, after in pieces:
        if out and not (strong or _verb(piece, 2)):
            out[-1] += glue + piece
        elif piece.strip() and set(_words(piece)) - {"por", "favor"}:
            out.append(piece)
        glue = after
    return [" ".join(c.split()).strip(" ,.;!?") for c in out]


def _part(clause: str, today: Day) -> Part:
    text = re.sub(r"\be-mail", "email", _norm(clause))
    text = re.sub(r"\bpor favor\b", " ", text)
    words = _words(text)
    verb = _verb(text)
    if verb not in _OPEN or set(words) & _OTHER:
        return Part(clause, verb)
    mail, day = bool(set(words) & _MAIL), None
    found = next((m for m in (p.search(text) for p in _DATES) if m), None)
    if found:
        month = int(found["m"]) if found["m"].isdigit() else _MONTHS[found["m"]]
        day = (int(found["d"]), month) if 1 <= month <= 12 else None
    else:
        found = _DAY_ONLY.search(text)
        if found:
            day = (int(found[1]), None)
            if mail:                     # mensagem só tem data passada: "dia 30" é o último dia 30
                past = next((today - timedelta(n) for n in range(62) if (today - timedelta(n)).day == day[0]), None)
                day = (day[0], past.month if past else None)
        else:
            found = re.search(rf"\b(?:{'|'.join(_RELATIVE)})\b", text)
            if found:
                when = today - timedelta(_RELATIVE[found[0]])
                day = (when.day, when.month)
    if found and day:
        text = text[:found.start()] + " " + text[found.end():]
    site = site_name = ""
    for name, host in _sites().items():
        # "o e-mail do GitHub" fala de quem mandou; só o nome do próprio webmail é o lugar
        at = None if mail and name not in _WEBMAIL_NAMES else re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text)
        if at:
            site, site_name = host, name
            text = text[:at.start()] + " " + text[at.end():]
            break
    if not site and re.search(r"\bsite\b|\bhttps?\b|\bwww\.", text):
        at = re.search(r"(?<!\S)(?:/*)((?:[a-z0-9-]+\.)+[a-z]{2,})(?:/\S*)?(?!\S)", text)      # endereço escrito
        if at:
            site = site_name = at[1].removeprefix("www.")
            text = re.sub(r"\bhttps?\b", " ", text[:at.start()] + " " + text[at.end():])
    terms = tuple(w for w in _words(text) if w not in _OPEN and w not in _FILLER)
    checkable = bool(terms or day or site) and not set(terms) & _UNNAMED and not re.search(r"\w e \w", clause)
    return Part(clause, verb, terms, day, site, site_name, mail and bool(terms or day), checkable)


def parts(request: str, today: Optional[Day] = None) -> list:
    out = []
    for clause in _clauses(request):
        part = _part(clause, today or Day.today())
        if not part.verb and out and out[-1].verb in _OPEN and re.match(r"[oa]s? d[aeo]s?\b", _norm(clause)):
            whole = f"{out[-1].verb} {'email ' if out[-1].mail else ''}{clause}"      # "..., depois o do banco"
            part = replace(_part(whole, today or Day.today()), text=clause)
        out.append(part)
    return out


def charged(request: str, goal: str = "", *, opened_before: bool = False) -> list:
    """As partes que ESTE piloto tem de cumprir. Num plano com vários passos, só as que o objetivo dele cita."""
    mine = parts(request)
    if mine and goal and _norm(goal) != _norm(request):
        if not any(p.checkable for p in mine):
            mine = parts(goal) or mine             # "clica nele": quem ele é veio da conversa, no objetivo
        else:
            said = _words(goal)

            def cited(part):
                named = [w for w in _words(part.text) if w not in _FILLER | _OPEN | _OTHER]
                if not named:
                    return any(part.verb[:4] == w[:4] for w in said)
                return sum(w in said for w in named) * 2 >= len(named)
            mine = [p for p in mine if cited(p)] or mine        # objetivo que perdeu o detalhe não perdoa o pedido
    if opened_before and len(mine) > 1 and mine[0].verb in _OPEN:
        mine = mine[1:]                            # abrir o app foi o passo anterior; o piloto já começa dentro dele
    return mine


# ── O que a tela mostrou ──────────────────────────────────────────────────────────────────────────

def _carries(text: str, terms) -> bool:
    return set(terms) <= set(_words(text))


def _no_address(text: str) -> str:
    """O webmail põe a conta no título ("Entrada - aluno@faculdade.exemplo"): não é o nome de quem escreveu."""
    return re.sub(r"\S+@\S+", " ", str(text or ""))


def _on_day(text: str, day: Optional[tuple]) -> bool:
    if day is None:
        return True
    seen = []
    for pattern in _DATES:
        for m in pattern.finditer(_norm(text)):
            month = int(m["m"]) if m["m"].isdigit() else _MONTHS[m["m"]]
            seen.append((int(m["d"]), month, bool(m["stamp"])))
    own = [s for s in seen if s[2]] or seen
    return any(d == day[0] and day[1] in (None, m) for d, m, _ in own)


def _has_day(text: str) -> bool:
    return any(pattern.search(_norm(text)) for pattern in _DATES)


def message_of(url: str) -> Optional[str]:
    """Qual mensagem o endereço do webmail mostra. "" = lista, marcador ou busca; None = não é um webmail conhecido."""
    host = _host(url)
    split = urlsplit(url or "")
    if host == "mail.google.com":
        path = split.fragment.split("?")[0].split("/")
        # #inbox/<id>; marcador e busca levam um nome antes: #label/banco/<id>
        tail = path[2:] if path[0] in ("label", "search", "category", "advanced-search") else path[1:]
        return next((p for p in tail[-1:] if re.fullmatch(r"[A-Za-z0-9]{16,}", p)), "")
    if host.startswith("outlook."):
        found = re.search(r"/(?:id|sxs)/([^/?]+)", split.path)
    elif host.startswith("mail.yahoo."):
        found = re.search(r"/messages/([^/?]+)", split.path)
    else:
        return None
    return found[1] if found else ""


def _echo(url: str, terms) -> bool:
    """O título de uma página de busca repete o que foi digitado, não o que foi encontrado."""
    if any(s in _host(url) for s in _SEARCH_HOSTS):
        return True
    split = urlsplit(url or "")
    return bool(terms) and _carries(unquote(split.query.replace("+", " ")), terms)


def _in_force(acts) -> list:
    """Cliques que levaram à tela atual: do último que trocou de página em diante."""
    out = []
    for act in reversed(acts):
        if act.kind in ("click", "vision_click"):
            out.append(act)
        if act.moved:
            break
    return out


def _shows(part: Part, pages, acts) -> bool:
    page = pages[-1]
    host = _host(page.url)
    if part.site and host != part.site and not ("." in part.site_name and host.endswith("." + part.site)):
        return False
    if not part.terms and not part.day:
        return True
    title, clicks = _no_address(page.title), _in_force(acts)
    header = " ".join([title, *map(_no_address, page.texts[:_HEADER])])

    def dated(name: str) -> bool:
        return _on_day(name if _has_day(name) else header, part.day)

    if part.mail:
        message = message_of(page.url)
        if message == "":
            return False                 # lista, marcador ou busca: nenhuma mensagem está aberta
        opened = [a for a in clicks if (a.role in RECORDS if message is None
                                        else message_of(pages[a.page].url) != message)]
        if any(part.terms and _carries(a.name, part.terms) and dated(a.name) for a in opened):
            return True
        if message is None or not _on_day(header, part.day):
            return False
        return _carries(title, part.terms) if not opened else _carries(header, part.terms)
    for act in clicks:
        if part.terms and _carries(act.name, part.terms) and dated(act.name) and (
                act.moved or act.role in RECORDS or part.verb in _CLICK or not page.url):     # app não tem endereço
            return True
    return bool(part.terms) and not _echo(page.url, part.terms) and _carries(title, part.terms) and dated(title)


def _acted(part: Part, acts, on_web: bool) -> bool:
    if part.verb in _WRITE and on_web:
        return any(a.kind == "type" for a in acts)
    return bool(acts)                    # num app, a conta também entra pelos botões da calculadora


def judge(request: str, pages, acts=(), goal: str = "", *, opened_before: bool = False) -> dict:
    """-> {"state", "wanted": o que faltou, "done": frases do que foi comprovado, "undone": True se uma parte nem
    foi tentada, "loose": partes que pediam um efeito e não têm o que reler}.

    `pages`: uma tela por turno, a última é a atual. `acts`: o que o piloto fez, sem o endereço inicial."""
    pages, acts = list(pages) or [Page()], list(acts)
    mine = charged(request, goal, opened_before=opened_before)
    done, seen, missing, loose, since = [], [], [], [], 0
    undone, unknown = False, 0
    for n, part in enumerate(mine):
        if part.checkable:
            # A última coisa pedida tem de estar na tela agora; as anteriores, ter aparecido no caminho
            turns = [len(pages)] if n == len(mine) - 1 else range(since + 1, len(pages) + 1)
            at = next((k for k in turns if _shows(part, pages[:k], [a for a in acts if a.page < k - 1])), None)
            if at is None:
                missing.append(part)
            else:
                since = at - 1
                done.append(part)
                seen.append(_deed(part, pages[since]))
        elif part.verb and part.verb not in _READ and not _acted(
                part, [a for a in acts if a.page >= since], bool(pages[-1].url)):
            missing.append(part)
            undone = True
        else:
            unknown += 1
            if part.verb and part.verb not in _READ | _SEARCH:
                loose.append(part.text)
    state = MISSING if missing else PROVEN if done and not unknown else UNKNOWN
    named = missing or done
    return {"state": state, "wanted": "; ".join(p.label for p in named), "undone": undone,
            "left": [p.text for p in missing],
            "done": list(dict.fromkeys(seen)), "loose": loose}


# ── O desfecho ────────────────────────────────────────────────────────────────────────────────────

def _deed(part: Part, page: Page) -> str:
    if part.site_name and not part.terms and not part.day:
        return f"Abri o {part.site_name if '.' in part.site_name else part.site_name.title()}"
    head = _no_address(page.title).split(" - ")[0].strip()[:90]
    # Num app o título é o da janela ("WhatsApp"), não o do item
    named = head and (page.url or set(part.terms) & set(_words(head)))
    return f"Abri “{head}”" if named else f"Abri o que você pediu ({part.label})"


def refusal(proof: dict) -> str:
    """O que o piloto lê quando diz "done" cedo demais."""
    if proof["undone"]:
        return f"done RECUSADO: ainda falta fazer uma parte do pedido ({proof['wanted']}). Faca isso antes de concluir."
    return (f"done RECUSADO: a tela ainda nao mostra o que foi pedido ({proof['wanted']}). "
            "Abra exatamente esse item antes de concluir.")


def conclude(proof: dict, acts, say: str, result: str = "") -> dict:
    """"done" do modelo -> desfecho do piloto. A fala de sucesso do modelo nunca passa sozinha.

    done: comprovado, ou sem o que conferir (e a fala diz isso). uncertain: houve efeito e a prova não fechou.
    partial: uma parte do pedido foi comprovada e outra não. fail: o efeito principal não aconteceu.
    O selo "Feito e conferido" é de quem relê o mundo por fora (core/run_context), nunca do piloto."""
    status, said = _outcome(proof, acts, say)
    checked = status == "done"
    return {"ok": checked, "status": status, "say": said, "result": result if checked else said, "proof": proof,
            **({} if checked else {"user_message": said})}


def closed(request: str, goal: str, closing) -> dict:
    """A janela sumiu depois de um ato do piloto. Fechar está comprovado; o resto do pedido, se houver, não."""
    mine = charged(request, goal, opened_before=True)
    rest = [p.text for p in mine if not closing.search(_norm(p.text))]
    if rest and len(rest) < len(mine):
        return conclude({"state": MISSING, "wanted": "; ".join(rest), "left": rest, "undone": True,
                         "done": ["Fechei a janela"], "loose": []}, (), "")
    return {"ok": True, "status": "done", "result": "A janela foi fechada.", "say": "Pronto, fechei a janela."}


def _outcome(proof: dict, acts, say: str) -> tuple:
    done, wanted = proof["done"], proof["wanted"]
    if proof["state"] == PROVEN:
        return "done", ". ".join(done) + "."
    clicks = [a for a in acts if a.kind in ("click", "vision_click")]
    if proof["state"] == MISSING:
        if done:
            left = "não fiz" if proof["undone"] or not clicks else "não conferi"
            return "partial", f"{'. '.join(done)}, mas {left} esta parte: “{'”; “'.join(proof['left'])}”."
        if not clicks:
            return "fail", f"Não fiz o que você pediu ({wanted})." if proof["undone"] \
                else f"Não abri o que você pediu ({wanted})."
        name = re.sub(r"^unread, ", "", clicks[-1].name)[:60].strip()
        return "uncertain", (f"Cliquei em “{name}”" if name else "Cliquei na página") + \
            f", mas não conferi que é o que você pediu ({wanted})."
    said = re.sub(r"^\s*pronto\b[\s,.!:-]*|\s+com sucesso\b", "", str(say or ""), flags=re.I).strip()
    if not said:
        return "done", ""          # sem frase do modelo: a resposta sai do resultado, onde está o dado lido
    said = said[0].upper() + said[1:]
    if proof["loose"]:
        said = f"{said.rstrip('.')}. " + (f"Não conferi esta parte: {'; '.join(proof['loose'])}." if done
                                          else "Não conferi na tela se é o que você pediu.")
    return "done", said
