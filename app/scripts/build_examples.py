"""Gera as notas de exemplos de pedidos do Cérebro (pedido → caminho esperado), por agente.

O modelo local lê só os poucos mais parecidos com o pedido atual (core/recall.py). São frases compostas por
combinação, não execuções: servem de norte e a nota diz isso. A prova de tests/fixtures/local_brain_eval.json nunca
entra aqui.

    python app/scripts/build_examples.py          # escreve as notas
    python app/scripts/build_examples.py --check  # falha se as notas divergirem deste arquivo
"""
from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path
from urllib.parse import quote_plus

VAULT = Path(__file__).resolve().parents[2] / "vault"
PER_NOTE = 300
KIND = "exemplos-de-pedidos"

# (artigo, "do/da", "no/na", nome)
APPS = [("o", "do", "no", "Bloco de Notas"), ("a", "da", "na", "Calculadora"), ("o", "do", "no", "Paint"),
        ("o", "do", "no", "Word"), ("o", "do", "no", "Excel"), ("o", "do", "no", "PowerPoint"),
        ("o", "do", "no", "Spotify"), ("o", "do", "no", "Chrome"), ("o", "do", "no", "Edge"),
        ("o", "do", "no", "Explorador de Arquivos"), ("as", "das", "nas", "Configurações"),
        ("o", "do", "no", "Gerenciador de Tarefas"), ("o", "do", "no", "Fotos"), ("a", "da", "na", "Câmera"),
        ("o", "do", "no", "Calendário"), ("o", "do", "no", "Relógio"), ("o", "do", "no", "WhatsApp"),
        ("o", "do", "no", "Discord"), ("o", "do", "na", "Steam"), ("o", "do", "no", "VS Code"),
        ("o", "do", "no", "Terminal"), ("o", "do", "no", "PowerShell"), ("a", "da", "na", "Ferramenta de Captura"),
        ("o", "do", "no", "Outlook"), ("o", "do", "no", "Teams"), ("o", "do", "no", "Zoom"),
        ("o", "do", "no", "Telegram"), ("o", "do", "no", "OBS"), ("o", "do", "no", "Mapas"),
        ("o", "do", "no", "Painel de Controle")]
TAILS = ["", " pra mim", " aí", " por favor", " agora", " rapidinho"]


def _spread(rows: list, want: int) -> list:
    """Amostra uniforme e determinística: todas as famílias aparecem, sem sortear."""
    rows = list(dict.fromkeys(rows))
    if len(rows) <= want:
        return rows
    step = len(rows) / want
    return [rows[int(i * step)] for i in range(want)]


def open_apps() -> list:
    verbs = ["abre", "abra", "abrir", "me abre", "inicia", "inicie", "roda", "rode", "executa", "liga",
             "pode abrir", "quero abrir", "quero usar", "preciso usar", "bota pra rodar", "abre aí",
             "você consegue abrir", "chama"]
    return _spread([(f"{v} {art} {name}{t}", f"open_app app_name={name}")
                    for v, (art, _, _, name), t in itertools.product(verbs, APPS, TAILS)], 600)


