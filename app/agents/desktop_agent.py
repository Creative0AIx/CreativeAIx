"""
DesktopAgent v16 — Rotinas utilitárias + Few-shot LLM.
- Atalhos sem modelo: minimizar tudo, captura de tela, Alt+Tab, bloquear, volume e música
- Few-shot no prompt LLM (Paint círculo, Calculadora 15+20, Spotify lofi)
- Sem 'Ola!', Paint→LLM, Notepad sem digitar vazio
"""

import json, os, re
from core.ai_client import get_client
from core.config import get_config
from core.json_validator import safe_parse
from core.lexicon import norm
from agents.base_agent import brain_guide, with_procedure


def _build_steps(app, params):
    action_type = (params.get("action_type", "") or "").lower()
    person = params.get("person", "") or ""
    message = params.get("message", "") or params.get("text", "") or ""
    text = params.get("text", "") or message
    steps = []
    n = [0]

    def add(action, p, desc):
        n[0] += 1
        steps.append({"step": n[0], "action": action, "params": p, "description": desc, "agent": "DESKTOP"})

    # So abrir (sem contato nem mensagem): nada de procurar conversa por visao
    only_open = (not person.strip() and not message.strip()
                 and action_type in ("", "open"))

    if app in ("teams", "microsoft teams"):
        add("app_search", {"name": "Microsoft Teams"}, "Abrir Teams")
        add("wait", {"seconds": 5}, "Aguardar")
        if only_open:
            return steps
        add("focus_window", {"title": "Teams"}, "Focar")
        add("wait", {"seconds": 1}, "Aguardar")
        add("vision_click", {"description": "texto 'Chat' na barra lateral esquerda DENTRO do Teams"}, "Chat")
        add("wait", {"seconds": 2}, "Aguardar")
        add("hotkey", {"keys": ["ctrl", "shift", "f"]}, "Filtrar")
        add("wait", {"seconds": 1}, "Aguardar")
        add("type_text", {"text": person}, "Filtrar: " + person)
        add("wait", {"seconds": 2}, "Aguardar")
        add("vision_click", {"description": "conversa com " + person + " DENTRO do Teams"}, "Abrir")
        add("wait", {"seconds": 2}, "Aguardar")
        add("vision_click", {"description": "campo 'Digite uma mensagem' na PARTE INFERIOR DENTRO do Teams"}, "Focar")
        add("wait", {"seconds": 0.5}, "Aguardar")
        if action_type in ("send_message", "write_text", "") and message:
            add("type_text", {"text": message}, "Digitar")
            # Escrever nao e enviar: com action_type=write_text ("escreve oi na conversa") nao ha Enter. O envio
            # (send_message, ou o formato antigo sem action_type) ainda passa pela porta de efeito
            if action_type != "write_text":
                add("wait", {"seconds": 1}, "Aguardar")
                add("hotkey", {"keys": ["enter"], "effect": "enviar"}, "Enviar")
        # "chamada de audio/video" na descricao: a porta de efeito pede confirmacao antes de ligar para alguem
        elif action_type == "call":
            add("vision_click", {"description": "botao de chamada de audio (icone de telefone) DENTRO do Teams"}, "Ligar")
        elif action_type == "video_call":
            add("vision_click", {"description": "botao de chamada de video (icone de camera) DENTRO do Teams"}, "Video")
        add("hotkey", {"keys": ["escape"]}, "Limpar")
        return steps

    if app in ("whatsapp", "whats", "zap"):
        add("app_search", {"name": "WhatsApp"}, "Abrir WhatsApp")
        add("wait", {"seconds": 4}, "Aguardar")
        if only_open:
            return steps
        add("focus_window", {"title": "WhatsApp"}, "Focar")
        add("wait", {"seconds": 1}, "Aguardar")
        add("vision_click", {"description": "campo de pesquisa DENTRO do WhatsApp"}, "Pesquisa")
        add("wait", {"seconds": 1}, "Aguardar")
        add("type_text", {"text": person}, "Pesquisar")
        add("wait", {"seconds": 2}, "Aguardar")
        add("vision_click", {"description": "resultado " + person + " DENTRO do WhatsApp"}, person)
        add("wait", {"seconds": 2}, "Aguardar")
        add("vision_click", {"description": "campo 'Digite uma mensagem' DENTRO do WhatsApp"}, "Focar")
        if message:
            add("type_text", {"text": message}, "Digitar")
            if action_type != "write_text":
                add("hotkey", {"keys": ["enter"], "effect": "enviar"}, "Enviar")
        return steps

    if app in ("notepad", "bloco de notas"):
        add("app_search", {"name": "Bloco de Notas"}, "Abrir Notepad")
        add("wait", {"seconds": 3}, "Aguardar")
        if only_open:
            return steps
        # Notepad do Windows 11 reaproveita a janela aberta (com abas): sem
        # isto o texto caia no documento que o usuario ja estava editando.
        add("blank_document", {"app": "notepad"}, "Garantir documento em branco")
        if text and text.strip():
            # O Bloco de Notas deixa reler: o que entrou é conferido, como na janela já aberta
            add("app_type", {"window_title": "Notas", "text": text, "require_untitled": True,
                             "verify_literal": True}, "Digitar")
        return steps

    if app in ("word", "microsoft word"):
        add("app_search", {"name": "Word"}, "Abrir Word")
        add("wait", {"seconds": 5}, "Aguardar")
        # Ctrl+N na tela inicial cria o documento (antes: clique por visao, 1 chamada de IA)
        add("blank_document", {"app": "word"}, "Documento em branco")
        if text and text.strip():
            add("type_text", {"text": text}, "Digitar")
        return steps

    if app in ("excel", "microsoft excel"):
        add("app_search", {"name": "Excel"}, "Abrir Excel")
        add("wait", {"seconds": 5}, "Aguardar")
        # Ctrl+N na tela inicial cria a pasta (antes: clique por visao, 1 chamada de IA)
        add("blank_document", {"app": "excel"}, "Pasta de trabalho em branco")
        return steps

    if app in ("vscode", "vs code", "visual studio code"):
        add("app_search", {"name": "Visual Studio Code"}, "Abrir VS Code")
        add("wait", {"seconds": 4}, "Aguardar")
        return steps

    generic = {"paint": "Paint", "calculadora": "Calculadora", "calculator": "Calculadora", "spotify": "Spotify"}
    if app in generic:
        if action_type and action_type not in ("open", ""):
            return None
        add("app_search", {"name": generic[app]}, "Abrir " + generic[app])
        add("wait", {"seconds": 3}, "Aguardar")
        return steps

    if app in ("explorer", "explorador"):
        add("hotkey", {"keys": ["win", "e"]}, "Abrir Explorer")
        add("wait", {"seconds": 2}, "Aguardar")
        return steps

    if app == "outlook":
        add("app_search", {"name": "Outlook"}, "Abrir Outlook")
        add("wait", {"seconds": 5}, "Aguardar")
        add("hotkey", {"keys": ["ctrl", "n"]}, "Novo")
        add("wait", {"seconds": 2}, "Aguardar")
        if person:
            add("type_text", {"text": person}, "Para")
            add("hotkey", {"keys": ["tab"]}, "Tab")
        add("hotkey", {"keys": ["tab"]}, "Tab")
        if message:
            add("type_text", {"text": message}, "Corpo")
            # Enviar passa pela porta de efeito (core/action_risk.hotkey_risk); sem mensagem fica o rascunho
            add("hotkey", {"keys": ["ctrl", "enter"], "effect": "enviar"}, "Enviar")
        return steps

    return None


