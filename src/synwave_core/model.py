# =============================================================================
# SYNWAVE - src/synwave_core/model.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The model as plain data, so that consumers in other languages can check themselves against it."""
from __future__ import annotations

from enum import StrEnum
from itertools import product

from .alarms import Severity
from .autonomy import NEVER_COPIED, Refused
from .canonical import CanonicalState
from .errors import ErrorCode
from .permissions import DEFAULT_PERMISSIONS, Permission
from .profiles import PROFILE_TRANSITIONS, ProfileState, RuleResult
from .reference import ReferenceSource, StopCause
from .responses import responses
from .states import CONFIG_TRANSITIONS, ConfigState, Health, Quality, Role
from .transactions import CommitGuard
from .transmitter import TRANSMITTER_TRANSITIONS, RfCondition, TransmitterState, TxCondition, mute_confirmation

ENUMS: tuple[type[StrEnum], ...] = (Quality, Health, ConfigState, CommitGuard, Role, ErrorCode, TransmitterState, RfCondition, TxCondition,
                                    ProfileState, RuleResult, Severity, ReferenceSource, StopCause, Refused,
                                    CanonicalState, Permission)


def _table(states: type[StrEnum], transitions: dict) -> dict[str, list[str]]:
    return {state.value: [new.value for new in states if new in transitions.get(state, ())] for state in states}


def _mute_cases() -> list[dict[str, bool | None]]:
    """Every combination of the three mute readings and what it means."""
    values = (True, False, None)
    return [{"command_mute": command, "rf_permit": permit, "rf_silent": silent, "confirmed": mute_confirmation(command, permit, silent)}
            for command, permit, silent in product(values, repeat=3)]


def model() -> dict:
    return {
        "status": "draft",
        "enums": {enum.__name__: [member.value for member in enum] for enum in ENUMS},
        "transitions": {
            "ConfigState": _table(ConfigState, CONFIG_TRANSITIONS),
            "TransmitterState": _table(TransmitterState, TRANSMITTER_TRANSITIONS),
            "ProfileState": _table(ProfileState, PROFILE_TRANSITIONS),
        },
        "mute_confirmation": _mute_cases(),
        "never_copied": sorted(NEVER_COPIED),
        "responses": responses(),
        "permissions": {permission.value: [role.value for role in roles] for permission, roles in DEFAULT_PERMISSIONS.items()},
    }
