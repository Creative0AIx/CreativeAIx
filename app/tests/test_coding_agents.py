"""Contratos observáveis da conversa e regressão das rotas retiradas."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.automation_files import FileActions
from core.chat_targets import resolve_native
from core.file_contracts import direct_steps
from core.session import Session


class NativeChat(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.site = self.root / "Excel 99"
        self.site.mkdir()
        self.page = self.site / "index.html"
        self.page.write_text("<header>Excel</header>")
        self.session = Session()
        self.session.remember_code(str(self.site), [str(self.page)])

    def resolve(self, text):
        return resolve_native(text, self.session, [str(self.site)])

    def test_no_cli_even_if_configured(self):
        from core import coding_agents
        from core.action_policy import authorize
        from desktop.mcp_gateway import TOOL_NAMES
        self.assertNotIn("use_coding_agent", TOOL_NAMES)
        with patch("subprocess.Popen", side_effect=AssertionError):
            for tool in ("claude", "codex"):
                self.assertFalse(coding_agents.run(tool, "x", str(self.site))["success"])
                self.assertTrue(authorize("EXTCODE", tool, "ext_code_task", {}))

    def test_folder_destination(self):
        for text, expected in [("crie a pasta Imagens", self.site / "Imagens"),
                               (f"crie a pasta {self.root}\\Pesquisa-Áudio", self.root / "Pesquisa-Áudio")]:
            params = direct_steps(self.resolve(text)["task"])[0]["params"]
            FileActions()._create_folder(params)
            self.assertTrue(expected.is_dir())
        self.assertFalse((self.site / "Pesquisa-Áudio").exists())
        self.assertEqual(self.resolve("crie a pasta A ou B")["kind"], "clarify")
        self.assertFalse(FileActions()._create_folder({"path": "relative"})["success"])

    def test_same_project(self):
        from core.project_versions import apply_edit
        for text in ("agora melhore o cabeçalho do site", "Adicione mais duas seção no site. Uma de produtos e a outra de comunidade."):
            self.assertEqual(self.resolve(text)["target"], "code")
        content = "<header>Excel 99</header><section>Produtos</section><section>Comunidade</section>"
        self.assertTrue(apply_edit(self.session.code["folder"], [{"path": "index.html", "content": content}])["ok"])
        self.assertEqual(self.page.read_text(), content)
        self.assertEqual(list(self.root.iterdir()), [self.site])
        self.assertEqual(resolve_native(text, Session(), [])["kind"], "clarify")
        self.site.rename(self.root / "old")
        self.site.mkdir()
        self.page.touch()
        self.assertEqual(self.resolve(text)["kind"], "clarify")
