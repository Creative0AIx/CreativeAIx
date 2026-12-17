"""Preferências antigas não podem selecionar uma CLI."""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

class ChatBrainSettingTests(unittest.TestCase):

    def setUp(self):
        import tempfile
        from pathlib import Path
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "settings.json"

    def test_only_known_brains_are_saved(self):
        from core import user_settings as us
        self.assertEqual(us.load(self.path)["chat_brain"], "app")
        with self.assertRaises(ValueError):
            us.save({"chat_brain": "claude"}, self.path)
        with self.assertRaises(ValueError):
            us.save({"chat_brain": "gpt-qualquer"}, self.path)
        self.path.write_text('{"chat_brain": "invalido"}', encoding="utf-8")
        self.assertEqual(us.load(self.path)["chat_brain"], "app")

    def test_typed_request_goes_to_the_chosen_brain(self):
        from desktop.bridge_core import BridgeCore
        bridge = BridgeCore.__new__(BridgeCore)
        bridge._controller = mock.Mock()
        for brain, tool in (("claude", ""), ("codex", ""), ("app", "")):
            with mock.patch("core.user_settings.load", return_value={"chat_brain": brain}):
                BridgeCore.executeTask(bridge, "oi", False, True)
                from core.user_settings import chat_tool
                self.assertEqual(chat_tool(), tool)
            self.assertEqual(bridge._controller.execute_task.call_args.kwargs["tool"], tool)
