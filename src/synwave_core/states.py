# =============================================================================
# SYNWAVE - src/synwave_core/states.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D)
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Telemetry quality, configuration transaction states and roles."""
from __future__ import annotations

from enum import StrEnum


class Quality(StrEnum):
    VALID = "VALID"
    STALE = "STALE"
    INVALID = "INVALID"
    UNAVAILABLE = "UNAVAILABLE"
    SENSOR_FAULT = "SENSOR_FAULT"
    OUT_OF_RANGE = "OUT_OF_RANGE"
    SATURATED = "SATURATED"


class ConfigState(StrEnum):
    CREATED = "CREATED"
    STAGED = "STAGED"
    VALIDATED = "VALIDATED"
    COMMIT_REQUESTED = "COMMIT_REQUESTED"
    COMMITTED = "COMMITTED"
    REJECTED = "REJECTED"
    ABORTED = "ABORTED"


class Role(StrEnum):
    VIEWER = "viewer"
    OPERATOR = "operator"
    ENGINEER = "engineer"
    ADMINISTRATOR = "administrator"
    SERVICE = "service"


_NEXT = {
    ConfigState.CREATED: {ConfigState.STAGED, ConfigState.ABORTED},
    ConfigState.STAGED: {ConfigState.VALIDATED, ConfigState.REJECTED, ConfigState.ABORTED},
    ConfigState.VALIDATED: {ConfigState.COMMIT_REQUESTED, ConfigState.ABORTED},
    ConfigState.COMMIT_REQUESTED: {ConfigState.COMMITTED, ConfigState.REJECTED},
}


def can_move(current: ConfigState, new: ConfigState) -> bool:
    """True when a configuration transaction may go from `current` to `new`; a finished transaction never moves."""
    return new in _NEXT.get(current, set())


def quality_at(age_ms: int | None, limit_ms: int, reported: Quality = Quality.VALID) -> Quality:
    """The quality of a reading now: missing is unavailable, older than the limit is stale, never assumed good."""
    if age_ms is None or age_ms < 0:
        return Quality.UNAVAILABLE
    if reported is Quality.VALID and age_ms > limit_ms:
        return Quality.STALE
    return reported
