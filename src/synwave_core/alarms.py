# =============================================================================
# SYNWAVE - src/synwave_core/alarms.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Alarms and the sequence of events. Acknowledging an alarm never clears it."""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum


class Severity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class Alarm:
    alarm_id: str
    code: str
    severity: Severity
    source: str
    latched: bool = False
    active: bool = True
    acknowledged_by: str | None = None

    def acknowledge(self, actor: str) -> Alarm:
        """Records who saw it; the condition stays."""
        if not actor:
            raise ValueError("an acknowledgement needs an actor")
        return replace(self, acknowledged_by=actor)

    def clear(self, *, condition_verified: bool, authorised: bool = False) -> Alarm:
        """Closes the alarm when the cause is verified gone; a latched one also needs an authorised procedure."""
        if not condition_verified or (self.latched and not authorised):
            return self
        return replace(self, active=False)


def events_missed(last_boot: str | None, last_sequence: int | None, boot_id: str, sequence: int) -> int | None:
    """How many events were lost before this one; None when only a full snapshot can tell (first contact or reboot)."""
    if last_sequence is None or last_boot != boot_id:
        return None
    return max(0, sequence - last_sequence - 1)
