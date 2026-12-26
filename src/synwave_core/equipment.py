# =============================================================================
# SYNWAVE - src/synwave_core/equipment.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The equipment profile: what a unit is for and which power model it is, as the factory fixed it.

A profile hides or disables; it removes nothing. Until the factory fixes one, every function is available. Fixing it is
an operation of its own (permission "factory", held by no role as shipped). No figure of a real power model is kept
here: every limit is optional and comes with the profile. Every implementation reproduces
schemas/catalog/equipment-cases.json.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass, field
from enum import StrEnum

from .outputs import DAB_OUTPUTS, FM_OUTPUTS
from .schema import SCHEMAS

_CATALOG = json.loads((SCHEMAS / "catalog" / "equipment.json").read_text(encoding="utf-8"))
PROFILE_VERSION: str = _CATALOG["equipment_version"]
FEATURES: tuple[str, ...] = tuple(_CATALOG["features"])
PA_MODULE_COUNTS: tuple[int, ...] = tuple(_CATALOG["pa_module_counts"])


class Purpose(StrEnum):
    FM = "FM"
    DAB = "DAB"
    FM_DAB = "FM_DAB"


@dataclass(frozen=True)
class PowerModel:
    """None: not set, and nothing is assumed in its place."""

    id: str | None = None
    pa_module_type: str | None = None
    pa_modules: int | None = None
    max_fm_w: float | None = None
    max_dab_w: float | None = None
    # The highest ceiling of the output level of the Carrier this model allows.
    max_level_dbm: float | None = None


@dataclass(frozen=True)
class EquipmentProfile:
    purpose: Purpose = Purpose(_CATALOG["default_purpose"])
    dac_module: str | None = None
    power_model: PowerModel = field(default_factory=PowerModel)

    def document(self) -> dict:
        return {"purpose": self.purpose.value, "dac_module": self.dac_module, "power_model": asdict(self.power_model)}


def _number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _text(value: object, size: int) -> bool:
    return isinstance(value, str) and re.fullmatch(rf"[A-Za-z0-9._ -]{{1,{size}}}", value) is not None


_CHECKS = {
    "id": lambda v: _text(v, 64),
    "pa_module_type": lambda v: _text(v, 32),
    "pa_modules": lambda v: _number(v) and v in PA_MODULE_COUNTS,
    "max_fm_w": lambda v: _number(v) and v > 0,
    "max_dab_w": lambda v: _number(v) and v > 0,
    "max_level_dbm": _number,
}


def parse_profile(document: object) -> EquipmentProfile:
    """The profile of a document; ValueError with the field that is not understood. Nothing is guessed."""
    if not isinstance(document, dict) or set(document) - {"purpose", "dac_module", "power_model"}:
        raise ValueError("profile")
    if document.get("purpose") not in _CATALOG["purposes"]:
        raise ValueError("purpose")
    purpose = Purpose(document["purpose"])
    module = document.get("dac_module")
    if module is not None and (not isinstance(module, str) or purpose.value not in _CATALOG["dac_modules"].get(module, ())):
        raise ValueError("dac_module")
    power = document.get("power_model")
    power = {} if power is None else power
    if not isinstance(power, dict) or set(power) - set(_CHECKS):
        raise ValueError("power_model")
    for name, value in power.items():
        if value is not None and not _CHECKS[name](value):
            raise ValueError(f"power_model.{name}")
    return EquipmentProfile(purpose, module, PowerModel(**power))


def features(purpose: Purpose | str | None) -> dict[str, bool]:
    """What is available for a purpose; None, a profile that cannot be read, gives nothing that goes on air."""
    return {name: purpose in allowed for name, allowed in _CATALOG["features"].items()}


def setting_groups(purpose: Purpose | str | None) -> list[str]:
    """The groups of the settings catalog a client shows; the others are hidden, their values are kept."""
    available = features(purpose)
    return [group for group, needed in _CATALOG["setting_groups"].items() if needed is None or available[needed]]


def outputs(purpose: Purpose | str | None) -> dict[str, int]:
    available = features(purpose)
    return {"fm": FM_OUTPUTS if available["fm"] else 0, "dab": DAB_OUTPUTS if available["dab"] else 0}


def refused_changes(purpose: Purpose | str | None, changes: dict[str, object]) -> list[str]:
    """The settings that would put in use a channel the profile excludes. Taking one out of use is always allowed."""
    available = features(purpose)
    found = []
    for key, value in changes.items():
        match = re.fullmatch(r"(fm|dab)\.\d+\.enabled", key)
        if match and value is True and not available[match[1]]:
            found.append(key)
    return sorted(found)
