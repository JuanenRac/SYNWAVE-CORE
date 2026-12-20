# =============================================================================
# SYNWAVE - src/synwave_core/profiles.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Life cycle of a transmission profile and the outcome of its validation."""
from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum


class ProfileState(StrEnum):
    DRAFT = "DRAFT"
    VALIDATING = "VALIDATING"
    VALIDATED = "VALIDATED"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"
    ARCHIVED = "ARCHIVED"


class RuleResult(StrEnum):
    PASS = "PASS"
    WARNING = "WARNING"
    BLOCK = "BLOCK"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_EVALUATED = "NOT_EVALUATED"


_P = ProfileState

PROFILE_TRANSITIONS: dict[ProfileState, frozenset[ProfileState]] = {
    _P.DRAFT: frozenset({_P.VALIDATING, _P.ARCHIVED}),
    _P.VALIDATING: frozenset({_P.VALIDATED, _P.REJECTED}),
    # A change of hardware, engine or rules asks for the same revision to be evaluated again.
    _P.VALIDATED: frozenset({_P.VALIDATING, _P.SUPERSEDED, _P.ARCHIVED}),
    _P.REJECTED: frozenset({_P.SUPERSEDED, _P.ARCHIVED}),
    _P.SUPERSEDED: frozenset({_P.ARCHIVED}),
    _P.ARCHIVED: frozenset(),
}


def can_move(current: ProfileState, new: ProfileState) -> bool:
    return new in PROFILE_TRANSITIONS[current]


def editable(state: ProfileState) -> bool:
    """Only a draft is edited; any other change is a new revision."""
    return state is _P.DRAFT


def passes(results: Iterable[RuleResult]) -> bool:
    """True when a report has rules, none blocks and none is left without evaluation."""
    results = list(results)
    return bool(results) and not {RuleResult.BLOCK, RuleResult.NOT_EVALUATED}.intersection(results)
