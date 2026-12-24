# =============================================================================
# SYNWAVE - tests/test_quantities.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import unittest

from synwave_core import quantities as q
from synwave_core.reference import ReferenceSource
from synwave_core.schema import SCHEMAS, errors, load_schema
from synwave_core.states import Quality

CASES = json.loads((SCHEMAS / "catalog" / "alarm-cases.json").read_text(encoding="utf-8"))["cases"]


class CatalogTest(unittest.TestCase):
    def test_the_catalog_follows_its_schema(self):
        self.assertEqual(errors(q.load_catalog(), load_schema("quantity-catalog")), [])

    def test_the_identifiers_groups_and_inputs(self):
        catalog = q.load_catalog()
        ids = [item["id"] for item in catalog["quantities"]]
        self.assertEqual(len(ids), len(set(ids)))
        for item in catalog["quantities"]:
            self.assertEqual(item["id"].split(".")[0], item["group"], item["id"])
            self.assertIn(item["group"], catalog["groups"], item["id"])
            for source in item.get("inputs", []):
                self.assertIn(source, ids, item["id"])
            self.assertGreaterEqual(item["stale_after_ms"], item["sample_period_ms"], item["id"])
        for names in catalog["groups"].values():
            self.assertEqual(sorted(names), sorted(catalog["languages"]))

    def test_the_limits_are_in_order_and_inside_the_range(self):
        for item in q.load_catalog()["quantities"]:
            q.with_overrides(item, {})
            for limit in item["limits"].values():
                if limit is not None:
                    self.assertTrue(item["range"]["min"] <= limit <= item["range"]["max"], item["id"])

    def test_the_reference_sources_are_those_of_the_model(self):
        values = q.by_id()["frequency.reference_source"]["values"]
        self.assertEqual(sorted(values.values()), sorted(source.value for source in ReferenceSource))


class ReadingTest(unittest.TestCase):
    def make(self, value, **extra):
        return q.reading("pa.forward_power", value, origin="SIMULATED", source_id="simulator", instance="1", **extra)

    def test_a_reading_follows_the_telemetry_schema(self):
        for document in (self.make(100.0, timestamp="2000-01-01T00:00:00+00:00", sequence=1), self.make(None),
                         self.make(-1.0), self.make(float("nan"))):
            self.assertEqual(errors(document, load_schema("telemetry")), [])

    def test_what_cannot_be_read_carries_no_number(self):
        self.assertEqual(self.make(None)["quality"], "UNAVAILABLE")
        self.assertEqual(self.make(10**9)["quality"], "OUT_OF_RANGE")
        self.assertIsNone(self.make(10**9)["value"])
        self.assertIsNone(self.make(5.0, quality=Quality.SENSOR_FAULT)["value"])
        self.assertEqual(self.make(float("inf"))["quality"], "INVALID")

    def test_only_hardware_is_real(self):
        self.assertFalse(q.is_real(self.make(1.0)))
        self.assertFalse(q.is_real({"value": 1}))
        self.assertTrue(q.is_real({"origin": "HARDWARE"}))

    def test_an_unknown_origin_or_instance_is_refused(self):
        with self.assertRaises(ValueError):
            q.reading("pa.forward_power", 1, origin="REAL", source_id="x", instance="1")
        with self.assertRaises(ValueError):
            q.reading("pa.forward_power", 1, origin="SIMULATED", source_id="x", instance="9")
        with self.assertRaises(ValueError):
            q.reading("system.uptime", 1, origin="SIMULATED", source_id="x", instance="1")


class LimitTest(unittest.TestCase):
    def test_the_shared_cases(self):
        for case in CASES:
            monitor = q.LimitMonitor(case)
            for step in case["steps"]:
                self.assertEqual(monitor.update(step["value"], step["at_ms"]), step["level"], f"{case['name']} at {step['at_ms']}")

    def test_severity(self):
        vswr = q.by_id()["pa.vswr"]
        self.assertEqual(q.severity_of(vswr, "high_warning"), "WARNING")
        self.assertEqual(q.severity_of(vswr, "high_alarm"), "CRITICAL")

    def test_an_installation_may_change_the_limits_but_not_the_rest(self):
        vswr = q.by_id()["pa.vswr"]
        self.assertEqual(q.with_overrides(vswr, {"high_warning": 1.3})["limits"]["high_warning"], 1.3)
        self.assertEqual(vswr["limits"]["high_warning"], 1.5)
        for wrong in ({"unit": "W"}, {"high_warning": 3}, {"hysteresis": -1}, {"high_alarm": float("nan")}):
            with self.assertRaises(ValueError):
                q.with_overrides(vswr, wrong)


if __name__ == "__main__":
    unittest.main()