def interface() -> list:
    rows = []
    for v, (art, _, _, name), t in itertools.product(["fecha", "feche", "encerra", "pode fechar", "sai de"], APPS, TAILS[:4]):
        rows.append((f"{v} {art} {name}{t}" if v != "sai de" else f"{v} {name}{t}", f"close_app app_name={name}"))
    for v, (art, do, _, name), t in itertools.product(
            ["volta para", "traz para frente", "mostra a janela", "foca", "alterna para"], APPS, TAILS[:4]):
        phrase = f"{v} {art} {name}" if v in ("volta para", "alterna para", "traz para frente") else \
            f"{v} {do} {name}" if v == "mostra a janela" else f"{v} n{art} {name}"
        rows.append((phrase + t, f"focus_window title={name}"))
    rows = _spread(rows, 260)
    keys = [("copia isso|copia o texto selecionado|copiar a seleção|faz uma cópia do que está marcado", "ctrl+c"),
            ("cola aqui|cola o texto|colar o que copiei|cola no campo", "ctrl+v"),
            ("salva o arquivo|salva o documento|salvar o que fiz|grava as alterações", "ctrl+s"),
            ("desfaz isso|volta o que fiz|desfazer a última ação|anula a última mudança", "ctrl+z"),
            ("refaz a ação|refazer o que desfiz", "ctrl+y"),
            ("seleciona tudo|marca todo o texto", "ctrl+a"),
            ("abre uma nova aba|nova guia no navegador", "ctrl+t"),
            ("fecha essa aba|fecha a guia atual", "ctrl+w"),
            ("atualiza a página|recarrega o site", "f5"),
            ("minimiza tudo|mostra a área de trabalho|esconde todas as janelas", "win+d"),
            ("procura uma palavra nesta página|abre a busca do documento", "ctrl+f"),
            ("imprime este documento|manda para a impressora", "ctrl+p"),
            ("troca de janela|muda para a outra janela", "alt+tab"),
            ("aumenta o zoom|deixa a tela maior", "ctrl+="), ("diminui o zoom|afasta a visualização", "ctrl+-"),
            ("bloqueia o computador|trava a tela", "win+l"), ("abre o histórico da área de transferência", "win+v")]
    for (phrases, combo), head, tail in itertools.product(keys, ["", "pode ", "agora "], ["", " pra mim", " por favor"]):
        for phrase in phrases.split("|")[:3]:
            rows.append((f"{head}{phrase}{tail}", f"hotkey keys={combo}"))
    base = len(rows)
    texts = ["reunião às 14h", "comprar pão e leite", "ligar para o fornecedor", "entregar o relatório na sexta",
             "olá, tudo bem?", "pagar a conta de luz", "consulta médica quinta", "ideias para o projeto"]
    editors = [a for a in APPS if a[3] in ("Bloco de Notas", "Word", "Excel", "Teams", "Telegram")]
    writes = []
    for v, text, (art, _, no, name) in itertools.product(["escreve", "digita", "coloca", "anota", "bota"], texts, editors):
        writes.append((f'{v} "{text}" {no} {name}', f"app_type app={name} text={text}"))
        writes.append((f"{v} {no} {name}: {text}", f"app_type app={name} text={text}"))
        writes.append((f"abre {art} {name} e {v} {text}", f"open_app app_name={name} ; app_type app={name} text={text}"))
    rows += _spread(writes, 240)
    buttons = ["Salvar", "Cancelar", "Enviar", "Próximo", "Voltar", "Atualizar", "Modo escuro", "Entrar", "Fechar", "OK"]
    clicks = [(f"{v} {button} {no} {name}", f"uia_click app_name={name} element={button}")
              for v, button, (_, _, no, name) in itertools.product(
                  ["clica em", "aperta o botão", "seleciona a opção", "marca"], buttons, APPS[:12])]
    shots = [(f"{v}{t}", "screenshot") for v, t in itertools.product(
        ["tira um print", "captura a tela", "faz uma captura de tela", "printa a tela", "dá um print",
         "registra o que está na tela"], TAILS)]
    return rows[:base] + rows[base:] + _spread(clicks, 120) + shots + media_keys()


