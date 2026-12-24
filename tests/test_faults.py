# =============================================================================
# SYNWAVE - tests/test_faults.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import unittest

from synwave_core import faults as f
from synwave_core import machine as m
from synwave_core import quantities
from synwave_core.canonical import ARMED, CanonicalState, rf_allowed
from synwave_core.reference import ALARM_HOLDOVER_LIMIT
from synwave_core.schema import SCHEMAS, errors, load_schema

CASES = json.loads((SCHEMAS / "catalog" / "state-cases.json").read_text(encoding="utf-8"))
C = CanonicalState


class StateMachineTest(unittest.TestCase):
    def test_the_file_follows_its_schema_and_the_model(self):
        data = m.load_states()
        self.assertEqual(errors(data, load_schema("state-machine")), [])
        self.assertEqual([item["id"] for item in data["states"]], [state.value for state in C])
        self.assertEqual([item["number"] for item in data["states"]], list(range(len(C))))
        for item in data["states"]:
            self.assertEqual(item["rf_allowed"], rf_allowed(C(item["id"])), item["id"])

    def test_one_event_leads_to_one_place(self):
        keys = [(item["from"], item["event"]) for item in m.load_states()["transitions"]]
        self.assertEqual(len(keys), len(set(keys)))

    def test_every_state_can_be_left_and_all_but_the_fault_are_reached(self):
        moves = m.load_states()["transitions"]
        self.assertEqual({item["from"] for item in moves}, {state.value for state in C})
        self.assertEqual({item["to"] for item in moves} | {"BOOT_SAFE"}, {state.value for state in C})

    def test_emission_takes_two_orders(self):
        moves = m.load_states()["transitions"]
        self.assertEqual([(i["from"], i["event"]) for i in moves if i["to"] == "TX_ACTIVE"], [("ARMED_MUTED", "transmit")])
        self.assertEqual([(i["from"], i["event"]) for i in moves if i["to"] == "ARMED_MUTED"], [("ARM_PENDING", "arm_confirmed")])

    def test_the_shared_cases(self):
        for case in CASES["events"]:
            expected = None if case["to"] is None else C(case["to"])
            self.assertEqual(m.next_state(C(case["from"]), case["event"]), expected, case)

    def test_the_names(self):
        self.assertEqual(m.state_name(C.TX_ACTIVE, "es"), "Emitiendo")
        self.assertEqual(m.reason_name("OPERATOR"), "Order of the operator")


class FaultCatalogTest(unittest.TestCase):
    def test_the_catalog_follows_its_schema(self):
        self.assertEqual(errors(f.load_faults(), load_schema("fault-catalog")), [])

    def test_numbers_codes_groups_and_quantities(self):
        catalog = f.load_faults()
        items = catalog["faults"]
        self.assertEqual(len(f.by_code()), len(items))
        self.assertEqual(len(f.by_number()), len(items))
        self.assertEqual([item["number"] for item in items], sorted(item["number"] for item in items))
        blocks = list(catalog["groups"])
        for item in items:
            self.assertEqual(blocks[item["number"] // 100 - 1], item["group"], item["code"])
            if item["quantity"] is not None:
                self.assertIn(item["quantity"], quantities.by_id(), item["code"])
            for state, effect in item.get("by_state", {}).items():
                self.assertIn(state, C.__members__, item["code"])
                self.assertIn(effect, catalog["effects"], item["code"])
            if item["effect"] == "trip":
                self.assertTrue(item["latched"], item["code"])
        for names in catalog["groups"].values():
            self.assertEqual(sorted(names), sorted(catalog["languages"]))

    def test_the_alarm_codes_already_in_use_are_listed(self):
        for code in (ALARM_HOLDOVER_LIMIT, "RF_MUTE_UNCONFIRMED", "RF_MUTE_FEEDBACK_MISMATCH", "CONFIG_ROLLBACK_REQUIRED",
                     "STATE_NOT_RESTORED", "STATE_NOT_SAVED", "NOTIFY_CHANNEL_FAILED", "TELEMETRY_STALE",
                     "SIM_SENSOR_FAULT", "SIM_CRITICAL_FAULT"):
            self.assertIn(code, f.by_code())

    def test_the_shared_cases(self):
        for case in CASES["faults"]:
            self.assertEqual(f.state_after_fault(C(case["from"]), case["fault"]), C(case["to"]), case)

    def test_no_fault_arms_or_starts_emission(self):
        for code in f.by_code():
            for state in C:
                after = f.state_after_fault(state, code)
                self.assertTrue(after is state or after not in ARMED, f"{code} from {state}")

    def test_what_does_not_let_it_arm(self):
        self.assertEqual(f.arm_blockers(["REFERENCE_LOST", "SENSOR_FAULT", "PA_VSWR_HIGH", "FAN_FAILED"]),
                         ("PA_VSWR_HIGH", "SENSOR_FAULT"))
        self.assertEqual(f.arm_blockers(["SOMETHING_NEW"]), ("SOMETHING_NEW",))
        self.assertEqual(f.arm_blockers([]), ())

    def test_an_unknown_code_is_refused(self):
        with self.assertRaises(KeyError):
            f.state_after_fault(C.TX_ACTIVE, "SOMETHING_NEW")


if __name__ == "__main__":
    unittest.main()
