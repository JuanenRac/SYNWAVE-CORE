# =============================================================================
# SYNWAVE - tests/test_canonical.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import unittest
from pathlib import Path

from synwave_core import canonical
from synwave_core.canonical import CanonicalState
from synwave_core.transmitter import TransmitterState

VECTORS = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "conformance" / "canonical-states.json")
                     .read_text(encoding="utf-8"))


class CanonicalStatesTest(unittest.TestCase):
    def test_the_document_and_the_code_agree(self):
        self.assertEqual(VECTORS["states"], [state.value for state in CanonicalState])
        self.assertEqual(VECTORS["rf_allowed"], [s.value for s in CanonicalState if canonical.rf_allowed(s)])
        self.assertEqual(set(VECTORS["armed"]), {s.value for s in canonical.ARMED})
        self.assertEqual({k: set(v) for k, v in VECTORS["transmitter_equivalents"].items()},
                         {k.value: {s.value for s in v} for k, v in canonical.EQUIVALENTS.items()})

    def test_every_operating_state_has_an_equivalent(self):
        self.assertEqual(set(canonical.EQUIVALENTS), set(TransmitterState))
        reached = set().union(*canonical.EQUIVALENTS.values())
        self.assertEqual(reached, set(CanonicalState))

    def test_only_transmission_may_radiate(self):
        for state in CanonicalState:
            self.assertEqual(canonical.mute_expected(state), state is not CanonicalState.TX_ACTIVE)

    def test_a_restart_never_comes_back_armed_and_keeps_a_fault(self):
        for previous in (None, *CanonicalState):
            after = canonical.state_after_restart(previous)
            self.assertNotIn(after, canonical.ARMED)
            faulted = previous in (CanonicalState.FAULT_LATCHED, CanonicalState.RECOVERY_CHECK)
            self.assertIs(after, CanonicalState.FAULT_LATCHED if faulted else CanonicalState.BOOT_SAFE)


if __name__ == "__main__":
    unittest.main()
