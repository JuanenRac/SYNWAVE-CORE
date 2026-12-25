# =============================================================================
# SYNWAVE - src/synwave_core/frame.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The frame between the compute module and the FPGA (schemas/catalog/frame.json): format only.

A header of 40 bytes, a payload of 0 to 4096 bytes in words of 4 and a final CRC-32C, all integers little-endian.
schemas/catalog/frame-cases.json holds the frames every implementation must accept or refuse in the same way. Order,
duplicates, sessions and the heartbeat belong to the two ends, not to this module. Nothing here sends anything, and no
implementation has run on hardware. A CRC detects errors; it does not authenticate.
"""
from __future__ import annotations

import json
import struct
from functools import lru_cache

from .schema import SCHEMAS

_HEADER = struct.Struct("<4sHHHHIIIQII")


@lru_cache(maxsize=None)
def load_frame() -> dict:
    return json.loads((SCHEMAS / "catalog" / "frame.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def messages() -> dict[int, dict]:
    return {message["id"]: message for message in load_frame()["messages"]}


@lru_cache(maxsize=None)
def _table() -> tuple[int, ...]:
    polynomial = load_frame()["crc32c_reflected_polynomial"]
    table = []
    for value in range(256):
        for _ in range(8):
            value = (value >> 1) ^ (polynomial if value & 1 else 0)
        table.append(value)
    return tuple(table)


def crc32c(data: bytes) -> int:
    """CRC-32C (Castagnoli): initial value and final XOR 0xFFFFFFFF."""
    table, crc = _table(), 0xFFFFFFFF
    for byte in data:
        crc = (crc >> 8) ^ table[(crc ^ byte) & 0xFF]
    return crc ^ 0xFFFFFFFF


class FrameError(Exception):
    """`answerable`: both CRCs are right, so a NACK can be sent; otherwise the frame is dropped and counted."""

    def __init__(self, result: str, answerable: bool = False):
        super().__init__(result)
        self.result, self.answerable = result, answerable


def pack_raw(message_type: int, payload: bytes = b"", sequence: int = 0, transaction_id: int = 0, boot_id: int = 0,
             config_generation: int = 0, flags: int = 0, major: int | None = None, minor: int | None = None) -> bytes:
    """A frame with right CRCs and no other check, for tests of the refusals."""
    data = load_frame()
    fields = (data["magic"].encode("ascii"), data["protocol_major"] if major is None else major,
              data["protocol_minor"] if minor is None else minor, message_type, flags, len(payload), sequence,
              transaction_id, boot_id, config_generation)
    header = _HEADER.pack(*fields, crc32c(_HEADER.pack(*fields, 0)))
    return header + payload + struct.pack("<I", crc32c(header + payload))


def _check(message_type: int, flags: int, length: int) -> None:
    rule = messages().get(message_type)
    if rule is None:
        raise FrameError("BAD_TYPE", True)
    if flags & ~sum(load_frame()["flags"].values()):
        raise FrameError("BAD_SCHEMA", True)
    size = rule["payload_bytes"]
    if length % 4 or (length < size if rule.get("data_follows") else length != size):
        raise FrameError("BAD_LENGTH", True)


def encode(message_type: int, payload: bytes = b"", **fields: int) -> bytes:
    if len(payload) > load_frame()["max_payload_bytes"]:
        raise FrameError("BAD_LENGTH")
    _check(message_type, fields.get("flags", 0), len(payload))
    try:
        return pack_raw(message_type, payload, **fields)
    except struct.error:
        # A number that does not fit its field of the header.
        raise FrameError("BAD_SCHEMA") from None


def decode(frame: bytes) -> dict:
    """The order of the checks is part of the format: the first one that fails names the refusal."""
    data = load_frame()
    header_bytes, trailer, largest = data["header_bytes"], data["trailer_bytes"], data["max_payload_bytes"]
    if not header_bytes + trailer <= len(frame) <= header_bytes + largest + trailer:
        raise FrameError("BAD_LENGTH")
    magic, major, minor, kind, flags, length, sequence, transaction, boot, generation, crc = _HEADER.unpack_from(frame)
    if magic != data["magic"].encode("ascii"):
        raise FrameError("BAD_MAGIC")
    if crc32c(frame[:header_bytes - 4] + bytes(4)) != crc:
        raise FrameError("BAD_CRC")
    if length > largest or len(frame) != header_bytes + length + trailer:
        raise FrameError("BAD_LENGTH")
    if crc32c(frame[:-4]) != struct.unpack("<I", frame[-4:])[0]:
        raise FrameError("BAD_CRC")
    if major != data["protocol_major"]:
        raise FrameError("BAD_VERSION", True)
    _check(kind, flags, length)
    return {"message": messages()[kind]["name"], "message_type": kind, "flags": flags, "minor": minor,
            "sequence": sequence, "transaction_id": transaction, "boot_id": boot, "config_generation": generation,
            "payload": frame[header_bytes:-trailer]}
