"""O modelo de localização recebe a tela no tamanho que processa sem redimensionar (senão o clique se desloca)."""
import os
import unittest
from unittest.mock import MagicMock, patch

from PIL import Image

from core import vision


class ModelSizeTest(unittest.TestCase):
    def test_limits_by_model_generation(self):
        for model, screen, expected in (
                ("claude-sonnet-5", (1920, 1080), (1920, 1080)),
                ("claude-haiku-5-5", (2560, 1440), (2560, 1440)),
                ("claude-opus-4-8", (3840, 2160), (2576, 1449)),
                ("claude-sonnet-4-6", (1920, 1080), (1456, 819)),
                ("claude-haiku-4-5-20251001", (1075, 1520), (924, 1307)),
                ("modelo-desconhecido", (1920, 1080), (1456, 819))):
            with self.subTest(model=model, screen=screen):
                self.assertEqual(vision.model_size(model, *screen), expected)

    def _locate(self, screen, *points):
        engine = vision.VisionEngine.__new__(vision.VisionEngine)
        engine.model, engine.last_img = "claude-sonnet-5", None
        replies = iter({"found": True, "x": x, "y": y, "confidence": 0.9} for x, y in points)
        with patch.object(vision.pyautogui, "screenshot", return_value=Image.new("RGB", screen)), \
                patch.object(engine, "_call", create=True, side_effect=lambda *a, **k: next(replies)) as call:
            return engine._locate("o botão", None), call.call_count

    def test_screen_within_limits_needs_one_call(self):
        found, calls = self._locate((1920, 1080), (1700, 40))
        self.assertEqual((found["x"], found["y"], calls), (1700, 40, 1))

    def test_larger_screen_is_scaled_back_and_refined(self):
        # (1000, 500) na imagem de 2576 vale (1490, 745) na tela; o zoom de 640x400 começa em (1170, 545).
        found, calls = self._locate((3840, 2160), (1000, 500), (330, 210))
        self.assertEqual((found["x"], found["y"], calls), (1500, 755, 2))

    def test_busy_screen_goes_as_jpeg_with_the_matching_media_type(self):
        engine = vision.VisionEngine.__new__(vision.VisionEngine)
        engine.model = "claude-sonnet-5"
        noise = Image.frombytes("RGB", (1920, 1080), os.urandom(1920 * 1080 * 3))
        with patch.object(vision.pyautogui, "screenshot", return_value=noise):
            b64, _, scale = engine._capture(max_side=None)
        self.assertEqual((b64[:4], scale), ("/9j/", 1.0))
        self.assertLess(len(b64), 5_000_000)
        client = MagicMock()
        client.message.return_value = '{"found": false}'
        with patch.object(vision, "get_client", return_value=client):
            engine._call("p", b64, effort="low")
        self.assertEqual(client.message.call_args.kwargs["images"][0]["media_type"], "image/jpeg")


if __name__ == "__main__":
    unittest.main()
