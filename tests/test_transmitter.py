# =============================================================================
# SYNWAVE - tests/test_transmitter.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import unittest

from synwave_core.transmitter import (RfCondition, Signal, TransmitterState, TxCondition, can_move, rf_condition, state_after_restart,
                                      tx_blockers)

S = TransmitterState


class StateMachineTest(unittest.TestCase):
    def test_the_normal_path(self):
        path = (S.STOPPED, S.VALIDATING, S.PREPARING, S.READY_MUTED, S.TX_ACTIVE, S.STOPPING, S.STOPPED)
        for current, new in zip(path, path[1:]):
            self.assertTrue(can_move(current, new), (current, new))

    def test_only_ready_and_muted_reaches_transmission(self):
        self.assertEqual([s for s in S if can_move(s, S.TX_ACTIVE)], [S.READY_MUTED])

    def test_a_fault_is_reachable_from_everywhere_and_left_by_recovery_only(self):
        for state in S:
            if state is not S.FAULT_MUTED:
                self.assertTrue(can_move(state, S.FAULT_MUTED), state)
        self.assertEqual([s for s in S if can_move(S.FAULT_MUTED, s)], [S.RECOVERY_REQUIRED])

    def test_a_restart_never_resumes(self):
        for state in (None, *S):
            self.assertIn(state_after_restart(state), (S.STOPPED, S.FAULT_MUTED))
        self.assertEqual(state_after_restart(S.TX_ACTIVE), S.STOPPED)
        self.assertEqual(state_after_restart(S.RECOVERY_REQUIRED), S.FAULT_MUTED)


class RfConditionTest(unittest.TestCase):
    def test_the_condition_needs_the_feedback_to_agree(self):
        self.assertEqual(rf_condition(S.TX_ACTIVE, False), RfCondition.ACTIVE)
        self.assertEqual(rf_condition(S.TX_ACTIVE, True), RfCondition.UNKNOWN)
        self.assertEqual(rf_condition(S.READY_MUTED, True), RfCondition.MUTED)
        self.assertEqual(rf_condition(S.READY_MUTED, False), RfCondition.UNKNOWN)
        self.assertEqual(rf_condition(S.FAULT_MUTED, True), RfCondition.FAULT_MUTED)
        self.assertEqual(rf_condition(S.STOPPED, None), RfCondition.UNKNOWN)
        self.assertEqual(rf_condition(None, True), RfCondition.UNKNOWN)


class PermitTest(unittest.TestCase):
    def signals(self):
        return {condition: Signal(True, 10, 100) for condition in TxCondition}

    def test_all_fresh_and_true_permits(self):
        self.assertEqual(tx_blockers(self.signals()), ())

    def test_missing_false_old_or_unknown_blocks(self):
        for bad in (Signal(False, 10, 100), Signal(None, 10, 100), Signal(True, 101, 100), Signal(True, None, 100), Signal(True, -1, 100)):
            signals = self.signals()
            signals[TxCondition.INTERLOCK_OK] = bad
            self.assertEqual(tx_blockers(signals), (TxCondition.INTERLOCK_OK,), bad)
        self.assertEqual(tx_blockers({}), tuple(TxCondition))

if __name__ == "__main__":
    unittest.main()
