# =============================================================================
# SYNWAVE - tests/test_autonomy.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from synwave_core.autonomy import Refused, copyable, resume_refusals, return_refusals, takeover_refusals
from synwave_core.reference import Holdover, ReferenceSource
from synwave_core.timing import Timing, load

# Invented for the tests; they describe no unit.
T = Timing(holdover_fm_s=900, holdover_dab_s=200, error_fm_hz=7.0, error_dab_hz=3.0, max_resumes=2, resume_window_s=50,
           stable_return_s=20, max_returns=2, return_window_s=500, peer_lost_s=4)


def resume(**change):
    given = dict(enabled=True, local_only=False, latched_fault=False, updated=False, source=ReferenceSource.GNSS, has_dab=True,
                 holdover=Holdover(), resumed_at_s=(), now_s=1000.0, timing=T)
    return resume_refusals(**{**given, **change})


def takeover(**change):
    given = dict(enabled=True, local_only=False, latched_fault=False, peer_failed_and_silent=False, peer_quiet_s=4, copy_current=True,
                 source=ReferenceSource.GNSS, has_dab=True, holdover=Holdover(), now_s=0.0, timing=T)
    return takeover_refusals(**{**given, **change})


def back(**change):
    given = dict(local_only=False, latched_fault=False, updated=False, stable_s=20, returned_at_s=(), now_s=1000.0, timing=T)
    return return_refusals(**{**given, **change})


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

    def test_the_count_in_the_window(self):
        self.assertEqual(resume(resumed_at_s=(990,)), ())
        self.assertEqual(resume(resumed_at_s=(960, 990)), (Refused.TOO_OFTEN,))
        self.assertEqual(resume(resumed_at_s=(100, 990)), ())


class StandbyTest(unittest.TestCase):
    def test_takeover_waits_for_the_principal_to_be_gone(self):
        self.assertEqual(takeover(), ())
        self.assertEqual(takeover(peer_quiet_s=3), (Refused.PEER_PRESENT,))
        self.assertEqual(takeover(peer_quiet_s=None), (Refused.PEER_PRESENT,))
        self.assertEqual(takeover(peer_quiet_s=0, peer_failed_and_silent=True), ())
        self.assertEqual(takeover(local_only=None, copy_current=False), (Refused.LOCAL_ONLY, Refused.STALE_COPY))

    def test_the_return_needs_stability_and_is_limited(self):
        self.assertEqual(back(), ())
        self.assertEqual(back(stable_s=19), (Refused.NOT_STABLE,))
        self.assertEqual(back(returned_at_s=(900, 950)), (Refused.TOO_OFTEN,))
        self.assertEqual(back(returned_at_s=(100, 950)), ())
        self.assertEqual(back(updated=True), (Refused.UPDATED,))

    def test_without_figures_nothing_is_permitted(self):
        self.assertEqual(resume(timing=Timing()), (Refused.TOO_OFTEN,))
        self.assertEqual(takeover(timing=Timing()), (Refused.PEER_PRESENT,))
        self.assertEqual(back(timing=Timing()), (Refused.NOT_STABLE, Refused.TOO_OFTEN))

    def test_what_belongs_to_a_unit_is_not_copied(self):
        settings = {"profile.frequency": 1, "network.address": "a", "serial_number": "b", "local_only": True, "rds.pi": 2}
        self.assertEqual(copyable(settings), {"profile.frequency": 1, "rds.pi": 2})


class TimingFileTest(unittest.TestCase):
    def read(self, document):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "timing.json"
            path.write_text(document if isinstance(document, str) else json.dumps(document), encoding="utf-8")
            with mock.patch.dict(os.environ, {"SYNWAVE_TIMING_FILE": str(path)}):
                return load()

    def test_the_private_file(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(load(), Timing())
        self.assertEqual(self.read({"max_resumes": 2, "holdover_fm_s": 900}), Timing(holdover_fm_s=900, max_resumes=2))
        for document in ("nothing", [], {"other": 1}, {"max_resumes": 1.5}, {"peer_lost_s": -1}, {"error_fm_hz": True}):
            with self.assertRaises(ValueError, msg=repr(document)):
                self.read(document)


if __name__ == "__main__":
    unittest.main()
