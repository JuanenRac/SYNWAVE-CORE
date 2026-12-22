# =============================================================================
# SYNWAVE - src/synwave_core/canonical.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The canonical states of the transmitter and how the operating states of `transmitter` read in them.

Added next to `TransmitterState`: no value on the wire changes. Nothing here arms or transmits.
"""
from __future__ import annotations

from enum import StrEnum

from synwave_core.transmitter import TransmitterState


class CanonicalState(StrEnum):
    BOOT_SAFE = "BOOT_SAFE"
    DISCOVERY = "DISCOVERY"
    SELF_TEST = "SELF_TEST"
    DISARMED_READY = "DISARMED_READY"
    CONFIG_STAGING = "CONFIG_STAGING"
    CONFIG_VALIDATING = "CONFIG_VALIDATING"
    CONFIG_PREPARING = "CONFIG_PREPARING"
    CONFIG_COMMITTING = "CONFIG_COMMITTING"
    ARM_PENDING = "ARM_PENDING"
    ARMED_MUTED = "ARMED_MUTED"
    TX_ACTIVE = "TX_ACTIVE"
    FAULT_LATCHED = "FAULT_LATCHED"
    RECOVERY_CHECK = "RECOVERY_CHECK"


_C = CanonicalState
_T = TransmitterState

# One operating state can stand for several canonical ones; the reader that needs one of them must know more.
# STOPPING is not a canonical state: it is the reason shown while TX_ACTIVE is being muted and stopped.
EQUIVALENTS: dict[TransmitterState, frozenset[CanonicalState]] = {
    _T.STOPPED: frozenset({_C.BOOT_SAFE, _C.DISCOVERY, _C.SELF_TEST, _C.DISARMED_READY}),
    _T.VALIDATING: frozenset({_C.CONFIG_STAGING, _C.CONFIG_VALIDATING}),
    _T.PREPARING: frozenset({_C.CONFIG_PREPARING, _C.CONFIG_COMMITTING}),
    _T.READY_MUTED: frozenset({_C.DISARMED_READY, _C.ARM_PENDING, _C.ARMED_MUTED}),
    _T.TX_ACTIVE: frozenset({_C.TX_ACTIVE}),
    _T.STOPPING: frozenset({_C.TX_ACTIVE}),
    _T.FAULT_MUTED: frozenset({_C.FAULT_LATCHED}),
    _T.RECOVERY_REQUIRED: frozenset({_C.RECOVERY_CHECK}),
}

ARMED = frozenset({_C.ARMED_MUTED, _C.TX_ACTIVE})


def rf_allowed(state: CanonicalState) -> bool:
    """Only TX_ACTIVE may radiate, and the hardware interlock still has the last word."""
    return state is _C.TX_ACTIVE


def mute_expected(state: CanonicalState) -> bool:
    return not rf_allowed(state)


def state_after_restart(previous: CanonicalState | None) -> CanonicalState:
    """A reset, a watchdog or a lost link never comes back armed; a latched fault is still there."""
    if previous in (_C.FAULT_LATCHED, _C.RECOVERY_CHECK):
        return _C.FAULT_LATCHED
    return _C.BOOT_SAFE
