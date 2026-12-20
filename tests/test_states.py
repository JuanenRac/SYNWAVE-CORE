# =============================================================================
# SYNWAVE - tests/test_states.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import unittest

from synwave_core.states import ConfigState, Health, Quality, can_move, health_at, quality_at


class StatesTest(unittest.TestCase):
    def test_missing_and_old_readings_are_never_good(self):
        self.assertEqual(quality_at(None, 100), Quality.UNAVAILABLE)
        self.assertEqual(quality_at(-1, 100), Quality.UNAVAILABLE)
        self.assertEqual(quality_at(101, 100), Quality.STALE)
        self.assertEqual(quality_at(100, 100), Quality.VALID)
        self.assertEqual(quality_at(1, 100, Quality.SENSOR_FAULT), Quality.SENSOR_FAULT)

    def test_a_silent_subsystem_is_unknown(self):
        self.assertEqual(health_at(None, 100, Health.ONLINE), Health.UNKNOWN)
        self.assertEqual(health_at(101, 100, Health.ONLINE), Health.UNKNOWN)
        self.assertEqual(health_at(100, 100, Health.ONLINE), Health.ONLINE)

    def test_commit_needs_validation_and_preparation(self):
        self.assertFalse(can_move(ConfigState.STAGED, ConfigState.COMMITTED))
        self.assertFalse(can_move(ConfigState.VALIDATED, ConfigState.COMMITTED))
        self.assertTrue(can_move(ConfigState.PREPARED, ConfigState.COMMITTED))
        self.assertFalse(can_move(ConfigState.COMMITTED, ConfigState.ABORTED))

    def test_finished_transactions_never_move(self):
        for state in (ConfigState.COMPLETE, ConfigState.REJECTED, ConfigState.ABORTED, ConfigState.EXPIRED, ConfigState.ROLLBACK_REQUIRED):
            self.assertFalse(any(can_move(state, new) for new in ConfigState), state)

if __name__ == "__main__":
    unittest.main()