def web() -> list:
    themes = ["receita de bolo de cenoura", "cotação do dólar", "previsão do tempo em Curitiba", "passagens para Salvador",
              "notebook para estudo", "horário do jogo de hoje", "como plantar manjericão", "vagas de estágio",
              "melhores filmes do ano", "preço do iphone", "curso de inglês grátis", "clínica veterinária perto",
              "tabela do brasileirão", "notícias de tecnologia", "hotel em Gramado", "manual da impressora"]
    rows = []
    for v, q, t in itertools.product(
            ["pesquisa", "procura", "busca", "pesquise", "dá uma olhada em", "vê na internet", "joga no google"],
            themes, ["", " no google", " na internet", " pra mim"]):
        rows.append((f"{v} {q}{t}", f"web_goto url=https://www.google.com/search?q={quote_plus(q)}"))
    for v, q in itertools.product(["quanto custa", "qual o preço de", "me acha o menor preço de"],
                                  ["uma cadeira gamer", "um fone bluetooth", "um monitor 24 polegadas", "um ventilador",
                                   "uma geladeira", "um teclado mecânico", "um aspirador"]):
        rows.append((f"{v} {q}?", f"browser_task goal=pesquisar preço de {q}"))
    rows = _spread(rows, 320)
    video = []
    for v, q, t in itertools.product(["toca", "procura no youtube", "abre no youtube", "quero ver vídeo de"],
                                     ["música para estudar", "aula de violão", "receita de lasanha", "documentário do oceano",
                                      "treino em casa", "tutorial de excel", "trailer do filme novo"], ["", " aí", " no youtube"]):
        if "youtube" in v and "youtube" in t:
            continue
        video.append((f"{v} {q}{t}", f"web_goto url=https://www.youtube.com/results?search_query={quote_plus(q)}"))
    sites = [("o site do Google", "google.com"), ("a Wikipédia", "pt.wikipedia.org"), ("o Gmail", "mail.google.com"),
             ("o YouTube", "youtube.com"), ("o site da Receita Federal", "gov.br/receitafederal"),
             ("o Mercado Livre", "mercadolivre.com.br"), ("o GitHub", "github.com"), ("o LinkedIn", "linkedin.com"),
             ("o site do G1", "g1.globo.com"), ("o Google Drive", "drive.google.com"), ("o Netflix", "netflix.com"),
             ("o site dos Correios", "correios.com.br")]
    pages = [(f"{v} {name}{t}", f"web_goto url=https://{url}")
             for v, (name, url), t in itertools.product(["abre", "entra em", "vai para", "acessa", "me leva para"], sites, TAILS[:4])]
    return rows + _spread(video, 100) + _spread(pages, 200)


def files() -> list:
    places = [("Documentos", "<Documentos>"), ("Downloads", "<Downloads>"), ("área de trabalho", "<Área de Trabalho>"),
              ("Imagens", "<Imagens>"), ("Músicas", "<Músicas>")]
    names = ["Contas", "Fotos da viagem", "Trabalho", "Escola", "Recibos", "Projetos", "Clientes", "Backup"]
    rows = []
    for v, (place, path), t in itertools.product(
            ["lista os arquivos de", "o que tem em", "mostra o conteúdo de", "quais arquivos estão em", "me diz o que há em"],
            places, TAILS):
        rows.append((f"{v} {place}{t}", f"list_files path={path}"))
    for v, kind, ext, (place, path) in itertools.product(
            ["procura", "acha", "localiza", "encontra"], ["os PDFs", "as fotos", "as planilhas", "os vídeos", "os documentos Word"],
            ["x"], places):
        pattern = {"os PDFs": "*.pdf", "as fotos": "*.jpg", "as planilhas": "*.xlsx", "os vídeos": "*.mp4",
                   "os documentos Word": "*.docx"}[kind]
        rows.append((f"{v} {kind} em {place}", f"find_files path={path} pattern={pattern}"))
    for v, name, (place, path) in itertools.product(["cria", "faz", "crie", "monta", "adiciona"], names, places):
        rows.append((f"{v} uma pasta {name} em {place}", f"create_folder path={path}\\{name}"))
        rows.append((f"{v} a pasta {name} dentro de {place}", f"create_folder path={path}\\{name}"))
    for v, file, (place, path), (other, target) in itertools.product(
            ["copia", "move"], ["contrato.pdf", "lista.txt", "foto.jpg", "orçamento.xlsx"], places[:3], places[:3]):
        if path != target:
            action = "copy_file" if v == "copia" else "move_file"
            rows.append((f"{v} o arquivo {file} de {place} para {other}",
                         f"{action} source={path}\\{file} destination={target}\\{file}"))
    for v, file, (place, path) in itertools.product(["apaga", "exclui", "deleta", "joga na lixeira"],
                                                    ["rascunho.txt", "copia antiga.pdf", "teste.docx"], places[:3]):
        rows.append((f"{v} o arquivo {file} de {place}", f"delete_file path={path}\\{file} (pedir confirmação)"))
    for v, (place, path), t in itertools.product(["abre a pasta", "mostra a pasta", "entra na pasta"], places, TAILS[:4]):
        rows.append((f"{v} {place}{t}", f"open_path path={path}"))
    return _spread(rows, 700) + _spread(tools(places), 260)


