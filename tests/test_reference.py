# =============================================================================
# SYNWAVE - tests/test_reference.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import unittest

from synwave_core.reference import Holdover, ReferenceSource, StopCause, arm_refusal, holdover_remaining_s, needs_new_arming, stop_cause
from synwave_core.timing import Timing

# Invented for the tests; they describe no unit.
T = Timing(holdover_fm_s=900, holdover_dab_s=200, error_fm_hz=7.0, error_dab_hz=3.0)


class ArmingTest(unittest.TestCase):
    def arm(self, source, *, has_dab, needs=False, holdover=Holdover(), now=0.0, timing=T):
        return arm_refusal(source, needs_reference=needs, holdover=holdover, now_s=now, has_dab=has_dab, timing=timing)

    def test_dab_and_single_frequency_networks_need_a_reference(self):
        for source in (None, ReferenceSource.NONE):
            self.assertEqual(self.arm(source, has_dab=True), StopCause.REFERENCE_REQUIRED)
            self.assertEqual(self.arm(source, has_dab=False, needs=True), StopCause.REFERENCE_REQUIRED)
        for source in (ReferenceSource.GNSS, ReferenceSource.EXTERNAL_10MHZ, ReferenceSource.EXTERNAL_1PPS):
            self.assertIsNone(self.arm(source, has_dab=True))

    def test_fm_arms_without_one_until_its_period_is_over(self):
        self.assertIsNone(self.arm(ReferenceSource.NONE, has_dab=False))
        lost = Holdover().lose(0)
        self.assertIsNone(self.arm(None, has_dab=False, holdover=lost, now=899))
        self.assertEqual(self.arm(None, has_dab=False, holdover=lost, now=900), StopCause.HOLDOVER_LIMIT)
        self.assertEqual(self.arm(None, has_dab=False, holdover=lost, now=1, timing=Timing()), StopCause.HOLDOVER_LIMIT)

    def test_adding_dab_arms_again(self):
        self.assertTrue(needs_new_arming(False, True))
        self.assertFalse(needs_new_arming(True, True))
        self.assertFalse(needs_new_arming(True, False))


class HoldoverTest(unittest.TestCase):
    def test_the_periods_count_from_the_first_loss(self):
        lost = Holdover().lose(100).lose(5000)
        self.assertEqual(lost.lost_at_s, 100)
        self.assertEqual(holdover_remaining_s(lost, 100, has_dab=False, timing=T), 900)
        self.assertEqual(holdover_remaining_s(lost, 150, has_dab=True, timing=T), 150)
        self.assertEqual(stop_cause(lost, 300, has_dab=True, timing=T), StopCause.HOLDOVER_LIMIT)
        self.assertIsNone(stop_cause(lost, 300, has_dab=False, timing=T))
        self.assertIsNone(holdover_remaining_s(lost.recover(), 100, has_dab=True, timing=T))

    def test_the_frequency_limit_stops_earlier(self):
        lost = Holdover().lose(0)
        self.assertIsNone(stop_cause(lost, 1, has_dab=True, frequency_error_hz=-3.0, timing=T))
        self.assertEqual(stop_cause(lost, 1, has_dab=True, frequency_error_hz=3.1, timing=T), StopCause.HOLDOVER_LIMIT)
        self.assertIsNone(stop_cause(lost, 1, has_dab=False, frequency_error_hz=7.0, timing=T))
        self.assertEqual(stop_cause(lost, 1, has_dab=False, frequency_error_hz=float("nan"), timing=T), StopCause.HOLDOVER_LIMIT)
        self.assertIsNone(stop_cause(Holdover(), 1, has_dab=True, frequency_error_hz=999.0, timing=T))

    def test_a_missing_figure_or_a_clock_that_moved_back_leaves_nothing(self):
        lost = Holdover().lose(1000)
        self.assertEqual(holdover_remaining_s(lost, 10, has_dab=False, timing=T), 0)
        self.assertEqual(holdover_remaining_s(lost, 1001, has_dab=False), 0)
        self.assertEqual(stop_cause(lost, 1001, has_dab=False, frequency_error_hz=0.0, timing=Timing(holdover_fm_s=900)),
                         StopCause.HOLDOVER_LIMIT)

    def test_only_a_person_renews_and_only_fm(self):
        lost = Holdover().lose(0)
        self.assertEqual(lost.renew(50, has_dab=False, by_person=True).lost_at_s, 50)
        self.assertEqual(lost.renew(50, has_dab=False, by_person=False), lost)
        self.assertEqual(lost.renew(50, has_dab=True, by_person=True), lost)
        self.assertEqual(Holdover().renew(50, has_dab=False, by_person=True), Holdover())


if __name__ == "__main__":
    unittest.main()
