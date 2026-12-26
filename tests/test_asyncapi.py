# =============================================================================
# SYNWAVE - tests/test_asyncapi.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import unittest
from pathlib import Path

from miniyaml import load

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = ROOT / "openapi" / "synwave-server-async.yaml"
TOPICS = {
    "synwave/server/status": {"qos": 1, "retain": True},
    "synwave/server/events": {"qos": 1, "retain": False},
    "synwave/server/alarms": {"qos": 1, "retain": False},
    "synwave/server/telemetry": {"qos": 0, "retain": False},
}
# The messages of /ws that carry a type, in the order the server sends them after the token.
WS_TYPES = {"auth", "snapshot", "event", "telemetry", "meters", "processor"}


def document() -> dict:
    return load(CONTRACT.read_text(encoding="utf-8"))


def walk(node):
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


class AsyncContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = document()
        cls.channels = cls.contract["channels"]
        cls.schemas = cls.contract["components"]["schemas"]

    def test_it_is_an_asyncapi_3_document(self):
        self.assertEqual(self.contract["asyncapi"], "3.0.0")
        self.assertEqual({"asyncapi", "info", "servers", "channels", "operations", "components"}, set(self.contract))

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

    def test_every_message_and_schema_is_used(self):
        used = {ref.rsplit("/", 1)[1] for ref in references(self.contract) if ref.startswith("#/components/")}
        for group in ("messages", "schemas"):
            for name in self.contract["components"][group]:
                self.assertIn(name, used, f"{group}/{name} is never referenced")

    def test_the_mqtt_topics_are_exactly_these_and_each_says_its_qos_and_retention(self):
        topics = {channel["address"] for name, channel in self.channels.items() if name.startswith("mqtt")}
        self.assertEqual(topics, set(TOPICS))
        publishing = {}
        for name, operation in self.contract["operations"].items():
            channel = self.channels[operation["channel"]["$ref"].rsplit("/", 1)[1]]
            if channel["address"] in TOPICS:
                publishing[channel["address"]] = operation
                self.assertEqual(operation["action"], "send", name)
                binding = operation["bindings"]["mqtt"]
                self.assertEqual({"qos": binding["qos"], "retain": binding["retain"]}, TOPICS[channel["address"]], name)
        self.assertEqual(set(publishing), set(TOPICS))

    def test_the_server_receives_only_the_token_and_nothing_by_mqtt(self):
        receiving = [name for name, operation in self.contract["operations"].items() if operation["action"] == "receive"]
        self.assertEqual(receiving, ["wsReceiveAuth", "wsReceiveMeters"])
        operation = self.contract["operations"]["wsReceiveAuth"]
        self.assertEqual(operation["channel"]["$ref"], "#/channels/ws")
        self.assertEqual(operation["messages"], [{"$ref": "#/channels/ws/messages/auth"}])

    def test_the_websocket_messages_have_the_types_the_server_sends(self):
        types = set()
        for name in ("WsAuth", "WsSnapshot", "WsEvent", "WsTelemetry", "WsMeters", "WsProcessor"):
            payload = self.contract["components"]["messages"][name]["payload"]["$ref"].rsplit("/", 1)[1]
            schema = self.schemas[payload]
            self.assertIn("type", schema["required"], payload)
            types.add(schema["properties"]["type"]["const"])
        self.assertEqual(types, WS_TYPES)
        status = self.schemas[self.contract["components"]["messages"]["WsStatus"]["payload"]["$ref"].rsplit("/", 1)[1]]
        self.assertNotIn("type", status["properties"])
        self.assertEqual(set(self.channels["ws"]["messages"]), {"status", "auth", "snapshot", "event", "telemetry", "meters", "processor"})
        self.assertEqual(self.channels["ws"]["address"], "/ws")

    def test_the_snapshot_holds_what_a_reconnecting_client_needs(self):
        snapshot = self.schemas["Snapshot"]
        self.assertEqual(set(snapshot["required"]), {"boot_id", "config_generation", "health", "transmitter", "alarms", "telemetry"})
        self.assertEqual(set(snapshot["properties"]), set(snapshot["required"]))
        events = json.loads((ROOT / "schemas" / "event.schema.json").read_text(encoding="utf-8"))
        self.assertTrue({"boot_id", "sequence"}.issubset(events["required"]))

    def test_the_enums_equal_the_exported_model(self):
        self.assertEqual(sorted(self.schemas["Health"]["enum"]), sorted(model_enum("Health")))
        view = self.schemas["TransmitterView"]["properties"]
        self.assertEqual(sorted(view["state"]["enum"]), sorted(model_enum("TransmitterState")))
        self.assertEqual(sorted(view["rf_condition"]["enum"]), sorted(model_enum("RfCondition")))

    def test_every_status_says_transmit_is_inhibited(self):
        self.assertEqual(self.schemas["ServerStatus"]["properties"]["transmit"]["const"], "inhibited")
        self.assertEqual(self.schemas["TransmitterView"]["properties"]["transmit"]["const"], "inhibited")
        self.assertEqual(self.schemas["ServerStatus"]["properties"]["status"]["enum"], ["ok", "offline"])

    def test_the_mqtt_status_carries_the_version_of_the_contract(self):
        payload = self.contract["components"]["messages"]["MqttStatus"]["payload"]["$ref"].rsplit("/", 1)[1]
        status, base = self.schemas[payload], self.schemas["ServerStatus"]
        self.assertEqual(status["required"], base["required"] + ["contract"])
        self.assertRegex(status["properties"]["contract"]["const"], r"^[0-9]+\.[0-9]+$")
        self.assertEqual({key: value for key, value in status["properties"].items() if key != "contract"}, base["properties"])

    def test_nothing_arms_or_transmits(self):
        names = [*self.channels, *self.contract["operations"], *self.contract["components"]["messages"]]
        for name in names:
            self.assertNotRegex(name.lower(), r"(^|[^a-z])(arm|transmit|tx|enable|power)([^a-z]|$)", name)
        self.assertEqual(set(self.contract["servers"]), {"websocket", "broker"})


if __name__ == "__main__":
    unittest.main()
