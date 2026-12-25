# =============================================================================
# SYNWAVE - src/synwave_core/settings.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What can be changed (schemas/catalog/settings.json), the check of a change and the way back.

A change is checked as a whole: one wrong setting and nothing is applied. Applying a configuration never arms and never
starts emission. schemas/catalog/settings-cases.json holds cases every implementation must reproduce.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache

from . import quantities
from .permissions import DEFAULT_PERMISSIONS, Permission
from .schema import SCHEMAS
from .states import Role

INVALID = "INVALID_SCHEMA"
DENIED = "PERMISSION_DENIED"
STATE = "INVALID_STATE"
PLAN = "RF_PLAN_CONFLICT"


@lru_cache(maxsize=None)
def load_settings() -> dict:
    return json.loads((SCHEMAS / "catalog" / "settings.json").read_text(encoding="utf-8"))


def keys(spec: dict) -> list[str]:
    """The keys of one entry of the catalog, one per instance."""
    if spec["instance"] is None:
        return [spec["id"]]
    return [spec["id"].replace("{" + spec["instance"]["dimension"] + "}", str(n)) for n in range(1, spec["instance"]["max"] + 1)]


@lru_cache(maxsize=None)
def _index() -> dict[str, dict]:
    return {key: spec for spec in load_settings()["settings"] for key in keys(spec)}


def defaults() -> dict[str, object]:
    """The factory configuration: every setting of every channel. Alarm limits are those of the quantity catalog."""
    return {key: spec["default"] for key, spec in _index().items()}


def _alarm(key: str) -> tuple[dict, str] | None:
    head, _, field_name = key.rpartition(".")
    if not head.startswith("alarm.") or field_name not in load_settings()["alarm_limits"]["fields"]:
        return None
    quantity = quantities.by_id().get(head[len("alarm."):])
    return None if quantity is None else (quantity, field_name)


def spec_of(key: str) -> dict | None:
    """The rules of one key: an entry of the catalog, or those made up for an alarm limit."""
    if key in _index():
        return _index()[key]
    if _alarm(key) is None:
        return None
    limits = load_settings()["alarm_limits"]
    return {"id": key, "type": "number", "permission": limits["permission"], "apply": limits["apply"], "min": None,
            "max": None, "step": None, "values": None, "max_length": None}


def _value_problem(spec: dict, value: object) -> str | None:
    kind = spec["type"]
    if kind == "boolean":
        return None if isinstance(value, bool) else "not true or false"
    if kind == "string":
        if not isinstance(value, str):
            return "not a text"
        return None if len(value) <= spec["max_length"] else f"longer than {spec['max_length']}"
    if kind == "enum":
        same = any(value == option and type(value) is type(option) for option in spec["values"])
        return None if same else "not one of the values"
    # The bound also keeps a whole number of hundreds of digits out of the arithmetic below.
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not -1e18 <= value <= 1e18:
        return "not a number"
    if kind == "integer" and not isinstance(value, int):
        return "not a whole number"
    if spec["min"] is not None and value < spec["min"]:
        return f"below {spec['min']}"
    if spec["max"] is not None and value > spec["max"]:
        return f"above {spec['max']}"
    if spec["step"]:
        steps = (value - (spec["min"] or 0)) / spec["step"]
        if abs(steps - round(steps)) > 1e-6:
            return f"not a step of {spec['step']}"
    return None


_HEX4 = re.compile(r"[0-9A-Fa-f]{4}")


def _format_problem(key: str, value: str) -> str | None:
    if key.endswith(".rds_pi") and not _HEX4.fullmatch(value):
        return "not four hexadecimal digits"
    if key.endswith(".rds_af_mhz") and value:
        for part in value.split(","):
            try:
                number = float(part)
            except ValueError:
                return "not a list of frequencies"
            if not 87.6 <= number <= 107.9:
                return "an alternative frequency is between 87.6 and 107.9 MHz"
    return None


