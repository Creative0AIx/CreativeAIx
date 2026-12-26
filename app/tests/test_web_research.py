"""Leitura multimodal com Chromium real e fontes sintéticas; nunca chama provedor pago."""
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import importlib.util
import os
from pathlib import Path
import threading
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from core.web_research import (PublicWebReader, ReadLimits, ReaderUnavailable, analyze_documents,
                               chunks, recall_sources, remember_sources, run_research)


PARAGRAPHS = "".join(f"<p>Seção {i}. " + (f"Informação observável {i} com detalhes de origem. " * 6) + "</p>" for i in range(65))
HTML = ('''<!doctype html><html lang="pt"><head><title>Fonte controlada</title>
<style>body{font:18px sans-serif;margin:30px}main{max-width:850px}img,canvas{display:block}p{margin:16px 0}</style></head>
<body><main><h1>Pesquisa de referência</h1><h2>Gráfico observado</h2><img src="/chart.svg" width="460" height="180" alt="Gráfico: A 7 e B 12">
<table><tr><th>Grupo</th><th>Valor</th></tr><tr><td>A</td><td>7</td></tr><tr><td>B</td><td>12</td></tr></table>
''' + PARAGRAPHS + '''<p>MARCADOR_DEPOIS_DE_12000: a conclusão está no fim da página.</p>
<a href="/source-two">Fonte secundária</a></main><script>
let appended=false;addEventListener('scroll',()=>{if(!appended&&scrollY+innerHeight>=document.documentElement.scrollHeight-20){
appended=true;setTimeout(()=>{let p=document.createElement('p');p.textContent='CONTEUDO_CARREGADO_AO_ROLAR: confirmação tardia.';
document.querySelector('main').append(p);let c=document.createElement('canvas');c.width=460;c.height=160;document.querySelector('main').append(c);
let x=c.getContext('2d');x.fillStyle='#125b98';x.fillRect(0,0,460,160);x.fillStyle='white';x.font='32px sans-serif';x.fillText('Resultado visual: 42',20,80);},100);
}});</script></body></html>''').encode()
SVG = b'<svg xmlns="http://www.w3.org/2000/svg" width="460" height="180"><rect width="460" height="180" fill="#f3f7fc"/><rect x="50" y="90" width="120" height="70" fill="#137e70"/><rect x="230" y="40" width="120" height="120" fill="#135a98"/><text x="60" y="70" font-size="24">A: 7</text><text x="240" y="25" font-size="24">B: 12</text></svg>'


class Handler(BaseHTTPRequestHandler):
    hits = []          # caminhos requisitados, para provar o que o leitor nem chegou a pedir

    def do_GET(self):
        self.hits.append(self.path)
        if self.path == "/denied":
            self.send_error(403)
            return
        if self.path.startswith("/hop"):
            self.send_response(302)
            self.send_header("Location", self.path.replace("/hop", "/private"))
            self.end_headers()
            return
        data, mime = (SVG, "image/svg+xml") if self.path == "/chart.svg" else (HTML, "text/html; charset=utf-8")
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


def document(text="Texto observado.", *, source_id="P1", views=0):
    return {"id": source_id, "origin": "public_browser", "title": "Fonte", "url": f"https://example.com/{source_id}",
            "text": text, "headings": ["Título"], "tables": [], "figures": [], "links": [],
            "views": [{"id": f"{source_id}-V{i}", "figures": [], "base64": "fixture", "media_type": "image/png"} for i in range(views)],
            "coverage": {"end_reached": True, "text_clipped": False, "views_collected": views,
                         "figures_detected": 1, "figures_captured": 1, "frames_unread": 0,
                         "reason": "", "blocked_resources": 0}}


class BrowserCollectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if importlib.util.find_spec("playwright") is None:
            raise unittest.SkipTest("Playwright opcional não está instalado.")
        cache = Path.home() / "AppData/Local/ms-playwright"
        cls.env = patch.dict(os.environ, {"PLAYWRIGHT_BROWSERS_PATH": str(cache)}) if cache.is_dir() else patch.dict(os.environ, {})
        cls.env.start()
        cls.online = patch("core.egress.offline", return_value=False)
        cls.online.start()
        try:
            with PublicWebReader():
                pass
        except ReaderUnavailable as error:
            cls.online.stop()
            cls.env.stop()
            raise unittest.SkipTest(str(error))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.origin = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.online.stop()
        cls.env.stop()
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def reader(self, **kwargs):
        return PublicWebReader(allow_loopback=True, limits=ReadLimits(seconds=30, scrolls=40, views=4), **kwargs)

    def test_auto_captures_only_where_the_page_has_almost_no_text(self):
        with self.reader() as reader:          # uma só abertura de navegador para as duas leituras
            long_page = reader.read(self.origin + "/article", visuals="auto")
            with patch(__name__ + ".HTML", b"<html><body><p>Menu</p></body></html>"):
                sparse_page = reader.read(self.origin + "/article", visuals="auto")
        self.assertFalse(long_page["views"])
        self.assertEqual(len(sparse_page["views"]), 1)

    def test_timeout_keeps_text(self):
        from playwright.sync_api import Page, TimeoutError
        with patch.object(Page, "screenshot", side_effect=TimeoutError("capture")), self.reader() as reader:
            result = reader.read(self.origin + "/article", visuals=True)
        self.assertIn("MARCADOR_DEPOIS_DE_12000", result["text"])
        self.assertIn("Captura visual interrompida", result["coverage"]["reason"])
        self.assertFalse(result["views"])

    def test_tall_figure_across_views(self):
        with patch(__name__ + ".HTML", HTML.replace(b'height="180"', b'height="1680"')), self.reader() as reader:
            result = reader.read(self.origin + "/article", visuals=True)
        self.assertIn("MARCADOR_DEPOIS_DE_12000", result["text"])
        self.assertGreaterEqual(len(result["views"]), 2)
        self.assertTrue(set(result["views"][0]["figures"]) & set(result["views"][1]["figures"]))

    def test_real_browser_scrolls_collects_tail_lazy_content_tables_and_visual_pixels(self):
        with self.reader() as reader:
            result = reader.read(self.origin + "/article")
        self.assertGreater(len(result["text"]), 12000)
        self.assertIn("MARCADOR_DEPOIS_DE_12000", result["text"])
        self.assertIn("CONTEUDO_CARREGADO_AO_ROLAR", result["text"])
        self.assertTrue(result["coverage"]["end_reached"])
        self.assertFalse(result["coverage"]["text_clipped"])
        self.assertEqual(result["tables"][0][1], ["A", "7"])
        self.assertGreaterEqual(result["coverage"]["figures_detected"], 2)
        self.assertTrue(result["views"])
        self.assertTrue(all(base64.b64decode(v["base64"]).startswith(b"\x89PNG") for v in result["views"]))
        self.assertTrue(any(link["url"].endswith("/source-two") for link in result["links"]))

    def test_real_collection_passes_actual_page_images_to_inference_and_retains_evidence(self):
        calls = []
        def infer(system, payload, images):
            calls.append((system, payload, images))
            from core.ai_client import _gate
            self.assertEqual(_gate("claude-sonnet-5", "fixture multimodal"), "anthropic")
            return "A fonte apresenta uma tabela e um gráfico [P1]."
        def factory(**kwargs):
            return PublicWebReader(allow_loopback=True, **kwargs)
        with patch("core.egress.offline", return_value=False):
            result = run_research("Leia texto e gráficos", urls=[self.origin + "/article"], reader_factory=factory, infer=infer)
        self.assertTrue(result["ok"])
        self.assertTrue(any(images for _, _, images in calls))
        self.assertTrue(any("MARCADOR_DEPOIS_DE_12000" in payload for _, payload, _ in calls))
        self.assertIn("CONTEUDO_CARREGADO_AO_ROLAR", result["web_sources"][0]["text"])
        self.assertNotIn("base64", str(result["web_sources"]))
        self.assertIn("Fontes e cobertura", result["say"])

    def test_redirect_to_a_refused_address_is_never_requested(self):
        class Guarded(PublicWebReader):
            def allowed(self, url):        # "/private" faz o papel do endereço interno
                return "/private" not in url and super().allowed(url)
        page = HTML.replace(b"<h1>", b'<img src="/hop-img" width="200" height="200"><h1>')
        Handler.hits.clear()
        with patch(__name__ + ".HTML", page), Guarded(allow_loopback=True, limits=ReadLimits(seconds=30, scrolls=2)) as reader:
            result = reader.read(self.origin + "/article", visuals=False)
            with self.assertRaisesRegex(ValueError, "endereço não permitido"):
                reader.read(self.origin + "/hop-nav", visuals=False)
        self.assertIn("/hop-img", Handler.hits)
        self.assertIn("/hop-nav", Handler.hits)
        self.assertFalse([path for path in Handler.hits if path.startswith("/private")])
        self.assertEqual(result["coverage"]["blocked_resources"], 1)

    def test_denied_page_is_not_summarized_and_private_addresses_are_not_public_sources(self):
        with self.reader() as reader:
            with self.assertRaisesRegex(ValueError, "HTTP 403"):
                reader.read(self.origin + "/denied")
        reader = PublicWebReader()
        self.assertFalse(reader.allowed(self.origin))
        self.assertFalse(reader.allowed("http://169.254.169.254/latest/meta-data"))
        self.assertFalse(reader.allowed("file:///C:/private.txt"))
        self.assertFalse(reader.allowed("https://user:password@example.com"))


