import unittest
from unittest.mock import patch

from core.goal import assess
from core.response_constraints import check, count, enforce, parse
from core.run_context import RunContext

CITED = "Leia a segunda fonte que você citou e explique o gráfico em duas frases."


class Parsing(unittest.TestCase):
    def one(self, task):
        limits = parse(task)
        self.assertEqual(len(limits), 1, (task, limits))
        return limits[0]

    def test_length_requirements(self):
        for task, unit, low, high in (
                (CITED, "sentences", 2, 2),
                ("Responda em uma frase", "sentences", 1, 1),
                ("Resuma em até 3 frases", "sentences", 0, 3),
                ("Explique com no máximo 50 palavras", "words", 0, 50),
                ("Liste em 3 tópicos", "items", 3, 3),
                ("Resuma em pelo menos dois parágrafos", "paragraphs", 2, 0),
                ("Responda em 2 a 4 frases", "sentences", 2, 4),
                ("Resuma em 100 palavras", "words", 80, 110)):
            limit = self.one(task)
            self.assertEqual((limit.unit, limit.low, limit.high), (unit, low, high), task)

    def test_subject_quotes_and_approximations_are_not_requirements(self):
        for task in ("Quais as três frases mais famosas de Machado?",
                     "O que significa “responda em duas frases”?",
                     "Explique em umas 3 frases, sem pressa",
                     "Explique em cerca de 100 palavras",
                     "Leia https://example.com/em-2-frases"):
            self.assertEqual(parse(task), (), task)

    def test_content_and_table(self):
        units = [limit.unit for limit in parse('Compare em uma tabela, mencione "Safira" e não use "talvez"')]
        self.assertEqual(sorted(units), ["exclude", "include", "table"])


class Counting(unittest.TestCase):
    def test_sentences_ignore_versions_urls_headings_and_refs(self):
        answer = ("## Gráfico\n\nO Python 3.15.3 saiu em https://python.org/downloads/release/python-3153/. "
                  "O Dr. Silva citou a versão, p.ex. no rodapé [P1].")
        self.assertEqual(count("sentences", answer), 2)

    def test_items_without_punctuation_count_as_sentences(self):
        self.assertEqual(count("sentences", "- um\n- dois\n- três"), 3)
        self.assertEqual(count("items", "1. um\n2) dois\ntexto"), 2)

    def test_terms_match_whole_words(self):
        rows = check(parse('não use "ia"'), "A média caiu.")
        self.assertTrue(rows[0]["ok"])


class Enforcing(unittest.TestCase):
    def test_one_rewrite_when_it_improves(self):
        calls = []

        def rewrite(system, payload):
            calls.append(payload)
            return "Primeira. Segunda."

        answer, report = enforce(CITED, "Um. Dois. Três.", rewrite)
        self.assertEqual(answer, "Primeira. Segunda.")
        self.assertTrue(report["ok"])
        self.assertEqual(report["attempts"], 1)
        self.assertEqual(len(calls), 1)

    def test_keeps_original_when_rewrite_does_not_help_or_fails(self):
        for rewrite in (lambda *_: "A. B. C. D.", lambda *_: "", lambda *_: (_ for _ in ()).throw(RuntimeError())):
            answer, report = enforce(CITED, "Um. Dois. Três.", rewrite)
            self.assertEqual(answer, "Um. Dois. Três.")
            self.assertFalse(report["ok"])

    def test_no_requirement_means_no_call(self):
        answer, report = enforce("Explique o gráfico", "Texto.", lambda *_: self.fail("chamada desnecessária"))
        self.assertEqual((answer, report), ("Texto.", None))


def read_row(url, checked=None):
    reading = {"requested_urls": [url]}
    if checked:
        reading["response_check"] = checked
    return {"action": "browser_task", "success": True, "verified": False, "evidence_level": 1, "reading": reading}


class Outcomes(unittest.TestCase):
    url = "https://example.com/b"

    def outcome(self, checked, cited=True, url=None):
        run = RunContext(CITED, lambda: False)
        if cited:
            run.cited_url = self.url
        run.evidence.append(read_row(url or self.url, checked))
        return assess(run, True)

    def test_cited_source_read_is_action_only_never_goal(self):
        outcome = self.outcome(enforce(CITED, "Um. Dois.")[1])
        self.assertTrue(outcome.success)
        self.assertFalse(outcome.goal_verified)
        self.assertFalse(outcome.verified)

    def test_unmet_requirement_is_partial(self):
        outcome = self.outcome(enforce(CITED, "Um. Dois. Três.")[1])
        self.assertFalse(outcome.success)
        self.assertEqual(outcome.outcome, "partial")

    def test_other_source_or_unbound_reference_stays_partial(self):
        for outcome in (self.outcome(None, url="https://example.com/a"), self.outcome(None, cited=False)):
            self.assertFalse(outcome.success)
            self.assertEqual(outcome.outcome, "partial")


class ResearchResult(unittest.TestCase):
    def test_research_answer_is_rewritten_and_reported(self):
        from core import web_research

        class Reader:
            def __init__(self, **_):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self, url, source_id, visuals):
                return {"id": source_id, "url": url, "title": "T", "text": "Gráfico de vendas.", "headings": [],
                        "views": [], "coverage": {"end_reached": True, "text_clipped": False, "views_collected": 0,
                                                  "figures_detected": 0, "figures_captured": 0, "frames_unread": 0,
                                                  "reason": "", "blocked_resources": 0}}

        replies = iter(["Um. Dois. Três.", "Sobe. Depois cai."])
        with patch("core.research_proof.remember"):
            result = web_research.run_research(CITED, urls=["https://example.com/b"], reader_factory=Reader,
                                               infer=lambda system, payload, images: next(replies))
        self.assertIn("Sobe. Depois cai.", result["result"])
        self.assertNotIn("Exigência não atendida", result["result"])
        self.assertTrue(result["reading"]["response_check"]["ok"])
        self.assertEqual(result["reading"]["requested_urls"], ["https://example.com/b"])


if __name__ == "__main__":
    unittest.main()