TEXT_EDITORS = ("notepad", "bloco de notas", "word", "wordpad")
# Acoes sobre o documento que JA esta aberto num editor. A rotina do editor so sabe abrir e criar documento em
# branco: "salvar o arquivo no Bloco de Notas" abria um documento NOVO e contava como sucesso (incidente de
# 2026-11-17). Essas acoes vao para o piloto na janela aberta.
EDITOR_ACTS = re.compile(r"\b(?:salv\w*|grav\w*|fech\w*|imprim\w*|renome\w*|export\w*|desfa\w*|refa\w*)\b")

# Configuracoes do Windows: abre a pagina certa direto (ms-settings:), sem procurar no menu
_SETTINGS = re.compile(r"\b(configura\w*|config|ajustes|settings|painel de controle)\b")
# Palavra INTEIRA (\b): "tema" casava dentro de "sistema" e abria Cores.
SETTINGS_PAGES = [
    (r"\b(?:bluetooth|fones?|dispositivos)\b", "ms-settings:bluetooth"),
    (r"\b(?:wi-?fi|rede|redes|internet)\b", "ms-settings:network-status"),
    (r"\b(?:som|audio|volume|microfone|alto-?falante)\b", "ms-settings:sound"),
    (r"\b(?:tela|monitor|video|resolucao|brilho|exibicao|display)\b", "ms-settings:display"),
    (r"\b(?:atualizac\w*|atualizar|update|windows update)\b", "ms-settings:windowsupdate"),
    (r"\b(?:bateria|energia)\b", "ms-settings:powersleep"),
    (r"\b(?:aplicativos?|apps?|programas?)\b", "ms-settings:appsfeatures"),
    (r"\b(?:papel de parede|plano de fundo|fundo de tela)\b", "ms-settings:personalization-background"),
    (r"\b(?:temas?|cores|modo escuro|modo claro|tema escuro)\b", "ms-settings:colors"),
    (r"\b(?:personaliza\w*)\b", "ms-settings:personalization"),
    (r"\b(?:privacidade|seguranca)\b", "ms-settings:privacy"),
    (r"\b(?:data|hora|relogio|fuso)\b", "ms-settings:dateandtime"),
    (r"\b(?:idiomas?|lingua|teclado|regiao)\b", "ms-settings:regionlanguage"),
    (r"\b(?:mouse|touchpad)\b", "ms-settings:mousetouchpad"),
    (r"\b(?:impressoras?|scanner)\b", "ms-settings:printers"),
    (r"\b(?:notificac\w*)\b", "ms-settings:notifications"),
    (r"\b(?:armazenamento|disco|espaco)\b", "ms-settings:storagesense"),
    (r"\b(?:contas?|usuario|login|senha do windows)\b", "ms-settings:accounts"),
    (r"\b(?:acessibilidade)\b", "ms-settings:easeofaccess"),
    (r"\b(?:jogos|game bar|xbox)\b", "ms-settings:gaming-gamebar"),
    (r"\b(?:sistema|sobre o pc|sobre)\b", "ms-settings:about"),
]

