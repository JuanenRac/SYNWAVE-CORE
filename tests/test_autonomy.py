# =============================================================================
# SYNWAVE - tests/test_autonomy.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import unittest

from synwave_core.autonomy import Refused, copyable, resume_refusals, return_refusals, takeover_refusals
from synwave_core.reference import Holdover, ReferenceSource


def resume(**change):
    given = dict(enabled=True, local_only=False, latched_fault=False, updated=False, source=ReferenceSource.GNSS, has_dab=True,
                 holdover=Holdover(), resumed_at_s=(), now_s=10_000.0)
    return resume_refusals(**{**given, **change})


def takeover(**change):
    given = dict(enabled=True, local_only=False, latched_fault=False, peer_failed_and_silent=False, peer_quiet_s=10, copy_current=True,
                 source=ReferenceSource.GNSS, has_dab=True, holdover=Holdover(), now_s=0.0)
    return takeover_refusals(**{**given, **change})


class ResumeTest(unittest.TestCase):
    def test_nothing_refuses_only_when_everything_holds(self):
        self.assertEqual(resume(), ())
        self.assertEqual(resume(enabled=None), (Refused.NOT_ENABLED,))
        self.assertEqual(resume(updated=None), (Refused.UPDATED,))
        self.assertEqual(resume(latched_fault=True), (Refused.LATCHED_FAULT,))

    def test_a_lock_that_cannot_be_read_is_set(self):
        for value in (True, None):
            self.assertEqual(resume(local_only=value), (Refused.LOCAL_ONLY,))

    def test_dab_without_a_reference_stays_silent_and_fm_may_not(self):
        self.assertEqual(resume(source=ReferenceSource.NONE), (Refused.REFERENCE,))
        self.assertEqual(resume(source=ReferenceSource.NONE, has_dab=False), ())

    def test_three_in_an_hour_at_most(self):
        self.assertEqual(resume(resumed_at_s=(9000, 9500)), ())
        self.assertEqual(resume(resumed_at_s=(9000, 9500, 9900)), (Refused.TOO_OFTEN,))
        self.assertEqual(resume(resumed_at_s=(1000, 9500, 9900)), ())


class StandbyTest(unittest.TestCase):
    def test_takeover_waits_for_the_principal_to_be_gone(self):
        self.assertEqual(takeover(), ())
        self.assertEqual(takeover(peer_quiet_s=9), (Refused.PEER_PRESENT,))
        self.assertEqual(takeover(peer_quiet_s=None), (Refused.PEER_PRESENT,))
        self.assertEqual(takeover(peer_quiet_s=0, peer_failed_and_silent=True), ())
        self.assertEqual(takeover(local_only=None, copy_current=False), (Refused.LOCAL_ONLY, Refused.STALE_COPY))

    def test_the_return_needs_stability_and_happens_once_a_day(self):
        def back(**change):
            given = dict(local_only=False, latched_fault=False, updated=False, stable_s=1800, returned_at_s=(), now_s=100_000.0)
            return return_refusals(**{**given, **change})
        self.assertEqual(back(), ())
        self.assertEqual(back(stable_s=1799), (Refused.NOT_STABLE,))
        self.assertEqual(back(returned_at_s=(90_000,)), (Refused.TOO_OFTEN,))
        self.assertEqual(back(returned_at_s=(1_000,)), ())
        self.assertEqual(back(updated=True), (Refused.UPDATED,))

    def test_what_belongs_to_a_unit_is_not_copied(self):
        settings = {"profile.frequency": 1, "network.address": "a", "serial_number": "b", "local_only": True, "rds.pi": 2}
        self.assertEqual(copyable(settings), {"profile.frequency": 1, "rds.pi": 2})


if __name__ == "__main__":
    unittest.main()
