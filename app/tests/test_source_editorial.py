import unittest
from unittest.mock import patch

from core import source_editorial
from core.web_research import needs_visuals, run_research

TEXT = "O Python 3.15.3 foi lançado em 2026 com correções de segurança para Windows e Linux. " * 12
QUOTE = "O Python 3.15.3 foi lançado em 2026 com correções de segurança"


def doc(source_id="P1", url="https://www.python.org/downloads/", text=TEXT, dates=()):
    return {"id": source_id, "url": url, "text": text, "date_claims": list(dates)}


class Assessment(unittest.TestCase):
    def test_split_removes_the_block_from_the_answer(self):
        body, rows = source_editorial.split('Resposta [P1].\n\n```json\n<<<FONTES>>>\n[{"id":"P1"}]\n```')
        self.assertEqual(body, "Resposta [P1].")
        self.assertEqual(rows, [{"id": "P1"}])
        self.assertEqual(source_editorial.split("Sem bloco"), ("Sem bloco", []))
        self.assertEqual(source_editorial.split("R\n<<<FONTES>>>\n[quebrado")[1], [])

    def test_relevance_needs_a_quote_that_is_really_on_the_page(self):
        rows = [{"id": "P1", "relevancia": "alta", "tipo": "oficial", "trecho": QUOTE},
                {"id": "P2", "relevancia": "alta", "tipo": "imprensa", "trecho": "uma frase que o modelo inventou agora"}]
        result = source_editorial.assess([doc(dates=["2026-10-01"]), doc("P2", "https://blog.example.com/p")],
                                         rows, "python.org")
        self.assertTrue(result["P1"]["quote_confirmed"])
        self.assertTrue(result["P1"]["requested_domain"])
        self.assertIn("relevância alta", source_editorial.describe(result["P1"]))
        self.assertNotIn("fonte ", source_editorial.describe(result["P1"]))       # o tipo é palpite do modelo
        self.assertFalse(result["P2"]["quote_confirmed"])
        self.assertIn("não comprovada", source_editorial.describe(result["P2"]))
        self.assertIn("sem data declarada", source_editorial.describe(result["P2"]))

    def test_unrated_source_still_gets_host_signals(self):
        result = source_editorial.assess([doc(url="https://www.gov.br/dados")], [], "")
        self.assertTrue(result["P1"]["public_domain"])
        self.assertIn("Relevância não avaliada", source_editorial.describe(result["P1"]))


class Reader:
    reads = []
    text = TEXT

    def __init__(self, **_):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, url, source_id, visuals):
        Reader.reads.append(visuals)
        views = [{"id": f"{source_id}-V{i}", "base64": "aGVhZGVy", "figures": [], "media_type": "image/png"}
                 for i in (1, 2)] if visuals is True else []
        return {"id": source_id, "url": url, "title": "T", "text": Reader.text, "headings": [], "views": views,
                "date_claims": [], "coverage": {"end_reached": True, "text_clipped": False, "views_collected": len(views),
                                                "figures_detected": 3, "figures_captured": 0, "frames_unread": 0,
                                                "reason": "", "blocked_resources": 0}}


class VisualCost(unittest.TestCase):
    def research(self, request, text=TEXT):
        Reader.reads, Reader.text = [], text
        calls = []

        def infer(system, payload, images):
            calls.append(len(images or []))
            return "Resposta [P1].\n<<<FONTES>>>\n" + f'[{{"id":"P1","relevancia":"alta","tipo":"oficial","trecho":"{QUOTE}"}}]'

        with patch("core.research_proof.remember"):
            result = run_research(request, urls=["https://www.python.org/a", "https://www.python.org/b",
                                                 "https://www.python.org/c"],
                                  reader_factory=Reader, infer=infer)
        return result, calls

    def test_text_question_uses_one_call_and_no_images(self):
        result, calls = self.research("Compare as versões nestas páginas")
        self.assertEqual(calls, [0])
        self.assertEqual(Reader.reads, ["auto"] * 3)
        self.assertIn("imagens não analisadas", result["result"])
        self.assertNotIn("<<<FONTES>>>", result["result"])
        self.assertIn("trecho conferido na página", result["result"])
        self.assertEqual(result["web_sources"][0]["visual_notes"], "")

    def test_visual_question_still_reads_images(self):
        _, calls = self.research("Explique o gráfico destas páginas")
        self.assertEqual(Reader.reads, [True, True, True])
        self.assertEqual(calls, [4, 2, 0])   # dois lotes visuais e a síntese

    def test_the_text_to_be_copied_carries_the_sources_it_cites(self):
        """02/01: o resumo chegou ao Bloco de Notas com [P1] e [P2] e nenhuma lista dizendo o que eram."""
        result, _ = self.research("Compare as versões nestas páginas")
        written = result["answer"]
        self.assertIn("Resposta [P1].", written)
        self.assertIn("[P1] T — https://www.python.org/a", written)
        self.assertNotIn("https://www.python.org/b", written)                      # só o que foi citado
        self.assertNotIn("Cobertura", written)

    def test_requirement_words(self):
        self.assertTrue(needs_visuals("o que mostra a figura?"))
        self.assertFalse(needs_visuals("cite dois links sobre https://x.com/graficos-design"))


if __name__ == "__main__":
    unittest.main()