# Pedido de INTERAGIR (clicar, ativar, mudar...) com as Configuracoes: nao e so abrir
# uma pagina — vai para o piloto de apps na janela aberta.
_SETTINGS_ACT = re.compile(r"\b(clic\w*|clique|selecion\w*|aperta\w*|marc\w*|ativ\w*|desativ\w*|lig\w*|"
                           r"deslig\w*|mud\w*|troc\w*|alter\w*|escolh\w*|rol\w*|desc[ae]\w*)\b")


def _vault_settings_page(t: str) -> tuple[str, str]:
    """Pagina das Configuracoes ensinada no Obsidian (70 Dicionario/Configuracoes do Windows).
    -> (uri, jeito de falar que casou). 'abre a tela de bloqueio' -> ms-settings:lockscreen."""
    try:
        from core.lexicon import get_lexicon
        best_uri, best_v = "", ""
        for e in get_lexicon().table("Configuracoes do Windows"):
            uri = e.meaning.strip("` ")
            if not uri.startswith("ms-settings:") or uri == "ms-settings:":
                continue                               # so paginas especificas
            for v in e.variants:
                if len(v) > len(best_v) and len(v) >= 3 and re.search(rf"\b{re.escape(v)}\b", t):
                    best_uri, best_v = uri, v          # o jeito de falar mais especifico vence
        return best_uri, best_v
    except Exception:
        return "", ""


def settings_steps(task_text: str):
    """'abra as configuracoes do windows' / 'abre o bluetooth nas configuracoes' -> ms-settings:.
    So para ABRIR: 'clica em sistema', 'ativa o modo escuro' vao para o piloto."""
    from core.lexicon import norm
    t = norm(task_text)
    if not _SETTINGS.search(t):
        return None
    # "configuracoes do youtube/do chrome/do site" nao sao do Windows
    if re.search(r"\b(youtube|chrome|edge|navegador|site|spotify|whatsapp|teams|vs ?code|word|excel|jogo)\b", t) \
            and "windows" not in t:
        return None
    # Nome de varias palavras ensinado no Obsidian ("tela de bloqueio") e mais especifico que a
    # lista em codigo ("tela" -> Video); palavra solta: a lista em codigo vem primeiro.
    vault_uri, vault_v = _vault_settings_page(t)
    code_uri = next((u for pat, u in SETTINGS_PAGES if re.search(pat, t)), "")
    page = (vault_uri if " " in vault_v else "") or code_uri or vault_uri or "ms-settings:"
    steps = [{"step": 1, "action": "open_path", "params": {"path": page},
              "description": "Abrir Configurações do Windows" + ("" if page == "ms-settings:" else f" ({page.split(':')[1]})"),
              "agent": "DESKTOP"}]
    if _SETTINGS_ACT.search(t):
        # Abre a pagina mais proxima e o piloto termina o pedido (clicar/ativar) nela
        steps += [{"step": 2, "action": "app_task", "params": {"goal": task_text, "app": "configuracoes"},
                   "description": f"Nas Configurações: {task_text[:50]}", "agent": "DESKTOP"}]
    return steps


_DO_MORE = re.compile(r"\b(escrev\w*|digit\w*|preench\w*|anot\w*|coloc\w*|bot[ae]|insir\w*|cri[ae]\w* uma? "
                      r"(?:tabela|lista|planilha)|calcul(?:e|a|ar|ando)|clic\w*|selecion\w*|toc\w*|pesquis\w*|procur\w*|"
                      r"desenh\w*|mand\w*|envi\w*)\b")
_FILLER = frozenset("o a os as um uma no na de do da para pra por favor mim me ai aqui la agora ja pronto so isso "
                    "tambem depois entao e abra abre abrir".split())
TYPING_ACTIONS = ("app_type", "type_text", "vision_type", "uia_type", "app_task")


def editor_without_text(task: str) -> str:
    """O editor citado quando a pessoa manda escrever nele sem dizer o quê (o texto vem da etapa anterior)."""
    from core.lexicon import norm
    said = norm(task)
    editor = next((app for name, app in _NAMED_APPS.items() if _said(said, (name,)) and app in TEXT_EDITORS), "")
    return editor if editor and _DO_MORE.search(said) and not _dictated(task) else ""


def _dictated(task: str) -> str:
    """Modo local: o Maestro só escolhe o agente, então ninguém separou o texto a escrever. O modelo local copia
    esse texto do pedido; palavra que não está no pedido não entra (nada de texto inventado na janela da pessoa)."""
    from core.ai_client import local_brain
    from core.lexicon import norm
    said = norm(task)
    if not local_brain() or not (_DO_MORE.search(said) or ":" in task):
        return ""
    schema = {"type": "object", "additionalProperties": False, "required": ["texto"],
              "properties": {"texto": {"type": "string"}}}
    try:
        raw = get_client().message(
            model=local_brain(), max_tokens=600, json_schema=schema, agent="DESKTOP",
            system=("Copie do pedido só o texto que a pessoa quer ver escrito no programa, com as palavras dela, sem "
                    "o comando (abrir, anotar, escrever). Se ela só quer abrir o programa, responda vazio."),
            user_content=task[:2000])
        text = json.loads(raw)["texto"].strip()
    except Exception:
        return ""
    words = norm(text).split()
    # "escreve um resumo", "uma lista de compras": pede um texto, não dita essas palavras (só com ":" ou aspas)
    if words and not re.search(r"[:\"“”]", task) and (
            words[0] in ("um", "uma") or re.search(rf"\bum[a]? {re.escape(' '.join(words))}\b", said)):
        return ""
    # O pedido inteiro devolvido como texto é o comando, não o ditado: "escreve no bloco de notas" ia para a janela
    return text if words and all(word in said.split() for word in words) and words != said.split() else ""