def _plan_conflicts(values: dict[str, object], changed: set[str]) -> list[tuple[str, str]]:
    found = []
    for band, leaf in (("fm", "frequency_hz"), ("dab", "block")):
        used: dict[object, str] = {}
        for number in range(1, 9):
            if values.get(f"{band}.{number}.enabled") is True:
                key = f"{band}.{number}.{leaf}"
                value = values.get(key)
                if value in used and ({key, used[value], f"{band}.{number}.enabled"} & changed):
                    found.append((key, f"the same as {used[value]}"))
                used.setdefault(value, key)
    return found


def check_changes(changes: dict[str, object], *, current: dict[str, object], roles: list[str] | set[str],
                  rf_off: bool | None) -> list[dict[str, str]]:
    """Every reason to refuse the change, as {setting, code, reason}; empty when it may be applied.

    `current` is the configuration in force (what it lacks is the factory value). `rf_off` is True only when RF is
    confirmed off; None means unknown and blocks. Permissions are those by default; an installation may replace them.
    """
    held = {Role(role) for role in roles}
    found: list[dict[str, str]] = []

    def refuse(key: str, code: str, reason: str) -> None:
        found.append({"setting": key, "code": code, "reason": reason})

    for key, value in changes.items():
        spec = spec_of(key)
        if spec is None:
            refuse(key, INVALID, "no such setting")
            continue
        if not held & set(DEFAULT_PERMISSIONS[Permission(spec["permission"])]):
            refuse(key, DENIED, f"needs the permission {spec['permission']}")
            continue
        problem = _value_problem(spec, value) or (_format_problem(key, value) if isinstance(value, str) else None)
        if problem:
            refuse(key, INVALID, problem)
        elif spec["apply"] == "rf_off" and rf_off is not True:
            refuse(key, STATE, "only with RF off")
    wrong = {item["setting"] for item in found}
    values = {**defaults(), **current, **{k: v for k, v in changes.items() if k not in wrong}}
    for key in changes:
        alarm = None if key in wrong else _alarm(key)
        if alarm:
            quantity, _ = alarm
            prefix = f"alarm.{quantity['id']}."
            overrides = {k[len(prefix):]: v for k, v in values.items() if k.startswith(prefix)}
            try:
                quantities.with_overrides(quantity, overrides)
            except (ValueError, TypeError) as error:
                refuse(key, INVALID, str(error))
    for key, reason in _plan_conflicts(values, set(changes)):
        refuse(key, PLAN, reason)
    return found


class ChangeRefused(ValueError):
    def __init__(self, errors: list[dict[str, str]]) -> None:
        super().__init__("; ".join(f"{e['setting']}: {e['reason']}" for e in errors))
        self.errors = errors


@dataclass
class Configuration:
    """The settings in force and the ones before. Every change, the way back included, makes a new generation."""

    values: dict[str, object] = field(default_factory=defaults)
    generation: int = 0
    previous: dict[str, object] | None = None

    def commit(self, changes: dict[str, object], *, base_generation: int, roles: list[str] | set[str], rf_off: bool | None) -> int:
        if base_generation != self.generation:
            raise ChangeRefused([{"setting": "", "code": "STALE_REVISION", "reason": "another change came first"}])
        errors = check_changes(changes, current=self.values, roles=roles, rf_off=rf_off)
        if errors:
            raise ChangeRefused(errors)
        self.previous, self.values = self.values, {**self.values, **changes}
        self.generation += 1
        return self.generation

    def rollback(self, *, rf_off: bool | None) -> int:
        """Puts the earlier values back, as after a readback that differs."""
        if self.previous is None:
            raise ChangeRefused([{"setting": "", "code": STATE, "reason": "there is nothing to go back to"}])
        undone = [key for key in {*self.values, *self.previous} if self.values.get(key) != self.previous.get(key)]
        if rf_off is not True and any(spec_of(key)["apply"] == "rf_off" for key in undone):
            raise ChangeRefused([{"setting": "", "code": STATE, "reason": "only with RF off"}])
        self.values, self.previous = self.previous, None
        self.generation += 1
        return self.generation
