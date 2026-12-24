# =============================================================================
# SYNWAVE - src/synwave_core/multiplex.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The configuration of a DAB multiplex: its capacity and the rules a schema cannot say.

The fields are those of the multiplex configuration of SYNWAVE-MUX; protection is EEP profile A (ETSI EN 300 401).
SYNWAVE-MUX makes the last check, with the room in the FIC.
"""
from __future__ import annotations

from .schema import errors, load_schema

CAPACITY_CU = 864
# Capacity units for each 8 kbit/s at the protection levels 1-A to 4-A.
CU_PER_8_KBPS = {1: 12, 2: 8, 3: 6, 4: 4}


def size_cu(bitrate_kbps: int, level: int) -> int:
    if bitrate_kbps % 8 or not 8 <= bitrate_kbps <= 1728 or level not in CU_PER_8_KBPS:
        raise ValueError("EEP-A needs a multiple of 8 kbit/s and a level from 1 to 4")
    return bitrate_kbps // 8 * CU_PER_8_KBPS[level]


def used_cu(config: dict) -> int:
    return sum(size_cu(item["bitrate_kbps"], item["level"]) for item in config["subchannels"])


def _short_of(short: str, label: str) -> bool:
    """A short label takes its characters from the label, in order."""
    rest = iter(label)
    return len(short) <= 8 and all(char in rest for char in short)


def problems(config: object) -> list[str]:
    """Every way in which the multiplex is wrong; empty when it is right. The schema is looked at first."""
    found = errors(config, load_schema("multiplex-config"))
    if found:
        return found
    ids = [item["id"] for item in config["subchannels"]]
    if len(ids) != len(set(ids)):
        found.append("$.subchannels: an identifier is repeated")
    try:
        total = used_cu(config)
        if total > CAPACITY_CU:
            found.append(f"$.subchannels: {total} CU of {CAPACITY_CU}")
    except ValueError as error:
        found.append(f"$.subchannels: {error}")
    sids = [item["sid"].upper() for item in config["services"]]
    if len(sids) != len(set(sids)):
        found.append("$.services: a service identifier is repeated")
    for where, item in [("$.ensemble", config["ensemble"]), *((f"$.services[{n}]", s) for n, s in enumerate(config["services"]))]:
        identifier = item.get("id", item.get("sid"))
        if len(identifier) != 4 or any(char not in "0123456789abcdefABCDEF" for char in identifier):
            found.append(f"{where}: {identifier!r} is not four hexadecimal digits")
        if len(item["label"]) > 16:
            found.append(f"{where}.label: longer than 16")
        elif not _short_of(item["short_label"], item["label"]):
            found.append(f"{where}.short_label: at most 8 characters of the label, in order")
    for item in config["services"]:
        if not item["components"]:
            found.append(f"$.services: {item['sid']} has no component")
        if any(part["subchannel"] not in ids for part in item["components"]):
            found.append(f"$.services: {item['sid']} names a sub-channel that does not exist")
    return found