def asks_more_than_open(text: str) -> bool:
    """"Abre a calculadora e faz 45 vezes 12": sobra algo depois do "e", fora nomes de programa e palavras de ligação.
    Uma lista de verbos deixava passar, e o app dizia "feito" só por ter aberto o programa."""
    from core.lexicon import norm
    parts = re.split(r"\b(?:e|depois|entao)\b", norm(text), maxsplit=1)
    names = "|".join(map(re.escape, sorted(_NAMED_APPS, key=len, reverse=True)))
    left = re.sub(rf"\b(?:{names})\b", " ", parts[1]) if len(parts) > 1 else ""
    return any(word not in _FILLER for word in re.findall(r"\w+", left))


def _then_do_rest(steps: list, app: str, task_text: str, params: dict) -> list:
    """Rotina de ABRIR + o resto do pedido. As rotinas so abrem o app; quando o
    pedido tambem manda escrever/preencher/clicar ("abre o Excel e preenche as
    colunas"), o piloto de apps faz o resto NA janela que acabou de abrir."""
    from core.lexicon import norm
    if any(s["action"] in TYPING_ACTIONS for s in steps):
        return steps
    t = norm(task_text)
    after_open = re.split(r"\b(?:e|depois|entao)\b", t, maxsplit=1)
    rest = after_open[1] if len(after_open) > 1 else ""
    wants = (params.get("text") or params.get("message")) or asks_more_than_open(task_text) or _DO_MORE.search(rest or t)
    if not wants or app in ("notepad", "bloco de notas"):
        return steps
    from core.lexicon import get_lexicon
    key = get_lexicon().app_key(app) or app
    return steps + [{"step": len(steps) + 1, "action": "app_task",
                     "params": {"goal": task_text, "app": key},
                     "description": f"Fazer no {app}: {task_text[:50]}", "agent": "DESKTOP"}]


def vault_steps(name: str) -> list:
    """Abre pelo link do Obsidian e confere a janela: o titulo traz o nome do cofre."""
    from core.obsidian_vaults import vault_uri
    return [{"step": 1, "action": "open_path", "params": {"path": vault_uri(name)},
             "description": f"Abrir o cofre {name} no Obsidian", "agent": "DESKTOP"},
            {"step": 2, "action": "focus_window", "params": {"title": name, "timeout": 12},
             "description": f"Confirmar a janela do cofre {name}", "agent": "DESKTOP"}]


def continue_steps(cont: dict, task_text: str, params: dict) -> list:
    """Passos para continuar numa janela ja aberta (sem reabrir o app).
    Editor de texto + texto pedido -> digita no MESMO documento; qualquer outra
    coisa (tocar a musica de baixo, calcular, clicar...) -> piloto de apps."""
    title = cont.get("title", "")
    key = (cont.get("key") or "").lower()
    text = (params.get("text") or params.get("message") or "").strip()
    from core.lexicon import norm
    t = norm(task_text)
    # "abre o Excel" com o Excel ja aberto: so trazer para a frente (nada de reabrir).
    # "voltar para a tela anterior" e NAVEGAR dentro do app (piloto), nao trazer a janela.
    from core.chat_targets import blank_document_request, continued_literal
    blank = blank_document_request(task_text)
    text = text or (continued_literal(task_text) if key in TEXT_EDITORS or "bloco de notas" in title.lower() else "")
    if not text and blank is None and re.match(r"^(?:abr\w*|mostr\w*|traz\w*|traga|volt\w* (?:pro|para|ao|a)|vai (?:pro|para|no|na)|"
                             r"foc\w*|ir (?:pro|para))\b", t) \
            and not re.search(r"\b(clic|selecion|digit|escrev|preench|toc|pesquis|procur|marc|aperta)", t) \
            and not re.search(r"\b(anterior|atras|pagina|tela|inicio|menu|aba|item|opcao|secao)\b", t):
        return [{"step": 1, "action": "focus_window", "params": {"hwnd": cont.get("hwnd"), "title": title},
                 "description": f"Trazer {title[:40]} para a frente", "agent": "DESKTOP"}]
    editor = key in TEXT_EDITORS or "bloco de notas" in title.lower() or "word" in title.lower()
    notepad = key in ("notepad", "bloco de notas") or "bloco de notas" in title.lower()
    if editor and not text and cont.get("hwnd"):
        if blank is not None:
            # Sem modelo e com prova: o motor cria a aba, confere que as anteriores continuam e vincula a nova
            return [{"step": 1, "action": "focus_window", "params": {"hwnd": cont.get("hwnd"), "title": title},
                     "description": f"Voltar para {title[:40]}", "agent": "DESKTOP"},
                    {"step": 2, "action": "blank_document",
                     "params": {"app": "notepad" if notepad else "word", "require_target": True,
                                "require_new": blank["new"]},
                     "description": "Abrir um documento em branco", "agent": "DESKTOP"}]
    if not (text and editor):
        return [{"step": 1, "action": "app_task",
                 "params": {"goal": task_text, "hwnd": cont.get("hwnd"), "title": title},
                 "description": f"Continuar em {title[:30]}: {task_text[:50]}", "agent": "DESKTOP"}]
    if cont.get("last_text"):
        text = "\n\n" + text          # continua abaixo do que ja foi escrito
    typing = {"window_title": title, "hwnd": cont.get("hwnd"), "text": text,
              "expect_title": title, "tab_identity": cont.get("tab_identity")}
    if notepad and cont.get("tab_identity"):
        typing["verify_literal"] = True       # o Bloco de Notas deixa reler o documento: confere o que entrou
    return [{"step": 1, "action": "focus_window",
             "params": {"hwnd": cont.get("hwnd"), "title": title},
             "description": f"Voltar para {title[:40]}", "agent": "DESKTOP"},
            {"step": 2, "action": "app_type", "params": typing,
             "description": "Digitar", "agent": "DESKTOP"}]


