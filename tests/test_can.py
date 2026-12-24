# =============================================================================
# SYNWAVE - tests/test_can.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import unittest

from synwave_core import can, faults, quantities
from synwave_core.schema import SCHEMAS

CASES = json.loads((SCHEMAS / "catalog" / "can-cases.json").read_text(encoding="utf-8"))


class CanTest(unittest.TestCase):
    def test_every_message_has_a_frame_that_is_produced_and_read_back(self):
        self.assertEqual({case["message"] for case in CASES["frames"]}, set(can.messages()))
        for case in CASES["frames"]:
            with self.subTest(case["message"], address=case["address"]):
                can_id, data = int(case["id"], 16), bytes.fromhex(case["data"])
                self.assertEqual(can.identifier(case["message"], case["address"]), can_id)
                self.assertEqual(can.encode(case["message"], case["fields"]), data)
                self.assertEqual(can.decode(can_id, data), (case["message"], case["address"], case["fields"]))

    def test_refused_frames(self):
        for case in CASES["refused"]:
            with self.subTest(case["why"]):
                self.assertIsNone(can.decode(int(case["id"], 16), bytes.fromhex(case["data"])))

    def test_what_was_not_measured_is_absent_and_not_zero(self):
        for case in CASES["quality"]:
            with self.subTest(case["why"]):
                name, _, fields = can.decode(can.identifier(case["message"], 1), bytes.fromhex(case["data"]))
                self.assertEqual(can.measured_values(name, fields), case["values"])

    def test_identifiers_are_unique_and_alarms_win(self):
        ids = [can.identifier(name, address) for name in can.messages() for address in range(31)]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertLess(max(can.identifier("ALARM", address) for address in range(31)), can.identifier("INHIBIT", 0))
        with self.assertRaises(ValueError):
            can.identifier("ALARM", 31)
        with self.assertRaises(ValueError):
            can.encode("INHIBIT", {"reason": 1, "counter": 1, "other": 0})

    def test_the_catalog_is_consistent(self):
        catalog = can.load_can()
        for message in catalog["messages"]:
            self.assertEqual(message["base_id"], message["class"] << 8 | message["message"] << 5, message["name"])
            for field in message["fields"]:
                if "quantity" in field:
                    self.assertIn(field["quantity"], quantities.by_id(), message["name"])
        addresses = [item["address"] for item in catalog["addresses"]]
        self.assertEqual(len(addresses), 27)
        self.assertEqual(len(set(addresses)), 27)
        self.assertFalse(set(addresses) & {0, 8, 16, 24, 31})
        numbers = [state["number"] for state in catalog["node_states"]]
        self.assertEqual(numbers, list(range(9)))
        for item in catalog["node_states"] + catalog["address_states"]:
            self.assertEqual(sorted(item["names"]), sorted(catalog["languages"]), item["id"])

    def test_the_alarms_point_at_faults_of_the_catalog(self):
        codes = [alarm["code"] for alarm in can.load_can()["alarms"]]
        self.assertEqual(len(codes), len(set(codes)))
        for alarm in can.load_can()["alarms"]:
            if alarm["fault"] is not None:
                self.assertIn(alarm["fault"], faults.by_code(), alarm["id"])


if __name__ == "__main__":
    unittest.main()