def tools(places: list) -> list:
    """Ferramentas que agem direto no caminho citado: sem listar antes e sem arquivo que só descreve a ação."""
    rows = []
    folders = ["Recibos", "Contratos", "Trabalho", "Escola"]
    for v, name, (place, path) in itertools.product(
            ["organiza por tipo", "arruma separando por tipo de arquivo", "separa por tipo"], folders, places[:3]):
        rows.append((f"{v} a pasta {name} de {place}", f"organize_folder path={path}\\{name}"))
    for v, name, (place, path) in itertools.product(
            ["compacta a pasta", "faz um zip da pasta", "zipa a pasta", "compacte a pasta"], folders, places[:3]):
        rows.append((f"{v} {name} de {place}", f"zip_files source={path}\\{name} destination={path}\\{name}.zip"))
    for v, name, (place, path) in itertools.product(
            ["extrai o zip", "descompacta o arquivo", "abre o pacote e extrai"], ["entregas", "modelos"], places[:3]):
        rows.append((f"{v} {name}.zip de {place}", f"unzip_file source={path}\\{name}.zip destination={path}\\{name}"))
    for v, (place, path) in itertools.product(
            ["tem arquivo repetido em", "procura arquivos duplicados em", "acha as cópias iguais em",
             "quais arquivos são idênticos em"], places):
        rows.append((f"{v} {place}?", f"find_duplicates path={path}"))
    for v, line, (place, path) in itertools.product(
            ["acrescenta", "anota", "adiciona", "põe"], ["comprar sabão", "ligar para a escola"], places[:3]):
        rows.append((f"{v} {line} no arquivo afazeres.txt de {place}",
                     f"append_text path={path}\\afazeres.txt content={line}"))
    for v, (item, value), (place, path) in itertools.product(
            ["adiciona uma linha", "põe mais uma linha", "acrescenta a linha", "lança"],
            [("aluguel", "1500"), ("internet", "110"), ("mercado", "430")], places[:3]):
        rows.append((f"{v} {item} {value} na planilha contas.csv de {place}",
                     f"append_rows path={path}\\contas.csv content={item};{value}"))
    return rows


def media_keys() -> list:
    """Volume é tecla e música é comando ao player: não abrem programa nem clicam na tela."""
    keys = [("pula essa faixa|passa essa música|vai para a próxima", "media do=next"),
            ("volta para a música de antes|repete a faixa anterior", "media do=previous"),
            ("pausa o que está tocando|para a música um instante", "media do=pause"),
            ("dá play de novo", "media do=play"),
            ("som mais alto|sobe o volume|deixa mais alto", "hotkey keys=volumeup"),
            ("som mais baixo|abaixa um pouco o som|deixa mais baixo", "hotkey keys=volumedown"),
            ("tira o som|deixa sem áudio", "hotkey keys=volumemute")]
    return [(f"{phrase}{tail}", combo)
            for phrases, combo in keys for phrase in phrases.split("|") for tail in TAILS[:4]]


