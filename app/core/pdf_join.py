"""Junta PDFs inteiros, página por página, com o Qt que o app já distribui.

Cada página entra como imagem, com o texto dela por baixo: a aparência é a do original e a busca continua achando as
palavras. O que se perde (links, formulários, assinatura e a nitidez infinita do texto) é dito a quem pediu."""
from __future__ import annotations

from pathlib import Path

DPI = 200
MAX_PAGES = 200
MAX_BYTES = 64 * 1024 * 1024
LOST = "As páginas entram como imagem, com o texto pesquisável; links, formulários e assinaturas digitais não vêm junto."


def _open(path):
    """Dos bytes, não do caminho: o Qt segura o arquivo da pessoa aberto enquanto o documento existir."""
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtPdf import QPdfDocument
    document = QPdfDocument(None)
    source = QBuffer(document)
    source.setData(Path(path).read_bytes())
    source.open(QIODevice.OpenModeFlag.ReadOnly)
    document.load(source)
    if document.error() != QPdfDocument.Error.None_ or not document.pageCount():
        document.close()
        raise ValueError(f"não consegui abrir {Path(path).name} como PDF (pode ter senha ou estar com defeito)")
    return document


def _picture(document, page: int, dpi: float):
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QImage, QPainter
    points = document.pagePointSize(page)
    size = QSize(max(1, round(points.width() * dpi / 72)), max(1, round(points.height() * dpi / 72)))
    seen = document.render(page, size)
    if seen.isNull():
        raise ValueError(f"não consegui desenhar a página {page + 1}")
    paper = QImage(size, QImage.Format.Format_RGB32)
    paper.fill(Qt.GlobalColor.white)
    painter = QPainter(paper)
    painter.drawImage(0, 0, seen)
    painter.end()
    return paper


def _text_below(painter, document, page: int, scale: float) -> None:
    """As linhas da página, cada uma no lugar dela; a imagem cobre por cima."""
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QFont
    start = 0
    for line in document.getAllText(page).text().split("\n"):
        words = line.rstrip("\r")
        if words.strip():
            box = document.getSelectionAtIndex(page, start, len(words)).boundingRectangle()
            font = QFont("Arial")
            font.setPixelSize(max(1, round(box.height() * scale * 0.8)))
            painter.setFont(font)
            painter.drawText(QPointF(box.left() * scale, box.bottom() * scale), words)
        start += len(line) + 1


def join(paths, target) -> int:
    """Grava em `target` todas as páginas, na ordem dada, e relê: mesma quantidade, mesmo tamanho e mesma aparência."""
    from PySide6.QtCore import QMarginsF, QRectF, QSizeF
    from PySide6.QtGui import QPageLayout, QPageSize, QPainter, QPdfWriter
    from core.document_artifact import _application
    _application()
    if sum(Path(path).stat().st_size for path in paths) > MAX_BYTES:
        raise ValueError(f"os PDFs somam mais de {MAX_BYTES // 1024 ** 2} MB")
    sources = []
    try:
        for path in paths:
            sources.append(_open(path))
        pages = [(document, page) for document in sources for page in range(document.pageCount())]
        if len(pages) > MAX_PAGES:
            raise ValueError(f"são {len(pages)} páginas, e o limite é {MAX_PAGES}")
        writer = QPdfWriter(str(target))
        writer.setResolution(DPI)
        painter = None
        for document, page in pages:
            size = QPageSize(document.pagePointSize(page), QPageSize.Unit.Point, "", QPageSize.SizeMatchPolicy.ExactMatch)
            writer.setPageLayout(QPageLayout(size, QPageLayout.Orientation.Portrait, QMarginsF()))
            if painter is None:
                painter = QPainter(writer)
            else:
                writer.newPage()
            _text_below(painter, document, page, DPI / 72)
            picture = _picture(document, page, DPI)
            painter.drawImage(QRectF(0, 0, picture.width(), picture.height()), picture)
        painter.end()
        del painter, writer
        made = _open(target)
        sources.append(made)
        if made.pageCount() != len(pages) or not all(_same(document, page, made, at)
                                                     for at, (document, page) in enumerate(pages)):
            raise ValueError("o PDF gravado não ficou igual às páginas de origem")
        return len(pages)
    finally:
        for document in sources:
            document.close()


def _same(source, page: int, made, at: int) -> bool:
    """A página gravada tem o tamanho e a aparência da original? Em baixa resolução, para o serrilhado não contar."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage
    before, after = source.pagePointSize(page), made.pagePointSize(at)
    if abs(before.width() - after.width()) > 2 or abs(before.height() - after.height()) > 2:
        return False
    small = [bytes(_picture(document, number, 72).scaled(
        64, 64, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        .convertToFormat(QImage.Format.Format_Grayscale8).constBits()) for document, number in ((source, page), (made, at))]
    return sum(abs(a - b) for a, b in zip(*small)) / len(small[0]) < 6
