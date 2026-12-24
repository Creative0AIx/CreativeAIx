"""Ditado: o que foi ouvido volta como rascunho; nada e entendido, executado nem falado."""
import queue
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from desktop.voice import VoiceController  # noqa: E402


def controller() -> VoiceController:
    voice = VoiceController.__new__(VoiceController)
    voice._voice_epoch, voice._recording, voice._rec_cancel, voice.live = 0, False, False, False
    voice._audio_q, voice._rec_stop = queue.Queue(maxsize=4), threading.Event()
    voice.stt, voice.tts = Mock(), Mock()
    voice._set, voice._say, voice._heard_cue, voice._level = Mock(), Mock(), Mock(), Mock()
    voice.handle_text = Mock()
    return voice


class Dictation(unittest.TestCase):
    def events(self, run) -> list:
        with patch("desktop.voice.bus") as bus:
            run()
        return [c.args[1] for c in bus.emit.call_args_list if c.args[0] == "voice_dictation"]

    def test_text_returns_as_draft_without_running_anything(self):
        voice = controller()
        sent = self.events(lambda: voice._dictated("principal", {"text": "  apague os relatórios  "}))
        self.assertEqual(sent, [{"origin": "principal", "text": "apague os relatórios", "reason": ""}])
        voice.handle_text.assert_not_called()
        voice._say.assert_not_called()

    def test_failure_and_silence_are_told_apart(self):
        voice = controller()
        sent = self.events(lambda: (voice._dictated("mini", {"error": "modelo ausente", "text": ""}),
                                    voice._dictated("mini", {"text": "   "})))
        self.assertEqual([e["reason"] for e in sent], ["error", "silence"])

    def test_nobody_spoke(self):
        voice = controller()
        voice._dictation = "principal"
        with patch("core.voice.recorder.record_utterance", return_value=None):
            sent = self.events(voice._record_once)
        self.assertEqual(sent, [{"origin": "principal", "text": "", "reason": "silence"}])
        self.assertTrue(voice._audio_q.empty())

    def test_cancelled_dictation_says_nothing(self):
        voice = controller()
        voice._dictation, voice._rec_cancel = "principal", True
        with patch("core.voice.recorder.record_utterance", return_value=None):
            self.assertEqual(self.events(voice._record_once), [])

    def test_dictated_audio_is_queued_apart_from_voice_messages(self):
        voice = controller()
        with patch("core.voice.recorder.record_utterance", return_value=[0.1]):
            voice._dictation = "mini"
            voice._record_once()
            voice._dictation = ""
            voice._record_once()
        self.assertEqual([voice._audio_q.get_nowait()[1] for _ in range(2)], ["dictate:mini", "record"])

    def test_second_click_only_finishes_the_recording(self):
        voice = controller()
        voice._recording = True
        voice.dictate_toggle("principal")
        self.assertTrue(voice._rec_stop.is_set())
        self.assertEqual(getattr(voice, "_dictation", ""), "")


if __name__ == "__main__":
    unittest.main()
