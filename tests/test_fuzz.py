# =============================================================================
# SYNWAVE - tests/test_fuzz.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Damaged envelopes, made from a fixed seed: each gets an answer of the catalogue, and only a right one passes."""
import copy
import json
import random
import unittest
from pathlib import Path

from synwave_core.envelope import check_envelope
from synwave_core.errors import ErrorCode

GOOD = {"protocol_version": {"major": 1, "minor": 0}, "message_type": "telemetry", "message_id": "m1", "boot_id": "b1",
        "config_generation": 0, "payload_length": 4, "payload_digest": "d"}
ODD = (None, True, False, 0, -1, 1, 2**70, 0.5, float("nan"), float("inf"), "", "x", "1", [], [1], {}, {"major": 1})


def damaged(generator: random.Random) -> object:
    envelope = copy.deepcopy(GOOD)
    for _ in range(generator.randrange(1, 4)):
        key = generator.choice([*GOOD, "extra", "deadline", "error_code"])
        action = generator.randrange(3)
        if action == 0:
            envelope.pop(key, None)
        elif action == 1:
            envelope[key] = generator.choice(ODD)
        else:
            envelope["protocol_version"] = {generator.choice(("major", "minor", "patch")): generator.choice(ODD)}
    return envelope


class FuzzTest(unittest.TestCase):
    def test_the_good_envelope_passes(self):
        self.assertIsNone(check_envelope(GOOD, major=1, boot_id="b1", payload_length=4))

    def test_every_damaged_envelope_gets_a_catalogue_answer_and_is_not_changed(self):
        generator = random.Random(20)
        seen = set()
        for number in range(4000):
            envelope = damaged(generator)
            before = repr(envelope)
            answer = check_envelope(envelope, major=1, boot_id="b1", payload_length=4)
            self.assertEqual(repr(envelope), before, number)
            self.assertIn(answer, (None, *ErrorCode), number)
            seen.add(answer)
            if answer is None:
                self.assertEqual((envelope["boot_id"], envelope["payload_length"]), ("b1", 4), number)
                self.assertEqual(envelope["protocol_version"]["major"], 1, number)
        self.assertTrue({None, ErrorCode.BAD_SCHEMA, ErrorCode.BAD_VERSION, ErrorCode.STALE_CONTEXT, ErrorCode.BAD_LENGTH} <= seen)

    def test_values_that_are_not_objects_are_refused(self):
        for value in ODD:
            self.assertIn(check_envelope(value, major=1, boot_id="b1"), (ErrorCode.BAD_SCHEMA, ErrorCode.BAD_VERSION), repr(value))


if __name__ == "__main__":
    unittest.main()
