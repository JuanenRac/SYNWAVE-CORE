# =============================================================================
# SYNWAVE - src/synwave_core/variants.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What a unit may be asked to emit: the DAC module that was read, the channel limits and the power table of the PA.

A host model. A missing figure always refuses; nothing is interpolated or assumed, and nothing here arms or transmits.

No figure of a real unit is kept here: the limits, what each module may combine and the power table are read with
`load` from a private file of the installation. Without it there is no profile, and everything is refused.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

# Environment variable that names the private file read by `load`.
FILE_VARIABLE = "SYNWAVE_VARIANTS_FILE"


class DacModule(StrEnum):
    ECO = "ECO"
    PRO = "PRO"


class Refusal(StrEnum):
    BAD_REQUEST = "BAD_REQUEST"
    MODE_NOT_SUPPORTED = "MODE_NOT_SUPPORTED"
    PROFILE_MISSING = "PROFILE_MISSING"
    PROFILE_NOT_RELEASED = "PROFILE_NOT_RELEASED"
    CHANNEL_COUNT_TOO_HIGH = "CHANNEL_COUNT_TOO_HIGH"
    PA_LIMIT_MISSING = "PA_LIMIT_MISSING"
    PA_POWER_TOO_HIGH = "PA_POWER_TOO_HIGH"


@dataclass(frozen=True)
class Request:
    """What a transmission profile asks for. The power and module figures count only when there is a PA."""

    fm: int
    dab: int
    average_power_w: float | None = None
    useful_modules: int | None = None
    spread: bool = False


@dataclass(frozen=True)
class Limits:
    """Channel maxima of one source (variant profile or capabilities of the loaded bitstream); None is unknown."""

    max_fm: int | None
    max_dab: int | None


@dataclass(frozen=True)
class VariantProfile:
    module: DacModule
    limits: Limits
    released: bool = False
    # Whether this module may be asked for FM and DAB at once; only True allows it.
    both_bands: bool | None = None


@dataclass(frozen=True)
class PaRow:
    """One measured case. It covers exactly this case and no other."""

    useful_modules: int
    fm: int
    dab: int
    spread: bool
    max_average_w: float


@dataclass(frozen=True)
class PaProfile:
    rows: tuple[PaRow, ...]
    released: bool = False


def _count(number: object) -> bool:
    return isinstance(number, int) and not isinstance(number, bool) and number >= 0


def _power(number: object) -> bool:
    return isinstance(number, (int, float)) and not isinstance(number, bool) and math.isfinite(number) and number >= 0


def check(request: Request, module_read: DacModule | None, variant: VariantProfile | None,
          capabilities: Limits | None, pa: PaProfile | None = None, *, has_pa: bool = False,
          service: bool = False) -> tuple[Refusal, ...]:
    """Every reason to refuse the request; empty when nothing here refuses it.

    `module_read` is the module read from the hardware, never the one a file declares. `has_pa` says the unit has a
    PA, so a missing PA profile refuses. `service` lets a profile that is not released be used on the bench.
    """
    if not _count(request.fm) or not _count(request.dab) or request.fm + request.dab == 0:
        return (Refusal.BAD_REQUEST,)
    if variant is None or (has_pa and pa is None):
        return (Refusal.PROFILE_MISSING,)
    found: list[Refusal] = []
    both = request.fm > 0 and request.dab > 0
    if module_read is None or module_read != variant.module or (both and variant.both_bands is not True):
        found.append(Refusal.MODE_NOT_SUPPORTED)
    if not service and (not variant.released or (pa is not None and not pa.released)):
        found.append(Refusal.PROFILE_NOT_RELEASED)
    for asked, attribute in ((request.fm, "max_fm"), (request.dab, "max_dab")):
        if asked == 0:
            continue
        maxima = [None if source is None else getattr(source, attribute) for source in (variant.limits, capabilities)]
        if any(not _count(maximum) or asked > maximum for maximum in maxima):
            found.append(Refusal.CHANNEL_COUNT_TOO_HIGH)
            break
    if pa is not None:
        case = (request.useful_modules, request.fm, request.dab, request.spread)
        limits = [row.max_average_w for row in pa.rows if (row.useful_modules, row.fm, row.dab, row.spread) == case]
        if not limits or not all(_power(limit) for limit in limits):
            found.append(Refusal.PA_LIMIT_MISSING)
        elif not _power(request.average_power_w):
            found.append(Refusal.BAD_REQUEST)
        elif request.average_power_w > min(limits):
            found.append(Refusal.PA_POWER_TOO_HIGH)
    return tuple(found)


@dataclass(frozen=True)
class Figures:
    """What the private file holds; empty when there is no file."""

    variants: dict[DacModule, VariantProfile]
    pa: PaProfile | None = None


def _known(entry: object, keys: set[str]) -> dict:
    if not isinstance(entry, dict) or set(entry) - keys:
        raise ValueError(f"the variants file has an entry that is not understood (expected only {sorted(keys)})")
    return entry


def _row(entry: object) -> PaRow:
    row = PaRow(**_known(entry, {"useful_modules", "fm", "dab", "spread", "max_average_w"}))
    if not (_count(row.useful_modules) and _count(row.fm) and _count(row.dab) and isinstance(row.spread, bool) and _power(row.max_average_w)):
        raise ValueError("the variants file has a power row with a figure that is not valid")
    return row


def load(path: str | Path | None = None) -> Figures:
    """Reads the figures from `path`, or from the file named by SYNWAVE_VARIANTS_FILE. No file named: no figures.

    A file that is named and cannot be read or understood raises, so that nothing goes on with half of it.
    """
    path = path or os.environ.get(FILE_VARIABLE)
    if not path:
        return Figures({})
    document = _known(json.loads(Path(path).read_text(encoding="utf-8")), {"variants", "pa"})
    variants = {}
    for name, entry in _known(document.get("variants", {}), {module.value for module in DacModule}).items():
        entry = _known(entry, {"max_fm", "max_dab", "both_bands", "released"})
        for key in ("max_fm", "max_dab"):
            if entry.get(key) is not None and not _count(entry[key]):
                raise ValueError(f"the variants file has a {key} that is not a whole number")
        variants[DacModule(name)] = VariantProfile(DacModule(name), Limits(entry.get("max_fm"), entry.get("max_dab")),
                                                   entry.get("released") is True, entry.get("both_bands") is True)
    pa = None
    if "pa" in document:
        entry = _known(document["pa"], {"released", "rows"})
        pa = PaProfile(tuple(_row(row) for row in entry.get("rows", [])), entry.get("released") is True)
    return Figures(variants, pa)
