# =============================================================================
# SYNWAVE - tests/test_processor.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The catalog of the audio processor (schemas/catalog/processor.json)."""
import json
import unittest
from pathlib import Path

CATALOG = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "catalog" / "processor.json").read_text(encoding="utf-8"))
LANGUAGES = {"en", "es", "de", "fr", "it", "ja", "zh", "pt"}


def stages(band):
    return CATALOG["bands"][band]["stages"]


def parameters(band):
    return {p["key"]: p for stage in stages(band) for p in stage["params"]}


class ProcessorCatalogTest(unittest.TestCase):
    def test_every_name_is_in_eight_languages(self):
        named = list(CATALOG["factory_presets"])
        for band in CATALOG["bands"].values():
            named += [band, *band["stages"], *(p for s in band["stages"] for p in s["params"])]
        for item in named:
            self.assertEqual(set(item["names"]), LANGUAGES, item.get("id", item.get("key")))
            self.assertTrue(all(item["names"].values()))

    def test_the_defaults_are_inside_their_ranges(self):
        for band in CATALOG["bands"]:
            for key, p in parameters(band).items():
                if p["type"] == "choice":
                    self.assertIn(p["default"], p["choices"], key)
                    continue
                values = p["default"] if p["count"] > 1 else [p["default"]]
                self.assertEqual(len(values), p["count"], key)
                self.assertTrue(all(p["min"] <= v <= p["max"] for v in values), key)

    def test_the_factory_presets_use_only_known_settings(self):
        for preset in CATALOG["factory_presets"]:
            known = parameters(preset["band"])
            switches = {s["switch"] for s in stages(preset["band"]) if s["switch"]}
            for key, value in preset["values"].items():
                self.assertIn(key, set(known) | switches, preset["id"])
                if key in switches:
                    self.assertIsInstance(value, bool)

    def test_the_dab_leveller_has_no_settings(self):
        self.assertEqual(parameters("dab"), {})
        self.assertEqual(set(CATALOG["bands"]), {"fm", "dab"})


if __name__ == "__main__":
    unittest.main()
