# =============================================================================
# SYNWAVE - src/synwave_core/quantities.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The catalog of the quantities (schemas/catalog/quantities.json) and the way its limits are watched.

The limits are provisional monitoring defaults that an installation may replace. They protect nothing: the hardware
protection is independent. schemas/catalog/alarm-cases.json holds cases every implementation must reproduce.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache

from .alarms import Severity
from .schema import SCHEMAS
from .states import Quality

LEVELS = ("low_alarm", "low_warning", "high_warning", "high_alarm")
ORIGINS = ("HARDWARE", "SIMULATED")


@lru_cache(maxsize=None)
def load_catalog() -> dict:
    return json.loads((SCHEMAS / "catalog" / "quantities.json").read_text(encoding="utf-8"))


def by_id() -> dict[str, dict]:
    return {quantity["id"]: quantity for quantity in load_catalog()["quantities"]}


def instances(quantity: dict) -> list[str]:
    """The instance names a quantity may carry; [""] when there is only one of it."""
    spec = quantity["instance"]
    if spec is None:
        return [""]
    return list(spec["names"]) if "names" in spec else [str(number) for number in range(1, spec["max"] + 1)]


def is_real(reading: dict) -> bool:
    """Only a reading that says it comes from hardware. A missing origin is not a real reading."""
    return reading.get("origin") == "HARDWARE"


def reading(quantity_id: str, value: float | None, *, origin: str, source_id: str, instance: str = "",
            quality: Quality = Quality.VALID, timestamp: str | None = None, sequence: int | None = None) -> dict:
    """A telemetry reading of the catalog. A value outside the range is reported as OUT_OF_RANGE and carries no number."""
    quantity = by_id()[quantity_id]
    if origin not in ORIGINS:
        raise ValueError(f"unknown origin {origin!r}")
    if instance not in instances(quantity):
        raise ValueError(f"{quantity_id} has no instance {instance!r}")
    span = quantity["range"]
    if value is not None and not math.isfinite(value):
        value, quality = None, Quality.INVALID
    if quality is Quality.VALID and value is None:
        quality = Quality.UNAVAILABLE
    if value is not None and span is not None and not span["min"] <= value <= span["max"]:
        value, quality = None, Quality.OUT_OF_RANGE
    if quality not in (Quality.VALID, Quality.STALE):
        value = None
    out = {"schema_version": "0.2", "metric_id": quantity_id, "source_id": source_id, "origin": origin, "value": value,
           "unit": quantity["unit"], "quality": quality.value, "sample_period_ms": quantity["sample_period_ms"]}
    if instance:
        out["instance"] = instance
    if timestamp is not None:
        out["timestamp"] = timestamp
    if sequence is not None:
        out["sequence"] = sequence
    return out


def _finite(value: float) -> bool:
    """math.isfinite, with False for a whole number too large to be one of them."""
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def with_overrides(quantity: dict, overrides: dict) -> dict:
    """The quantity with the limits, hysteresis or delays of an installation; raises when they make no sense."""
    out = {**quantity, "limits": dict(quantity["limits"])}
    for name, value in overrides.items():
        if name in LEVELS:
            if value is not None and (isinstance(value, bool) or not _finite(value)):
                raise ValueError(f"{name} is not a number")
            out["limits"][name] = value
        elif name in ("hysteresis", "raise_delay_ms", "clear_delay_ms"):
            if isinstance(value, bool) or not _finite(value) or value < 0:
                raise ValueError(f"{name} is not zero or more")
            out[name] = value
        else:
            raise ValueError(f"{name} cannot be changed")
    ordered = [out["limits"][name] for name in LEVELS if out["limits"][name] is not None]
    if ordered != sorted(ordered):
        raise ValueError("the limits are not in order")
    return out


def severity_of(quantity: dict, level: str) -> Severity:
    return Severity.WARNING if level.endswith("warning") else Severity(quantity["alarm_severity"])


def _rank(level: str | None) -> int:
    return 0 if level is None else 2 if level.endswith("alarm") else 1


def _breached(value: float, level: str, limit: float, margin: float) -> bool:
    return value < limit + margin if level.startswith("low") else value > limit - margin


@dataclass
class LimitMonitor:
    """Watches one quantity (one instance). Raising and clearing each wait for their delay; a reading that is not
    valid changes nothing, so it never clears an alarm."""

    quantity: dict
    level: str | None = None
    _above: dict[int, int] = field(default_factory=dict)  # rank -> since when the reading asks for it
    _lower_since: int | None = None

    def _wanted(self, value: float) -> str | None:
        found: str | None = None
        for level in LEVELS:
            limit = self.quantity["limits"][level]
            if limit is None:
                continue
            held = self.level is not None and level[:3] == self.level[:3] and _rank(level) <= _rank(self.level)
            margin = self.quantity["hysteresis"] if held else 0
            if _breached(value, level, limit, margin) and _rank(level) > _rank(found):
                found = level
        return found

    def update(self, value: float | None, now_ms: int) -> str | None:
        """The level that holds after this reading: None, or one of LEVELS."""
        if value is None or not math.isfinite(value):
            self._above.clear()
            self._lower_since = None
            return self.level
        wanted = self._wanted(value)
        for rank in (1, 2):
            if _rank(wanted) >= rank:
                self._above.setdefault(rank, now_ms)
            else:
                self._above.pop(rank, None)
        crossed = wanted is not None and self.level is not None and wanted[:3] != self.level[:3]
        if _rank(wanted) > _rank(self.level) or crossed:
            self._lower_since = None
            due = [rank for rank, since in self._above.items() if now_ms - since >= self.quantity["raise_delay_ms"]]
            if due and (max(due) > _rank(self.level) or crossed):
                side = wanted[:3]
                name = "alarm" if max(due) == 2 else "warning"
                self.level = next(level for level in LEVELS if level.startswith(side) and level.endswith(name))
                if self.quantity["limits"][self.level] is None:
                    self.level = wanted
        elif wanted == self.level:
            self._lower_since = None
        else:
            if self._lower_since is None:
                self._lower_since = now_ms
            if now_ms - self._lower_since >= self.quantity["clear_delay_ms"]:
                self.level, self._lower_since = wanted, None
        return self.level
