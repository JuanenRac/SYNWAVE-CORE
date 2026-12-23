# =============================================================================
# SYNWAVE - tests/test_responses.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from synwave_core.errors import ErrorCode  # noqa: E402
from synwave_core.responses import FROM_NATIVE, HTTP_STATUS, ApiCode, refusal_code, retryable  # noqa: E402
from synwave_core.transmitter import Signal, TxCondition, tx_blockers  # noqa: E402


class ResponsesTest(unittest.TestCase):
    def test_every_code_has_a_status_and_every_native_code_a_reading(self):
        self.assertEqual(set(HTTP_STATUS), set(ApiCode))
        self.assertEqual(set(FROM_NATIVE), set(ErrorCode))

    def test_the_list_agrees_with_the_codes_the_server_contract_answers(self):
        text = (ROOT / "openapi" / "synwave-server.yaml").read_text(encoding="utf-8")
        rows = re.findall(r"^ {8}([A-Z_]+): \{http: (\d{3}), retryable: (true|false)\}$", text, re.MULTILINE)
        self.assertGreater(len(rows), 10)
        for name, status, retry in rows:
            code = ApiCode(name)
            self.assertEqual((HTTP_STATUS[code], retryable(code)), (int(status), retry == "true"), name)

    def test_nothing_refuses_only_without_blockers_and_without_the_lock(self):
        self.assertIsNone(refusal_code((), False))
        self.assertEqual(refusal_code((), True), ApiCode.LOCAL_ONLY)
        self.assertEqual(refusal_code((), None), ApiCode.LOCAL_ONLY)

    def test_the_first_cause_of_the_list_names_the_refusal(self):
        C = TxCondition
        blockers = [C.PA_READY, C.REFERENCE_OK, C.CLOCKS_VALID, C.INTERLOCK_OK, C.NO_LATCHED_FAULT]
        self.assertEqual(refusal_code(blockers, True), ApiCode.FAULT_LATCHED)
        self.assertEqual(refusal_code(blockers[:-1], True), ApiCode.INTERLOCK_OPEN)
        self.assertEqual(refusal_code(blockers[:-2], True), ApiCode.LOCAL_ONLY)
        self.assertEqual(refusal_code(blockers[:-2], False), ApiCode.CLOCK_NOT_READY)
        self.assertEqual(refusal_code(blockers[:-3], False), ApiCode.REFERENCE_REQUIRED)
        self.assertEqual(refusal_code(blockers[:1], False), ApiCode.INVALID_STATE)


class SignalReadyTest(unittest.TestCase):
    def test_the_signal_blocks_to_start_and_does_not_cut_an_emission(self):
        signals = {c: Signal(True, 0, 100) for c in TxCondition}
        signals[TxCondition.SIGNAL_READY] = Signal(False, 0, 100)
        self.assertEqual(tx_blockers(signals), (TxCondition.SIGNAL_READY,))
        self.assertEqual(tx_blockers(signals, emitting=True), ())
        signals[TxCondition.INTERLOCK_OK] = Signal(False, 0, 100)
        self.assertEqual(tx_blockers(signals, emitting=True), (TxCondition.INTERLOCK_OK,))


if __name__ == "__main__":
    unittest.main()
