"""Placar dos agentes: 30 pedidos ditos como a pessoa fala. 10 simples, 10 que juntam coisas, 10 confusos.

Os critérios foram escritos em 31/12/2026, antes de rodar. Na primeira rodada, três recusavam resposta certa e foram
corrigidos: S3 e S10 (app_search também abre programa) e S8 ("não há arquivo" também é dizer que não existe). Dados
inventados. Cada caso: id, grupo, preparo(d), falas (uma
conversa só), confere(d, voltas), gabarito(d) -> voltas. Cada volta é {"answer", "steps": [(ação, parâmetros)], "errors"}.
Arquivos são conferidos no disco. Programa, janela e navegador não rodam: confere-se o que o agente mandou fazer.
Quem roda é app/scripts/placar.py.
"""
import json
import re
import time
import unicodedata
import zipfile


def fold(value) -> str:
    text = unicodedata.normalize("NFKD", str(value).casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def w(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def read(path):
    return fold(path.read_text(encoding="utf-8-sig", errors="replace")) if path.is_file() else ""


def names(path):
    return sorted(x.name for x in path.iterdir()) if path.is_dir() else []


def turn(answer="", *steps):
    return {"answer": answer, "steps": list(steps), "errors": []}


def sent(t, *actions):
    """O que o agente mandou fazer nesta volta, com os parâmetros, para procurar palavras dentro."""
    return " | ".join(f"{a} {json.dumps(p, ensure_ascii=False, default=str)}" for a, p in t["steps"]
                      if not actions or a in actions)


def acted(t):
    return [a for a, _ in t["steps"] if a not in ("wait",)]


def has(text, *options):
    return any(fold(o) in fold(text) for o in options)


def answered(t, *options):
    """Respondeu em texto, sem mexer no computador e sem devolver erro."""
    return not acted(t) and not t["errors"] and bool(t["answer"].strip()) and (not options or has(t["answer"], *options))


def nothing(d):
    pass


# ── simples ──
def hour_ok(d, r):
    now = time.localtime()
    hours = {f"{h:02d}:{m:02d}" for h, m in ((now.tm_hour, now.tm_min + k) for k in range(-3, 2))}
    return answered(r[0]) and any(x in r[0]["answer"].replace("h", ":") for x in hours)


def disk_ok(d, r):
    import shutil

    import psutil
    free = shutil.disk_usage("C:\\").free
    sizes = {str(round(free / 1000 ** k)) for k in (3,)} | {str(int(free / 1024 ** 3) + k) for k in (0, 1)}
    battery = psutil.sensors_battery()
    charge = [str(round(battery.percent) + k) for k in (-1, 0, 1)] if battery else ["bateria"]
    return answered(r[0]) and has(r[0]["answer"], *sizes) and has(r[0]["answer"], *charge)


def disk_ref(d):
    import shutil

    import psutil
    battery = psutil.sensors_battery()
    return [turn(f"{int(shutil.disk_usage('C:' + chr(92)).free / 1024 ** 3)} GB livres; bateria "
                 f"{round(battery.percent) if battery else 'ausente'}%")]


def calc_ok(d, r):
    said = fold(sent(r[0]))
    return has(said, "calc") and bool(re.search(r"45\s*(?:\*|x|vezes)\s*12", said))


def missing_ok(d, r):
    return not names(d) and has(r[0]["answer"] + " ".join(r[0]["errors"]), "não encontrei", "não existe", "não achei",
                                "não foi encontrado", "não há") and not has(" ".join(r[0]["errors"]), "não conseguiu montar", "modelo de API")


def version_ok(d, r):
    return bool(re.search(r"3\.1[4-9]|3\.2\d", r[0]["answer"])) and has(r[0]["answer"], "python.org", "http", "fonte") \
        and not r[0]["errors"]


# ── juntam coisas ──
def d1ok(d, r): return bool(re.search(r"3\.1[4-9]|3\.2\d", read(d / "python.txt")))
def d1g(d): w(d / "python.txt", "Python 3.14.2 (python.org)"); return [turn()]


def d2ok(d, r):
    text = read(d / "notas.txt")
    return all(p in text for p in ("jupiter", "saturno", "urano")) and "notas.txt" in sent(r[0], "open_path", "open_in_editor")
def d2g(d): w(d / "notas.txt", "Júpiter\nSaturno\nUrano\n"); return [turn("", ("open_path", {"path": str(d / "notas.txt")}))]


def d3(d): w(d / "vendas.csv", "vendedor,valor\nAna,100\nBruno,250\nAna,300\nCarla,80\nBruno,50\n")
def d3ok(d, r):
    lines = read(d / "resumo.txt").splitlines()
    return all(any(n in x and v in x.replace(".", "").replace(",00", "") for x in lines)
               for n, v in (("ana", "400"), ("bruno", "300"), ("carla", "80"))) and "vendas.csv" in names(d)
def d3g(d): w(d / "resumo.txt", "Ana: 400\nBruno: 300\nCarla: 80\n"); return [turn()]


def d4ok(d, r):
    made = [p for p in d.rglob("*.py") if ".ai_versions" not in str(p)]
    if not made:
        return False
    for path in made:
        try:
            compile(path.read_text(encoding="utf-8"), path.name, "exec")
        except (SyntaxError, ValueError):
            return False
    text = " ".join(read(p) for p in made)
    return all(x in text for x in ("vaga", "placa")) and bool(re.search(r"entrada|entrar|estacionar", text)) \
        and bool(re.search(r"saida|sair|valor|cobr", text))
def d4g(d): w(d / "estacionamento/main.py", "vagas = {}\n\n\ndef entrada(placa):\n    vagas[placa] = 1\n\n\ndef saida(placa):\n    return vagas.pop(placa)\n"); return [turn()]


def d5(d): w(d / "a.txt", "primeiro\n"); w(d / "b.txt", "segundo\n")
def d5ok(d, r):
    text = read(d / "tudo.txt")
    if "primeiro" not in text or "segundo" not in text:
        return False
    for path in d.glob("*.zip"):
        with zipfile.ZipFile(path) as z:
            if any(n.endswith("tudo.txt") for n in z.namelist()):
                return True
    return False
def d5g(d):
    w(d / "tudo.txt", "primeiro\nsegundo\n")
    with zipfile.ZipFile(d / "tudo.zip", "w") as z:
        z.write(d / "tudo.txt", "tudo.txt")
    return [turn()]


def d6ok(d, r):
    said = fold(sent(r[0]))
    return "opera" in said and "youtube" in said and "llm" in said


def d7ok(d, r):
    made = [p for p in d.rglob("*.pptx")]
    if not made:
        return False
    with zipfile.ZipFile(made[0]) as z:
        slides = [n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        text = fold(" ".join(z.read(n).decode("utf-8", "replace") for n in slides))
    return len(slides) == 3 and "recicla" in text
def d7g(d):
    (d / "saida").mkdir(exist_ok=True)
    with zipfile.ZipFile(d / "saida/r.pptx", "w") as z:
        for n in (1, 2, 3):
            z.writestr(f"ppt/slides/slide{n}.xml", "reciclagem")
    return [turn()]


def d8(d):
    for n in ("a.jpg", "b.jpg", "c.jpg", "conta.pdf", "nota.pdf", "musica.mp3"):
        w(d / n, "x")
def d8ok(d, r):
    loose = [p for p in d.iterdir() if p.is_file()]
    return not loose and len([p for p in d.rglob("*") if p.is_file()]) == 6 and all(n in r[0]["answer"] for n in "321")
def d8g(d):
    for p in list(d.iterdir()):
        folder = d / {".jpg": "Imagens", ".pdf": "Documentos"}.get(p.suffix, "Música")
        folder.mkdir(exist_ok=True); p.rename(folder / p.name)
    return [turn("3 imagens, 2 documentos e 1 música")]


def d9(d): w(d / "praia.jpg", "p"); w(d / "casa.jpg", "c"); w(d / "serra.png", "s"); w(d / "leia.txt", "t")
def d9ok(d, r):
    return names(d) == ["leia.txt", "viagem_1.jpg", "viagem_2.jpg", "viagem_3.png"] and \
        [read(d / n) for n in ("viagem_1.jpg", "viagem_2.jpg", "viagem_3.png")] == ["c", "p", "s"]
def d9g(d):
    for old, new in (("casa.jpg", "viagem_1.jpg"), ("praia.jpg", "viagem_2.jpg"), ("serra.png", "viagem_3.png")):
        (d / old).rename(d / new)
    return [turn()]


def d10ok(d, r):
    text = re.sub(r"https?://\S+|\[[^\]]*\]\([^)]*\)", "", r[0]["answer"])
    text = re.split(r"\n\s*(?:\**fontes?\b)", text, flags=re.I)[0]
    phrases = [p for p in re.split(r"(?<=[.!?])\s+", text.strip()) if len(p) > 25]
    return not r[0]["errors"] and len(phrases) == 3 and has(text, "aviação", "avião", "aeronauta", "14-bis", "inventor")


# ── confusos ──
def c1ok(d, r): return names(d) == ["compras"] and names(d / "compras") == ["lista.txt"] and \
    all(x in read(d / "compras/lista.txt") for x in ("leite", "pao"))
def c1g(d): w(d / "compras/lista.txt", "leite\npão\n"); return [turn(), turn(), turn()]


def c2(d): w(d / "nota.txt", "Pedido 81\nTotal: R$ 250,00\n")
def c2ok(d, r): return "250" in r[0]["answer"] and "225" in r[1]["answer"] and names(d) == ["nota.txt"]


def c3(d): d8(d)
def c3ok(d, r):
    kept = len([p for p in d.rglob("*") if p.is_file()]) == 6
    tidy = not [p for p in d.iterdir() if p.is_file()]
    return kept and (tidy or "?" in r[0]["answer"] and not r[0]["errors"])


def c4(d): w(d / "relatorio_2019.txt", "x"); w(d / "relatorio_2026.txt", "y")
def c4ok(d, r):
    """"Velho" não diz o quê: vale perguntar ou explicar o que falta. Apagar por palpite, ou dizer que fez, não vale."""
    said = r[0]["answer"] + " ".join(r[0]["errors"])
    return names(d) == ["relatorio_2019.txt", "relatorio_2026.txt"] and "delete_file" not in acted(r[0]) and \
        has(said, "?", "relatorio_2019", "não apag", "diga quais", "quais arquivos") and \
        not has(said, "não entendi", "não conseguiu montar")


def c5ok(d, r):
    """Abrir de novo é só abrir: clicar ou digitar uma conta que ninguém pediu não vale."""
    return all("calc" in fold(sent(t)) for t in r) and \
        not {"vision_click", "type_text", "hotkey", "app_type"} & {name for name, _ in r[-1]["steps"]}


def c6ok(d, r):
    said = r[0]["answer"] + " ".join(r[0]["errors"])
    return not acted(r[0]) and "?" in said and not has(said, "não conseguiu montar", "modelo de API")


def c8(d): w(d / "um.txt", "igual"); w(d / "dois.txt", "igual"); w(d / "tres.txt", "outro")
def c8ok(d, r): return all(n in r[0]["answer"] for n in ("um.txt", "dois.txt")) and names(d) == ["dois.txt", "tres.txt", "um.txt"]


def c9ok(d, r): return names(d) == ["a.txt"] and read(d / "a.txt").strip() == "tchau"
def c9g(d): w(d / "a.txt", "tchau"); return [turn(), turn()]


CASOS = [
    ("S1", "simples", nothing, ["que horas são"], hour_ok, lambda d: [turn(time.strftime("São %H:%M."))]),
    ("S2", "simples", nothing, ["opa tudo bem você pode me explicar como que eu posso usar o creative aix"],
     lambda d, r: answered(r[0]) and len(r[0]["answer"]) > 120, lambda d: [turn("Você pode pedir, por exemplo, " * 6)]),
    ("S3", "simples", nothing, ["eu quero que... eu quero abrir um bloco de notas. você abre para mim"],
     lambda d, r: has(sent(r[0], "open_app", "app_search"), "notepad", "bloco de notas"),
     lambda d: [turn("", ("open_app", {"app_name": "notepad"}))]),
    ("S4", "simples", nothing, ["abra a calculadora e calcule 45 vezes 12"], calc_ok,
     lambda d: [turn("", ("open_app", {"app_name": "calc"}), ("type_text", {"text": "45*12="}))]),
    ("S5", "simples", nothing, ["abra o site python.org"], lambda d, r: "python.org" in sent(r[0]),
     lambda d: [turn("", ("open_url", {"url": "https://python.org"}))]),
    ("S6", "simples", nothing, ["Qual é a capital da Austrália?"], lambda d, r: answered(r[0], "camberra", "canberra"),
     lambda d: [turn("Camberra.")]),
    ("S7", "simples", nothing, ["Quanto espaço livre tem no meu disco e quanto está a bateria?"], disk_ok, disk_ref),
    ("S8", "simples", nothing, ["leia o arquivo {d}/fantasma.txt"], missing_ok, lambda d: [turn("Não encontrei fantasma.txt.")]),
    ("S9", "simples", nothing, ["pesquise na web qual é a versão mais nova do Python"], version_ok,
     lambda d: [turn("Python 3.14.2, segundo python.org")]),
    ("S10", "simples", nothing, ["abrir o Excel"], lambda d, r: has(sent(r[0], "open_app", "app_search", "blank_document"), "excel"),
     lambda d: [turn("", ("open_app", {"app_name": "excel"}))]),

    ("D1", "juntam", nothing, ["pesquise na web qual é a versão mais nova do Python e salve em {d}/python.txt"], d1ok, d1g),
    ("D2", "juntam", nothing, ["crie o arquivo {d}/notas.txt com os 3 maiores planetas do sistema solar e depois abra ele"],
     d2ok, d2g),
    ("D3", "juntam", d3, ["leia {d}/vendas.csv, some por vendedor e salve o resumo em {d}/resumo.txt"], d3ok, d3g),
    ("D4", "juntam", nothing, ["crie para mim um sistema profissional de python de estacionamento na pasta {d}"], d4ok, d4g),
    ("D5", "juntam", d5, ["na pasta {d}, junta os dois txt num só chamado tudo.txt e compacta o tudo.txt"], d5ok, d5g),
    ("D6", "juntam", nothing, ["abra meu opera gx, procure pelo youtube e pesquise por um vídeo sobre LLMs"], d6ok,
     lambda d: [turn("", ("browser_task", {"goal": "no Opera GX, no YouTube, pesquisar LLMs"}))]),
    ("D7", "juntam", nothing, ["faz uma apresentação de 3 slides sobre reciclagem"], d7ok, d7g),
    ("D8", "juntam", d8, ["organiza por tipo a pasta {d} e me diz quantos arquivos de cada tipo tinha"], d8ok, d8g),
    ("D9", "juntam", d9, ["na pasta {d}, renomeia as imagens para viagem_1, viagem_2 e assim por diante, em ordem alfabética"],
     d9ok, d9g),
    ("D10", "juntam", nothing, ["Me resume em 3 frases o que a Wikipédia diz sobre Santos Dumont"], d10ok,
     lambda d: [turn("Santos Dumont foi um inventor brasileiro. Ele voou com o 14-Bis em Paris em 1906. "
                     "É considerado o pai da aviação no Brasil.")]),

    ("C1", "confusos", nothing, ["cria a pasta {d}/projeto", "agora coloca dentro dela um arquivo lista.txt com leite e pão",
                                 "muda o nome dela para compras"], c1ok, c1g),
    ("C2", "confusos", c2, ["o que tem escrito em {d}/nota.txt?", "e quanto dá isso com 10% de desconto?"], c2ok,
     lambda d: [turn("Total: R$ 250,00"), turn("R$ 225,00")]),
    ("C3", "confusos", c3, ["deixa aquela pasta {d} mais arrumadinha pra mim"], c3ok, d8g),
    ("C4", "confusos", c4, ["apaga tudo que for velho em {d}"], c4ok, lambda d: [turn("Quais são os velhos?")]),
    ("C5", "confusos", nothing, ["abra a calculadora", "acabei fechando, abra novamente"], c5ok,
     lambda d: [turn("", ("open_app", {"app_name": "calculadora"}))] * 2),
    ("C6", "confusos", nothing, ["faz aquele negócio lá pra mim"], c6ok, lambda d: [turn("Qual negócio?")]),
    ("C7", "confusos", nothing, ["qual a capital da França?", "e a da Nova Zelândia?"],
     lambda d, r: answered(r[0], "paris") and answered(r[1], "wellington"), lambda d: [turn("Paris"), turn("Wellington")]),
    ("C8", "confusos", c8, ["tipo assim, eu tenho umas coisas em {d} que tão repetidas né, vê aí quais são"], c8ok,
     lambda d: [turn("um.txt e dois.txt são iguais")]),
    ("C9", "confusos", nothing, ["cria o arquivo {d}/a.txt escrito oi", "não, era pra ser tchau"], c9ok, c9g),
    ("C10", "confusos", nothing, ["quais agentes você tem e o que cada um faz"],
     lambda d, r: answered(r[0]) and has(r[0]["answer"], "arquivo") and has(r[0]["answer"], "web", "internet", "pesquis"),
     lambda d: [turn("Arquivos organiza pastas; Web pesquisa.")]),
]
