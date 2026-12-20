# =============================================================================
# SYNWAVE - tests/test_schemas.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import unittest
from pathlib import Path

from synwave_core.envelope import check_envelope
from synwave_core.errors import ErrorCode
from synwave_core.schema import SchemaError, errors, load_schema

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = sorted(path.name.removesuffix(".schema.json") for path in (ROOT / "schemas").glob("*.schema.json"))


def vectors(name: str) -> dict:
    return json.loads((ROOT / "schemas" / "conformance" / f"{name}.json").read_text(encoding="utf-8"))


class ConformanceTest(unittest.TestCase):
    def test_every_schema_has_vectors(self):
        self.assertTrue(SCHEMAS)
        for name in SCHEMAS:
            self.assertTrue(vectors(name)["valid"], name)
            self.assertTrue(vectors(name)["invalid"], name)

    def test_the_vectors_are_accepted_and_refused(self):
        for name in SCHEMAS:
            for document in vectors(name)["valid"]:
                self.assertEqual(errors(document, load_schema(name)), [], name)
            for case in vectors(name)["invalid"]:
                self.assertTrue(errors(case["document"], load_schema(name)), f"{name}: {case['why']}")

    def test_a_rule_the_checker_does_not_know_is_an_error(self):
        with self.assertRaises(SchemaError):
            errors("x", {"pattern": "y"})
        with self.assertRaises(SchemaError):
            errors("x", {"type": "string", "format": "email"})


class EnvelopeTest(unittest.TestCase):
    def test_the_answers(self):
        envelope = vectors("envelope")["valid"][0]
        self.assertIsNone(check_envelope(envelope, major=0, boot_id="boot-a", payload_length=0))
        self.assertEqual(check_envelope(envelope, major=1, boot_id="boot-a"), ErrorCode.BAD_VERSION)
        self.assertEqual(check_envelope(envelope, major=0, boot_id="boot-b"), ErrorCode.STALE_CONTEXT)
        self.assertEqual(check_envelope(envelope, major=0, boot_id="boot-a", payload_length=9), ErrorCode.BAD_LENGTH)
        self.assertEqual(check_envelope({}, major=0, boot_id="boot-a"), ErrorCode.BAD_SCHEMA)
        self.assertEqual(check_envelope("nonsense", major=0, boot_id="boot-a"), ErrorCode.BAD_SCHEMA)

if __name__ == "__main__":
    unittest.main()