SHEETS = [("despesas", "Item, Categoria, Valor", "total =SUM"), ("vendas", "Data, Produto, Quantidade, Preço, Total", "=C2*D2 e =SUM"),
          ("estoque", "Produto, Quantidade, Mínimo, Situação", "=IF(B2<C2,\"Repor\",\"OK\")"),
          ("clientes", "Nome, Telefone, E-mail, Cidade", "sem fórmula"), ("notas dos alunos", "Aluno, Nota 1, Nota 2, Média", "=AVERAGE"),
          ("horas trabalhadas", "Nome, Entrada, Saída, Horas", "=C2-B2 e =SUM"), ("orçamento de obra", "Etapa, Material, Mão de obra, Total", "=B2+C2 e =SUM"),
          ("finanças pessoais", "Mês, Receitas, Despesas, Saldo", "=B2-C2"), ("contas a pagar", "Conta, Vencimento, Valor, Pago", "=SUM"),
          ("contas a receber", "Cliente, Vencimento, Valor, Recebido", "=SUM"), ("folha de pagamento", "Funcionário, Salário, Descontos, Líquido", "=B2-C2"),
          ("comissões", "Vendedor, Vendas, Percentual, Comissão", "=B2*C2"), ("lista de compras", "Item, Quantidade, Preço, Subtotal", "=B2*C2 e =SUM"),
          ("cronograma de estudos", "Dia, Matéria, Horário, Feito", "sem fórmula"), ("treinos", "Dia, Exercício, Séries, Repetições", "sem fórmula"),
          ("cardápio da semana", "Dia, Almoço, Jantar", "sem fórmula"), ("manutenção do carro", "Data, Serviço, Km, Custo", "=SUM"),
          ("abastecimento", "Data, Litros, Valor, Preço por litro", "=C2/B2"), ("metas", "Meta, Prazo, Progresso", "=AVERAGE"),
          ("tarefas da equipe", "Tarefa, Responsável, Prazo, Status", "=COUNTIF"), ("fornecedores", "Nome, Produto, Contato, Preço", "sem fórmula"),
          ("assinaturas", "Serviço, Valor mensal, Valor anual", "=B2*12 e =SUM"), ("viagem", "Item, Estimado, Gasto, Diferença", "=B2-C2"),
          ("presença", "Nome, Presenças, Faltas, Frequência", "=B2/(B2+C2)"), ("pedidos", "Número, Cliente, Valor, Status", "=SUM"),
          ("patrimônio", "Bem, Aquisição, Valor", "=SUM"), ("doações", "Doador, Data, Valor", "=SUM"), ("campeonato", "Time, Vitórias, Empates, Pontos", "=B2*3+C2")]


def data() -> list:
    verbs = ["cria", "crie", "faz", "faça", "monta", "monte", "gera", "quero", "preciso de", "me faz", "organiza"]
    nouns = ["uma planilha de", "uma tabela de", "um controle de", "um excel de", "uma planilha para controlar"]
    rows = [(f"{v} {n} {theme}{t}", f"create_workbook colunas={columns} ; fórmulas={formula}")
            for v, n, (theme, columns, formula), t in itertools.product(verbs, nouns, SHEETS, TAILS[:4])]
    return _spread(rows, 1200)


def calculations() -> list:
    asks = [("soma os valores da coluna", "=SUM(B2:B20)"), ("calcula o total", "=SUM(B2:B20)"), ("faz a média", "=AVERAGE(B2:B20)"),
            ("mostra o maior valor", "=MAX(B2:B20)"), ("mostra o menor valor", "=MIN(B2:B20)"), ("conta quantos itens tem", "=COUNTA(A2:A20)"),
            ("calcula a porcentagem de cada item", "=B2/SUM($B$2:$B$20)"), ("multiplica quantidade por preço", "=B2*C2"),
            ("calcula o saldo", "=B2-C2"), ("soma só o que foi pago", "=SUMIF(C2:C20,\"Sim\",B2:B20)"),
            ("aplica 10% de desconto", "=B2*0.9"), ("aumenta os preços em 5%", "=B2*1.05"),
            ("calcula juros simples", "=B2*C2*D2"), ("divide a conta por pessoa", "=B2/C2"),
            ("diz quem passou de ano", "=IF(D2>=6,\"Aprovado\",\"Reprovado\")")]
    rows = [(f"{a} {where} de {theme}{t}", f"create_workbook ; fórmula={formula}")
            for (a, formula), where, (theme, _, _), t in itertools.product(
                asks, ["na planilha", "na tabela", "no controle"], SHEETS, TAILS[:3])]
    return _spread(rows, 600)


