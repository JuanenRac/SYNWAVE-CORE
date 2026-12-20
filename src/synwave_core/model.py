# =============================================================================
# SYNWAVE - src/synwave_core/model.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The model as plain data, so that consumers in other languages can check themselves against it."""
from __future__ import annotations

from enum import StrEnum

from .alarms import Severity
from .errors import ErrorCode
from .profiles import PROFILE_TRANSITIONS, ProfileState, RuleResult
from .states import CONFIG_TRANSITIONS, ConfigState, Health, Quality, Role
from .transactions import CommitGuard
from .transmitter import TRANSMITTER_TRANSITIONS, RfCondition, TransmitterState, TxCondition

ENUMS: tuple[type[StrEnum], ...] = (Quality, Health, ConfigState, CommitGuard, Role, ErrorCode, TransmitterState, RfCondition, TxCondition,
                                    ProfileState, RuleResult, Severity)


def _table(states: type[StrEnum], transitions: dict) -> dict[str, list[str]]:
    return {state.value: [new.value for new in states if new in transitions.get(state, ())] for state in states}


def model() -> dict:
    return {
        "status": "draft",
        "enums": {enum.__name__: [member.value for member in enum] for enum in ENUMS},
        "transitions": {
            "ConfigState": _table(ConfigState, CONFIG_TRANSITIONS),
            "TransmitterState": _table(TransmitterState, TRANSMITTER_TRANSITIONS),
            "ProfileState": _table(ProfileState, PROFILE_TRANSITIONS),
        },
    }
