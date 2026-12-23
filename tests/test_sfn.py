# =============================================================================
# SYNWAVE - tests/test_sfn.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import random
import tempfile
import unittest
from pathlib import Path

from synwave_core.reference import Holdover
from synwave_core.sfn import FrameArrival, FrameSync, SfnCause, arm_refusals, stop_causes
from synwave_core.timing import Timing, load

# Invented for the tests; they describe no unit.
T = Timing(holdover_fm_s=900, holdover_dab_s=200, error_fm_hz=7.0, error_dab_hz=3.0, sfn_resync_frames=5)


def synced(count=5):
    frames = FrameSync()
    for _ in range(count):
        frames = frames.observe(FrameArrival.ON_TIME)
    return frames


class ArmTest(unittest.TestCase):
    def test_both_references_and_a_run_of_frames_in_time_are_needed(self):
        self.assertEqual(arm_refusals(frequency_locked=True, time_locked=True, frames=synced(), timing=T), ())
        self.assertEqual(arm_refusals(frequency_locked=True, time_locked=None, frames=synced(), timing=T), (SfnCause.TIME_REFERENCE,))
        self.assertEqual(arm_refusals(frequency_locked=False, time_locked=True, frames=synced(4), timing=T),
                         (SfnCause.FREQUENCY_REFERENCE, SfnCause.FRAMES_NOT_IN_TIME))

    def test_without_its_figure_nothing_is_synchronised(self):
        self.assertFalse(synced(10_000).synchronised())
        self.assertFalse(synced(1).synchronised(Timing(sfn_resync_frames=0)))

    def test_anything_but_a_frame_in_time_starts_the_run_again(self):
        for arrival in FrameArrival:
            after = synced().observe(arrival)
            self.assertEqual(after.synchronised(T), arrival is FrameArrival.ON_TIME, arrival)

    def test_a_run_from_a_fixed_seed(self):
        dice = random.Random(1234)
        frames = FrameSync()
        run = 0
        for _ in range(2000):
            arrival = dice.choices(list(FrameArrival), weights=(20, 1, 1, 1, 1))[0]
            frames = frames.observe(arrival)
            run = run + 1 if arrival is FrameArrival.ON_TIME else 0
            self.assertEqual(frames.synchronised(T), run >= 5)


class StopTest(unittest.TestCase):
    def stop(self, holdover, now, *, frequency=False, time=False, timing=T, error=None):
        return stop_causes(frequency_locked=frequency, time_locked=time, holdover=holdover, now_s=now, has_dab=True,
                           frequency_error_hz=error, timing=timing)

    def test_the_holdover_limit_stops_the_site(self):
        lost = Holdover().lose(100)
        self.assertEqual(self.stop(lost, 299), ())
        self.assertEqual(self.stop(lost, 300), (SfnCause.HOLDOVER_LIMIT,))
        self.assertEqual(self.stop(lost, 101, error=3.1), (SfnCause.HOLDOVER_LIMIT,))
        self.assertEqual(self.stop(lost, 101, timing=Timing()), (SfnCause.HOLDOVER_LIMIT,))
        self.assertEqual(self.stop(lost, 5000, frequency=True, time=True), ())

    def test_a_loss_that_was_never_counted_leaves_no_time(self):
        self.assertEqual(self.stop(Holdover(), 0, frequency=True), (SfnCause.TIME_REFERENCE,))
        self.assertEqual(self.stop(Holdover(), 0, time=None, frequency=None),
                         (SfnCause.FREQUENCY_REFERENCE, SfnCause.TIME_REFERENCE))


class TimingFileTest(unittest.TestCase):
    def test_the_frame_count_is_a_whole_number(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "timing.json"
            file.write_text(json.dumps({"sfn_resync_frames": 3}), encoding="utf-8")
            self.assertEqual(load(file).sfn_resync_frames, 3)
            file.write_text(json.dumps({"sfn_resync_frames": 2.5}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load(file)


if __name__ == "__main__":
    unittest.main()
