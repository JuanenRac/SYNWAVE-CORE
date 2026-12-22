# =============================================================================
# SYNWAVE - src/synwave_core/envelope.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Checks of the logical message envelope. Serialisation, transport and integrity algorithm are not decided."""
from __future__ import annotations

from .errors import ErrorCode
from .schema import errors as schema_errors
from .schema import load_schema


def check_envelope(envelope: object, *, major: int, boot_id: str, payload_length: int | None = None) -> ErrorCode | None:
    """None when the envelope can be processed, otherwise the code to answer with.

    An unknown major version is refused; a newer minor version is accepted and its unknown optional fields are ignored.
    """
    version = envelope.get("protocol_version") if isinstance(envelope, dict) else None
    declared = version.get("major") if isinstance(version, dict) else None
    if isinstance(declared, int) and not isinstance(declared, bool) and declared != major:
        return ErrorCode.BAD_VERSION
    if schema_errors(envelope, load_schema("envelope")):
        return ErrorCode.BAD_SCHEMA
    if envelope["boot_id"] != boot_id:
        return ErrorCode.STALE_CONTEXT
    if payload_length is not None and envelope["payload_length"] != payload_length:
        return ErrorCode.BAD_LENGTH
    return None
