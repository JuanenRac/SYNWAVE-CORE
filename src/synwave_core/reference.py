# =============================================================================
# SYNWAVE - src/synwave_core/reference.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The external time reference: what needs one to arm, and how long emission may go on after it is lost.

A host model. Nothing here arms, transmits or mutes: it only says what refuses and what has to stop. The durations and
the frequency limits are defaults; an installation may configure them.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from enum import StrEnum

DAY_S = 86_400
# Time without a reference before emission stops, counted from the loss.
DEFAULT_HOLDOVER_S = {"fm": 30 * DAY_S, "dab": 7 * DAY_S}
# Largest frequency error accepted while there is no reference.
DEFAULT_ERROR_HZ = {"fm": 300.0, "dab": 10.0}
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
                         limits: dict[str, int] = DEFAULT_HOLDOVER_S) -> float | None:
    """Seconds left, never below zero; None while nothing was lost. A clock that cannot be trusted leaves none."""
    if holdover.lost_at_s is None:
        return None
    elapsed = now_s - holdover.lost_at_s
    if not _number(now_s) or not _number(holdover.lost_at_s) or elapsed < 0:
        return 0
    return max(0, limits["dab" if has_dab else "fm"] - elapsed)


def stop_cause(holdover: Holdover, now_s: float, *, has_dab: bool, frequency_error_hz: float | None = None,
               limits: dict[str, int] = DEFAULT_HOLDOVER_S, errors: dict[str, float] = DEFAULT_ERROR_HZ) -> StopCause | None:
    """HOLDOVER_LIMIT when the time is over or, without a reference, the measured error is past its limit.

    A profile with both FM and DAB follows the limits of DAB.
    """
    remaining = holdover_remaining_s(holdover, now_s, has_dab=has_dab, limits=limits)
    if remaining is None:
        return None
    error_over = frequency_error_hz is not None and (
        not _number(frequency_error_hz) or abs(frequency_error_hz) > errors["dab" if has_dab else "fm"])
    return StopCause.HOLDOVER_LIMIT if remaining <= 0 or error_over else None


def arm_refusal(source: ReferenceSource | None, *, needs_reference: bool, holdover: Holdover, now_s: float,
                has_dab: bool) -> StopCause | None:
    """Why the reference refuses to arm. A profile with DAB, or in a single frequency network, needs one now; FM does
    not, unless its period without a reference is over."""
    if needs_reference or has_dab:
        if source is None or source is ReferenceSource.NONE:
            return StopCause.REFERENCE_REQUIRED
        return None
    if source is None or source is ReferenceSource.NONE:
        return stop_cause(holdover, now_s, has_dab=False)
    return None


def needs_new_arming(armed_has_dab: bool, new_has_dab: bool) -> bool:
    """Going from FM alone to DAB has to stop and arm again, so that the reference is checked."""
    return new_has_dab and not armed_has_dab
