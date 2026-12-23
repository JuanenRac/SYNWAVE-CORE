# =============================================================================
# SYNWAVE - src/synwave_core/responses.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The single list of the answers of the API, and how the codes of the lower layers read in it.

Draft. Nothing here arms or transmits; no component invents a list of its own.
"""
from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum

from .errors import ErrorCode
from .transmitter import TxCondition


class Outcome(StrEnum):
    """Whether an order gets in."""

    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    CONFLICT = "CONFLICT"


class OperationStatus(StrEnum):
    """How an accepted order goes. SUCCEEDED needs a readback; UNKNOWN is consulted, never repeated."""

    EXECUTING = "EXECUTING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class ApiCode(StrEnum):
    """Why not."""

    INVALID_SCHEMA = "INVALID_SCHEMA"
    UNAUTHENTICATED = "UNAUTHENTICATED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    LICENSE_DENIED = "LICENSE_DENIED"
    NOT_FOUND = "NOT_FOUND"
    STALE_REVISION = "STALE_REVISION"
    STALE_COMMAND = "STALE_COMMAND"
    ID_CONFLICT = "ID_CONFLICT"
    INVALID_STATE = "INVALID_STATE"
    EXPIRED = "EXPIRED"
    PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
    INCOMPATIBLE_HARDWARE = "INCOMPATIBLE_HARDWARE"
    MODE_NOT_SUPPORTED = "MODE_NOT_SUPPORTED"
    UNSUPPORTED_CAPABILITY = "UNSUPPORTED_CAPABILITY"
    RF_PLAN_CONFLICT = "RF_PLAN_CONFLICT"
    PA_ROUTE_UNAVAILABLE = "PA_ROUTE_UNAVAILABLE"
    CALIBRATION_INVALID = "CALIBRATION_INVALID"
    INTEGRITY_ERROR = "INTEGRITY_ERROR"
    INTERLOCK_OPEN = "INTERLOCK_OPEN"
    RF_CHAIN_OPEN = "RF_CHAIN_OPEN"
    CLOCK_NOT_READY = "CLOCK_NOT_READY"
    SYNC_NOT_READY = "SYNC_NOT_READY"
    REFERENCE_REQUIRED = "REFERENCE_REQUIRED"
    FAULT_LATCHED = "FAULT_LATCHED"
    LOCAL_ONLY = "LOCAL_ONLY"
    RATE_LIMITED = "RATE_LIMITED"
    RESOURCE_EXHAUSTED = "RESOURCE_EXHAUSTED"
    INTERNAL_FAULT = "INTERNAL_FAULT"
    BUSY = "BUSY"
    TIMEOUT = "TIMEOUT"


_A = ApiCode

HTTP_STATUS: dict[ApiCode, int] = {
    _A.INVALID_SCHEMA: 400, _A.UNAUTHENTICATED: 401, _A.PERMISSION_DENIED: 403, _A.LICENSE_DENIED: 403,
    _A.NOT_FOUND: 404,
    _A.STALE_REVISION: 409, _A.STALE_COMMAND: 409, _A.ID_CONFLICT: 409, _A.INVALID_STATE: 409, _A.EXPIRED: 409,
    _A.PAYLOAD_TOO_LARGE: 413,
    _A.INCOMPATIBLE_HARDWARE: 422, _A.MODE_NOT_SUPPORTED: 422, _A.UNSUPPORTED_CAPABILITY: 422, _A.RF_PLAN_CONFLICT: 422,
    _A.PA_ROUTE_UNAVAILABLE: 422, _A.CALIBRATION_INVALID: 422, _A.INTEGRITY_ERROR: 422,
    _A.INTERLOCK_OPEN: 423, _A.RF_CHAIN_OPEN: 423, _A.CLOCK_NOT_READY: 423, _A.SYNC_NOT_READY: 423,
    _A.REFERENCE_REQUIRED: 423, _A.FAULT_LATCHED: 423, _A.LOCAL_ONLY: 423,
    _A.RATE_LIMITED: 429, _A.RESOURCE_EXHAUSTED: 429,
    _A.INTERNAL_FAULT: 500, _A.BUSY: 503, _A.TIMEOUT: 503,
}


def retryable(code: ApiCode) -> bool:
    """Only what can pass by itself or by waiting."""
    return HTTP_STATUS[code] in (423, 429, 503)


FROM_NATIVE: dict[ErrorCode, ApiCode] = {
    ErrorCode.BAD_VERSION: _A.INCOMPATIBLE_HARDWARE,
    ErrorCode.BAD_LENGTH: _A.INTERNAL_FAULT,
    ErrorCode.BAD_CRC: _A.INTEGRITY_ERROR,
    ErrorCode.BAD_SCHEMA: _A.INVALID_SCHEMA,
    ErrorCode.OUT_OF_RANGE: _A.INVALID_SCHEMA,
    ErrorCode.STALE_CONTEXT: _A.STALE_REVISION,
    ErrorCode.TXN_CONFLICT: _A.ID_CONFLICT,
    ErrorCode.TXN_EXPIRED: _A.EXPIRED,
    ErrorCode.SUBSYSTEM_BUSY: _A.BUSY,
    ErrorCode.PREPARE_FAILED: _A.INCOMPATIBLE_HARDWARE,
    ErrorCode.COMMIT_FAILED: _A.INTERNAL_FAULT,
    ErrorCode.READBACK_MISMATCH: _A.INTEGRITY_ERROR,
    ErrorCode.CLOCK_UNLOCKED: _A.CLOCK_NOT_READY,
    ErrorCode.HW_PROFILE_MISMATCH: _A.INCOMPATIBLE_HARDWARE,
    ErrorCode.INTERLOCK_ACTIVE: _A.INTERLOCK_OPEN,
    ErrorCode.FAULT_LATCHED: _A.FAULT_LATCHED,
    ErrorCode.PERMISSION_DENIED: _A.PERMISSION_DENIED,
    ErrorCode.INTERNAL_ERROR: _A.INTERNAL_FAULT,
}


def refusal_code(blockers: Iterable[TxCondition], local_only: bool | None) -> ApiCode | None:
    """The code that names a refusal to arm or to start; None when nothing refuses.

    Every blocker is still reported; this only picks the first. A "local only" lock that cannot be read is taken as set.
    """
    held = set(blockers)
    order = (
        (TxCondition.NO_LATCHED_FAULT in held, _A.FAULT_LATCHED),
        (TxCondition.INTERLOCK_OK in held, _A.INTERLOCK_OPEN),
        (local_only is not False, _A.LOCAL_ONLY),
        (TxCondition.CLOCKS_VALID in held, _A.CLOCK_NOT_READY),
        (TxCondition.REFERENCE_OK in held, _A.REFERENCE_REQUIRED),
        (bool(held), _A.INVALID_STATE),
    )
    return next((code for applies, code in order if applies), None)


def responses() -> dict:
    """The lists as plain data, for consumers in other languages."""
    return {
        "outcomes": [outcome.value for outcome in Outcome],
        "operation_statuses": [status.value for status in OperationStatus],
        "api_errors": {code.value: {"http": HTTP_STATUS[code], "retryable": retryable(code)} for code in ApiCode},
        "from_native": {native.value: code.value for native, code in FROM_NATIVE.items()},
    }
