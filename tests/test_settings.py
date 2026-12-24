# =============================================================================
# SYNWAVE - tests/test_settings.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import copy
import json
import unittest

from synwave_core import multiplex, settings
from synwave_core.permissions import Permission
from synwave_core.schema import SCHEMAS, errors, load_schema

CASES = json.loads((SCHEMAS / "catalog" / "settings-cases.json").read_text(encoding="utf-8"))["cases"]


class CatalogTest(unittest.TestCase):
    def test_the_catalog_follows_its_schema(self):
        self.assertEqual(errors(settings.load_settings(), load_schema("settings-catalog")), [])

    def test_identifiers_groups_and_permissions(self):
        catalog = settings.load_settings()
        ids = [item["id"] for item in catalog["settings"]]
        self.assertEqual(len(ids), len(set(ids)))
        for item in catalog["settings"]:
            self.assertIn(item["group"], catalog["groups"], item["id"])
            Permission(item["permission"])
            self.assertEqual(item["instance"] is None, "{" not in item["id"], item["id"])

    def test_the_factory_values_are_right_and_leave_everything_unused(self):
        values = settings.defaults()
        for key, value in values.items():
            self.assertIsNone(settings._value_problem(settings.spec_of(key), value), key)
        self.assertFalse(any(value for key, value in values.items() if key.endswith((".enabled", ".edi_enabled", ".eti_output"))))


class ChangeTest(unittest.TestCase):
    def test_the_shared_cases(self):
        for case in CASES:
            found = settings.check_changes(case["changes"], current=case["current"], roles=case["roles"], rf_off=case["rf_off"])
            self.assertEqual([{"setting": e["setting"], "code": e["code"]} for e in found], case["errors"], case["name"])

    def test_one_wrong_setting_applies_nothing(self):
        configuration = settings.Configuration()
        with self.assertRaises(settings.ChangeRefused):
            configuration.commit({"fm.1.stereo": False, "fm.1.level_db": 9}, base_generation=0, roles=["engineer"], rf_off=True)
        self.assertEqual((configuration.generation, configuration.values["fm.1.stereo"]), (0, True))

    def test_commit_and_the_way_back(self):
        configuration = settings.Configuration()
        self.assertEqual(configuration.commit({"fm.1.frequency_hz": 99000000}, base_generation=0, roles=["engineer"], rf_off=True), 1)
        with self.assertRaises(settings.ChangeRefused):
            configuration.commit({"fm.1.stereo": False}, base_generation=0, roles=["engineer"], rf_off=True)
        with self.assertRaises(settings.ChangeRefused):
            configuration.rollback(rf_off=False)
        self.assertEqual(configuration.rollback(rf_off=True), 2)
        self.assertEqual(configuration.values["fm.1.frequency_hz"], 87500000)
        with self.assertRaises(settings.ChangeRefused):
            configuration.rollback(rf_off=True)


class MultiplexTest(unittest.TestCase):
    def setUp(self):
        self.good = json.loads((SCHEMAS / "conformance" / "multiplex-config.json").read_text(encoding="utf-8"))["valid"][0]

    def wrong(self, change) -> list[str]:
        config = copy.deepcopy(self.good)
        change(config)
        return multiplex.problems(config)

    def test_capacity(self):
        self.assertEqual(multiplex.problems(self.good), [])
        self.assertEqual(multiplex.used_cu(self.good), 72)
        self.assertEqual([multiplex.size_cu(128, level) for level in (1, 2, 3, 4)], [192, 128, 96, 64])
        with self.assertRaises(ValueError):
            multiplex.size_cu(100, 3)

    def test_the_shared_multiplex_cases(self):
        shared = json.loads((SCHEMAS / "catalog" / "multiplex-cases.json").read_text(encoding="utf-8"))
        self.assertEqual({str(rate): list(sizes) for rate, sizes in multiplex.UEP_CU.items()}, shared["uep_cu"])
        for case in shared["cases"]:
            found = multiplex.problems(case["config"])
            self.assertEqual(not found, case["accepted"], (case["name"], found))
            if case["accepted"]:
                self.assertEqual(multiplex.used_cu(case["config"]), case["used_cu"], case["name"])

    def test_the_conformance_documents_follow_the_rules(self):
        for document in json.loads((SCHEMAS / "conformance" / "multiplex-config.json").read_text(encoding="utf-8"))["valid"]:
            self.assertEqual(multiplex.problems(document), [])

    def test_the_tables_of_the_standard(self):
        # Table 8 has 64 profiles; tables 9 and 10 give the units of equal protection.
        self.assertEqual(sum(size is not None for sizes in multiplex.UEP_CU.values() for size in sizes), 64)
        self.assertEqual([multiplex.size_cu(64, level, "eep-b") for level in (1, 2, 3, 4)], [54, 42, 36, 30])
        for rate, level, protection in ((56, 1, "uep"), (64, 0, "uep"), (64, 6, "uep"), (48, 3, "eep-b"), (1856, 4, "eep-b"),
                                        (64, 5, "eep-a"), (64, 3, "eep-c")):
            with self.assertRaises(ValueError):
                multiplex.size_cu(rate, level, protection)

    def test_the_rules(self):
        cases = [lambda c: c["subchannels"][0].update(bitrate_kbps=1728), lambda c: c["subchannels"][0].update(bitrate_kbps=100),
                 lambda c: c["subchannels"].append(c["subchannels"][0]), lambda c: c["services"].append(c["services"][0]),
                 lambda c: c["ensemble"].update(label="x" * 17), lambda c: c["ensemble"].update(short_label="xE"),
                 lambda c: c["services"][0].update(sid="ZZZZ"), lambda c: c["services"][0].update(components=[]),
                 lambda c: c["services"][0]["components"][0].update(subchannel=9)]
        for number, change in enumerate(cases):
            self.assertTrue(self.wrong(change), number)


if __name__ == "__main__":
    unittest.main()
