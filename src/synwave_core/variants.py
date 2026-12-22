# =============================================================================
# SYNWAVE - src/synwave_core/variants.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What a unit may be asked to emit: the DAC module that was read, the channel limits and the power table of the PA.

A host model. A missing figure always refuses; nothing is interpolated or assumed, and nothing here arms or transmits.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum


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
    if module_read is None or module_read != variant.module or (module_read is DacModule.ECO and both):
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
