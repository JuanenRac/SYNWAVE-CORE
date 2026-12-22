# =============================================================================
# SYNWAVE - src/synwave_core/autonomy.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The two emissions that could start without a person, both off unless an administrator switches them on: resuming
after a power cut and the takeover of a standby unit. Here are only the reasons that refuse them, and what a standby
unit may copy from the principal one.

A host model: it never arms. An empty result means that nothing here refuses, and everything else still applies.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from enum import StrEnum

from synwave_core.reference import Holdover, ReferenceSource, arm_refusal

# At most this many resumes in this window; after that, silence and a warning.
MAX_RESUMES = 3
RESUME_WINDOW_S = 3600
# A principal unit returns only after being well and silent this long, and on its own only once in this window.
STABLE_RETURN_S = 30 * 60
RETURN_WINDOW_S = 24 * 3600
# A principal unit that does not answer for this long counts as gone.
PEER_LOST_S = 10
HEARTBEAT_S = 1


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


def _within(times: Iterable[float], now_s: float, window_s: float) -> int:
    # A time in the future means the clock moved back: it counts.
    return sum(1 for when in times if now_s - when < window_s)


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
                    now_s: float) -> tuple[Refused, ...]:
    """Why the unit stays silent after a power cut."""
    found = _common(enabled, local_only, latched_fault)
    if updated is not False:
        found.append(Refused.UPDATED)
    if arm_refusal(source, needs_reference=False, holdover=holdover, now_s=now_s, has_dab=has_dab) is not None:
        found.append(Refused.REFERENCE)
    if _within(resumed_at_s, now_s, RESUME_WINDOW_S) >= MAX_RESUMES:
        found.append(Refused.TOO_OFTEN)
    return tuple(found)


def takeover_refusals(*, enabled: bool | None, local_only: bool | None, latched_fault: bool | None,
                      peer_failed_and_silent: bool, peer_quiet_s: float | None, copy_current: bool | None,
                      source: ReferenceSource | None, has_dab: bool, holdover: Holdover, now_s: float,
                      lost_after_s: float = PEER_LOST_S) -> tuple[Refused, ...]:
    """Why a standby unit does not take over. `peer_quiet_s` is the time since the last heartbeat; None is never heard."""
    found = _common(enabled, local_only, latched_fault)
    if not peer_failed_and_silent and (peer_quiet_s is None or peer_quiet_s < lost_after_s):
        found.append(Refused.PEER_PRESENT)
    if copy_current is not True:
        found.append(Refused.STALE_COPY)
    if arm_refusal(source, needs_reference=False, holdover=holdover, now_s=now_s, has_dab=has_dab) is not None:
        found.append(Refused.REFERENCE)
    return tuple(found)


def return_refusals(*, local_only: bool | None, latched_fault: bool | None, updated: bool | None, stable_s: float | None,
                    returned_at_s: Iterable[float], now_s: float, stable_for_s: float = STABLE_RETURN_S) -> tuple[Refused, ...]:
    """Why the service does not go back on its own to the principal unit."""
    found = _common(True, local_only, latched_fault)
    if updated is not False:
        found.append(Refused.UPDATED)
    if stable_s is None or stable_s < stable_for_s:
        found.append(Refused.NOT_STABLE)
    if _within(returned_at_s, now_s, RETURN_WINDOW_S) >= 1:
        found.append(Refused.TOO_OFTEN)
    return tuple(found)