def code() -> list:
    projects = [("um jogo da velha", "main.py, README.md"), ("um jogo da cobrinha", "index.html, game.js, style.css"),
                ("um jogo de perguntas", "quiz.py, perguntas.json"), ("uma calculadora", "calculadora.py"),
                ("uma lista de tarefas", "index.html, app.js, style.css"), ("um cronômetro", "index.html, app.js"),
                ("um conversor de temperatura", "conversor.py"), ("um gerador de senhas", "senhas.py"),
                ("um site para uma padaria", "index.html, style.css"), ("uma landing page de academia", "index.html, style.css"),
                ("um cardápio online", "index.html, style.css"), ("um portfólio de designer", "index.html, style.css"),
                ("um script que organiza arquivos por tipo", "organizar.py"), ("um contador de palavras", "contador.py"),
                ("um relógio digital", "index.html, app.js"), ("um sistema de cadastro de clientes", "app.py, dados.json"),
                ("um controle de estoque em terminal", "estoque.py"), ("um sorteador de nomes", "sorteio.py"),
                ("uma agenda de contatos", "agenda.py"), ("um jogo da forca", "forca.py")]
    verbs = ["cria", "crie", "faz", "faça", "desenvolve", "programa", "escreve o código de", "monta", "quero", "preciso de"]
    langs = ["", " em python", " em javascript", " com html e css"]
    rows = [(f"{v} {what}{lang}{t}", f"create_project arquivos={names}")
            for v, (what, names), lang, t in itertools.product(verbs, projects, langs, TAILS[:3])]
    does = ["calcula a média de notas", "calcula juros de um empréstimo", "calcula o desconto de uma compra",
            "calcula a área de um terreno", "converte metros em centímetros", "divide a conta do restaurante",
            "controla o consumo de água", "sorteia os números de uma rifa", "avisa a hora da pausa",
            "junta vários arquivos de texto", "redimensiona imagens de uma pasta", "conta os dias até uma data"]
    little = [(f"{v} um {noun} que {what}{t}", "create_project arquivos=main.py, README.md")
              for v, noun, what, t in itertools.product(["faz", "cria", "escreve", "quero", "preciso de"],
                                                        ["programa", "programinha", "script", "código"], does, TAILS[:2])]
    return _spread(rows, 600) + _spread(little, 160)


def talk() -> list:
    topics = ["inflação", "fotossíntese", "um banco de dados", "inteligência artificial", "a internet", "um antivírus",
              "a memória RAM", "um SSD", "o Wi-Fi", "uma senha forte", "a nuvem", "um algoritmo", "o backup",
              "uma planilha", "um navegador", "o sistema operacional"]
    rows = [(f"{v} {topic}{t}", "responder sem ferramenta") for v, topic, t in itertools.product(
        ["o que é", "me explica", "explica rapidinho", "pra que serve", "como funciona"], topics, ["", "?", " pra mim"])]
    rows += [(f"{v} {topic}{how}", "responder sem ferramenta") for v, topic, how in itertools.product(
        ["me explica o que é", "explica o que é", "resume o que é", "me conta o que é"], topics,
        [" em poucas palavras", " de um jeito simples", " resumidamente", " em uma frase"])]
    howto = ["abro o bloco de notas", "faço uma planilha", "tiro um print", "crio uma pasta", "pesquiso no google",
             "faço um site", "apago um arquivo", "abro a calculadora", "copio um texto", "instalo um programa"]
    rows += [(f"{v} {what}{t}", "responder sem ferramenta (é uma pergunta, não um pedido para fazer)")
             for v, what, t in itertools.product(["como eu", "como é que se faz: eu", "me ensina como", "qual o jeito certo quando eu"],
                                                 howto, ["?", ""])]
    social = ["oi", "olá", "bom dia", "boa tarde", "boa noite", "tudo bem?", "como vai?", "obrigado", "obrigada",
              "valeu", "ótimo trabalho", "ficou bom", "perfeito", "entendi", "beleza", "até mais", "tchau",
              "quem é você?", "o que você sabe fazer?", "você é um robô?"]
    rows += [(f"{s}{t}", "responder sem ferramenta") for s, t in itertools.product(social, ["", " então", " viu", " aí"])]
    ops = [("vezes", "multiplicação"), ("mais", "soma"), ("menos", "subtração"), ("dividido por", "divisão")]
    numbers = [3, 7, 12, 25, 48, 150, 320, 1000]
    rows += [(f"{v} {a} {op} {b}?", f"responder com a conta ({name})")
             for v, a, (op, name), b in itertools.product(["quanto é", "quanto dá", "calcula"], numbers[::2], ops, numbers[1::2])]
    rows += [(f"{v} {what}?", "responder sem ferramenta") for v, what in itertools.product(
        ["qual é a opinião sobre", "o que você acha de", "você conhece", "tem alguma dica sobre", "pode me aconselhar sobre"],
        ["estudar à noite", "trabalhar em casa", "usar senhas diferentes", "aprender inglês", "fazer exercícios",
         "dormir pouco", "guardar dinheiro", "ler todo dia"])]
    return _spread(rows, 900)


