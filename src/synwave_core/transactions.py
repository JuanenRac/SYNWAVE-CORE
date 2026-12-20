# =============================================================================
# SYNWAVE - src/synwave_core/transactions.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Configuration transaction: idempotency, stale context, commit guard and readback.

A completed transaction changes parameters only. It never arms and never enables transmission.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum

from .errors import ErrorCode
from .states import ConfigState, can_move

UNCOMMITTED = frozenset({ConfigState.CREATED, ConfigState.STAGED, ConfigState.VALIDATED, ConfigState.PREPARED})


class TransactionError(Exception):
    def __init__(self, code: ErrorCode | None, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Transaction:
    txn_id: str
    boot_id: str
    base_generation: int
    target_generation: int
    payload_digest: str
    state: ConfigState = ConfigState.CREATED

    def move(self, new: ConfigState) -> Transaction:
        """The same transaction in state `new`; raises when the move is not allowed."""
        if not can_move(self.state, new):
            raise TransactionError(None, f"a transaction cannot go from {self.state} to {new}")
        return replace(self, state=new)


class CommitGuard(StrEnum):
    """What has to be true, read now, before a commit."""

    VALIDATED_AND_PREPARED = "VALIDATED_AND_PREPARED"
    NOT_EXPIRED = "NOT_EXPIRED"
    SAME_BOOT = "SAME_BOOT"
    BASE_GENERATION = "BASE_GENERATION"
    TARGET_GENERATION = "TARGET_GENERATION"
    SAME_DIGEST = "SAME_DIGEST"
    MUTE_CONFIRMED = "MUTE_CONFIRMED"
    DISARMED = "DISARMED"
    HARDWARE_COMPATIBLE = "HARDWARE_COMPATIBLE"
    NO_LATCHED_FAULT = "NO_LATCHED_FAULT"


def commit_blockers(txn: Transaction, *, boot_id: str, active_generation: int, staged_digest: str | None, expired: bool | None,
                    mute_confirmed: bool | None, disarmed: bool | None, hardware_compatible: bool | None,
                    latched_fault: bool | None) -> tuple[CommitGuard, ...]:
    """The guards that do not hold; an empty result allows the commit. None means unknown or stale and always blocks."""
    held = {
        CommitGuard.VALIDATED_AND_PREPARED: txn.state is ConfigState.PREPARED,
        CommitGuard.NOT_EXPIRED: expired is False,
        CommitGuard.SAME_BOOT: txn.boot_id == boot_id,
        CommitGuard.BASE_GENERATION: txn.base_generation == active_generation,
        CommitGuard.TARGET_GENERATION: txn.target_generation == txn.base_generation + 1,
        CommitGuard.SAME_DIGEST: staged_digest == txn.payload_digest,
        CommitGuard.MUTE_CONFIRMED: mute_confirmed is True,
        CommitGuard.DISARMED: disarmed is True,
        CommitGuard.HARDWARE_COMPATIBLE: hardware_compatible is True,
        CommitGuard.NO_LATCHED_FAULT: latched_fault is False,
    }
    return tuple(guard for guard, holds in held.items() if not holds)


def readback(txn: Transaction, digest: str | None, generation: int | None) -> Transaction:
    """Ends a committed transaction: complete only when what is read back is what was asked, otherwise roll back."""
    if txn.state is not ConfigState.COMMITTED:
        raise TransactionError(None, f"readback needs a committed transaction, not {txn.state}")
    matches = digest == txn.payload_digest and generation == txn.target_generation
    return txn.move(ConfigState.COMPLETE if matches else ConfigState.ROLLBACK_REQUIRED)


class TransactionLog:
    """The transactions of one boot, so that a repeated request never acts twice."""

    def __init__(self, boot_id: str) -> None:
        self.boot_id = boot_id
        self._known: dict[str, Transaction] = {}

    def submit(self, txn: Transaction) -> tuple[Transaction, bool]:
        """(the transaction on record, True when it is new). A repeat returns the known result without side effects."""
        if txn.boot_id != self.boot_id:
            raise TransactionError(ErrorCode.STALE_CONTEXT, "the transaction belongs to another boot")
        known = self._known.get(txn.txn_id)
        if known is None:
            self._known[txn.txn_id] = txn
            return txn, True
        if known.payload_digest != txn.payload_digest:
            raise TransactionError(ErrorCode.TXN_CONFLICT, "the same txn_id came with another payload")
        return known, False

    def record(self, txn: Transaction) -> None:
        """Stores the next state of a known transaction; nothing else about it may change."""
        known = self._known.get(txn.txn_id)
        if known is None or replace(known, state=txn.state) != txn:
            raise TransactionError(ErrorCode.TXN_CONFLICT, "the transaction is not the one on record")
        if txn.state is not known.state:
            known.move(txn.state)
        self._known[txn.txn_id] = txn

    def interrupt(self) -> list[Transaction]:
        """A reset, a watchdog or a lost link: everything not yet committed is discarded."""
        dropped = [txn.move(ConfigState.ABORTED) for txn in self._known.values() if txn.state in UNCOMMITTED]
        for txn in dropped:
            self._known[txn.txn_id] = txn
        return dropped
