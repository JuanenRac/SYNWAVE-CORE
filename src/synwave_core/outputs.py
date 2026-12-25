# =============================================================================
# SYNWAVE - src/synwave_core/outputs.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The outputs a unit runs at once, where the DAB chain of each multiplex lives and which cores its programs use.

Channel N of the settings (dab.N.*) and of the telemetry is the multiplex of the chain service N. Chain 1 keeps the
names a single multiplex always had. Every implementation reproduces schemas/catalog/outputs-cases.json.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from .schema import SCHEMAS

_CATALOG = json.loads((SCHEMAS / "catalog" / "outputs.json").read_text(encoding="utf-8"))
FM_OUTPUTS: int = _CATALOG["fm"]["outputs"]
DAB_OUTPUTS: int = _CATALOG["dab"]["outputs"]
CPU_MAX = 1023


@dataclass(frozen=True)
class ChainInstance:
    channel: int
    settings: str
    unit: str
    data_dir: str
    statistics_file: str
    encoder_port_base: int
    edi_port: int
    eti_port: int


def chain_instance(channel: int) -> ChainInstance:
    """The names and ports of the chain service of one multiplex; ValueError outside 1 to DAB_OUTPUTS."""
    if isinstance(channel, bool) or not isinstance(channel, int) or not 1 <= channel <= DAB_OUTPUTS:
        raise ValueError(f"a multiplex is numbered from 1 to {DAB_OUTPUTS}")
    chain, step = _CATALOG["chain"], channel - 1
    names = chain["first" if channel == 1 else "further"]
    return ChainInstance(channel, **{key: value.format(channel=channel) for key, value in names.items()},
                         encoder_port_base=chain["encoder_port_base"] + step * chain["encoder_port_stride"],
                         edi_port=chain["edi_port"] + step * chain["output_port_stride"],
                         eti_port=chain["eti_port"] + step * chain["output_port_stride"])


def big_cores(capacities: dict[int, int]) -> list[int]:
    """The fast cores of a machine that has two kinds; empty when all are alike or nothing is known.

    `capacities` gives for each CPU its capacity or its highest frequency. A core counts as fast when it is at least
    half way between the slowest and the fastest.
    """
    if not capacities:
        return []
    low, high = min(capacities.values()), max(capacities.values())
    return [] if low == high else sorted(cpu for cpu, value in capacities.items() if 2 * value >= low + high)


def affinity_cpus(setting: str, capacities: dict[int, int]) -> list[int]:
    """The cores the programs of a chain are kept on; empty: not restricted.

    `setting` is "auto" (the fast cores), "off" or a list such as "4-7" or "1,4-6". ValueError for anything else.
    """
    if setting == "off":
        return []
    if setting == "auto":
        return big_cores(capacities)
    if not re.fullmatch(r"\d{1,4}(-\d{1,4})?(,\d{1,4}(-\d{1,4})?)*", setting):
        raise ValueError("cpu_affinity is auto, off or a list such as 4-7 or 0,2")
    found: set[int] = set()
    for part in setting.split(","):
        first, _, last = part.partition("-")
        low, high = int(first), int(last or first)
        if low > high or high > CPU_MAX:
            raise ValueError("cpu_affinity names a range that does not exist")
        found.update(range(low, high + 1))
    return sorted(found)
