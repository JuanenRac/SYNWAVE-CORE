# =============================================================================
# SYNWAVE - src/synwave_core/machine.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The state machine of the transmitter, read from schemas/catalog/states.json. Nothing here arms or transmits."""
from __future__ import annotations

import json
from functools import lru_cache

from .canonical import CanonicalState
from .schema import SCHEMAS


@lru_cache(maxsize=None)
def load_states() -> dict:
    return json.loads((SCHEMAS / "catalog" / "states.json").read_text(encoding="utf-8"))


def state_name(state: CanonicalState, language: str = "en") -> str:
    return next(item for item in load_states()["states"] if item["id"] == state)["names"][language]


def reason_name(reason: str, language: str = "en") -> str:
    return next(item for item in load_states()["reasons"] if item["id"] == reason)["names"][language]


def next_state(current: CanonicalState, event: str) -> CanonicalState | None:
    """Where the event leads from the current state; None when it is not allowed, and then nothing changes."""
    for item in load_states()["transitions"]:
        if item["from"] == current and item["event"] == event:
            return CanonicalState(item["to"])
    return None
