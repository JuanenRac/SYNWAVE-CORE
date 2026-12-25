# =============================================================================
# SYNWAVE - tests/test_outputs.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import dataclasses
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from synwave_core import outputs  # noqa: E402
from synwave_core.settings import defaults  # noqa: E402

CASES = json.loads((ROOT / "schemas" / "catalog" / "outputs-cases.json").read_text(encoding="utf-8"))
SETTINGS = json.loads((ROOT / "schemas" / "catalog" / "settings.json").read_text(encoding="utf-8"))["settings"]


class OutputsTest(unittest.TestCase):
    def test_the_instances_are_those_of_the_cases(self):
        for case in CASES["instances"]:
            self.assertEqual(dataclasses.asdict(outputs.chain_instance(case["channel"])), case)

    def test_no_two_instances_share_a_name_or_a_port(self):
        every = [outputs.chain_instance(n) for n in range(1, outputs.DAB_OUTPUTS + 1)]
        for name in ("settings", "unit", "data_dir", "statistics_file", "edi_port", "eti_port"):
            self.assertEqual(len({getattr(item, name) for item in every}), len(every), name)
        ports = [port for item in every for port in range(item.encoder_port_base, item.encoder_port_base + 64)]
        self.assertEqual(len(ports), len(set(ports)))
        self.assertFalse(set(ports) & {port for item in every for port in (item.edi_port, item.eti_port)})

    def test_an_instance_outside_the_range_is_refused(self):
        for channel in (0, outputs.DAB_OUTPUTS + 1, True, "1"):
            with self.assertRaises(ValueError):
                outputs.chain_instance(channel)

    def test_the_settings_have_room_for_every_output(self):
        for band, count in (("fm", outputs.FM_OUTPUTS), ("dab", outputs.DAB_OUTPUTS)):
            sizes = {item["instance"]["max"] for item in SETTINGS if item["id"].startswith(band + ".{channel}.")}
            self.assertTrue(all(size >= count for size in sizes), band)
        values = defaults()
        for channel in range(1, outputs.FM_OUTPUTS + 1):
            self.assertIs(values[f"fm.{channel}.enabled"], False)

    def test_the_affinity_cases(self):
        for case in CASES["affinity"]:
            capacities = {int(cpu): value for cpu, value in case["capacities"].items()}
            self.assertEqual(outputs.affinity_cpus(case["setting"], capacities), case["cpus"], case["name"])

    def test_what_is_not_an_affinity_is_refused(self):
        for setting in CASES["refused_settings"]:
            with self.assertRaises(ValueError, msg=repr(setting)):
                outputs.affinity_cpus(setting, {})


if __name__ == "__main__":
    unittest.main()
