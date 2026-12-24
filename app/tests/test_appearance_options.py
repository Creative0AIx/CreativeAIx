"""Aparencia: fotos e paletas passam pela validacao do Harness; o antigo modo Arte vira a foto do mesmo assunto
e qualquer outro valor continua recusado (volta ao padrao)."""

import json
import unittest
from concurrent.futures import ThreadPoolExecutor
import tempfile
from pathlib import Path

from core import harness, wallpapers


class AppearanceOptions(unittest.TestCase):
    def test_concurrent_sections_are_preserved_and_versions_remain_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = harness.Harness(Path(directory))
            settings.save({})
            updates = [{"agents": {"FILE": {"instructions": "Confirme o destino."}}},
                       {"appearance": {"palette": "oceano"}},
                       {"response": {"extra": "Responda de forma direta."}}]
            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(settings.patch, updates))
            saved = settings.load()
            self.assertEqual(saved["agents"]["FILE"]["instructions"], "Confirme o destino.")
            self.assertEqual(saved["appearance"]["palette"], "oceano")
            self.assertEqual(saved["response"]["extra"], "Responda de forma direta.")
            for version in settings.versions():
                path = settings.folder / "harness_versoes" / (version["id"] + ".json")
                self.assertIsInstance(json.loads(path.read_text(encoding="utf-8")), dict)
            self.assertEqual(list(settings.folder.glob("*.tmp")), [])

    def test_retired_art_wallpapers_become_the_photo_of_the_same_subject(self):
        for saved, photo in [("gen:halftone:retro", "horizonte-neon"), ("gen:dither", "horizonte-neon"),
                             ("gen:dither:rio", "rio-de-janeiro"), ("gen:ascii:praia", "praia-dos-coqueiros")]:
            look = harness.validate({"appearance": {"wallpaper": saved, "photoStyle": "halftone",
                                                    "art": {"quality": "eco"}}})["appearance"]
            self.assertEqual(look["wallpaper"], f"catalog:{photo}", saved)
            self.assertNotIn("art", look)
            self.assertNotIn("photoStyle", look)

    def test_every_retired_scene_points_to_a_bundled_photo(self):
        bundled = {item["id"] for item in wallpapers.catalog()}
        for scene, photo in harness.RETIRED_ART.items():
            self.assertIn(f"catalog:{photo}", bundled, scene)

    def test_unknown_wallpapers_are_refused(self):
        for wp in ("gen:matrix", "gen:", "gen:ascii;rm", "gen:ascii:marte", "gen:ascii:rio:x", "http://x/y.png",
                   "C:\\x.png", "personal:../x"):
            self.assertEqual(harness.validate({"appearance": {"wallpaper": wp}})["appearance"]["wallpaper"], "", wp)

    def test_new_palettes_exist_in_the_theme_and_validate(self):
        theme = json.loads((Path(harness.__file__).resolve().parents[1] / "design" / "theme.json").read_text(encoding="utf-8"))
        for name in harness.PALETTES:
            self.assertIn(name, theme["palettes"]["dark"], name)
            self.assertIn(name, theme["palettes"]["light"], name)
            self.assertEqual(harness.validate({"appearance": {"palette": name}})["appearance"]["palette"], name)
        self.assertGreaterEqual(len(harness.PALETTES), 20)

    def test_ui_lists_match_the_core(self):
        ui = (Path(harness.__file__).resolve().parents[2] / "ui" / "src" / "views" / "AppearancePanel.tsx").read_text(encoding="utf-8")
        for name in harness.PALETTES:
            self.assertIn(f'["{name}", ', ui, name)


if __name__ == "__main__":
    unittest.main()
