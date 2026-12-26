# =============================================================================
# SYNWAVE - tests/test_equipment.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from synwave_core import equipment  # noqa: E402
from synwave_core.permissions import DEFAULT_PERMISSIONS, Permission  # noqa: E402

CASES = json.loads((ROOT / "schemas" / "catalog" / "equipment-cases.json").read_text(encoding="utf-8"))
SETTINGS = json.loads((ROOT / "schemas" / "catalog" / "settings.json").read_text(encoding="utf-8"))


class EquipmentTest(unittest.TestCase):
    def test_every_case(self):
        for case in CASES["cases"]:
            with self.subTest(case["name"]):
                purpose = case["purpose"]
                self.assertEqual(equipment.features(purpose), case["features"])
                self.assertEqual(equipment.setting_groups(purpose), case["setting_groups"])
                self.assertEqual(equipment.outputs(purpose), case["outputs"])
                self.assertEqual(equipment.refused_changes(purpose, case["changes"]), case["refused"])

    def test_the_default_has_everything(self):
        profile = equipment.EquipmentProfile()
        self.assertTrue(all(equipment.features(profile.purpose).values()))
        self.assertIsNone(profile.power_model.max_level_dbm)
        self.assertEqual(equipment.setting_groups(profile.purpose), list(SETTINGS["groups"]))

    def test_accepted_profiles_read_back_the_same(self):
        for document in CASES["accepted"]:
            profile = equipment.parse_profile(document)
            self.assertEqual(equipment.parse_profile(profile.document()), profile)

    def test_refused_profiles(self):
        for case in CASES["refused"]:
            with self.subTest(case["name"]), self.assertRaises(ValueError):
                equipment.parse_profile(case["profile"])
        for document in (None, [], {"purpose": "FM", "power_model": []}, {"purpose": "FM", "power_model": {"max_fm_w": float("nan")}}):
            with self.assertRaises(ValueError):
                equipment.parse_profile(document)

    def test_no_role_holds_the_factory_permission_as_shipped(self):
        self.assertEqual(DEFAULT_PERMISSIONS[Permission.FACTORY], ())
