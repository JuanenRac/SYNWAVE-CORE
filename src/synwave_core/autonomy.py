# =============================================================================
# SYNWAVE - src/synwave_core/autonomy.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The two emissions that could start without a person, both off unless an administrator switches them on: resuming
after a power cut and the takeover of a standby unit. Here are only the reasons that refuse them, and what a standby
unit may copy from the principal one.

The counts and times come from the installation (see `timing`); one that is missing refuses.

A host model: it never arms. An empty result means that nothing here refuses, and everything else still applies.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from enum import StrEnum

from synwave_core.reference import Holdover, ReferenceSource, arm_refusal
from synwave_core.timing import NO_TIMING, Timing

class Refused(StrEnum):
    NOT_ENABLED = "NOT_ENABLED"
    LOCAL_ONLY = "LOCAL_ONLY"
    UPDATED = "UPDATED"
    LATCHED_FAULT = "LATCHED_FAULT"
    REFERENCE = "REFERENCE"
    TOO_OFTEN = "TOO_OFTEN"
    PEER_PRESENT = "PEER_PRESENT"
    STALE_COPY = "STALE_COPY"
    NOT_STABLE = "NOT_STABLE"


# What belongs to each unit of a pair and is never copied to the other one.
NEVER_COPIED = frozenset({
    "network", "hostname", "serial_number", "unit_uuid", "model", "revisions", "certificates", "private_keys", "passwords", "calibration",
    "dac_module", "pa_settings", "pa_limits", "authorised_limits", "licences", "antenna_delay", "chain_delay", "local_only", "faults",
    "counters", "standby_option",
})


def copyable(settings: Mapping[str, object]) -> dict[str, object]:
    """The settings a standby unit may take: a setting is refused by the first part of its name."""
    return {name: value for name, value in settings.items() if name.split(".", 1)[0] not in NEVER_COPIED}


def _too_often(times: Iterable[float], now_s: float, window_s: float | None, at_most: int | None) -> bool:
    # A time in the future means the clock moved back: it counts. So does one that is not a number.
    return window_s is None or at_most is None or not math.isfinite(now_s) or sum(1 for when in times if not now_s - when >= window_s) >= at_most


def _common(enabled: bool | None, local_only: bool | None, latched_fault: bool | None) -> list[Refused]:
    found = []
    if enabled is not True:
        found.append(Refused.NOT_ENABLED)
    # A lock that cannot be read is taken as set.
    if local_only is not False:
        found.append(Refused.LOCAL_ONLY)
    if latched_fault is not False:
        found.append(Refused.LATCHED_FAULT)
    return found


def resume_refusals(*, enabled: bool | None, local_only: bool | None, latched_fault: bool | None, updated: bool | None,
                    source: ReferenceSource | None, has_dab: bool, holdover: Holdover, resumed_at_s: Iterable[float],
                    now_s: float, timing: Timing = NO_TIMING) -> tuple[Refused, ...]:
    """Why the unit stays silent after a power cut."""
    found = _common(enabled, local_only, latched_fault)
    if updated is not False:
        found.append(Refused.UPDATED)
    if arm_refusal(source, needs_reference=False, holdover=holdover, now_s=now_s, has_dab=has_dab, timing=timing) is not None:
        found.append(Refused.REFERENCE)
    if _too_often(resumed_at_s, now_s, timing.resume_window_s, timing.max_resumes):
        found.append(Refused.TOO_OFTEN)
    return tuple(found)


def takeover_refusals(*, enabled: bool | None, local_only: bool | None, latched_fault: bool | None,
                      peer_failed_and_silent: bool, peer_quiet_s: float | None, copy_current: bool | None,
                      source: ReferenceSource | None, has_dab: bool, holdover: Holdover, now_s: float,
                      timing: Timing = NO_TIMING) -> tuple[Refused, ...]:
    """Why a standby unit does not take over. `peer_quiet_s` is the time since the last heartbeat; None is never heard."""
    found = _common(enabled, local_only, latched_fault)
    lost = timing.peer_lost_s
    if not peer_failed_and_silent and (lost is None or peer_quiet_s is None or not lost <= peer_quiet_s < math.inf):
        found.append(Refused.PEER_PRESENT)
    if copy_current is not True:
        found.append(Refused.STALE_COPY)
    if arm_refusal(source, needs_reference=False, holdover=holdover, now_s=now_s, has_dab=has_dab, timing=timing) is not None:
        found.append(Refused.REFERENCE)
    return tuple(found)


def return_refusals(*, local_only: bool | None, latched_fault: bool | None, updated: bool | None, stable_s: float | None,
                    returned_at_s: Iterable[float], now_s: float, timing: Timing = NO_TIMING) -> tuple[Refused, ...]:
    """Why the service does not go back on its own to the principal unit."""
    found = _common(True, local_only, latched_fault)
    if updated is not False:
        found.append(Refused.UPDATED)
    if timing.stable_return_s is None or stable_s is None or not timing.stable_return_s <= stable_s < math.inf:
        found.append(Refused.NOT_STABLE)
    if _too_often(returned_at_s, now_s, timing.return_window_s, timing.max_returns):
        found.append(Refused.TOO_OFTEN)
    return tuple(found)
