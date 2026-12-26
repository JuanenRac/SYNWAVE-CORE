# =============================================================================
# SYNWAVE - tests/test_limits.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The limits of the contracts: sizes, bounds, which statuses each kind of route may answer, and the typed error codes."""
import json
import re
import unittest
from pathlib import Path

from synwave_core.errors import ErrorCode
from test_openapi import document, operations

ROOT = Path(__file__).resolve().parent.parent
MUTE = ("post", "/api/v1/rf/inhibit")


def routes():
    contract = document()
    return contract, [(method, path, item) for method, path, item in operations(contract) if path.startswith("/api/v1")]


class RouteLimitsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract, cls.routes = routes()
        cls.catalogue = cls.contract["components"]["schemas"]["ApiErrorCode"]["x-synwave-errors"]

    def test_a_route_with_a_body_can_be_too_large_or_malformed_and_one_without_cannot(self):
        for method, path, item in self.routes:
            has_body = "requestBody" in item
            for status in ("400", "413"):
                if has_body:
                    self.assertIn(status, item["responses"], f"{method} {path} must answer {status}")
                elif status == "413":
                    self.assertNotIn(status, item["responses"], f"{method} {path} has no body to be too large")

    def test_every_post_has_a_body_and_every_read_has_none(self):
        for method, path, item in self.routes:
            self.assertEqual("requestBody" in item, method == "post", f"{method} {path}")

    def test_only_the_requests_to_take_the_rf_off_are_never_rate_limited(self):
        without = {(method, path) for method, path, item in self.routes if "429" not in item["responses"]}
        self.assertEqual(without, {MUTE, ("post", "/api/v1/transmitter/stop")})

    def test_every_route_of_the_api_can_fail_for_its_token_and_its_server(self):
        for method, path, item in self.routes:
            for status in ("401", "500"):
                self.assertIn(status, item["responses"], f"{method} {path}")

    def test_the_success_status_is_201_only_when_something_is_created(self):
        created = {(method, path) for method, path, item in self.routes if "201" in item["responses"]}
        self.assertEqual(created, {("post", "/api/v1/config-transactions")})
        for method, path, item in self.routes:
            successes = [status for status in item["responses"] if status[0] == "2"]
            self.assertEqual(len(successes), 1, f"{method} {path} has one success status")

    def test_the_busy_and_locked_statuses_are_where_the_cause_can_pass(self):
        statuses = {"423": set(), "503": set()}
        for method, path, item in self.routes:
            for status in statuses:
                if status in item["responses"]:
                    statuses[status].add(path)
        self.assertEqual(statuses["423"], {"/api/v1/config-transactions/{id}/commit", "/api/v1/maintenance/clear-fault",
                                           "/api/v1/transmitter/arm-request", "/api/v1/transmitter/activate-request",
                                       "/api/v1/clock/holdover/renew"})
        self.assertEqual(statuses["503"], {"/api/v1/maintenance/clear-fault", "/api/v1/transmitter/arm-request", "/api/v1/clock/holdover/renew",
                                           "/api/v1/transmitter/level-ceiling", "/api/v1/equipment",
                                           "/api/v1/transmitter/activate-request"})

    def test_every_status_of_the_catalogue_is_answered_by_some_route(self):
        documented = {status for _, _, item in self.routes for status in item["responses"]}
        for code, row in self.catalogue.items():
            self.assertIn(str(row["http"]), documented, f"{code} is in the catalogue but no route answers {row['http']}")

    def test_a_number_that_counts_something_cannot_be_negative(self):
        schemas = self.contract["components"]["schemas"]
        self.assertEqual(schemas["CreateTransactionParameters"]["properties"]["base_generation"]["minimum"], 0)
        self.assertEqual(schemas["Envelope"]["properties"]["config_generation"]["minimum"], 0)
        events = next(item for method, path, item in self.routes if path == "/api/v1/events")
        sequence = next(p for p in events["parameters"] if p.get("name") == "sequence")
        self.assertEqual(sequence["schema"]["minimum"], 0)
        self.assertEqual(sequence["schema"]["type"], "integer")

    def test_the_token_cannot_be_empty(self):
        schemes = self.contract["components"]["securitySchemes"]
        self.assertTrue(schemes)
        parameter_texts = json.dumps(self.contract["components"])
        self.assertIn('"minLength": 1', parameter_texts)


class SizeLimitsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas = document()["components"]["schemas"]

    def test_settings_hold_one_to_sixty_four_entries_and_say_so(self):
        settings = self.schemas["Settings"]
        self.assertEqual((settings["minProperties"], settings["maxProperties"]), (1, 64))
        self.assertIn("1 to 64", settings["description"])
        self.assertIn("256 characters", settings["description"])

    def test_a_setting_is_a_scalar_and_never_a_nested_value(self):
        self.assertEqual(sorted(self.schemas["Settings"]["additionalProperties"]["type"]), ["boolean", "number", "string"])

    def test_the_identifier_of_a_transaction_says_its_length(self):
        text = self.schemas["CreateTransactionParameters"]["properties"]["txn_id"]["description"]
        numbers = [int(n) for n in re.findall(r"\d+", text)]
        self.assertEqual(numbers, [1, 64])

    def test_the_limits_in_the_prose_are_those_of_the_schema(self):
        settings = self.schemas["Settings"]
        stated = [int(n) for n in re.search(r"(\d+) to (\d+)", settings["description"]).groups()]
        self.assertEqual(stated, [settings["minProperties"], settings["maxProperties"]])


class SchemaLimitsTest(unittest.TestCase):
    def test_a_text_without_a_fixed_form_is_never_empty(self):
        for path in sorted((ROOT / "schemas").glob("*.schema.json")):
            schema = json.loads(path.read_text(encoding="utf-8"))
            for where, node in walk(schema):
                if node.get("type") == "string" and not {"enum", "const", "format", "pattern"} & set(node):
                    self.assertGreaterEqual(node.get("minLength", 0), 1, f"{path.name}: {where} may be empty")

    def test_only_the_envelope_accepts_extra_properties(self):
        # The envelope is the one object that may grow with a newer minor version; every other message is closed.
        open_ones = set()
        for path in sorted((ROOT / "schemas").glob("*.schema.json")):
            schema = json.loads(path.read_text(encoding="utf-8"))
            if schema.get("additionalProperties") is not False:
                open_ones.add(path.name.removesuffix(".schema.json"))
        self.assertEqual(open_ones, {"envelope"})


def walk(node, where="$"):
    if isinstance(node, dict):
        yield where, node
        for key, value in node.items():
            yield from walk(value, f"{where}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk(value, f"{where}[{index}]")


class TypedErrorCodesTest(unittest.TestCase):
    def test_each_code_is_its_own_name_in_upper_snake_case(self):
        for member in ErrorCode:
            self.assertEqual(member.value, member.name)
            self.assertRegex(member.value, r"^[A-Z]+(_[A-Z]+)*$")

    def test_codes_are_unique_and_are_text(self):
        values = [member.value for member in ErrorCode]
        self.assertEqual(len(values), len(set(values)))
        self.assertTrue(all(isinstance(member, str) for member in ErrorCode))
        self.assertEqual(ErrorCode("BAD_CRC"), ErrorCode.BAD_CRC)

    def test_a_code_nobody_defined_is_refused(self):
        with self.assertRaises(ValueError):
            ErrorCode("NOT_A_CODE")

    def test_the_api_catalogue_is_typed_and_apart_from_the_contract_codes(self):
        catalogue = document()["components"]["schemas"]["ApiErrorCode"]
        for code in catalogue["enum"]:
            self.assertRegex(code, r"^[A-Z]+(_[A-Z]+)*$")
        # The two catalogues are separate by design: each API code carries an HTTP status, the others do not.
        self.assertIn("separate from the ABI codes", catalogue["description"])
        self.assertEqual(len(catalogue["enum"]), len(set(catalogue["enum"])))


if __name__ == "__main__":
    unittest.main()