# Atalhos sem modelo: (falas, teclas, repetições, descrição). Falas sem acento, comparadas por palavra inteira:
# "a reunião mudou para sexta" não é "mudo" e não tira o som do computador
_UTILITIES = (
    (("minimize tudo", "minimizar tudo", "minimizar todas", "minimize todas", "mostrar desktop",
      "mostrar area de trabalho"), ["win", "d"], 1, "Minimizar tudo (Win+D)"),
    (("volta pra tela", "trocar janela", "alt tab", "janela anterior"), ["alt", "tab"], 1, "Alt+Tab"),
    (("bloquear tela", "bloquear pc", "bloquear o computador", "lock", "travar tela"),
     ["win", "l"], 1, "Bloquear (Win+L)"),
    (("aumentar volume", "aumentar o volume", "aumenta o volume", "aumente o volume", "volume mais alto"),
     ["volumeup"], 3, "Vol+"),
    (("diminuir volume", "diminuir o volume", "diminui o volume", "diminua o volume", "abaixar volume",
      "abaixar o volume", "abaixa o volume", "abaixe o volume"), ["volumedown"], 3, "Vol-"),
    (("mutar", "silenciar", "mudo"), ["volumemute"], 1, "Mutar"),
)
# Som que já está no player: (verbo, ação, descrição). O pedido inteiro precisa ser isso: "toca a música do Queen"
# escolhe uma música e é do piloto; "volta para a tela anterior" não fala de música.
_SOUND = r"(?:musica|som|faixa|cancao|podcast|audio|spotify|reproducao)"
_MEDIA = (
    (r"(?:pausa\w*|pause|para|pare|parar|interromp\w*)", "pause", "Pausar"),
    (r"(?:despaus\w*|continu\w*|retom\w*|solt\w*|volt\w* a tocar|(?:da|de|dar|aperta o?) ?play n?|toca\w* de novo)", "play", "Tocar"),
    (r"(?:pul\w*|avanc\w*|(?:passa\w*|vai|toca\w*|bota|coloca|poe) (?:para |pra )?a? ?proxim[oa]|proxim[oa])", "next", "Próxima faixa"),
    (r"volt\w*", "previous", "Faixa anterior"),
)
_PREVIOUS = re.compile(rf"(?:(?:volt\w*|toca\w*|passa\w*|vai) )?(?:(?:para|pra) )?(?:a )?{_SOUND} anterior")
_POLITE = re.compile(r"^(?:(?:agora|por favor|ai|entao|e)\s+)+|(?:\s+(?:por favor|pra mim|para mim|ai|agora))+$")


def media_step(task: str):
    """"pause a música" / "no Spotify, despausar a música" -> ação de mídia. None: o pedido é outra coisa."""
    from core.chat_targets import _CONTINUED
    said = norm(_CONTINUED.sub("", str(task or "").strip(), count=1)).strip(" .!?")
    said = re.sub(r"[,.]", "", _POLITE.sub("", said)).strip()
    app = "spotify" if "spotify" in norm(str(task)) else ""
    said = re.sub(r"\s+(?:no|do) spotify$", "", said)
    found = ("previous", "Faixa anterior") if _PREVIOUS.fullmatch(said) else next(
        ((do, text) for verb, do, text in _MEDIA
         if re.fullmatch(rf"{verb}(?: ?(?:n?[ao]|ess[ae]|est[ae]|minha))? ?{_SOUND}", said)), None)
    if found is None:
        return None
    return {"step": 1, "action": "media", "params": {"do": found[0], **({"app": app} if app else {})},
            "description": found[1], "agent": "DESKTOP"}


# "feche todas as abas" é outro pedido: só o computador inteiro é recusado
_CLOSE_ALL = re.compile(r"\b(?:feche|fecha|fechar) (?:tudo\b|(?:todos|todas)(?: os| as)?"
                        r"(?: (?:programas|aplicativos|apps|janelas)\b|$))")
