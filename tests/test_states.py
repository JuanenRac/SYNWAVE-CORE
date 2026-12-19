# =============================================================================
# SYNWAVE - tests/test_states.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D)
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import unittest
from pathlib import Path

from synwave_core.states import ConfigState, Quality, can_move, quality_at

ROOT = Path(__file__).resolve().parent.parent


class StatesTest(unittest.TestCase):
    def test_missing_and_old_readings_are_never_good(self):
        self.assertEqual(quality_at(None, 100), Quality.UNAVAILABLE)
        self.assertEqual(quality_at(101, 100), Quality.STALE)
        self.assertEqual(quality_at(100, 100), Quality.VALID)
        self.assertEqual(quality_at(1, 100, Quality.SENSOR_FAULT), Quality.SENSOR_FAULT)

    def test_commit_needs_validation(self):
        self.assertFalse(can_move(ConfigState.STAGED, ConfigState.COMMIT_REQUESTED))
        self.assertTrue(can_move(ConfigState.VALIDATED, ConfigState.COMMIT_REQUESTED))
        self.assertFalse(can_move(ConfigState.COMMITTED, ConfigState.STAGED))

    def test_schema_lists_the_same_qualities(self):
        schema = json.loads((ROOT / "schemas" / "telemetry.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["quality"]["enum"], [q.value for q in Quality])


if __name__ == "__main__":
    unittest.main()
