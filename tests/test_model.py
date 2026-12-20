# =============================================================================
# SYNWAVE - tests/test_model.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import sys
import unittest
from pathlib import Path

from synwave_core import model, schema
from synwave_core.alarms import Severity
from synwave_core.errors import ErrorCode
from synwave_core.states import ConfigState, Quality, Role

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from export_model import TARGET, render  # noqa: E402


class ModelTest(unittest.TestCase):
    def test_the_exported_model_is_up_to_date(self):
        self.assertEqual(TARGET.read_text(encoding="utf-8"), render())

    def test_the_severities_and_roles(self):
        self.assertEqual([s.value for s in Severity], ["INFO", "WARNING", "ERROR", "CRITICAL"])
        self.assertEqual({r.value for r in Role}, {"viewer", "operator", "engineer", "service", "administrator"})

    def test_every_state_of_a_transition_table_exists(self):
        data = model.model()
        for name, table in data["transitions"].items():
            self.assertEqual(sorted(table), sorted(data["enums"][name]))

    def test_the_schemas_list_the_same_values_as_the_model(self):
        def enum_of(name, field):
            return [value for value in schema.load_schema(name)["properties"][field]["enum"] if value is not None]

        self.assertEqual(enum_of("telemetry", "quality"), [q.value for q in Quality])
        self.assertEqual(enum_of("event", "severity"), [s.value for s in Severity])
        self.assertEqual(enum_of("alarm", "severity"), [s.value for s in Severity])
        self.assertEqual(enum_of("config-transaction", "state"), [s.value for s in ConfigState])
        self.assertEqual(enum_of("envelope", "error_code"), [e.value for e in ErrorCode])
        self.assertEqual(enum_of("config-transaction", "error_code"), [e.value for e in ErrorCode])

if __name__ == "__main__":
    unittest.main()
