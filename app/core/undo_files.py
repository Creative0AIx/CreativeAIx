"""Desfazer o que o app fez em arquivos no último pedido.

Cada ação que cria, move ou copia devolve em `undo` como se desfaz, marcada com tamanho e data do que ela deixou.
Só se desfaz o que continua igual: arquivo criado vai para a Lixeira (nunca apagado de vez), movido volta se o lugar
antigo estiver livre e pasta criada sai só se estiver vazia.
"""
from __future__ import annotations

import os
import shutil


def mark(path: str) -> list | None:
    try:
        info = os.stat(path)
    except OSError:
        return None
    return [info.st_size, info.st_mtime_ns]


def trash(paths) -> list:
    return [{"op": "trash", "path": str(path), "mark": mark(str(path))} for path in paths]


def move(origin: str, destination: str) -> list:
    return [{"op": "move", "path": destination, "back": origin, "mark": mark(destination)}]


def folder(path: str) -> list:
    return [{"op": "rmdir", "path": path}]


def appended(path: str, size: int, was: list | None) -> list:
    """Texto acrescentado no fim: desfazer é voltar ao tamanho (e à data) de antes."""
    return [{"op": "truncate", "path": path, "size": size, "was": was, "mark": mark(path)}]


def created(result):
    """Planilha e documento novos: desfazer é mandar para a Lixeira os arquivos que a ação gravou."""
    if isinstance(result, dict) and result.get("success"):
        result["undo"] = trash((result.get("artifacts") or {}).get("files") or [])
    return result


def collect(records: list) -> list:
    """Os passos reversíveis de um pedido, na ordem em que aconteceram."""
    return [op for record in records if record.get("success") for op in record.get("undo") or []]


def apply(ops: list) -> tuple[list, list]:
    """Desfaz de trás para a frente. -> (o que foi desfeito, o que ficou e por quê), em frases."""
    done, kept = [], []
    for op in reversed(ops):
        path = str(op.get("path") or "")
        name = os.path.basename(path.rstrip("\\/")) or path
        try:
            if not os.path.lexists(path):
                kept.append(f"{name}: não está mais lá")
            elif op.get("op") == "rmdir":
                if os.listdir(path):
                    kept.append(f"{name}: a pasta não está vazia")
                else:
                    os.rmdir(path)
                    done.append(f"removi a pasta vazia {name}")
            elif os.path.isfile(path) and mark(path) != op.get("mark"):
                kept.append(f"{name}: foi alterado depois, então não mexi")
            elif op.get("op") == "move":
                back = str(op["back"])
                if os.path.lexists(back):
                    kept.append(f"{name}: já existe outro no lugar antigo")
                else:
                    os.makedirs(os.path.dirname(back), exist_ok=True)
                    shutil.move(path, back)
                    done.append(f"devolvi {name} para {os.path.dirname(back)}")
            elif op.get("op") == "truncate":
                os.truncate(path, int(op["size"]))
                if op.get("was"):                    # o acréscimo anterior do mesmo pedido ainda se reconhece
                    os.utime(path, ns=(int(op["was"][1]), int(op["was"][1])))
                done.append(f"tirei o que acrescentei em {name}")
            elif op.get("op") == "trash":
                from send2trash import send2trash
                send2trash(path)
                done.append(f"mandei {name} para a Lixeira")
        except OSError as error:
            kept.append(f"{name}: o Windows não deixou ({type(error).__name__})")
    return done, kept


def describe(done: list, kept: list) -> str:
    parts = []
    if done:
        parts.append("Desfeito: " + "; ".join(done[:8]) + (f" e mais {len(done) - 8}" if len(done) > 8 else "") + ".")
    if kept:
        parts.append("Ficou como estava: " + "; ".join(kept[:5])
                     + (f" e mais {len(kept) - 5}" if len(kept) > 5 else "") + ".")
    return " ".join(parts) or "Não havia o que desfazer."
