# =============================================================================
# SYNWAVE - src/synwave_core/sfn.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What a site of a single frequency network needs before it is armed, and what stops it.

The frequency reference, the time reference and the arrival of time-stamped frames are three separate things: none of
them stands for another. These rules are a method of this project, not those of a broadcasting standard; the time
stamps they speak of are those of EDI (ETSI TS 102 693).

A host model. Nothing here arms, transmits or mutes: it only says what refuses and what has to stop. A lock that is not
known to be true is taken as not locked, and a figure that is not configured permits nothing (see `timing`).
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from synwave_core.reference import Holdover, stop_cause
from synwave_core.timing import NO_TIMING, Timing


class FrameArrival(StrEnum):
    ON_TIME = "ON_TIME"
    LATE = "LATE"
    TOO_EARLY = "TOO_EARLY"
    NO_TIMESTAMP = "NO_TIMESTAMP"
    MISSING = "MISSING"


class SfnCause(StrEnum):
    FREQUENCY_REFERENCE = "FREQUENCY_REFERENCE"
    TIME_REFERENCE = "TIME_REFERENCE"
    FRAMES_NOT_IN_TIME = "FRAMES_NOT_IN_TIME"
    HOLDOVER_LIMIT = "HOLDOVER_LIMIT"


@dataclass(frozen=True)
class FrameSync:
    """The run of frames that arrived in time. Anything else starts it again."""

    in_time: int = 0

    def observe(self, arrival: FrameArrival) -> FrameSync:
        return FrameSync(self.in_time + 1) if arrival is FrameArrival.ON_TIME else FrameSync()

    def synchronised(self, timing: Timing = NO_TIMING) -> bool:
        needed = timing.sfn_resync_frames
        return needed is not None and needed > 0 and self.in_time >= needed


def arm_refusals(*, frequency_locked: bool | None, time_locked: bool | None, frames: FrameSync,
                 timing: Timing = NO_TIMING) -> tuple[SfnCause, ...]:
    """Why the site may not be armed. Holdover is not enough to arm: both references have to be there."""
    found = []
    if frequency_locked is not True:
        found.append(SfnCause.FREQUENCY_REFERENCE)
    if time_locked is not True:
        found.append(SfnCause.TIME_REFERENCE)
    if not frames.synchronised(timing):
        found.append(SfnCause.FRAMES_NOT_IN_TIME)
    return tuple(found)


def stop_causes(*, frequency_locked: bool | None, time_locked: bool | None, holdover: Holdover, now_s: float,
                has_dab: bool, frequency_error_hz: float | None = None,
                timing: Timing = NO_TIMING) -> tuple[SfnCause, ...]:
    """Why an armed site has to stop. Without a reference it goes on only inside the holdover limits; a loss that was
    never counted leaves no time at all. A single late frame is not here: it silences its own place only."""
    if frequency_locked is True and time_locked is True:
        return ()
    if holdover.lost_at_s is not None and stop_cause(holdover, now_s, has_dab=has_dab,
                                                     frequency_error_hz=frequency_error_hz, timing=timing) is None:
        return ()
    if holdover.lost_at_s is not None:
        return (SfnCause.HOLDOVER_LIMIT,)
    missing = []
    if frequency_locked is not True:
        missing.append(SfnCause.FREQUENCY_REFERENCE)
    if time_locked is not True:
        missing.append(SfnCause.TIME_REFERENCE)
    return tuple(missing)
