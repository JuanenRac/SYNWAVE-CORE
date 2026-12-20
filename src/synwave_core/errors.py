# =============================================================================
# SYNWAVE - src/synwave_core/errors.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Error codes of the software contract."""
from __future__ import annotations

from enum import StrEnum


class ErrorCode(StrEnum):
    BAD_VERSION = "BAD_VERSION"
    BAD_LENGTH = "BAD_LENGTH"
    BAD_CRC = "BAD_CRC"
    BAD_SCHEMA = "BAD_SCHEMA"
    OUT_OF_RANGE = "OUT_OF_RANGE"
    STALE_CONTEXT = "STALE_CONTEXT"
    TXN_CONFLICT = "TXN_CONFLICT"
    TXN_EXPIRED = "TXN_EXPIRED"
    SUBSYSTEM_BUSY = "SUBSYSTEM_BUSY"
    PREPARE_FAILED = "PREPARE_FAILED"
    COMMIT_FAILED = "COMMIT_FAILED"
    READBACK_MISMATCH = "READBACK_MISMATCH"
    CLOCK_UNLOCKED = "CLOCK_UNLOCKED"
    HW_PROFILE_MISMATCH = "HW_PROFILE_MISMATCH"
    INTERLOCK_ACTIVE = "INTERLOCK_ACTIVE"
    FAULT_LATCHED = "FAULT_LATCHED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
