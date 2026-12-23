# =============================================================================
# SYNWAVE - src/synwave_core/transmitter.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Operating states of the transmitter, the RF condition shown to people and the software transmit permission.

This is the software view. The hardware interlock has its own permission and the last word.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum


class TransmitterState(StrEnum):
    STOPPED = "STOPPED"
    VALIDATING = "VALIDATING"
    PREPARING = "PREPARING"
    READY_MUTED = "READY_MUTED"
    TX_ACTIVE = "TX_ACTIVE"
    STOPPING = "STOPPING"
    FAULT_MUTED = "FAULT_MUTED"
    RECOVERY_REQUIRED = "RECOVERY_REQUIRED"


class RfCondition(StrEnum):
    MUTED = "MUTED"
    ACTIVE = "ACTIVE"
    FAULT_MUTED = "FAULT-MUTED"
    UNKNOWN = "UNKNOWN"


_S = TransmitterState

TRANSMITTER_TRANSITIONS: dict[TransmitterState, frozenset[TransmitterState]] = {
    _S.STOPPED: frozenset({_S.VALIDATING, _S.FAULT_MUTED}),
    _S.VALIDATING: frozenset({_S.PREPARING, _S.STOPPED, _S.FAULT_MUTED}),
    _S.PREPARING: frozenset({_S.READY_MUTED, _S.STOPPED, _S.FAULT_MUTED}),
    _S.READY_MUTED: frozenset({_S.TX_ACTIVE, _S.STOPPING, _S.STOPPED, _S.FAULT_MUTED}),
    _S.TX_ACTIVE: frozenset({_S.STOPPING, _S.FAULT_MUTED}),
    _S.STOPPING: frozenset({_S.STOPPED, _S.FAULT_MUTED}),
    _S.FAULT_MUTED: frozenset({_S.RECOVERY_REQUIRED}),
    _S.RECOVERY_REQUIRED: frozenset({_S.VALIDATING, _S.STOPPED, _S.FAULT_MUTED}),
}


def can_move(current: TransmitterState, new: TransmitterState) -> bool:
    return new in TRANSMITTER_TRANSITIONS[current]


def state_after_restart(previous: TransmitterState | None) -> TransmitterState:
    """Nothing resumes by itself: a restart leaves the transmitter stopped, and a fault is still there."""
    if previous in (_S.FAULT_MUTED, _S.RECOVERY_REQUIRED):
        return _S.FAULT_MUTED
    return _S.STOPPED


def rf_condition(state: TransmitterState | None, mute_feedback: bool | None) -> RfCondition:
    """What to show, from the state and the physical mute feedback; a missing or contradicting reading is unknown."""
    if state is None or mute_feedback is None:
        return RfCondition.UNKNOWN
    if not mute_feedback:
        return RfCondition.ACTIVE if state is _S.TX_ACTIVE else RfCondition.UNKNOWN
    if state is _S.TX_ACTIVE:
        return RfCondition.UNKNOWN
    return RfCondition.FAULT_MUTED if state is _S.FAULT_MUTED else RfCondition.MUTED


def mute_confirmation(command_mute: bool | None, rf_permit: bool | None, rf_silent: bool | None) -> bool | None:
    """Whether a mute is confirmed by its three readings: the mute command held by the FPGA, the permit feedback of the
    inhibit circuit (True while it still permits RF) and the RF detector after the switch (True when it measures silence).

    True only when the three agree on silence; False when any reading that exists contradicts it (a mismatch); None when
    nothing contradicts it but a reading is missing.
    """
    readings = (command_mute, None if rf_permit is None else not rf_permit, rf_silent)
    if any(reading is not None and reading is not True for reading in readings):
        return False
    return True if all(reading is True for reading in readings) else None


class TxCondition(StrEnum):
    TX_REQUEST = "TX_REQUEST"
    SYSTEM_READY = "SYSTEM_READY"
    CONFIG_VALID = "CONFIG_VALID"
    # Every active channel is ready. It counts to arm and to start; it does not cut an emission that is on.
    SIGNAL_READY = "SIGNAL_READY"
    FPGA_READY = "FPGA_READY"
    DAC_READY = "DAC_READY"
    CLOCKS_VALID = "CLOCKS_VALID"
    # The reference is enough for the loaded profile (see reference.arm_refusal); it is not the lock of the clocks.
    REFERENCE_OK = "REFERENCE_OK"
    PA_READY = "PA_READY"
    COOLING_OK = "COOLING_OK"
    RF_PATH_VALID = "RF_PATH_VALID"
    WATCHDOG_OK = "WATCHDOG_OK"
    INTERLOCK_OK = "INTERLOCK_OK"
    NO_LATCHED_FAULT = "NO_LATCHED_FAULT"


def _finite(number: object) -> bool:
    """A real, finite number; a boolean, a missing value, NaN and infinity are not."""
    return isinstance(number, (int, float)) and not isinstance(number, bool) and math.isfinite(number)


@dataclass(frozen=True)
class Signal:
    """One condition as last read. The freshness limit comes from the installation; there is no default."""

    value: bool | None
    age_ms: int | None
    limit_ms: int

    def holds(self) -> bool:
        if self.value is not True or not _finite(self.age_ms) or not _finite(self.limit_ms):
            return False
        return 0 <= self.age_ms <= self.limit_ms


# Conditions that are asked for to arm and to start, and that do not stop an emission already on.
ONLY_TO_START = frozenset({TxCondition.SIGNAL_READY})


def tx_blockers(signals: Mapping[TxCondition, Signal], *, emitting: bool = False) -> tuple[TxCondition, ...]:
    """The conditions that are false, stale or missing. Only an empty result permits, as far as software can tell.

    While emitting, the conditions of `ONLY_TO_START` are not asked for.
    """
    asked = (c for c in TxCondition if not (emitting and c in ONLY_TO_START))
    return tuple(c for c in asked if c not in signals or not signals[c].holds())
