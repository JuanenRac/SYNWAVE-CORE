# =============================================================================
# SYNWAVE - tests/test_broadcast_telemetry.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import copy
import json
import unittest

from synwave_core.broadcast_telemetry import dab_problems, fm_problems
from synwave_core.schema import SCHEMAS


def vectors(name: str) -> dict:
    return json.loads((SCHEMAS / "conformance" / f"{name}.json").read_text(encoding="utf-8"))


class FmTest(unittest.TestCase):
    def test_the_vectors(self):
        for document in vectors("fm-telemetry")["valid"]:
            self.assertEqual(fm_problems(document), [])
        for case in vectors("fm-telemetry")["invalid"]:
            self.assertTrue(fm_problems(case["document"]), case["why"])


class DabTest(unittest.TestCase):
    def setUp(self):
        self.good = vectors("dab-telemetry")["valid"][0]

    def wrong(self, change) -> list[str]:
        document = copy.deepcopy(self.good)
        change(document)
        return dab_problems(document)

    def second(self, document, start: int, identifier: int = 1):
        document["subchannels"].append({**document["subchannels"][0], "id": identifier, "start_cu": start})
        document["capacity"]["used_cu"] = 192

    def test_the_vectors(self):
        for document in vectors("dab-telemetry")["valid"]:
            self.assertEqual(dab_problems(document), [])
        for case in vectors("dab-telemetry")["invalid"]:
            self.assertTrue(dab_problems(case["document"]), case["why"])

    def test_two_sub_channels_side_by_side_are_right(self):
        self.assertEqual(self.wrong(lambda d: self.second(d, 96)), [])

    def test_the_rules_across_the_parts(self):
        cases = [lambda d: self.second(d, 95), lambda d: self.second(d, 96, identifier=0), lambda d: self.second(d, 800),
                 lambda d: d["capacity"].update(used_cu=10), lambda d: d["services"].append(d["services"][0]),
                 lambda d: d["services"][0].update(subchannel_ids=[7])]
        for number, change in enumerate(cases):
            self.assertTrue(self.wrong(change), number)


if __name__ == "__main__":
    unittest.main()
