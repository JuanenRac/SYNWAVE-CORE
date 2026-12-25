# =============================================================================
# SYNWAVE - tests/test_bad_values.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Values that are not numbers or do not fit: each one is refused or read as unknown, never as permission."""
import math
import unittest

from synwave_core import can, frame, quantities, settings
from synwave_core.autonomy import Refused, resume_refusals, return_refusals, takeover_refusals
from synwave_core.reference import Holdover, holdover_remaining_s
from synwave_core.timing import Timing

TIMING = Timing(holdover_fm_s=100, max_resumes=1, resume_window_s=60, stable_return_s=10, max_returns=1, return_window_s=60, peer_lost_s=5)
BAD = (math.nan, math.inf)


class AutonomyWithoutNumbersTest(unittest.TestCase):
    def test_a_clock_that_is_not_a_number_does_not_allow_a_resume(self):
        refused = resume_refusals(enabled=True, local_only=False, latched_fault=False, updated=False, source=None, has_dab=False,
                                  holdover=Holdover(), resumed_at_s=[1.0], now_s=math.nan, timing=TIMING)
        self.assertIn(Refused.TOO_OFTEN, refused)

    def test_a_quiet_time_that_is_not_a_number_does_not_take_over(self):
        for quiet in BAD:
            refused = takeover_refusals(enabled=True, local_only=False, latched_fault=False, peer_failed_and_silent=False,
                                        peer_quiet_s=quiet, copy_current=True, source=None, has_dab=False, holdover=Holdover(),
                                        now_s=10.0, timing=TIMING)
            self.assertIn(Refused.PEER_PRESENT, refused, quiet)

    def test_a_stable_time_that_is_not_a_number_does_not_return(self):
        for stable in BAD:
            refused = return_refusals(local_only=False, latched_fault=False, updated=False, stable_s=stable, returned_at_s=[],
                                      now_s=10.0, timing=TIMING)
            self.assertIn(Refused.NOT_STABLE, refused, stable)

    def test_no_clock_leaves_no_time_without_a_reference(self):
        for now in (None, math.nan):
            self.assertEqual(holdover_remaining_s(Holdover(1.0), now, has_dab=False, timing=TIMING), 0, now)


class NumbersThatDoNotFitTest(unittest.TestCase):
    def test_a_reading_that_is_not_a_number_never_clears_nor_raises_an_alarm(self):
        quantity = next(q for q in quantities.load_catalog()["quantities"] if q["limits"]["high_alarm"] is not None)
        monitor = quantities.LimitMonitor(quantity)
        monitor.level = "high_alarm"
        for step, value in enumerate((math.nan, math.inf, -math.inf)):
            self.assertEqual(monitor.update(value, step * 10_000_000), "high_alarm")

    def test_a_whole_number_of_hundreds_of_digits_is_refused(self):
        huge = 10 ** 400
        key = next(name for name, value in settings.defaults().items() if settings.spec_of(name)["type"] == "number")
        found = settings.check_changes({key: huge}, current={}, roles=["viewer", "operator", "engineer", "administrator", "service", "auditor"], rf_off=True)
        self.assertEqual([item["code"] for item in found], ["INVALID_SCHEMA"])
        quantity = quantities.load_catalog()["quantities"][0]
        with self.assertRaises(ValueError):
            quantities.with_overrides(quantity, {"hysteresis": huge})

    def test_a_number_too_large_for_the_frame_header_is_refused(self):
        kind, rule = next((k, r) for k, r in frame.messages().items() if r["payload_bytes"] == 0)
        for fields in ({"sequence": 1 << 40}, {"boot_id": -1}):
            with self.assertRaises(frame.FrameError, msg=fields):
                frame.encode(kind, **fields)

    def test_a_field_of_the_bus_that_is_missing_or_too_large_is_refused(self):
        name, layout = next((n, m["fields"]) for n, m in can.messages().items() if m["fields"])
        zeros = {field["name"]: 0 for field in layout}
        with self.assertRaises(ValueError):
            can.encode(name, {})
        with self.assertRaises(ValueError):
            can.encode(name, {**zeros, layout[0]["name"]: 1 << 70})


if __name__ == "__main__":
    unittest.main()
