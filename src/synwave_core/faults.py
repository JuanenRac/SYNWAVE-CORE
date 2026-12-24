# =============================================================================
# SYNWAVE - src/synwave_core/faults.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The numbered catalog of faults (schemas/catalog/faults.json) and what each one does to the state.

The `code` is the one an alarm carries. A fault never arms and never starts emission; the hardware protection is
independent. schemas/catalog/state-cases.json holds cases every implementation must reproduce.
"""
from __future__ import annotations

import json
from collections.abc import Iterable
from functools import lru_cache

from .canonical import CanonicalState
from .schema import SCHEMAS

_C = CanonicalState
_ARMING_OR_ARMED = frozenset({_C.ARM_PENDING, _C.ARMED_MUTED, _C.TX_ACTIVE})


@lru_cache(maxsize=None)
def load_faults() -> dict:
    return json.loads((SCHEMAS / "catalog" / "faults.json").read_text(encoding="utf-8"))


def by_code() -> dict[str, dict]:
    return {fault["code"]: fault for fault in load_faults()["faults"]}


def by_number() -> dict[int, dict]:
    return {fault["number"]: fault for fault in load_faults()["faults"]}


def fault_name(code: str, language: str = "en") -> str:
    return by_code()[code]["names"][language]


def state_after_fault(current: CanonicalState, code: str) -> CanonicalState:
    """The state once the fault has acted. An unknown code raises KeyError."""
    fault = by_code()[code]
    effect = fault.get("by_state", {}).get(current.value, fault["effect"])
    if effect == "trip":
        return _C.FAULT_LATCHED
    if effect == "disarm" and current in _ARMING_OR_ARMED:
        return _C.DISARMED_READY
    if effect == "refuse_arm" and current is _C.ARM_PENDING:
        return _C.DISARMED_READY
    return current


def arm_blockers(active: Iterable[str]) -> tuple[str, ...]:
    """The active faults that do not let the transmitter be armed, by number. An unknown code blocks too."""
    known = by_code()
    blocking = {code for code in active
                if code not in known or known[code]["latched"] or known[code]["effect"] in ("trip", "disarm", "refuse_arm")}
    return tuple(sorted(blocking, key=lambda code: (known[code]["number"] if code in known else 0, code)))
