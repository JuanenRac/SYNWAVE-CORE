# =============================================================================
# SYNWAVE - src/synwave_core/broadcast_telemetry.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The FM and DAB snapshots: their schema and the rules a schema cannot say."""
from __future__ import annotations

from .schema import errors, load_schema


def fm_problems(snapshot: object) -> list[str]:
    """Every way in which an FM snapshot is wrong; empty when it is right."""
    return errors(snapshot, load_schema("fm-telemetry"))


def dab_problems(snapshot: object) -> list[str]:
    """Every way in which a DAB snapshot is wrong; empty when it is right. The schema is looked at first."""
    found = errors(snapshot, load_schema("dab-telemetry"))
    if found:
        return found
    subchannels = snapshot["subchannels"]
    identifiers = [item["id"] for item in subchannels]
    if len(identifiers) != len(set(identifiers)):
        found.append("$.subchannels: an identifier is repeated")
    end = 0
    for item in sorted(subchannels, key=lambda entry: entry["start_cu"]):
        if item["start_cu"] < end:
            found.append(f"$.subchannels: {item['id']} overlaps another one")
        end = max(end, item["start_cu"] + item["size_cu"])
    if end > snapshot["capacity"]["total_cu"]:
        found.append("$.subchannels: beyond the capacity of the main service channel")
    if sum(item["size_cu"] for item in subchannels) != snapshot["capacity"]["used_cu"]:
        found.append("$.capacity.used_cu: not the sum of the sub-channels")
    sids = [item["sid"] for item in snapshot["services"]]
    if len(sids) != len(set(sids)):
        found.append("$.services: a service identifier is repeated")
    for item in snapshot["services"]:
        missing = [number for number in item["subchannel_ids"] if number not in identifiers]
        if missing:
            found.append(f"$.services: {item['sid']} names a sub-channel that does not exist")
    return found
