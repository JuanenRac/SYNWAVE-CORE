# =============================================================================
# SYNWAVE - tests/test_openapi.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import sys
import unittest
from pathlib import Path

from miniyaml import YamlSubsetError, load, scalar

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from synwave_core.permissions import Permission  # noqa: E402
from synwave_core.responses import HTTP_STATUS, ApiCode, retryable  # noqa: E402

ACTIONS = tuple(permission.value for permission in Permission)
CONTRACT = ROOT / "openapi" / "synwave-server.yaml"
METHODS = ("get", "post", "put", "patch", "delete")
PUBLIC = {("get", "/api/health"), ("get", "/api/info")}
# What the server answers to every request of /api/v1, whatever the route.
EVERY_ROUTE = ("401", "500")


def document() -> dict:
    return load(CONTRACT.read_text(encoding="utf-8"))


def operations(contract: dict):
    for path, item in contract["paths"].items():
        for method in METHODS:
            if method in item:
                yield method, path, item[method]


def walk(node):
    """Every value of a nested document."""
    yield node
    if isinstance(node, dict):
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def references(contract: dict):
    for node in walk(contract):
        if isinstance(node, dict) and isinstance(node.get("$ref"), str):
            yield node["$ref"]


def model_enum(name: str) -> list:
    return json.loads((ROOT / "schemas" / "conformance" / "model.json").read_text(encoding="utf-8"))["enums"][name]


class ReaderTest(unittest.TestCase):
    def test_the_subset_reader(self):
        self.assertEqual(load('a:\n  b: [x, "y"]\n  c: {n: 1, ok: true}\n  d:\n    - k: 1\n      m: 2\n    - z\n'),
                         {"a": {"b": ["x", "y"], "c": {"n": 1, "ok": True}, "d": [{"k": 1, "m": 2}, "z"]}})

    def test_what_it_does_not_know_is_refused(self):
        for text in ("a: &x 1", "a: |", "a: 'q'", "a: 1\na: 2", "a: \"x\\ny\""):
            with self.assertRaises(YamlSubsetError, msg=text):
                load(text)
        with self.assertRaises(YamlSubsetError):
            scalar("[1, 2")


class ContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = document()

    def test_it_is_an_openapi_31_document(self):
        self.assertEqual(self.contract["openapi"], "3.1.0")
        self.assertEqual({"openapi", "info", "servers", "security", "tags", "paths", "components"}, set(self.contract))

    def test_every_reference_resolves(self):
        refs = list(references(self.contract))
        self.assertTrue(refs)
        for ref in refs:
            if ref.startswith("#/"):
                node = self.contract
                for part in ref[2:].split("/"):
                    self.assertIn(part, node, ref)
                    node = node[part]
            else:
                self.assertTrue(ref.startswith("../schemas/") and ref.endswith(".schema.json"), ref)
                json.loads((CONTRACT.parent / ref).read_text(encoding="utf-8"))

    def test_every_component_is_used(self):
        used = {ref.rsplit("/", 1)[1] for ref in references(self.contract) if ref.startswith("#/")}
        for group in ("schemas", "responses", "parameters", "requestBodies"):
            for name in self.contract["components"][group]:
                self.assertIn(name, used, f"{group}/{name} is never referenced")

    def test_operations_have_unique_ids_and_a_summary(self):
        ids = [item["operationId"] for _m, _p, item in operations(self.contract)]
        self.assertEqual(len(ids), len(set(ids)))
        for method, path, item in operations(self.contract):
            self.assertTrue(item.get("summary"), f"{method} {path}")
            self.assertTrue(item.get("tags"), f"{method} {path}")

    def test_path_parameters_are_declared(self):
        for method, path, item in operations(self.contract):
            declared = []
            for parameter in item.get("parameters", []):
                if "$ref" in parameter:
                    parameter = self.contract["components"]["parameters"][parameter["$ref"].rsplit("/", 1)[1]]
                if parameter["in"] == "path":
                    declared.append(parameter["name"])
            self.assertEqual(declared, [part[1:-1] for part in path.split("/") if part.startswith("{")], f"{method} {path}")

    def test_only_health_and_information_need_no_token(self):
        self.assertEqual(self.contract["security"], [{"bearerAuth": []}])
        self.assertEqual(self.contract["components"]["securitySchemes"]["bearerAuth"]["scheme"], "bearer")
        open_routes = {(method, path) for method, path, item in operations(self.contract) if item.get("security") == []}
        self.assertEqual(open_routes, PUBLIC)

    def test_every_route_of_the_api_names_its_permission_and_its_failures(self):
        for method, path, item in operations(self.contract):
            if (method, path) in PUBLIC:
                continue
            where = f"{method} {path}"
            self.assertTrue(path.startswith("/api/v1/"), where)
            # Only "who am I" is open to every role, whatever it may read.
            self.assertIn(item["x-synwave-permission"], ("any",) if path == "/api/v1/me" else ACTIONS, where)
            for code in EVERY_ROUTE:
                self.assertIn(code, item["responses"], where)
            self.assertIn("403", item["responses"], where)
            if method == "get":
                self.assertTrue({"200"}.issubset(item["responses"]), where)
                self.assertNotIn("requestBody", item, where)
                self.assertTrue(item["x-synwave-permission"] in ("any", "read", "audit"), where)
            else:
                self.assertEqual(method, "post", where)
                for code in ("400", "413"):
                    self.assertIn(code, item["responses"], where)
                self.assertTrue(item["requestBody"], where)
                self.assertTrue(item["x-synwave-action"] and item["x-synwave-target"], where)

    def test_actions_are_unique_and_match_the_command_naming(self):
        actions = [item["x-synwave-action"] for method, _p, item in operations(self.contract) if method == "post"]
        self.assertEqual(len(actions), len(set(actions)))
        for action in actions:
            self.assertRegex(action, r"^[a-z]+\.[a-z]+$")

    def test_the_error_catalogue_is_complete_and_consistent(self):
        codes = self.contract["components"]["schemas"]["ApiErrorCode"]
        table = codes["x-synwave-errors"]
        self.assertEqual(sorted(table), sorted(codes["enum"]))
        for code, row in table.items():
            self.assertEqual(sorted(row), ["http", "retryable"], code)
            self.assertIsInstance(row["http"], int, code)
            self.assertIsInstance(row["retryable"], bool, code)
            # Only what can pass by itself or by waiting may be retried.
            self.assertEqual(row["retryable"], row["http"] in (423, 429, 503), code)
        error = self.contract["components"]["schemas"]["ApiError"]
        self.assertEqual(set(error["required"]), {"code", "message", "retryable", "correlation_id"})
        self.assertIn("details", error["properties"])
        envelope = self.contract["components"]["schemas"]["Envelope"]
        self.assertEqual(set(envelope["required"]), {"request_id", "timestamp_utc", "system_boot_id", "config_generation", "status"})

    def test_every_documented_failure_status_exists_in_the_catalogue(self):
        table = self.contract["components"]["schemas"]["ApiErrorCode"]["x-synwave-errors"]
        statuses = {str(row["http"]) for row in table.values()}
        for method, path, item in operations(self.contract):
            for status in item["responses"]:
                if status[0] != "2":
                    self.assertIn(status, statuses, f"{method} {path}")

    def test_the_error_catalogue_is_the_single_list_of_answers(self):
        codes = self.contract["components"]["schemas"]["ApiErrorCode"]
        self.assertEqual(codes["enum"], [code.value for code in ApiCode])
        self.assertEqual(codes["x-synwave-errors"],
                         {code.value: {"http": HTTP_STATUS[code], "retryable": retryable(code)} for code in ApiCode})

    def test_the_enums_are_those_of_the_model(self):
        schemas = self.contract["components"]["schemas"]
        pairs = {"Role": "Role", "Health": "Health", "TransmitterState": "TransmitterState", "RfCondition": "RfCondition",
                 "TxCondition": "TxCondition", "CommitGuard": "CommitGuard", "ReferenceSource": "ReferenceSource",
                 "Action": "Permission"}
        for schema, name in pairs.items():
            self.assertEqual(sorted(schemas[schema]["enum"]), sorted(model_enum(name)), schema)
        self.assertEqual(sorted(schemas["ValidationLine"]["properties"]["result"]["enum"]), sorted(model_enum("RuleResult")))

    def test_only_the_two_transmitter_orders_arm_or_activate_and_nothing_real_is_on_air(self):
        allowed = {"/api/v1/transmitter/arm-request": ("arm", "transmitter.arm"),
                   "/api/v1/transmitter/activate-request": ("transmit", "transmitter.activate")}
        forbidden = ("arm", "activate", "transmit", "tx", "start", "enable", "on-air", "power")
        for method, path, item in operations(self.contract):
            words = path.replace("-", "/").split("/")
            if path in allowed:
                self.assertEqual((item["x-synwave-permission"], item["x-synwave-action"]), allowed[path])
                self.assertIn("422", item["responses"])
                continue
            for word in forbidden:
                self.assertNotIn(word, words, f"{method} {path}")
        schemas = self.contract["components"]["schemas"]
        self.assertEqual(schemas["TransmitterView"]["properties"]["transmit"]["const"], "inhibited")
        self.assertEqual(schemas["ServerStatus"]["properties"]["transmit"]["const"], "inhibited")
        self.assertEqual(schemas["Capabilities"]["properties"]["transmit"]["const"], "never")
        self.assertEqual(schemas["ArmSummary"]["properties"]["mode"]["const"], "SIMULATION")
        self.assertIs(schemas["Capabilities"]["properties"]["simulated"]["const"], True)
        self.assertEqual(schemas["Capabilities"]["properties"]["evidence"]["const"], "simulator")

    def test_stopping_is_never_held_back(self):
        stop = self.contract["paths"]["/api/v1/transmitter/stop"]["post"]
        self.assertEqual(stop["x-synwave-permission"], "inhibit")
        for code in ("429", "503", "423", "422"):
            self.assertNotIn(code, stop["responses"])

    def test_the_clock_is_read_by_who_reads_and_says_it_is_simulated(self):
        route = self.contract["paths"]["/api/v1/clock"]
        self.assertEqual(list(route), ["get"])
        self.assertEqual(route["get"]["x-synwave-permission"], "read")
        schemas = self.contract["components"]["schemas"]
        self.assertEqual(schemas["ClockView"]["required"], ["simulated", "reference", "ocxo", "time_quality"])
        self.assertEqual(schemas["ClockView"]["properties"]["time_quality"]["enum"], ["SYNCED", "HOLDOVER", "UNSYNCED"])
        self.assertEqual(schemas["OcxoView"]["required"], ["tune_used_percent", "exhaustion_date"])

    def test_the_warning_ends_with_a_restart_only_when_it_is_not_resumed(self):
        description = self.contract["paths"]["/api/v1/ews"]["post"]["description"]
        self.assertIn("unless the server is set to resume it (ews.resume)", description)

    def test_the_new_things_of_a_source_are_listed_by_the_service_and_start_off(self):
        schemas = self.contract["components"]["schemas"]
        fields = schemas["DabMultiplexView"]["properties"]["source_fields"]["items"]["enum"]
        for name in ("test_input", "input_backup", "stereo_alarm_after_s", "packets"):
            self.assertIn(name, fields)
        source = schemas["ChainSource"]
        self.assertEqual(source["required"], ["subchannel", "codec"])
        self.assertIn("off", source["properties"]["stereo_alarm_after_s"]["description"])

    def test_the_profiles_of_the_rds_editor(self):
        profile = self.contract["components"]["schemas"]["WritePreferencesChanges"]["properties"]["rds_profile"]
        self.assertEqual(profile["enum"], ["basic", "intermediate", "advanced", "complete", "rds2"])

    def test_renewing_the_holdover_is_an_order_of_a_person_who_may_arm(self):
        renew = self.contract["paths"]["/api/v1/clock/holdover/renew"]["post"]
        self.assertEqual((renew["x-synwave-permission"], renew["x-synwave-action"]), ("arm", "holdover.renew"))
        self.assertEqual(self.contract["components"]["schemas"]["RenewHoldoverParameters"]["required"], ["confirm"])

    def test_changing_the_level_ceiling_needs_its_own_permission(self):
        path = self.contract["paths"]["/api/v1/transmitter/level-ceiling"]
        self.assertEqual(path["get"]["x-synwave-permission"], "read")
        self.assertEqual((path["post"]["x-synwave-permission"], path["post"]["x-synwave-action"]), ("level_ceiling", "ceiling.set"))
        parameters = self.contract["components"]["schemas"]["SetLevelCeilingParameters"]
        self.assertEqual(parameters["required"], ["level_dbm"])

    def test_the_only_command_on_the_rf_side_is_the_mute_request(self):
        rf = [(path, item) for method, path, item in operations(self.contract) if method == "post" and "/rf/" in path]
        self.assertEqual([path for path, _item in rf], ["/api/v1/rf/inhibit"])
        self.assertEqual(rf[0][1]["x-synwave-permission"], "inhibit")
        self.assertEqual(rf[0][1]["x-synwave-action"], "rf.inhibit")
        # A mute request is never held back by the state of the server.
        for code in ("429", "503", "423", "422"):
            self.assertNotIn(code, rf[0][1]["responses"])

    def test_fault_injection_exists_only_with_simulator_control(self):
        gated = [path for _m, path, item in operations(self.contract) if item.get("x-synwave-requires")]
        self.assertEqual(gated, ["/api/v1/sim/faults"])

    def test_commit_is_guarded_by_the_interlock(self):
        commit = self.contract["paths"]["/api/v1/config-transactions/{id}/commit"]["post"]
        self.assertIn("423", commit["responses"])
        for guard in ("mute confirmed", "disarmed", "no latched fault"):
            self.assertIn(guard, commit["description"])

    def test_the_commands_are_the_command_schema(self):
        body = self.contract["components"]["requestBodies"]["Command"]
        self.assertEqual(body["content"]["application/json"]["schema"]["$ref"], "../schemas/command.schema.json")
        self.assertIs(body["required"], True)


if __name__ == "__main__":
    unittest.main()