class EvidenceAndResearchTests(unittest.TestCase):
    def test_provider_discovery_uses_search_evidence_not_links_in_model_prose(self):
        from types import SimpleNamespace
        from core.model_provider import ModelCapabilities
        reader = PublicWebReader()
        reader._check = Mock()
        reader.allowed = Mock(return_value=True)
        response = SimpleNamespace(stop_reason="end_turn", content=[
            SimpleNamespace(type="web_search_tool_result", content=[
                {"type": "web_search_result", "title": "Artigo original", "url": "https://science.example/paper"}]),
            SimpleNamespace(type="text", text="https://invented.example/not-a-result", citations=[]),
        ])
        client = Mock(converse=Mock(return_value=response))
        cfg = Mock(get_model=Mock(return_value="claude-sonnet-5"), get=Mock(side_effect=lambda key, default=None: default))
        with patch("core.config.get_config", return_value=cfg), \
                patch("core.provider_registry.capabilities", return_value=ModelCapabilities(server_tools=True)), \
                patch("core.provider_registry.configured", return_value=True), \
                patch("core.ai_client.get_client", return_value=client):
            links = reader._server_search("tema público")
        self.assertEqual(links, [{"title": "Artigo original", "url": "https://science.example/paper"}])
        self.assertEqual(client.converse.call_args.args[3][0]["max_uses"], 2)

    def test_search_never_uses_footer_links_as_sources_and_tries_a_second_engine(self):
        reader = PublicWebReader(allow_server_search=False)
        reader._check = Mock()
        reader.allowed = Mock(return_value=True)
        footer = {"links": [{"title": "Privacidade", "url": "https://privacy.example"}], "search_results": []}
        organic = {"search_results": [{"title": "Pesquisa original", "url": "https://science.example/paper"}]}
        reader.read = Mock(side_effect=[footer, organic])
        self.assertEqual(reader.search("tema"), organic["search_results"])
        self.assertEqual(reader.read.call_count, 2)
        self.assertEqual(reader.search_attempts[0]["results"], 0)
        self.assertEqual(reader._search_links(footer), [])

    @unittest.skipUnless(importlib.util.find_spec("playwright"), "Playwright opcional não está instalado.")
    def test_cancel_and_offline_prevent_browser_startup(self):
        from core.egress import EgressDenied
        from core.web_research import ReadStopped
        factory = Mock()
        with self.assertRaises(ReadStopped):
            run_research("pedido", urls=["https://example.com"], should_stop=lambda: True, reader_factory=factory)
        factory.assert_not_called()
        with patch("core.egress.offline", return_value=True), patch("playwright.sync_api.sync_playwright") as start:
            with self.assertRaises(EgressDenied):
                with PublicWebReader():
                    self.fail("Não pode abrir navegador no modo offline.")
            start.assert_not_called()

    def test_an_error_without_text_still_says_why_the_page_was_not_read(self):
        reader = Mock()
        reader.__enter__ = Mock(return_value=reader)
        reader.__exit__ = Mock(return_value=False)
        reader.read.side_effect = TimeoutError()
        with self.assertRaisesRegex(ValueError, "páginas de origem: TimeoutError"):
            run_research("Leia fonte pública", urls=["https://example.com"], reader_factory=Mock(return_value=reader),
                         infer=Mock())

    def test_multimodal_inference_does_not_inherit_or_authorize_private_file_history(self):
        from core import file_egress as egress
        from core.session import Session
        from core.ai_client import _gate
        from core.egress import EgressDenied
        reader = Mock()
        reader.__enter__ = Mock(return_value=reader)
        reader.__exit__ = Mock(return_value=False)
        reader.read.return_value = document(views=1)
        outer, confirm = Session(), Mock(return_value=False)
        self.addCleanup(egress.revoke, outer)
        with TemporaryDirectory(prefix="multimodal-egress-", dir=Path.cwd()) as tmp:
            path = Path(tmp) / "private.txt"
            path.write_text("SEGREDO_SINTETICO_DE_ARQUIVO", encoding="utf-8")
            def infer(system, payload, images):
                self.assertEqual(_gate("claude-sonnet-5", "fixture"), "anthropic")
                self.assertNotIn("SEGREDO_SINTETICO", payload)
                return "Resposta pública [P1]."
            with egress.scope(outer, confirm), patch("core.egress.offline", return_value=False):
                egress.track(str(path))
                result = run_research("Leia fonte pública", urls=["https://example.com"], reader_factory=Mock(return_value=reader), infer=infer)
                self.assertTrue(result["ok"])
                confirm.assert_not_called()
                with self.assertRaises(EgressDenied):
                    _gate("claude-sonnet-5", "arquivo privado")

    def test_private_read_then_web_tool_is_refused_even_if_model_requests_it(self):
        from agents.chat_agent import ChatAgent
        from tests.test_chat_agent import FakeClient, config, reply, text, tool
        client = FakeClient(reply(tool("ler_arquivo", {"caminho": "C:/fixture/private.txt"})),
                            reply(tool("ler_pagina_web", {"url": "https://example.com"})),
                            reply(text("Faça a pesquisa em outra mensagem.")))
        agent = ChatAgent(client=client, config=config())
        agent.system_prompt = lambda: "SYSTEM"
        agent.run_tool = Mock(return_value="Conteúdo sintético privado.")
        result = agent.respond("Leia C:/fixture/private.txt")
        self.assertEqual(result.kind, "answer")
        self.assertEqual(agent.run_tool.call_count, 1)
        self.assertNotIn("ler_pagina_web", {t["name"] for t in client.calls[1]["tools"]})
        self.assertTrue(client.calls[2]["messages"][-1]["content"][0]["is_error"])

    def test_chunking_covers_every_character_including_the_end(self):
        original = ("Linha longa com informação.\n" * 3000) + "ULTIMA_EVIDENCIA"
        parts = list(chunks(original, 12000))
        self.assertEqual("".join(p["text"] for p in parts), original)
        seen, images_seen = [], []
        def infer(system, payload, images):
            seen.append(json.loads(payload))
            images_seen.extend(images)
            return "Notas da fonte e vista observada."
        answer, evidence = analyze_documents([document(original, views=7)], "Analise", infer, limits=ReadLimits(chunk_chars=12000))
        self.assertTrue(any("ULTIMA_EVIDENCIA" in p.get("text", "") for p in seen))
        self.assertEqual(len(images_seen), 7)
        self.assertEqual(evidence[0]["text"], original)
        self.assertTrue(answer)

    def test_research_opens_search_results_and_keeps_failed_sources_explicit(self):
        reader = Mock()
        reader.__enter__ = Mock(return_value=reader)
        reader.__exit__ = Mock(return_value=False)
        reader.search.return_value = [{"url": "https://a.example"}, {"url": "https://b.example"}]
        reader.read.side_effect = [document(), ValueError("Login necessário")]
        with patch("core.egress.offline", return_value=False):
            result = run_research("Compare fontes", query="tema", reader_factory=Mock(return_value=reader), infer=lambda *_: "Resposta [P1].")
        reader.search.assert_called_once_with("tema")
        self.assertEqual(reader.read.call_count, 2)
        self.assertIn("https://b.example", result["say"])
        self.assertIn("Login necessário", result["say"])
        self.assertEqual(len(result["web_sources"]), 1)

    def test_session_roundtrip_and_followup_use_original_source_text_without_network(self):
        from core.session import Session
        source = document("A métrica original é 42, não 24.")
        _, evidence = analyze_documents([source], "Leia", lambda *_: "Resumo [P1].")
        session = Session()
        remember_sources(session, evidence)
        restored = Session()
        restored.load(session.to_dict())
        result = recall_sources(restored, "métrica")
        payload = json.loads(result.split("\n", 1)[1])
        self.assertIn("42, não 24", payload["fontes"][0]["trechos"][0]["text"])
        evidence[0]["text"] = "Conteúdo adulterado"
        untouched = Session()
        remember_sources(untouched, evidence)
        self.assertEqual(untouched.web_sources, [])

    def test_routing_research_and_multiple_urls_preserves_execution_boundaries(self):
        from core.web_read import literal_research_plan
        self.assertEqual(literal_research_plan("Pesquise na web sobre o tema e compare as fontes")["subtasks"][0]["params"]["action_type"], "research")
        self.assertEqual(len(literal_research_plan("Compare https://a.example e https://b.example")["subtasks"][0]["params"]["urls"]), 2)
        self.assertIsNone(literal_research_plan("Pesquise um tema e envie o resultado para alguém"))
        self.assertIsNone(literal_research_plan("Não pesquise na web"))

    def test_search_inside_an_app_or_the_persons_space_is_not_public_research(self):
        from core.web_read import literal_research_plan
        for said in ("pesquisa dentro do meu youtube", "pesquisa lofi no youtube", "pesquisa no meu gmail a fatura",
                     "pesquise notebook no Mercado Livre", "procure nas minhas notas o plano"):
            with self.subTest(said=said):
                self.assertIsNone(literal_research_plan(said))
        for said in ("pesquisa preços de notebook na internet", "pesquise na web sobre o YouTube Premium",
                     "pesquise sobre a história do Brasil no século 19"):
            with self.subTest(said=said):
                self.assertIsNotNone(literal_research_plan(said))

    def test_chat_has_readonly_web_tools_and_recovers_followup_sources(self):
        from agents.chat_agent import ChatAgent
        from core.session import Session
        from tests.test_chat_agent import FakeClient, config, reply, text, tool
        _, evidence = analyze_documents([document("Fato confirmado na fonte: 42.")], "Leia", lambda *_: "Resposta [P1].")
        session = Session()
        client = FakeClient(reply(tool("ler_pagina_web", {"url": "https://example.com/P1"})), reply(text("Resposta com fonte.")))
        agent = ChatAgent(client=client, config=config())
        agent.system_prompt = lambda: "SYSTEM"
        with patch("core.web_research.run_research", return_value={"say": "Resposta [P1].", "web_sources": evidence}):
            result = agent.respond("O que essa página informa? https://example.com/P1", session, allow_actions=False)
        self.assertEqual(result.kind, "answer")
        self.assertTrue(session.web_sources)
        names = {t["name"] for t in client.calls[0]["tools"]}
        self.assertIn("ler_pagina_web", names)
        self.assertNotIn("executar_no_computador", names)
        self.assertIn("42", agent.run_tool("consultar_fontes_web", {"consulta": "Fato"}, None, session=session))


if __name__ == "__main__":
    unittest.main()
