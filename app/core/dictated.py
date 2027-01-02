"""O texto que a pessoa ditou para dentro de um arquivo, com as palavras dela.

O app conferia o arquivo contra o plano do modelo: "escrito pronto" virou "Arquivo criado com sucesso." e a resposta dizia
que conferiu. Aqui o modelo só aponta o trecho; vale o que está, palavra por palavra, no pedido. São perguntas separadas
porque juntas o modelo de 4B acerta metade (31/12/2026)."""
import logging
import re

logger = logging.getLogger("dictated")

_COPY = """Copie do pedido, com as palavras da pessoa, só o texto que ela quer ver escrito dentro do arquivo, sem o comando e sem o nome do arquivo. Se ela não ditou o texto (só disse o assunto, ou pediu para você criar, pesquisar ou converter), responda vazio.

"cria um recado.txt escrito volto logo" -> {"texto":"volto logo"}
"faz um word com o título Festa e o texto É sábado" -> {"texto":"Festa\\nÉ sábado"}
"faz um pdf sobre cuidados com o cão" -> {"texto":""}
"marca na agenda.txt que a prova é sexta" -> {"texto":"a prova é sexta"}"""
_JUDGE = """A pessoa pediu um arquivo. Um trecho do pedido foi separado. Ele é:
texto: as palavras que vão escritas no arquivo, prontas.
assunto: do que o arquivo trata; alguém ainda vai escrever, calcular ou pesquisar.
Responda só o JSON.

Pedido: "faz uma placa.pdf escrito Cuidado com o cão". Trecho: "Cuidado com o cão" -> {"e":"texto"}
Pedido: "faz um pdf sobre cuidados com o cão". Trecho: "cuidados com o cão" -> {"e":"assunto"}
Pedido: "cria avisos.txt com: fechar a janela, regar a horta". Trecho: "fechar a janela, regar a horta" -> {"e":"texto"}"""
_MORE = """A pessoa ditou um texto para um arquivo. Ela pediu que o arquivo tenha mais alguma coisa, escrita por você, além desse texto? Responda só o JSON.

Pedido: "faz uma placa.pdf escrito Cuidado com o cão". Ditado: "Cuidado com o cão" -> {"mais":false}
Pedido: "faz um word com a lista arroz e feijão e uma receita com eles". Ditado: "arroz e feijão" -> {"mais":true}
Pedido: "põe no aviso.docx o título Festa e o texto É sábado". Ditado: "Festa / É sábado" -> {"mais":false}"""
_TEXT = {"type": "object", "additionalProperties": False, "required": ["texto"], "properties": {"texto": {"type": "string"}}}
_KIND = {"type": "object", "additionalProperties": False, "required": ["e"],
         "properties": {"e": {"type": "string", "enum": ["texto", "assunto"]}}}
_EXTRA = {"type": "object", "additionalProperties": False, "required": ["mais"], "properties": {"mais": {"type": "boolean"}}}
_PATH = re.compile(r"(?:[a-z]:|~)?[\\/][^\s\"]*[\\/]([^\s\"\\/]+)", re.I)
_known: dict = {}


def plain(text: str) -> str:
    """Só as palavras, sem acento, caixa nem pontuação: "arroz, feijão" e uma lista com os dois dizem o mesmo."""
    from core.lexicon import norm
    return " ".join(re.findall(r"\w+", norm(text)))


def holds(text: str, part: str) -> bool:
    return f" {plain(part)} " in f" {plain(text)} "


def carries(text: str, part: str) -> bool:
    """O arquivo traz o que foi ditado? "arroz e feijão" em duas linhas, sem o "e", é a mesma lista."""
    def words(value):
        return " ".join(word for word in plain(value).split() if word != "e")
    return f" {words(part)} " in f" {words(text)} "


def parts(said: str, model: str = "") -> tuple:
    """Os trechos ditados, na ordem (título e texto vêm em linhas separadas). () = não ditou, ou o modelo não disse."""
    from core.ai_client import local_brain
    from core.local_helper import _decide, _remember
    model = model or local_brain()
    asked = _PATH.sub(r"\1", said or "").strip()                  # o caminho inteiro já foi copiado como se fosse o texto
    if not model or not asked:
        return ()
    if (model, asked) in _known:
        return _known[model, asked]
    try:
        copied = _decide(model, _COPY, asked, _TEXT, 400)["texto"]
        lines = [line.strip(" \t\"“”") for line in copied.splitlines()]
        found = tuple(line for line in lines if plain(line) and holds(asked, line) and not re.fullmatch(r"\S+\.\w{2,5}", line))
        whole = len(found) == sum(bool(plain(line)) for line in lines)      # uma palavra inventada derruba a cópia toda
        if found and (not whole or _decide(model, _JUDGE, f'Pedido: "{asked}". Trecho: "{max(found, key=len)}"', _KIND,
                                           12)["e"] != "texto"):
            found = ()
    except Exception as error:                                    # sem resposta, segue como antes: nada é afirmado
        logger.info("Sem decisão sobre texto ditado (%s)", type(error).__name__)
        return ()
    return _remember(_known, (model, asked), found)


def wants_more(said: str, found: tuple, model: str = "") -> bool:
    """A pessoa quer, além do que ditou, algo que o modelo escreva? Na dúvida, sim: nada que ela pediu some."""
    from core.ai_client import local_brain
    from core.local_helper import _decide
    try:
        asked = _PATH.sub(r"\1", said).strip()
        return _decide(model or local_brain(), _MORE, f'Pedido: "{asked}". Ditado: "{" / ".join(found)}"', _EXTRA,
                       12)["mais"] is True
    except Exception as error:
        logger.info("Sem decisão sobre o resto do documento (%s)", type(error).__name__)
        return True
