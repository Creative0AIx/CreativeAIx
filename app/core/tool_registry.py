"""As ferramentas de arquivo e código dos agentes: uma ficha para cada uma, num lugar só.

ACTIONS  o que o app executa, com o nome que a política, o motor e a conferência conhecem.
TOOLS    como o modelo vê e chama no trabalho passo a passo (core/work_loop).

As outras listas saem daqui: campos e formatos (core/file_contracts), o que cada agente pode (core/action_policy), o que
um plano de fora pode pedir (core/external_plan), os executores (core/automation) e as ferramentas do laço. Ferramenta
nova de arquivo = a ficha aqui, o executor `_nome` do motor e a conferência em core/file_tools.check.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from core.tables import HOW

TEXT_EXTENSIONS = (".txt", ".md", ".csv", ".json", ".log")      # só formatos que não executam
_TABLES = (".xlsx", ".csv")


class Action(BaseModel):
    """Um parâmetro terminado em _ é opcional."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    params: dict[str, str]                                       # parâmetro -> o que é (vai a quem planeja de fora)
    effect: Literal["leitura", "reversivel", "irreversivel"]
    text: tuple[str, ...] = ()                                   # parâmetros que são texto, não caminho
    formats: dict[str, tuple[str, ...]] = {}                     # parâmetro -> extensões aceitas
    confirm: Literal["nunca", "por_pasta", "sempre"] = "nunca"
    checked_by: str = ""                                         # quem confere o efeito depois
    where: Literal["plano", "plano_do_app", "laco"] = "plano"    # quem pode pedir; "plano" inclui os planos de fora
    offline: bool = True                                         # funciona no modo offline

    @model_validator(mode="after")
    def _coherent(self):
        names = {name.rstrip("_") for name in self.params}
        if not {*self.text, *self.formats} <= names:
            raise ValueError("texto ou formato de um parâmetro que não existe")
        if self.effect != "leitura" and not self.checked_by:
            raise ValueError("efeito sem conferência")
        if self.effect == "irreversivel" and self.confirm != "sempre":
            raise ValueError("efeito sem volta exige confirmação")
        return self

    @property
    def required(self) -> tuple[str, ...]:
        return tuple(name for name in self.params if not name.endswith("_"))