CLOSE_ALL_ANSWER = ("Não fecho tudo de uma vez: dá para perder trabalho não salvo. Diga quais programas fechar, "
                    "ou peça para minimizar tudo.")


def _said(text, phrases):
    return re.search(r"\b(?:" + "|".join(map(re.escape, phrases)) + r")\b", text)


def _utility_steps(task_lower):
    s = lambda n, a, p, d: {"step": n, "action": a, "params": p, "description": d, "agent": "DESKTOP"}
    said = norm(task_lower)
    media = media_step(task_lower)
    if media:
        return [media]

    if _said(said, ("print da tela", "screenshot", "captura de tela", "tire um print", "tirar print")):
        # Acao declarativa (destino fixo no motor): run_python e reprovado pelo validador e pelo motor
        return [s(1, "screenshot", {"reveal": True}, "Capturar a tela na Área de Trabalho")]
    for phrases, keys, times, description in _UTILITIES:
        if _said(said, phrases):
            return [s(n, "hotkey", {"keys": list(keys)}, description) for n in range(1, times + 1)]
    return None


# Programa citado no pedido, pela palavra inteira: "excelente" não abre o Excel nem "password" o Word
_NAMED_APPS = {
    "teams": "teams", "whatsapp": "whatsapp", "whats": "whatsapp", "notepad": "notepad",
    "bloco de notas": "notepad", "word": "word", "excel": "excel", "vscode": "vscode", "vs code": "vscode",
    "paint": "paint", "calculadora": "calculadora", "spotify": "spotify", "explorer": "explorer",
}
# Pedido que vai além de abrir o programa (desenhar, tocar)
_MORE_THAN_OPEN = re.compile(r"\b(?:desenh\w*|pint\w*|som\b|toc\w*|toqu\w*|play\b|ouc\w*)")


PROMPT_FALLBACK = (
    "Voce e o DESKTOP AGENT — especialista em operar apps Windows.\n"
    "Pense como humano: o que faria passo a passo?\n\n"
    "ACOES:\n"
    "app_search(name) | app_type(window_title, text) | focus_window(title)\n"
    "vision_click(description) | vision_type(description, text)\n"
    "type_text(text) | hotkey(keys) | wait(seconds)\n"
    "Volume sao TECLAS, sem abrir programa nem clicar: volumeup, volumedown, volumemute. "
    "Ex.: {\"action\":\"hotkey\",\"params\":{\"keys\":[\"volumeup\"]}}\n"
    "Musica que ja esta no player: media(do), com do = play (tocar, despausar), pause, next ou previous.\n"
    "O app recusa estes atalhos (win, win+r, win+x, win+s, win+q, ctrl+esc, ctrl+shift+esc): para abrir um programa "
    "use app_search.\n\n"

    "Faca so o que a TAREFA pede: se ela manda abrir, abra e pare. Os exemplos mostram o formato, nao o que fazer.\n\n"

    "═══ EXEMPLOS (few-shot) ═══\n\n"

    # Todo exemplo abria E fazia algo, e o modelo copiava a conta do exemplo num pedido que só abria
    "Tarefa: 'abre o bloco de notas'\n"
    '{"steps":['
    '{"step":1,"action":"app_search","params":{"name":"Bloco de Notas"},"description":"Abrir"},'
    '{"step":2,"action":"wait","params":{"seconds":3},"description":"Aguardar"}'
    ']}\n\n'

    "Tarefa: 'abra o paint e selecione a ferramenta circulo'\n"
    '{"steps":['
    '{"step":1,"action":"app_search","params":{"name":"Paint"},"description":"Abrir Paint"},'
    '{"step":2,"action":"wait","params":{"seconds":4},"description":"Aguardar"},'
    '{"step":3,"action":"vision_click","params":{"description":"ferramenta Circulo ou Oval DENTRO do Paint"},"description":"Selecionar circulo"}'
    ']}\n\n'

    "Tarefa: 'abra a calculadora e calcule 15+20'\n"
    '{"steps":['
    '{"step":1,"action":"app_search","params":{"name":"Calculadora"},"description":"Abrir"},'
    '{"step":2,"action":"wait","params":{"seconds":3},"description":"Aguardar"},'
    '{"step":3,"action":"vision_click","params":{"description":"botao 1 na calculadora"},"description":"1"},'
    '{"step":4,"action":"vision_click","params":{"description":"botao 5 na calculadora"},"description":"5"},'
    '{"step":5,"action":"vision_click","params":{"description":"botao + na calculadora"},"description":"+"},'
    '{"step":6,"action":"vision_click","params":{"description":"botao 2 na calculadora"},"description":"2"},'
    '{"step":7,"action":"vision_click","params":{"description":"botao 0 na calculadora"},"description":"0"},'
    '{"step":8,"action":"vision_click","params":{"description":"botao = na calculadora"},"description":"="}'
    ']}\n\n'

    "Tarefa: 'abra o spotify e toque musica lofi'\n"
    '{"steps":['
    '{"step":1,"action":"app_search","params":{"name":"Spotify"},"description":"Abrir"},'
    '{"step":2,"action":"wait","params":{"seconds":5},"description":"Aguardar"},'
    '{"step":3,"action":"vision_click","params":{"description":"campo Pesquisar DENTRO do Spotify"},"description":"Pesquisa"},'
    '{"step":4,"action":"wait","params":{"seconds":1},"description":"Aguardar"},'
    '{"step":5,"action":"type_text","params":{"text":"lofi"},"description":"lofi"},'
    '{"step":6,"action":"hotkey","params":{"keys":["enter"]},"description":"Buscar"},'
    '{"step":7,"action":"wait","params":{"seconds":2},"description":"Aguardar"},'
    '{"step":8,"action":"vision_click","params":{"description":"primeira playlist DENTRO do Spotify"},"description":"Tocar"}'
    ']}\n\n'

    "REGRAS:\n"
    "- SEMPRE wait(3-5) apos abrir app\n"
    "- Descricoes DENTRO DO APP (nunca taskbar)\n"
    "- NUNCA invente texto que o usuario nao pediu\n"
    "- Maximo 15 passos. JSON puro.\n\n"
    '{"steps":[{"step":1,"description":"...","action":"...","params":{}}]}'
)


