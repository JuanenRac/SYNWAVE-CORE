# =============================================================================
# SYNWAVE - tests/test_openapi_screens.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The contract of the routes outside /api/v1 (openapi/synwave-screens.yaml)."""
import unittest

from miniyaml import load
from test_openapi import CONTRACT, document, operations, references

SCREENS = CONTRACT.parent / "synwave-screens.yaml"
ROUTES = {
    ("get", "/api/levels"): "getLevels", ("get", "/api/levels/stream"): "streamLevels", ("get", "/api/mux-status"): "getMuxStatus",
    ("get", "/api/broadcast"): "getBroadcast",
    ("get", "/api/reception"): "getReception", ("post", "/api/reception/switch"): "switchReception",
    ("get", "/api/analyzer/calibration"): "getCalibration", ("post", "/api/analyzer/calibration"): "calibrate",
    ("get", "/api/pairing/settings"): "getPairingSettings", ("post", "/api/pairing/settings"): "setPairing",
    ("post", "/api/pairing/code"): "makePairingCode", ("get", "/api/pairing/{code}"): "readPairing",
}
PUBLIC = ("get", "/api/pairing/{code}")


class ScreensContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = load(SCREENS.read_text(encoding="utf-8"))
        cls.main = document()

    def test_the_routes_and_their_names_are_these(self):
        found = {(method, path): item["operationId"] for method, path, item in operations(self.contract)}
        self.assertEqual(found, ROUTES)

    def test_no_route_is_also_in_the_contract_of_api_v1(self):
        self.assertFalse(set(self.contract["paths"]) & set(self.main["paths"]))
        ids = {item["operationId"] for _m, _p, item in operations(self.main)}
        self.assertFalse(ids & set(ROUTES.values()))

    def test_every_reference_resolves_here_or_in_the_main_contract(self):
        for ref in references(self.contract):
            file, _, pointer = ref.partition("#/")
            self.assertIn(file, ("", CONTRACT.name), ref)
            node = self.main if file else self.contract
            for part in pointer.split("/"):
                self.assertIn(part, node, ref)
                node = node[part]

    def test_every_component_is_used(self):
        used = {ref.rsplit("/", 1)[1] for ref in references(self.contract) if ref.startswith("#/")}
        for group in ("schemas", "responses"):
            self.assertLessEqual(set(self.contract["components"][group]), used, group)

    def test_only_reading_a_pairing_code_needs_no_token(self):
        open_routes = [(method, path) for method, path, item in operations(self.contract) if item.get("security") == []]
        self.assertEqual(open_routes, [PUBLIC])

    def test_every_route_names_its_permission_and_its_failures(self):
        actions = {action for action in self.main["components"]["schemas"]["Action"]["enum"]}
        statuses = {str(row["http"]) for row in self.main["components"]["schemas"]["ApiErrorCode"]["x-synwave-errors"].values()}
        for method, path, item in operations(self.contract):
            where = f"{method} {path}"
            self.assertIn("200", item["responses"], where)
            for status in item["responses"]:
                self.assertTrue(status == "200" or status in statuses, f"{where} {status}")
            for status in ("429", "500"):
                self.assertIn(status, item["responses"], where)
            if (method, path) == PUBLIC:
                continue
            self.assertLessEqual({item["x-synwave-permission"], *item.get("x-synwave-also", [])}, actions, where)
            self.assertLessEqual({"401", "403"}, set(item["responses"]), where)
            self.assertEqual("requestBody" in item, method == "post", where)
            if method == "post":
                self.assertIn("400", item["responses"], where)
                self.assertRegex(item["x-synwave-action"], r"^[a-z]+\.[a-z]+$", where)
            else:
                self.assertEqual(item["x-synwave-permission"] == "read", "pairing" not in path, where)

    def test_nothing_here_can_arm_or_transmit(self):
        for method, path, _item in operations(self.contract):
            for word in path.replace("-", "/").split("/"):
                self.assertNotIn(word, ("arm", "activate", "transmit", "tx", "rf", "power"), f"{method} {path}")

    def test_each_calibration_step_takes_only_fields_that_exist(self):
        order = self.contract["components"]["schemas"]["CalibrationOrder"]
        fields = order["properties"]
        steps = order["x-synwave-fields"]
        self.assertEqual(list(steps), fields["action"]["enum"])
        for step, names in steps.items():
            self.assertLessEqual(set(names), set(fields) - {"action"}, step)


if __name__ == "__main__":
    unittest.main()