class Tool(BaseModel):
    """Argumento terminado em _ é opcional."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    summary: str = Field(max_length=420)                         # o que o modelo lê
    args: dict[str, str]
    action: str
    sends: dict[str, str] = {}                                   # parâmetro da ação -> argumento; vazio = o laço cuida
    needs: tuple[str, ...] = ()                                  # ".zip": há um arquivo assim; "pdf": pediram um

    @property
    def schema_(self) -> dict:
        return {"type": "object", "required": [a for a in self.args if not a.endswith("_")],
                "properties": {a.rstrip("_"): {"type": "string", "description": about} for a, about in self.args.items()}}


_DISK, _FILE_TOOLS = "relê o disco", "file_tools.check"

ACTIONS: dict[str, Action] = {
    "list_files": Action(params={"path": "pasta"}, effect="leitura"),
    "find_files": Action(params={"path": "pasta", "pattern": "padrão (ex.: *.pdf)"}, effect="leitura"),
    "read_file": Action(params={"path": "arquivo de texto"}, effect="leitura"),
    "create_folder": Action(params={"path": "pasta nova"}, effect="reversivel", checked_by=_DISK),
    "create_empty_file": Action(params={"path": "arquivo novo, vazio"}, effect="reversivel", checked_by=_DISK,
                                where="plano_do_app"),
    "create_text_file": Action(params={"path": "arquivo novo .txt, .md, .csv ou .json", "content": "texto do arquivo"},
                               text=("content",), formats={"path": TEXT_EXTENSIONS}, effect="reversivel", checked_by=_DISK),
    "copy_file": Action(params={"source": "origem", "destination": "destino"}, effect="reversivel", checked_by=_DISK),
    "move_file": Action(params={"source": "origem", "destination": "destino"}, effect="reversivel", checked_by=_DISK),
    "delete_file": Action(params={"path": "arquivo (vai para a lixeira; pede confirmação)"}, effect="irreversivel",
                          confirm="sempre", checked_by=_DISK),
    "open_path": Action(params={"path": "arquivo ou pasta para abrir"}, effect="leitura", offline=False),
    "append_text": Action(params={"path": "arquivo .txt, .md, .csv ou .log que já existe", "content": "texto para o fim"},
                          text=("content",), formats={"path": (".txt", ".md", ".csv", ".log")}, effect="reversivel",
                          checked_by=_FILE_TOOLS),
    "append_rows": Action(params={"path": "planilha .xlsx ou .csv que já existe (gera uma cópia nova)",
                                  "content": "uma linha por linha, colunas separadas por ;"},
                          text=("content",), formats={"path": _TABLES}, effect="reversivel", checked_by=_FILE_TOOLS),
    "replace_text": Action(params={"path": "arquivo .txt, .md, .csv, .log ou .json", "find": "texto exato",
                                   "replace": "texto novo"},
                           text=("find", "replace"), formats={"path": TEXT_EXTENSIONS}, effect="reversivel",
                           checked_by=_FILE_TOOLS),
    "set_cell": Action(params={"path": "planilha .xlsx ou .csv", "row": "texto que identifica a linha",
                               "column": "nome da coluna", "value": "valor novo"},
                       text=("row", "column", "value"), formats={"path": _TABLES}, effect="reversivel",
                       checked_by=_FILE_TOOLS),
    "sum_table": Action(params={"path": "planilha .xlsx ou .csv", "column": "coluna com os números",
                                "by_": "opcional: coluna para agrupar, ou mes", "how_": "opcional: " + " | ".join(HOW)},
                        text=("column",), formats={"path": _TABLES}, effect="leitura", checked_by=_FILE_TOOLS),
    "zip_files": Action(params={"source": "arquivo ou pasta", "destination": ".zip novo"},
                        formats={"destination": (".zip",)}, effect="reversivel", checked_by=_FILE_TOOLS),
    "unzip_file": Action(params={"source": "arquivo .zip", "destination": "pasta nova"}, formats={"source": (".zip",)},
                         effect="reversivel", checked_by=_FILE_TOOLS),
    "find_duplicates": Action(params={"path": "pasta (só lista os repetidos, não apaga)"}, effect="leitura",
                              checked_by=_FILE_TOOLS),
    "organize_folder": Action(params={"path": "pasta cujos arquivos soltos vão para subpastas por tipo"},
                              effect="reversivel", checked_by=_FILE_TOOLS),
    # Só o laço pede; fora dele nenhum plano pode
    "write_file": Action(params={"path": "arquivo de texto ou código"}, effect="reversivel", checked_by=_DISK, where="laco"),
    "save_result": Action(params={"path": "arquivo que um programa gerou"}, effect="reversivel", checked_by=_DISK,
                          where="laco"),
    "run_code": Action(params={"path": "pasta copiada para o isolamento"}, effect="reversivel", confirm="por_pasta",
                       checked_by="código de saída", where="laco"),
    "search_web": Action(params={"query": "o que buscar"}, text=("query",), effect="leitura", where="laco", offline=False),
}

_PATH = "caminho completo"
TOOLS: dict[str, Tool] = {
    "listar": Tool(summary="Lista os arquivos e pastas de uma pasta, com subpastas e tamanhos.", args={"pasta": _PATH},
                   action="list_files"),
    "ler": Tool(summary="Lê um arquivo: texto, código, PDF, Word ou planilha. Diz quantas linhas ele tem.",
                args={"arquivo": _PATH, "linha_inicial_": "para continuar um arquivo longo"}, action="read_file"),
    "procurar": Tool(summary="Procura um texto dentro dos arquivos de uma pasta, ou arquivos pelo nome.",
                     args={"pasta": _PATH, "texto_": "texto procurado dentro dos arquivos", "nome_": "parte do nome, ou *.pdf"},
                     action="find_files"),
    "escrever": Tool(summary="Cria ou substitui um arquivo de texto ou código com o conteúdo inteiro.",
                     args={"arquivo": _PATH, "conteudo": "conteúdo inteiro"}, action="write_file"),
    "editar": Tool(summary="Troca um trecho exato de um arquivo de texto ou código por outro.",
                   args={"arquivo": _PATH, "trecho": "trecho exato que existe no arquivo", "novo": "texto que entra no lugar",
                         "todas_": "sim, para trocar em todos os lugares onde o trecho aparece"}, action="write_file"),
    "mover": Tool(summary="Move ou renomeia um arquivo ou pasta. Mudar o nome (até só acrescentar algo no começo ou no fim) é "
                  "mover para a mesma pasta com o nome novo. Cria a pasta de destino se faltar.",
                  args={"origem": "caminho completo atual", "destino": "caminho completo novo, com o nome"},
                  action="move_file", sends={"source": "origem", "destination": "destino"}),
    "copiar": Tool(summary="Copia um arquivo ou pasta.", args={"origem": _PATH, "destino": "caminho completo novo, com o nome"},
                   action="copy_file", sends={"source": "origem", "destination": "destino"}),
    "criar_pasta": Tool(summary="Cria uma pasta.", args={"pasta": _PATH}, action="create_folder", sends={"path": "pasta"}),
    "apagar": Tool(summary="Manda um arquivo ou pasta para a Lixeira. A pessoa confirma na tela.", args={"caminho": _PATH},
                   action="delete_file"),
    "python": Tool(summary="Roda Python na pasta e devolve o que ele imprime. Use para contas, muitos arquivos de uma vez e "
                   "para testar programas (para rodar os testes, arquivo=test_x.py). Arquivos que ele criar ou mudar ficam na "
                   "pasta; ele não apaga nem move: para isso use as outras ferramentas.",
                   args={"pasta": "pasta de trabalho, caminho completo", "codigo_": "código Python (com print)",
                         "arquivo_": "nome de um .py da pasta para rodar", "argumentos_": "argumentos separados por espaço"},
                   action="run_code"),
    "mudar_celula": Tool(summary="Muda uma célula de uma planilha .xlsx ou .csv que já existe.",
                         args={"arquivo": _PATH, "linha": "texto que identifica a linha", "coluna": "nome da coluna",
                               "valor": "valor novo"}, action="set_cell", needs=_TABLES,
                         sends={"path": "arquivo", "row": "linha", "column": "coluna", "value": "valor"}),
    "acrescentar_linhas": Tool(summary="Acrescenta linhas numa planilha .xlsx ou .csv que já existe.",
                               args={"arquivo": _PATH, "linhas": "uma linha por linha, colunas separadas por ;"},
                               action="append_rows", needs=_TABLES, sends={"path": "arquivo", "content": "linhas"}),
    "somar_tabela": Tool(summary="Soma, média, contagem, maior ou menor de uma coluna de uma planilha .xlsx ou .csv.",
                         args={"arquivo": _PATH, "coluna": "coluna dos números", "agrupar_por_": "coluna para agrupar",
                               "conta_": "soma, media, contagem, maior ou menor"}, action="sum_table", needs=_TABLES,
                         sends={"path": "arquivo", "column": "coluna", "by": "agrupar_por", "how": "conta"}),
    "criar_documento": Tool(summary="Cria um PDF (.pdf) ou Word (.docx) novo com um texto. Não edita PDF que já existe. Para passar um arquivo de texto "
                            "para PDF ou Word, mande a origem em vez de copiar o texto.",
                            args={"arquivo": "caminho completo do documento novo, .pdf ou .docx",
                                  "texto_": "o texto do documento; # no começo da linha vira título",
                                  "origem_": "arquivo de texto que já existe, para passar inteiro"},
                            action="save_result", needs=("pdf", "docx")),
    "juntar_pdfs": Tool(summary="Junta PDFs que já existem num PDF novo, com todas as páginas, na ordem dada.",
                        args={"arquivos": "caminhos completos dos PDFs, um por linha, na ordem",
                              "destino": "caminho completo do PDF novo"}, action="save_result", needs=(".pdf",)),
    "compactar": Tool(summary="Compacta um arquivo ou pasta num .zip novo.",
                      args={"origem": _PATH, "destino_": "caminho do .zip"}, action="zip_files",
                      sends={"source": "origem", "destination": "destino"}),
    "extrair": Tool(summary="Extrai um .zip numa pasta nova.", args={"origem": _PATH, "destino_": "pasta nova"},
                    action="unzip_file", needs=(".zip",), sends={"source": "origem", "destination": "destino"}),
    "organizar_por_tipo": Tool(summary="Separa TODOS os arquivos soltos da pasta em subpastas por tipo (Imagens, "
                               "Documentos...).", args={"pasta": _PATH}, action="organize_folder", sends={"path": "pasta"}),
    "achar_repetidos": Tool(summary="Acha arquivos com conteúdo idêntico numa pasta.", args={"pasta": _PATH},
                            action="find_duplicates", sends={"path": "pasta"}),
    "pesquisar": Tool(summary="Pesquisa na internet e devolve trechos das páginas, com o endereço de cada uma. Use quando o "
                      "pedido precisa de um dado de fora ou atual.", args={"busca": "poucas palavras, como num buscador"},
                      action="search_web"),
    "abrir": Tool(summary="Abre na tela da pessoa um arquivo ou pasta que já existe. Só quando ela pediu para abrir ou mostrar.",
                  args={"arquivo": _PATH}, action="open_path", sends={"path": "arquivo"}),
}

for _name, _tool in TOOLS.items():                               # ficha errada não deixa o app subir calado
    _known = {p.rstrip("_") for p in ACTIONS[_tool.action].params}
    if not set(_tool.sends) <= _known or not set(_tool.sends.values()) <= {a.rstrip("_") for a in _tool.args}:
        raise ValueError(f"{_name}: argumento ou parâmetro que não existe")


# ── as listas de quem usa ────────────────────────────────────────────────────────────────────
def fields() -> dict:
    """{ação: parâmetros obrigatórios, na ordem em que são conferidos}, do que um plano de arquivos pode pedir."""
    return {name: a.required for name, a in ACTIONS.items() if a.where != "laco"}


def in_loop() -> set:
    return {name for name, a in ACTIONS.items() if a.where == "laco"}


def by_file_tools() -> set:
    """As ações que core/file_tools.check relê depois de feitas."""
    return {name for name, a in ACTIONS.items() if a.checked_by == _FILE_TOOLS}


def needs_network() -> set:
    """O que sai do controle do app no modo offline."""
    return {name for name, a in ACTIONS.items() if not a.offline}


def literals() -> frozenset:
    return frozenset(p for a in ACTIONS.values() for p in a.text)


def formats() -> dict:
    return {(name, param): kinds for name, a in ACTIONS.items() for param, kinds in a.formats.items()}


def external() -> dict:
    """O que um cérebro de fora do app pode pedir ao agente de Arquivos."""
    return {name: {p.rstrip("_"): about for p, about in a.params.items()} for name, a in ACTIONS.items() if a.where == "plano"}


def definitions(kinds=None, blocked=frozenset()) -> list:
    """As ferramentas no formato que o modelo recebe. kinds = extensões que existem no pedido (None = todas valem);
    blocked = ações que não valem agora."""
    return [{"name": name, "description": t.summary, "input_schema": t.schema_} for name, t in TOOLS.items()
            if t.action not in blocked and (kinds is None or not t.needs or kinds & set(t.needs))]
