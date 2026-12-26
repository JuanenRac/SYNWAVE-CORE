# =============================================================================
# SYNWAVE - src/synwave_core/can.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The protocol of the bus of the module controllers (schemas/catalog/can.json): identifiers and frames.

The identifier is class << 8 | message << 5 | address, so that alarms win the bus. A value that was not measured
is marked invalid and read as None, never as zero. schemas/catalog/can-cases.json holds the frames every
implementation must reproduce. Nothing here sends anything.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from functools import lru_cache

from .schema import SCHEMAS

_SIZES = {"u8": 1, "u16": 2, "i16": 2, "u32": 4, "u40": 5, "u48": 6, "u56": 7}


@lru_cache(maxsize=None)
def load_can() -> dict:
    return json.loads((SCHEMAS / "catalog" / "can.json").read_text(encoding="utf-8"))


def fault_of_alarm(number: int) -> str | None:
    """The fault code an alarm of a node raises; None for a known alarm that has none. A number that is not in the
    catalog of the bus is not dropped: it raises NODE_ALARM_UNKNOWN."""
    for alarm in load_can()["alarms"]:
        if alarm["code"] == number:
            return alarm["fault"]
    return "NODE_ALARM_UNKNOWN"


def messages() -> dict[str, dict]:
    return {message["name"]: message for message in load_can()["messages"]}


def identifier(name: str, address: int) -> int:
    """The 11 bit identifier of a message for a node address (or a group of the host)."""
    if not 0 <= address < load_can()["reserved_address"]:
        raise ValueError(f"address {address} cannot be used")
    return messages()[name]["base_id"] | address


def split(can_id: int) -> tuple[dict, int] | None:
    """(message, address), or None for what a receiver ignores and counts."""
    if not 0 <= can_id < 0x800:
        return None
    address = can_id & 0x1F
    if address == load_can()["reserved_address"]:
        return None
    for message in load_can()["messages"]:
        if message["base_id"] == can_id - address:
            return message, address
    return None


def encode(name: str, fields: Mapping[str, int]) -> bytes:
    """The 8 data bytes from the raw integers of every field; unused bytes are zero."""
    layout = messages()[name]["fields"]
    unknown = set(fields) - {field["name"] for field in layout}
    if unknown:
        raise ValueError(f"{name} has no field {sorted(unknown)}")
    missing = [field["name"] for field in layout if field["name"] not in fields]
    if missing:
        raise ValueError(f"{name} lacks {missing}")
    data = bytearray(8)
    for field in layout:
        size, signed = _SIZES[field["type"]], field["type"].startswith("i")
        value = fields[field["name"]]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{field['name']} is not an integer")
        try:
            data[field["offset"]:field["offset"] + size] = value.to_bytes(size, "little", signed=signed)
        except OverflowError:
            raise ValueError(f"{field['name']} does not fit in {field['type']}") from None
    return bytes(data)


def decode(can_id: int, data: bytes) -> tuple[str, int, dict[str, int]] | None:
    """(message name, address, raw fields), or None for a frame that is not one of the protocol."""
    found = split(can_id)
    if found is None or len(data) != 8:
        return None
    message, address = found
    fields, used = {}, set()
    for field in message["fields"]:
        size, start = _SIZES[field["type"]], field["offset"]
        fields[field["name"]] = int.from_bytes(data[start:start + size], "little", signed=field["type"].startswith("i"))
        used.update(range(start, start + size))
    if any(data[index] for index in range(8) if index not in used):
        return None
    return message["name"], address, fields


def measured_values(name: str, fields: Mapping[str, int]) -> dict[str, float | None]:
    """The scaled measurements of a frame; None for each one the quality byte does not mark as valid."""
    message = messages()[name]
    layout = {field["name"]: field for field in message["fields"]}
    out: dict[str, float | None] = {}
    for bit, item in enumerate(message.get("measured", [])):
        valid = fields["quality"] >> bit & 1
        out[item] = round(fields[item] * layout[item].get("scale", 1.0), 4) if valid else None
    return out
