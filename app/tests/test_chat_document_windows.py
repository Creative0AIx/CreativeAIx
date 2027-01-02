"""Páginas, slides e busca Office reais, sem modelo e sem bibliotecas adicionais."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from core.chat_tools import ReadScope, ToolError, read_text, search_files
from core.chat_document_windows import pptx_window, DocumentWindowError


def pptx_bytes(path, external=False):
    with ZipFile(path, 'w') as z:
        z.writestr('ppt/presentation.xml', '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:sldIdLst><p:sldId id="1" r:id="r2"/><p:sldId id="2" r:id="r1"/></p:sldIdLst></p:presentation>')
        mode = ' TargetMode="External"' if external else ''
        z.writestr('ppt/_rels/presentation.xml.rels', '<Relationships><Relationship Id="r1" Type="office/slide" Target="slides/slide1.xml"/><Relationship Id="r2" Type="office/slide" Target="slides/slide2.xml"' + mode + '/></Relationships>')
        for number, text in [(1, 'SEGUNDO beta'), (2, 'PRIMEIRO alfa')]:
            z.writestr(f'ppt/slides/slide{number}.xml', '<sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:p><a:t>' + text + '</a:t></a:p></sld>')


def word_bytes(path, body, extra=()):
    """Um pacote com as partes que o Word grava, não as que o app cria."""
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    office = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    with ZipFile(path, 'w') as z:
        z.writestr('[Content_Types].xml', '<Types/>')
        z.writestr('_rels/.rels', f'<Relationships><Relationship Id="rId1" Type="{office}/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/_rels/document.xml.rels', f'<Relationships><Relationship Id="rId9" Type="{office}/hyperlink" Target="https://exemplo.test" TargetMode="External"/></Relationships>')
        for name in ('docProps/app.xml', 'word/settings.xml', 'word/webSettings.xml', 'word/fontTable.xml', 'word/theme/theme1.xml', 'customXml/item1.xml'):
            z.writestr(name, '<x/>')
        z.writestr('word/document.xml', f'<w:document {ns}><w:body>{body}</w:body></w:document>')
        for name, xml in extra:
            z.writestr(name, xml.replace('NS', ns))


class DocumentWindowTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix='doc-window-', dir=Path.cwd())
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.scope = ReadScope([self.root])

    def test_pdf_window_selects_only_requested_page(self):
        from core.document_artifact import _application
        from PySide6.QtGui import QPdfWriter, QPainter, QFont
        _application()
        path = self.root / 'duas.pdf'
        writer = QPdfWriter(str(path))
        painter = QPainter(writer)
        painter.setFont(QFont('Arial', 14))
        painter.drawText(100, 500, 'PRIMEIRA alfa')
        writer.newPage()
        painter.drawText(100, 500, 'SEGUNDA beta')
        painter.end()
        del writer
        text = read_text(self.scope, str(path), page_start=2, max_pages=1)
        self.assertIn('SEGUNDA', text)
        self.assertNotIn('PRIMEIRA', text)
        self.assertIn('página 2', text)
        self.assertIn('PARCIAL', text)
        with self.assertRaises(ToolError):
            read_text(self.scope, str(path), page_start=3)
        with self.assertRaises(ToolError):
            read_text(self.scope, str(path), max_pages=13)

    def test_pptx_uses_declared_slide_order_and_rejects_external_relationship(self):
        path = self.root / 'slides.pptx'
        pptx_bytes(path)
        result = read_text(self.scope, str(path), slide_start=2, max_slides=1)
        self.assertIn('SEGUNDO', result)
        self.assertNotIn('PRIMEIRO', result)
        pptx_bytes(path, external=True)
        with self.assertRaises(DocumentWindowError):
            pptx_window(path.read_bytes(), 1, 1)

    def test_irrelevant_window_and_invalid_integer_are_rejected(self):
        path = self.root / 'texto.txt'
        path.write_text('abc', encoding='utf-8')
        with self.assertRaises(ToolError):
            read_text(self.scope, str(path), page_start=1)
        slides = self.root / 'a.pptx'
        pptx_bytes(slides)
        for invalid in (False, 0, -1, 1.5):
            with self.subTest(invalid=invalid), self.assertRaises(ToolError):
                read_text(self.scope, str(slides), slide_start=invalid)

    def test_content_search_in_docx_and_xlsx_preserves_sources_and_partial_label(self):
        from core.document_model import normalize, render_docx
        from openpyxl import Workbook
        source = self.root / 'contrato.docx'
        render_docx(normalize({'name': 'contrato', 'title': 'Contrato', 'paragraphs': ['Cliente Lince revisado.']}), str(source))
        book = Workbook()
        book.active.title = 'Clientes'
        book.active.append(['Cliente', 'Lince'])
        book.save(self.root / 'clientes.xlsx')
        book.close()
        result = search_files(self.scope, str(self.root), text='Lince')
        self.assertIn('contrato.docx [parágrafo', result)
        self.assertIn('clientes.xlsx [aba Clientes, linha 1]', result)
        self.assertIn('PARCIAL', result)

    def test_a_document_saved_by_word_is_read_with_tables_links_and_notes(self):
        """31/12: só o Word criado pelo próprio app era lido. Contrato salvo no Word dava "KeyError" ou "partes não permitidas"."""
        run = '<w:r><w:rPr><w:b/></w:rPr><w:t>{}</w:t></w:r>'.format
        cell = lambda text: f'<w:tc><w:p>{run(text)}</w:p></w:tc>'
        body = (f'<w:p><w:pPr><w:tabs><w:tab w:val="left"/></w:tabs></w:pPr>{run("O encontro ")}{run("ficou para as 15h")}</w:p>'
                f'<w:p><w:hyperlink>{run("site do evento")}</w:hyperlink><w:del><w:r><w:delText>velho</w:delText></w:r></w:del></w:p>'
                f'<w:tbl><w:tr>{cell("Item")}{cell("Valor")}</w:tr><w:tr>{cell("Multa")}{cell("12%")}</w:tr></w:tbl>'
                f'<w:sdt><w:sdtContent><w:p>{run("campo preenchido")}</w:p></w:sdtContent></w:sdt>')
        path = self.root / 'contrato.docx'
        word_bytes(path, body, [('word/footnotes.xml', f'<w:footnotes NS><w:footnote><w:p>{run("vale até maio")}</w:p></w:footnote></w:footnotes>')])
        lines = read_text(self.scope, str(path), numbered=False).splitlines()[1:]
        self.assertEqual(lines, ['O encontro ficou para as 15h', 'site do evento', 'Item | Valor', 'Multa | 12%',
                                 'campo preenchido', 'vale até maio'])

    def test_a_word_file_without_the_optional_part_is_read_and_a_broken_one_says_why(self):
        path = self.root / 'simples.docx'
        with ZipFile(path, 'w') as z:
            z.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>oi</w:t></w:r></w:p></w:body></w:document>')
        self.assertIn('oi', read_text(self.scope, str(path)))
        for name, content in (('entidade.docx', '<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>'), ('torta.docx', '<a>')):
            with ZipFile(self.root / name, 'w') as z:
                z.writestr('word/document.xml', content)
            with self.assertRaisesRegex(ToolError, 'danificado ou fora do padrão'):
                read_text(self.scope, str(self.root / name))

    def test_a_long_word_file_is_read_in_parts_instead_of_cut_in_silence(self):
        path = self.root / 'longo.docx'
        word_bytes(path, ''.join(f'<w:p><w:r><w:t>linha {n} {"x" * 60}</w:t></w:r></w:p>' for n in range(900)))
        first = read_text(self.scope, str(path))
        self.assertIn('peca linha_inicial=', first)
        self.assertIn('linha 899 ', read_text(self.scope, str(path), 880))