class DesktopAgent:
    def __init__(self):
        self._config = get_config()
        self._client = None
        self.model = self._config.get_model("desktop")
        self.effort = self._config.get_effort("desktop")
        self.name = "DESKTOP"

    def plan(self, task, context=None):
        """
        Subagentes: AppResolver (qual app) e ContentComposer (texto pronto)
        preparam a entrada; ScreenGuard revisa os passos antes de executar.
        """
        from agents.subagents import AppResolver, ContentComposer, ScreenGuard
        params = dict(task.get("params") or {}) if isinstance(task, dict) else {}
        if isinstance(context, dict) and "app" in context:
            params = dict(context)
        task_text = task.get("task", "") if isinstance(task, dict) else str(task)

        from core.chat_targets import browser_plan
        if browser_plan(task_text):
            return {"agent": "DESKTOP", "steps": [{"step": 1, "agent": "DESKTOP", "action": "app_search",
                    "params": {"name": "navegador padrão"}, "description": "Abrir navegador padrão"}]}
        if params.get("app_id"):
            name = str(params.get("app_name") or "")
            return {"agent": "DESKTOP", "steps": [{"step": 1, "agent": "DESKTOP", "action": "app_search",
                    "params": {"name": name, "app_id": str(params["app_id"])}, "description": f"Abrir {name}"}]}
        if params.get("vault"):
            return {"steps": vault_steps(params["vault"]), "agent": "DESKTOP"}
        if isinstance(params.get("existing"), dict):
            from core.existing_targets import existing_steps
            steps = existing_steps(params["existing"])
            return {"steps": steps, "agent": "DESKTOP",
                    **({} if steps else {"error": "O alvo nao existe mais; nada foi aberto."})}

        from core.chat_targets import literal_notepad, replace_notepad
        replacement = replace_notepad(task_text)
        if replacement is not None and params.get("replace_document") == replacement:
            cont = params.get("continue") or {}
            return {"agent": "DESKTOP", "steps": [{"step": 1, "action": "replace_document_literal",
                    "description": "Substituir texto na aba confirmada", "agent": "DESKTOP",
                    "params": {"hwnd": cont.get("hwnd"), "text": replacement, "tab_identity": cont.get("tab_identity")}}]}
        literal = literal_notepad(task_text)
        if literal is not None:
            steps = _build_steps("notepad", {"text": literal, "action_type": "write_text"})
            steps[-1]["params"]["verify_literal"] = True
            steps[-2]["params"]["require_target"] = True
            steps[-2]["params"]["require_new"] = bool(re.search(r"\bnovo documento em branco\b", task_text, re.I))
            cont = params.get("continue") or {}
            if cont.get("key") == "notepad" and cont.get("hwnd"):
                steps = [{"step": 1, "action": "focus_window",
                          "params": {"hwnd": cont["hwnd"], "title": cont.get("title", "")},
                          "description": "Retomar a janela confirmada", "agent": "DESKTOP"}] + steps[2:]
                for i, step in enumerate(steps, 1):
                    step["step"] = i
            guard = ScreenGuard().run(steps)
            return {"steps": guard.data["steps"] if guard.ok else [], "agent": "DESKTOP",
                    **({} if guard.ok else {"error": guard.summary})}
        # Pausar, despausar e trocar de faixa não dependem de achar o botão na janela
        media = media_step(task_text)
        if media:
            return {"agent": "DESKTOP", "steps": [media]}
        # Continuacao da conversa: age na MESMA janela do pedido anterior
        cont = params.get("continue") or {}
        if cont.get("type") == "app":
            steps = continue_steps(cont, task_text, params)
            guard = ScreenGuard().run(steps)
            return {"steps": guard.data["steps"], "agent": "DESKTOP",
                    "subagents": [ScreenGuard().trace(True, f"continuar em \"{cont.get('title', '')[:50]}\""),
                                  guard]}

        app_t = AppResolver().run(task_text, params)
        text_t = ContentComposer().run(params)
        params = text_t.data["params"]
        if params.get("app"):
            params["app"] = app_t.data["app"]

        if isinstance(task, dict):
            task = {**task, "params": params}
        if isinstance(context, dict) and "app" in context:
            context = params
        result = self._plan_steps(task, context)

        traces = [app_t, text_t]
        if result.get("steps"):
            guard = ScreenGuard().run(result["steps"])
            traces.append(guard)
            result["steps"] = guard.data["steps"]
            if not guard.ok:
                result = {"steps": [], "agent": "DESKTOP",
                          "error": f"ScreenGuard reprovou os passos: {guard.summary}"}
        result["subagents"] = traces
        return result

    def _plan_steps(self, task, context=None):
        params = {}
        task_text = task
        if isinstance(task, dict):
            params = task.get("params", {})
            task_text = task.get("task", str(task))
        if isinstance(context, dict) and "app" in context:
            params = context

        app = (params.get("app", "") or "").lower().strip()
        task_lower = str(task_text).lower()

        sett = settings_steps(str(task_text)) or (settings_steps(app) if app else None)
        if sett:
            print(f"  [DESKTOP] Configurações do Windows: {sett[0]['params']['path']}")
            return {"steps": sett, "agent": "DESKTOP"}

        # "abra a pasta downloads" / "abra C:\projetos": abre direto, sem
        # digitar no menu Iniciar (fragil) nem navegar pelo Explorer.
        from core.paths import is_open_folder_request, extract_path
        if is_open_folder_request(str(task_text)):
            path = extract_path(str(task_text))
            print(f"  [DESKTOP] Abrir caminho direto: {path}")
            return {"steps": [{"step": 1, "action": "open_path", "params": {"path": path},
                               "description": f"Abrir {path}", "agent": "DESKTOP"}],
                    "agent": "DESKTOP"}

        if app in TEXT_EDITORS and EDITOR_ACTS.search(norm(str(task_text))):
            from core.lexicon import get_lexicon
            key = get_lexicon().app_key(app) or app
            text = (params.get("text") or params.get("message") or "").strip()
            # The pilot owns the entire editing effect. Opening is the only
            # permitted preparatory action, otherwise the same text can be written twice.
            steps = (_build_steps(app, {"action_type": "open"}) or [])[:2] if text else []
            steps.append({"step": len(steps) + 1, "action": "app_task", "params": {"goal": str(task_text), "app": key},
                          "description": f"No {app} aberto: {str(task_text)[:50]}", "agent": "DESKTOP"})
            print(f"  [DESKTOP] Editor aberto: {len(steps)} steps")
            return {"steps": steps, "agent": "DESKTOP"}

        if app:
            steps = _build_steps(app, params)
            if not steps and (params.get("action_type") or "").lower() not in ("", "open"):
                # Rotina so sabe ABRIR: abre e o piloto de apps faz o resto na janela
                # ("abre a calculadora e calcula 15% de 200"). Antes caia no modo de
                # cliques "chutados" pela visao.
                steps = _build_steps(app, {**params, "action_type": "open", "text": "", "message": ""})
            if steps:
                steps = _then_do_rest(steps, app, str(task_text), params)
                print(f"  [DESKTOP] Rotina: {len(steps)} steps ($0)")
                return {"steps": steps, "agent": "DESKTOP"}

        said = norm(str(task_text))
        if _CLOSE_ALL.search(said):
            return {"steps": [], "agent": "DESKTOP", "error": CLOSE_ALL_ANSWER, "final": True}
        util = _utility_steps(task_lower)
        if util:
            print(f"  [DESKTOP] Utilitário: {len(util)} steps ($0)")
            return {"steps": util, "agent": "DESKTOP"}

        for kw, detected in _NAMED_APPS.items():
            if _said(said, (kw,)):
                if detected in ("paint", "spotify") and _MORE_THAN_OPEN.search(said):
                    break
                text = _dictated(str(task_text)) if detected == "notepad" else ""
                steps = _build_steps(detected, {"app": detected, "action_type": "write_text" if text else "open",
                                                "text": text})
                if steps:
                    return {"steps": _then_do_rest(steps, detected, str(task_text), params),
                            "agent": "DESKTOP"}

        print("  [DESKTOP] LLM fallback ($)")
        try:
            from core.action_policy import blocked_hotkey
            asked = f"TAREFA: {task_text}{brain_guide('DESKTOP', task_text)}\n"
            for again in ("", "O plano anterior usou um atalho que o app recusa. Refaça sem ele: app_search abre programas.\n"):
                raw = (self._client or get_client()).message(
                    model=self.model, system=with_procedure(PROMPT_FALLBACK, "DESKTOP"),
                    user_content=asked + again + "JSON puro.", max_tokens=8000, effort=self.effort, agent="DESKTOP",
                )
                plan = safe_parse(raw, self.model)
                # o mesmo que em Arquivos: o motivo da recusa volta uma vez, em vez de o pedido morrer no validador
                if not any(st.get("action") == "hotkey" and blocked_hotkey((st.get("params") or {}).get("keys"))
                           for st in plan.get("steps", [])):
                    break
            for st in plan.get("steps", []): st["agent"] = "DESKTOP"
            return {"steps": plan.get("steps", []), "agent": "DESKTOP"}
        except Exception as ex:
            return {"steps": [], "error": str(ex), "agent": "DESKTOP"}