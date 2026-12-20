# =============================================================================
# SYNWAVE - tests/test_transactions.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import unittest

from synwave_core.errors import ErrorCode
from synwave_core.states import ConfigState
from synwave_core.transactions import CommitGuard, Transaction, TransactionError, TransactionLog, commit_blockers, readback


def prepared(**changes) -> Transaction:
    values = {"txn_id": "t-1", "boot_id": "boot-a", "base_generation": 3, "target_generation": 4, "payload_digest": "d1",
              "state": ConfigState.PREPARED}
    return Transaction(**{**values, **changes})


GOOD = {"boot_id": "boot-a", "active_generation": 3, "staged_digest": "d1", "expired": False, "mute_confirmed": True, "disarmed": True,
        "hardware_compatible": True, "latched_fault": False}


class CommitTest(unittest.TestCase):
    def test_every_guard_holding_allows_the_commit(self):
        self.assertEqual(commit_blockers(prepared(), **GOOD), ())

    def test_each_wrong_value_blocks_on_its_own_guard(self):
        cases = {"boot_id": ("boot-b", CommitGuard.SAME_BOOT), "active_generation": (4, CommitGuard.BASE_GENERATION),
                 "staged_digest": ("d2", CommitGuard.SAME_DIGEST), "expired": (True, CommitGuard.NOT_EXPIRED),
                 "mute_confirmed": (False, CommitGuard.MUTE_CONFIRMED), "disarmed": (False, CommitGuard.DISARMED),
                 "hardware_compatible": (False, CommitGuard.HARDWARE_COMPATIBLE), "latched_fault": (True, CommitGuard.NO_LATCHED_FAULT)}
        for key, (value, guard) in cases.items():
            self.assertEqual(commit_blockers(prepared(), **{**GOOD, key: value}), (guard,), key)

    def test_an_unknown_reading_blocks(self):
        for key in ("expired", "mute_confirmed", "disarmed", "hardware_compatible", "latched_fault", "staged_digest"):
            self.assertTrue(commit_blockers(prepared(), **{**GOOD, key: None}), key)

    def test_state_and_target_generation_are_guards_too(self):
        self.assertIn(CommitGuard.VALIDATED_AND_PREPARED, commit_blockers(prepared(state=ConfigState.VALIDATED), **GOOD))
        self.assertIn(CommitGuard.TARGET_GENERATION, commit_blockers(prepared(target_generation=5), **GOOD))

    def test_only_a_matching_readback_completes(self):
        committed = prepared().move(ConfigState.COMMITTED)
        self.assertEqual(readback(committed, "d1", 4).state, ConfigState.COMPLETE)
        for digest, generation in (("d2", 4), ("d1", 3), (None, None)):
            self.assertEqual(readback(committed, digest, generation).state, ConfigState.ROLLBACK_REQUIRED)
        with self.assertRaises(TransactionError):
            readback(prepared(), "d1", 4)

    def test_an_illegal_move_raises(self):
        with self.assertRaises(TransactionError):
            prepared(state=ConfigState.CREATED).move(ConfigState.COMMITTED)


class LogTest(unittest.TestCase):
    def test_a_repeat_returns_the_known_result(self):
        log = TransactionLog("boot-a")
        first, new = log.submit(prepared(state=ConfigState.CREATED))
        self.assertTrue(new)
        log.record(first.move(ConfigState.STAGED))
        again, new = log.submit(prepared(state=ConfigState.CREATED))
        self.assertFalse(new)
        self.assertEqual(again.state, ConfigState.STAGED)

    def test_another_payload_or_boot_is_refused(self):
        log = TransactionLog("boot-a")
        log.submit(prepared())
        for txn, code in ((prepared(payload_digest="d2"), ErrorCode.TXN_CONFLICT), (prepared(boot_id="boot-b"), ErrorCode.STALE_CONTEXT)):
            with self.assertRaises(TransactionError) as raised:
                log.submit(txn)
            self.assertEqual(raised.exception.code, code)
        with self.assertRaises(TransactionError):
            log.record(prepared(txn_id="unknown"))

    def test_the_record_only_takes_the_next_state(self):
        log = TransactionLog("boot-a")
        first, _ = log.submit(prepared(state=ConfigState.STAGED))
        log.record(first)
        with self.assertRaises(TransactionError):
            log.record(prepared(state=ConfigState.COMMITTED))
        with self.assertRaises(TransactionError):
            log.record(prepared(state=ConfigState.VALIDATED, base_generation=9))
        dropped = log.interrupt()[0]
        with self.assertRaises(TransactionError):
            log.record(prepared(state=ConfigState.VALIDATED))
        self.assertEqual(log.submit(first)[0], dropped)

    def test_an_interruption_discards_only_what_is_not_committed(self):
        log = TransactionLog("boot-a")
        log.submit(prepared(txn_id="staged", state=ConfigState.STAGED))
        log.submit(prepared(txn_id="done", state=ConfigState.COMMITTED))
        self.assertEqual([(t.txn_id, t.state) for t in log.interrupt()], [("staged", ConfigState.ABORTED)])
        self.assertEqual(log.submit(prepared(txn_id="done"))[0].state, ConfigState.COMMITTED)

if __name__ == "__main__":
    unittest.main()
