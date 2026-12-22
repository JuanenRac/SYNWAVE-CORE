# =============================================================================
# SYNWAVE - tests/test_mute_confirmation.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import unittest
from itertools import product

from synwave_core.model import model
from synwave_core.transmitter import mute_confirmation


class MuteConfirmationTest(unittest.TestCase):
    def test_only_three_agreeing_readings_confirm(self):
        values = (True, False, None)
        confirmed = [case for case in product(values, repeat=3) if mute_confirmation(*case) is True]
        self.assertEqual(confirmed, [(True, False, True)])

    def test_each_contrary_reading_is_a_mismatch(self):
        for case in ((False, False, True), (True, True, True), (True, False, False)):
            self.assertIs(mute_confirmation(*case), False, case)
        # A contrary reading counts even when another is missing.
        self.assertIs(mute_confirmation(None, True, None), False)

    def test_a_missing_reading_never_confirms(self):
        for case in ((None, False, True), (True, None, True), (True, False, None), (None, None, None)):
            self.assertIsNone(mute_confirmation(*case), case)

    def test_the_model_lists_every_combination(self):
        cases = model()["mute_confirmation"]
        self.assertEqual(len(cases), 27)
        for case in cases:
            self.assertIs(mute_confirmation(case["command_mute"], case["rf_permit"], case["rf_silent"]), case["confirmed"])


if __name__ == "__main__":
    unittest.main()
