# =============================================================================
# SYNWAVE - src/synwave_core/multiplex.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The configuration of a DAB multiplex: its capacity and the rules a schema cannot say.

The fields are those of the multiplex configuration of SYNWAVE-MUX. Protection is equal, set A or set B ("eep-a", the
default, or "eep-b"), or unequal ("uep"), after ETSI EN 300 401 V2.1.1. SYNWAVE-MUX makes the last check, with the room
in the FIC.
"""
from __future__ import annotations

from .schema import errors, load_schema

CAPACITY_CU = 864
# Capacity units for each 8 kbit/s at the protection levels 1-A to 4-A (table 9).
CU_PER_8_KBPS = {1: 12, 2: 8, 3: 6, 4: 4}
# Capacity units for each 32 kbit/s at the protection levels 1-B to 4-B (table 10).
CU_PER_32_KBPS = {1: 27, 2: 21, 3: 18, 4: 15}
# Unequal protection (table 8): for each bit rate in kbit/s, the capacity units at the protection levels 1 to 5. None is a
# combination the standard does not provide.
UEP_CU = {
    32: (35, 29, 24, 21, 16),
    48: (52, 42, 35, 29, 24),
    56: (None, 52, 42, 35, 29),
    64: (70, 58, 48, 42, 32),
    80: (84, 70, 58, 52, 40),
    96: (104, 84, 70, 58, 48),
    112: (None, 104, 84, 70, 58),
    128: (140, 116, 96, 84, 64),
    160: (168, 140, 116, 104, 80),
    192: (208, 168, 140, 116, 96),
    224: (232, 208, 168, 140, 116),
    256: (280, 232, 192, 168, 128),
    320: (None, 280, None, 208, 160),
    384: (416, None, 280, None, 192),
}


def size_cu(bitrate_kbps: int, level: int, protection: str = "eep-a") -> int:
    """The capacity units of a sub-channel; ValueError when the standard has no such profile."""
    if protection == "eep-a":
        if bitrate_kbps % 8 or not 8 <= bitrate_kbps <= 1728 or level not in CU_PER_8_KBPS:
            raise ValueError("EEP-A needs a multiple of 8 kbit/s and a level from 1 to 4")
        return bitrate_kbps // 8 * CU_PER_8_KBPS[level]
    if protection == "eep-b":
        if bitrate_kbps % 32 or not 32 <= bitrate_kbps <= 1824 or level not in CU_PER_32_KBPS:
            raise ValueError("EEP-B needs a multiple of 32 kbit/s and a level from 1 to 4")
        return bitrate_kbps // 32 * CU_PER_32_KBPS[level]
    if protection == "uep":
        sizes = UEP_CU.get(bitrate_kbps)
        size = sizes[level - 1] if sizes and level in range(1, 6) else None
        if size is None:
            raise ValueError(f"UEP has no profile for {bitrate_kbps} kbit/s at level {level}")
        return size
    raise ValueError(f"unknown protection {protection!r}")


def used_cu(config: dict) -> int:
    return sum(size_cu(item["bitrate_kbps"], item["level"], item.get("protection", "eep-a")) for item in config["subchannels"])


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
        # Clause 6.2.1: DAB+ uses equal protection; DAB audio uses unequal protection at the bit rates of table 8.
        for part in item["components"]:
            for channel in config["subchannels"]:
                if channel["id"] != part["subchannel"]:
                    continue
                unequal = channel.get("protection") == "uep"
                if part["type"] == "dab+" and unequal:
                    found.append(f"$.services: {item['sid']}: DAB+ audio needs equal error protection")
                if part["type"] == "dab" and not unequal and channel["bitrate_kbps"] in UEP_CU:
                    found.append(f"$.services: {item['sid']}: DAB audio at this bit rate needs unequal error protection")
    return found