# (agente, pasta, tema, gerador). Agente "" = conversa (só o Maestro usa)
THEMES = [("DESKTOP", "10 Agentes/Desktop", "Abrir aplicativos", open_apps),
          ("DESKTOP", "10 Agentes/Desktop", "Interface e navegação", interface),
          ("WEB", "10 Agentes/Web", "Pesquisar e navegar", web),
          ("FILE", "10 Agentes/File", "Arquivos e pastas", files),
          ("DATA", "10 Agentes/Data", "Planilhas e dados", data),
          ("DATA", "10 Agentes/Data", "Cálculos", calculations),
          ("CODE", "10 Agentes/Code", "Projetos de código", code),
          ("", "00 Maestro", "Conversa sem ação", talk)]
OWNERS = {"DESKTOP": "Desktop Agent", "WEB": "Web Agent", "FILE": "File Agent", "DATA": "Data Agent",
          "CODE": "Code Agent", "": "Maestro"}


def notes() -> dict:
    out = {}
    for agent, folder, theme, build in THEMES:
        rows = build()
        total = (len(rows) + PER_NOTE - 1) // PER_NOTE
        for part in range(total):
            title = f"Exemplos - {theme} {part + 1:02d}"
            lines = ["---", f"tipo: {KIND}", f"responde: {agent or 'CONVERSA'}", "estado: exemplo", "verificado: nao",
                     "origem: composto por app/scripts/build_examples.py", "tags: [exemplos]", "---", f"# {title}", "",
                     f"Agente: [[{OWNERS[agent]}]] · Parte {part + 1} de {total}.", "",
                     "Jeitos de pedir e o caminho esperado. O app entrega ao modelo local só os mais parecidos com o pedido;",
                     "os nomes, textos e caminhos valem os do pedido real. Nenhuma linha foi executada.", "",
                     "| Pedido | Caminho |", "|---|---|"]
            clean = lambda text: text.replace("|", "/")
            lines += [f"| {clean(said)} | {clean(path)} |" for said, path in rows[part * PER_NOTE:(part + 1) * PER_NOTE]]
            out[f"{folder}/Exemplos/{title}.md"] = "\n".join(lines) + "\n"
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="só confere")
    args = parser.parse_args(argv)
    built = notes()
    current = {p.relative_to(VAULT).as_posix() for p in VAULT.glob("**/Exemplos/Exemplos - *.md")}
    if args.check:
        stale = sorted(rel for rel, text in built.items()
                       if not (VAULT / rel).is_file() or (VAULT / rel).read_text(encoding="utf-8") != text)
        stale += sorted(current - set(built))
        if stale:
            print("Notas de exemplos desatualizadas:", ", ".join(stale))
            return 1
    else:
        for rel in current - set(built):
            (VAULT / rel).unlink()
        for rel, text in built.items():
            (VAULT / rel).parent.mkdir(parents=True, exist_ok=True)
            (VAULT / rel).write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(built)} notas, {sum(text.count(chr(10) + '| ') - 1 for text in built.values())} exemplos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
