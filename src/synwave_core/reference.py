# =============================================================================
# SYNWAVE - src/synwave_core/reference.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The external time reference: what needs one to arm, and how long emission may go on after it is lost.

A host model. Nothing here arms, transmits or mutes: it only says what refuses and what has to stop. The durations and
the frequency limits come from the installation (see `timing`); without them nothing runs on without a reference.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from enum import StrEnum

from synwave_core.timing import NO_TIMING, Timing

ALARM_HOLDOVER_LIMIT = "CLOCK_HOLDOVER_LIMIT"


class ReferenceSource(StrEnum):
    GNSS = "GNSS"
    EXTERNAL_10MHZ = "EXTERNAL_10MHZ"
    EXTERNAL_1PPS = "EXTERNAL_1PPS"
    NONE = "NONE"


class StopCause(StrEnum):
    """Why something is refused or stopped. REFERENCE_REQUIRED is not an unlocked clock."""

    REFERENCE_REQUIRED = "REFERENCE_REQUIRED"
    HOLDOVER_LIMIT = "HOLDOVER_LIMIT"
    STANDBY_TAKEOVER = "STANDBY_TAKEOVER"
    STANDBY_RETURN = "STANDBY_RETURN"


def _number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


@dataclass(frozen=True)
class Holdover:
    """What has to outlive a restart: when the count without a reference started. None: there is a reference, or
    there never was one and none has been lost."""

    lost_at_s: float | None = None

    def lose(self, now_s: float) -> Holdover:
        """The first loss starts the count; a restart or a second loss does not move it."""
        return self if self.lost_at_s is not None else replace(self, lost_at_s=now_s)

    def recover(self) -> Holdover:
        return replace(self, lost_at_s=None)

    def renew(self, now_s: float, *, has_dab: bool, by_person: bool) -> Holdover:
        """FM only, by an order of a person: a new period starts. DAB waits for the reference."""
        if has_dab or not by_person or self.lost_at_s is None:
            return self
        return replace(self, lost_at_s=now_s)


def holdover_remaining_s(holdover: Holdover, now_s: float, *, has_dab: bool,
                         timing: Timing = NO_TIMING) -> float | None:
    """Seconds left, never below zero; None while nothing was lost. A clock that cannot be trusted, or a period that
    is not configured, leaves none."""
    if holdover.lost_at_s is None:
        return None
    elapsed = now_s - holdover.lost_at_s
    period = timing.holdover_s(has_dab)
    if period is None or not _number(now_s) or not _number(holdover.lost_at_s) or elapsed < 0:
        return 0
    return max(0, period - elapsed)


def stop_cause(holdover: Holdover, now_s: float, *, has_dab: bool, frequency_error_hz: float | None = None,
               timing: Timing = NO_TIMING) -> StopCause | None:
    """HOLDOVER_LIMIT when the time is over or, without a reference, the measured error is past its limit.

    A profile with both FM and DAB follows the limits of DAB.
    """
    remaining = holdover_remaining_s(holdover, now_s, has_dab=has_dab, timing=timing)
    if remaining is None:
        return None
    limit = timing.error_hz(has_dab)
    error_over = frequency_error_hz is not None and (
        limit is None or not _number(frequency_error_hz) or abs(frequency_error_hz) > limit)
    return StopCause.HOLDOVER_LIMIT if remaining <= 0 or error_over else None


def arm_refusal(source: ReferenceSource | None, *, needs_reference: bool, holdover: Holdover, now_s: float,
                has_dab: bool, timing: Timing = NO_TIMING) -> StopCause | None:
    """Why the reference refuses to arm. A profile with DAB, or in a single frequency network, needs one now; FM does
    not, unless its period without a reference is over."""
    if needs_reference or has_dab:
        if source is None or source is ReferenceSource.NONE:
            return StopCause.REFERENCE_REQUIRED
        return None
    if source is None or source is ReferenceSource.NONE:
        return stop_cause(holdover, now_s, has_dab=False, timing=timing)
    return None


def needs_new_arming(armed_has_dab: bool, new_has_dab: bool) -> bool:
    """Going from FM alone to DAB has to stop and arm again, so that the reference is checked."""
    return new_has_dab and not armed_has_dab
