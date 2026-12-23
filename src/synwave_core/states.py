# =============================================================================
# SYNWAVE - src/synwave_core/states.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Telemetry quality, subsystem health, configuration transaction states and roles."""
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


class Health(StrEnum):
    """Normalised state of a subsystem."""

    UNKNOWN = "UNKNOWN"
    STARTING = "STARTING"
    ONLINE = "ONLINE"
    DEGRADED = "DEGRADED"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"
    MAINTENANCE = "MAINTENANCE"
    OFFLINE = "OFFLINE"


class ConfigState(StrEnum):
    CREATED = "CREATED"
    STAGED = "STAGED"
    VALIDATED = "VALIDATED"
    PREPARED = "PREPARED"
    COMMITTED = "COMMITTED"
    COMPLETE = "COMPLETE"
    REJECTED = "REJECTED"
    ABORTED = "ABORTED"
    EXPIRED = "EXPIRED"
    ROLLBACK_REQUIRED = "ROLLBACK_REQUIRED"


class Role(StrEnum):
    VIEWER = "viewer"
    OPERATOR = "operator"
    ENGINEER = "engineer"
    ADMINISTRATOR = "administrator"
    SERVICE = "service"
    AUDITOR = "auditor"


_ENDED_BEFORE_COMMIT = {ConfigState.REJECTED, ConfigState.ABORTED, ConfigState.EXPIRED}

CONFIG_TRANSITIONS: dict[ConfigState, frozenset[ConfigState]] = {
    ConfigState.CREATED: frozenset({ConfigState.STAGED} | _ENDED_BEFORE_COMMIT),
    ConfigState.STAGED: frozenset({ConfigState.VALIDATED} | _ENDED_BEFORE_COMMIT),
    ConfigState.VALIDATED: frozenset({ConfigState.PREPARED} | _ENDED_BEFORE_COMMIT),
    # A commit that applied only part of the change cannot just be rejected.
    ConfigState.PREPARED: frozenset({ConfigState.COMMITTED, ConfigState.ROLLBACK_REQUIRED} | _ENDED_BEFORE_COMMIT),
    ConfigState.COMMITTED: frozenset({ConfigState.COMPLETE, ConfigState.ROLLBACK_REQUIRED}),
}


def can_move(current: ConfigState, new: ConfigState) -> bool:
    """True when a configuration transaction may go from `current` to `new`; a finished transaction never moves."""
    return new in CONFIG_TRANSITIONS.get(current, frozenset())


def quality_at(age_ms: int | None, limit_ms: int, reported: Quality = Quality.VALID) -> Quality:
    """The quality of a reading now: missing is unavailable, older than the limit is stale, never assumed good."""
    if age_ms is None or age_ms < 0:
        return Quality.UNAVAILABLE
    if reported is Quality.VALID and age_ms > limit_ms:
        return Quality.STALE
    return reported


def health_at(age_ms: int | None, limit_ms: int, reported: Health) -> Health:
    """The state of a subsystem now: without fresh telemetry it is unknown, whatever it said last."""
    if age_ms is None or age_ms < 0 or age_ms > limit_ms:
        return Health.UNKNOWN
    return reported
