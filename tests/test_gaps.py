# =============================================================================
# SYNWAVE - tests/test_gaps.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Second round of gap tests: exact bounds, booleans that are not numbers, values that are not objects, and file endings."""
import copy
import json
import unittest
from pathlib import Path

from synwave_core.alarms import Alarm, Severity, events_missed
from synwave_core.envelope import check_envelope
from synwave_core.errors import ErrorCode
from synwave_core.schema import errors, load_schema
from synwave_core.states import ConfigState
from synwave_core.transactions import CommitGuard, Transaction, TransactionError, TransactionLog, commit_blockers, readback
from synwave_core.transmitter import RfCondition, Signal, TransmitterState, TxCondition, rf_condition, state_after_restart, tx_blockers

ROOT = Path(__file__).resolve().parent.parent
ENVELOPE = json.loads((ROOT / "schemas" / "conformance" / "envelope.json").read_text(encoding="utf-8"))["valid"][0]


def txn(**changes) -> Transaction:
    values = {"txn_id": "t-1", "boot_id": "boot-a", "base_generation": 3, "target_generation": 4, "payload_digest": "d1"}
    return Transaction(**{**values, **changes})


class SchemaBoundsTest(unittest.TestCase):
    def test_a_boolean_is_neither_an_integer_nor_a_number(self):
        for kind in ("integer", "number"):
            for value in (True, False):
                self.assertTrue(errors(value, {"type": kind}), f"{value!r} as {kind}")
        self.assertEqual(errors(True, {"type": "boolean"}), [])

    def test_a_whole_float_is_a_number_and_not_an_integer(self):
        self.assertEqual(errors(3.0, {"type": "number"}), [])
        self.assertTrue(errors(3.0, {"type": "integer"}))

    def test_a_list_of_types_accepts_each_and_refuses_the_rest(self):
        schema = {"type": ["number", "null"]}
        self.assertEqual(errors(None, schema), [])
        self.assertEqual(errors(0, schema), [])
        for value in ("1", [], {}, True):
            self.assertTrue(errors(value, schema), repr(value))

    def test_the_minimum_is_inclusive(self):
        schema = {"type": "integer", "minimum": 0}
        self.assertEqual(errors(0, schema), [])
        self.assertTrue(errors(-1, schema))
        self.assertEqual(errors(0.0, {"type": "number", "minimum": 0.0}), [])
        self.assertTrue(errors(-0.001, {"type": "number", "minimum": 0}))

    def test_the_minimum_never_applies_to_a_text(self):
        self.assertEqual(errors("a", {"type": "string", "minimum": 5}), [])

    def test_a_text_of_exactly_the_minimum_length_is_enough(self):
        schema = {"type": "string", "minLength": 3}
        self.assertEqual(errors("abc", schema), [])
        self.assertTrue(errors("ab", schema))
        self.assertTrue(errors("", {"type": "string", "minLength": 1}))

    def test_a_value_that_is_not_an_object_is_refused_with_one_message(self):
        schema = load_schema("envelope")
        for value in (None, [], "text", 0, 1.5, True):
            found = errors(value, schema)
            self.assertEqual(len(found), 1, repr(value))
            self.assertIn("not of type object", found[0])

    def test_a_required_key_with_a_null_value_is_present(self):
        schema = {"type": "object", "required": ["a"], "properties": {"a": {"type": ["null", "string"]}}}
        self.assertEqual(errors({"a": None}, schema), [])
        self.assertEqual(errors({}, schema), ["$: a is missing"])

    def test_the_place_of_a_nested_error_is_reported(self):
        envelope = copy.deepcopy(ENVELOPE)
        envelope["protocol_version"]["major"] = -1
        self.assertEqual(errors(envelope, load_schema("envelope")), ["$.protocol_version.major: below 0"])

    def test_the_date_and_time_needs_a_zone_and_a_separator(self):
        schema = {"type": "string", "format": "date-time"}
        for good in ("2026-01-01T00:00:00Z", "2026-01-01T00:00:00+01:00", "2026-01-01T00:00:00.5-05:00"):
            self.assertEqual(errors(good, schema), [], good)
        for bad in ("", "T", "2026-01-01", "2026-01-01T00:00:00", "2026-01-01 00:00:00Z", "2026-13-01T00:00:00Z", "now"):
            self.assertTrue(errors(bad, schema), bad)

    def test_the_condition_of_an_if_is_checked_before_its_then(self):
        schema = {"type": "object", "if": {"properties": {"q": {"const": "OK"}}, "required": ["q"]}, "then": {"required": ["v"]}}
        self.assertEqual(errors({"q": "BAD"}, schema), [])
        self.assertEqual(errors({"q": "OK", "v": 1}, schema), [])
        self.assertEqual(errors({"q": "OK"}, schema), ["$: v is missing"])


class EnvelopeEdgesTest(unittest.TestCase):
    def check(self, envelope, **kwargs):
        return check_envelope(envelope, major=0, boot_id="boot-a", **kwargs)

    def test_anything_that_is_not_an_object_is_a_bad_schema(self):
        for value in (None, [], [ENVELOPE], "text", 0, 1.5, True):
            self.assertEqual(self.check(value), ErrorCode.BAD_SCHEMA, repr(value))

    def test_a_major_that_is_not_an_integer_is_a_bad_schema_not_a_bad_version(self):
        for major in ("0", "1", 1.0, None, False, [0]):
            envelope = copy.deepcopy(ENVELOPE)
            envelope["protocol_version"]["major"] = major
            self.assertEqual(self.check(envelope), ErrorCode.BAD_SCHEMA, repr(major))

    def test_a_protocol_version_that_is_not_an_object_is_a_bad_schema(self):
        for version in (None, 0, "0.1", [0, 1], True):
            envelope = copy.deepcopy(ENVELOPE)
            envelope["protocol_version"] = version
            self.assertEqual(self.check(envelope), ErrorCode.BAD_SCHEMA, repr(version))

    def test_the_version_is_judged_before_anything_else(self):
        envelope = copy.deepcopy(ENVELOPE)
        envelope["protocol_version"]["major"] = 7
        del envelope["boot_id"]
        self.assertEqual(self.check(envelope), ErrorCode.BAD_VERSION)

    def test_the_length_is_only_compared_when_one_is_given(self):
        self.assertIsNone(self.check(ENVELOPE))
        self.assertIsNone(self.check(ENVELOPE, payload_length=0))
        self.assertEqual(self.check(ENVELOPE, payload_length=1), ErrorCode.BAD_LENGTH)
        self.assertEqual(self.check(ENVELOPE, payload_length=-1), ErrorCode.BAD_LENGTH)

    def test_the_boot_is_judged_before_the_length(self):
        self.assertEqual(check_envelope(ENVELOPE, major=0, boot_id="boot-b", payload_length=9), ErrorCode.STALE_CONTEXT)

    def test_the_boot_identity_is_compared_exactly(self):
        for other in ("", "Boot-a", "boot-a ", "boot-a\n"):
            self.assertEqual(check_envelope(ENVELOPE, major=0, boot_id=other), ErrorCode.STALE_CONTEXT, repr(other))

    def test_a_negative_length_or_generation_in_the_envelope_is_a_bad_schema(self):
        for key in ("payload_length", "config_generation"):
            envelope = copy.deepcopy(ENVELOPE)
            envelope[key] = -1
            self.assertEqual(self.check(envelope), ErrorCode.BAD_SCHEMA, key)
            envelope[key] = True
            self.assertEqual(self.check(envelope), ErrorCode.BAD_SCHEMA, key)


class SignalEdgesTest(unittest.TestCase):
    def test_freshness_includes_zero_and_the_limit_and_excludes_both_sides(self):
        self.assertTrue(Signal(True, 0, 100).holds())
        self.assertTrue(Signal(True, 100, 100).holds())
        self.assertFalse(Signal(True, 101, 100).holds())
        self.assertFalse(Signal(True, -1, 100).holds())
        self.assertTrue(Signal(True, 0, 0).holds())
        self.assertFalse(Signal(True, 1, 0).holds())
        self.assertFalse(Signal(True, 0, -1).holds())

    def test_only_a_true_value_holds(self):
        for value in (False, None):
            self.assertFalse(Signal(value, 0, 100).holds())
        self.assertFalse(Signal(True, None, 100).holds())

    def test_a_value_that_is_only_truthy_does_not_hold(self):
        for value in (1, "yes", [1]):
            self.assertFalse(Signal(value, 0, 100).holds(), repr(value))

    def test_a_reading_that_is_not_a_number_is_stale(self):
        nan = float("nan")
        self.assertFalse(Signal(True, nan, 100).holds())
        self.assertFalse(Signal(True, 0, nan).holds())

    def test_nothing_known_blocks_every_condition_in_order(self):
        self.assertEqual(tx_blockers({}), tuple(TxCondition))
        self.assertEqual(len(tuple(TxCondition)), 14)

    def test_one_stale_condition_blocks_alone(self):
        signals = {c: Signal(True, 0, 100) for c in TxCondition}
        self.assertEqual(tx_blockers(signals), ())
        signals[TxCondition.PA_READY] = Signal(True, 101, 100)
        self.assertEqual(tx_blockers(signals), (TxCondition.PA_READY,))
        del signals[TxCondition.DAC_READY]
        self.assertEqual(tx_blockers(signals), (TxCondition.DAC_READY, TxCondition.PA_READY))


class RfConditionEdgesTest(unittest.TestCase):
    def test_every_state_with_each_feedback(self):
        for state in TransmitterState:
            muted = rf_condition(state, True)
            live = rf_condition(state, False)
            if state is TransmitterState.TX_ACTIVE:
                self.assertEqual((muted, live), (RfCondition.UNKNOWN, RfCondition.ACTIVE))
            elif state is TransmitterState.FAULT_MUTED:
                self.assertEqual((muted, live), (RfCondition.FAULT_MUTED, RfCondition.UNKNOWN))
            else:
                self.assertEqual((muted, live), (RfCondition.MUTED, RfCondition.UNKNOWN), state)

    def test_a_missing_reading_is_unknown_for_any_state(self):
        for state in list(TransmitterState) + [None]:
            self.assertEqual(rf_condition(state, None), RfCondition.UNKNOWN)
        self.assertEqual(rf_condition(None, True), RfCondition.UNKNOWN)
        self.assertEqual(rf_condition(None, False), RfCondition.UNKNOWN)

    def test_a_restart_never_resumes_any_state(self):
        for state in list(TransmitterState) + [None]:
            self.assertIn(state_after_restart(state), (TransmitterState.STOPPED, TransmitterState.FAULT_MUTED))
        self.assertEqual(state_after_restart(TransmitterState.TX_ACTIVE), TransmitterState.STOPPED)
        self.assertEqual(state_after_restart(TransmitterState.RECOVERY_REQUIRED), TransmitterState.FAULT_MUTED)


class TransactionEdgesTest(unittest.TestCase):
    GOOD = {"boot_id": "boot-a", "active_generation": 3, "staged_digest": "d1", "expired": False, "mute_confirmed": True,
            "disarmed": True, "hardware_compatible": True, "latched_fault": False}

    def test_a_flag_that_is_only_truthy_or_falsy_blocks(self):
        prepared = txn(state=ConfigState.PREPARED)
        for key, value in (("expired", 0), ("mute_confirmed", 1), ("disarmed", "yes"), ("hardware_compatible", 1),
                           ("latched_fault", 0)):
            self.assertTrue(commit_blockers(prepared, **{**self.GOOD, key: value}), key)

    def test_the_target_generation_must_be_exactly_one_more(self):
        for target in (3, 5, 0, 4 + 10):
            blockers = commit_blockers(txn(state=ConfigState.PREPARED, target_generation=target), **self.GOOD)
            self.assertEqual(blockers, (CommitGuard.TARGET_GENERATION,), target)

    def test_several_failures_are_listed_in_the_order_of_the_guards(self):
        blockers = commit_blockers(txn(state=ConfigState.CREATED), **{**self.GOOD, "latched_fault": True, "boot_id": "x"})
        self.assertEqual(blockers, (CommitGuard.VALIDATED_AND_PREPARED, CommitGuard.SAME_BOOT, CommitGuard.NO_LATCHED_FAULT))

    def test_the_readback_needs_both_the_digest_and_the_generation(self):
        committed = txn(state=ConfigState.COMMITTED)
        self.assertEqual(readback(committed, "d1", 4).state, ConfigState.COMPLETE)
        for digest, generation in (("d1", 3), ("d1", 5), ("d1", None), (None, 4), (None, None), ("D1", 4), ("d1", True)):
            self.assertEqual(readback(committed, digest, generation).state, ConfigState.ROLLBACK_REQUIRED, (digest, generation))

    def test_the_readback_refuses_every_state_but_committed(self):
        for state in ConfigState:
            if state is ConfigState.COMMITTED:
                continue
            with self.assertRaises(TransactionError, msg=str(state)) as caught:
                readback(txn(state=state), "d1", 4)
            self.assertIsNone(caught.exception.code)

    def test_a_transaction_of_another_boot_is_never_stored(self):
        log = TransactionLog("boot-a")
        with self.assertRaises(TransactionError) as caught:
            log.submit(txn(boot_id="boot-b"))
        self.assertEqual(caught.exception.code, ErrorCode.STALE_CONTEXT)
        self.assertEqual(log.interrupt(), [])

    def test_a_repeat_returns_the_record_even_after_the_state_moved(self):
        log = TransactionLog("boot-a")
        first, new = log.submit(txn())
        self.assertTrue(new)
        log.record(txn(state=ConfigState.STAGED))
        again, new = log.submit(txn())
        self.assertFalse(new)
        self.assertEqual(again.state, ConfigState.STAGED)
        self.assertEqual(first.state, ConfigState.CREATED)

    def test_the_same_id_with_any_other_digest_conflicts(self):
        log = TransactionLog("boot-a")
        log.submit(txn())
        for digest in ("d2", "", "D1"):
            with self.assertRaises(TransactionError) as caught:
                log.submit(txn(payload_digest=digest))
            self.assertEqual(caught.exception.code, ErrorCode.TXN_CONFLICT, digest)

    def test_recording_an_unknown_or_changed_transaction_conflicts(self):
        log = TransactionLog("boot-a")
        with self.assertRaises(TransactionError) as caught:
            log.record(txn())
        self.assertEqual(caught.exception.code, ErrorCode.TXN_CONFLICT)
        log.submit(txn())
        for changes in ({"target_generation": 9}, {"base_generation": 0}, {"boot_id": "boot-b"}, {"payload_digest": "x"}):
            with self.assertRaises(TransactionError, msg=str(changes)):
                log.record(txn(state=ConfigState.STAGED, **changes))

    def test_recording_the_same_state_again_is_allowed(self):
        log = TransactionLog("boot-a")
        log.submit(txn())
        log.record(txn())
        self.assertEqual(log.submit(txn())[0].state, ConfigState.CREATED)

    def test_an_interruption_keeps_what_is_committed_and_is_repeatable(self):
        log = TransactionLog("boot-a")
        for index, state in enumerate(ConfigState):
            log.submit(txn(txn_id=f"t-{index}", state=state))
        dropped = log.interrupt()
        self.assertTrue(dropped)
        self.assertTrue(all(item.state is ConfigState.ABORTED for item in dropped))
        self.assertEqual(log.interrupt(), [])


class AlarmEdgesTest(unittest.TestCase):
    def alarm(self, **changes) -> Alarm:
        values = {"alarm_id": "a-1", "code": "OVERTEMP", "severity": Severity.CRITICAL, "source": "pa"}
        return Alarm(**{**values, **changes})

    def test_a_missed_count_at_the_edges(self):
        self.assertEqual(events_missed("b", 0, "b", 1), 0)
        self.assertEqual(events_missed("b", 0, "b", 2), 1)
        self.assertEqual(events_missed("b", 5, "b", 5), 0)
        self.assertEqual(events_missed("b", 5, "b", 0), 0)
        self.assertEqual(events_missed("b", 0, "b", 0), 0)

    def test_first_contact_or_another_boot_needs_a_full_snapshot(self):
        self.assertIsNone(events_missed(None, None, "b", 0))
        self.assertIsNone(events_missed("b", None, "b", 7))
        self.assertIsNone(events_missed("a", 3, "b", 4))
        self.assertIsNone(events_missed(None, 3, "b", 4))

    def test_an_acknowledgement_needs_a_non_empty_actor_and_changes_nothing_else(self):
        alarm = self.alarm(latched=True)
        with self.assertRaises(ValueError):
            alarm.acknowledge("")
        seen = alarm.acknowledge("ana")
        self.assertEqual((seen.active, seen.latched, seen.acknowledged_by), (True, True, "ana"))
        self.assertIsNone(alarm.acknowledged_by)

    def test_clearing_needs_the_verified_condition_and_a_latched_one_also_an_authorisation(self):
        plain, latched = self.alarm(), self.alarm(latched=True)
        self.assertFalse(plain.clear(condition_verified=True).active)
        self.assertTrue(plain.clear(condition_verified=False).active)
        self.assertTrue(plain.clear(condition_verified=False, authorised=True).active)
        self.assertTrue(latched.clear(condition_verified=True).active)
        self.assertTrue(latched.clear(condition_verified=False, authorised=True).active)
        self.assertFalse(latched.clear(condition_verified=True, authorised=True).active)

    def test_a_truthy_verification_that_is_not_a_boolean_is_still_taken_as_given_only_when_true(self):
        # Documents the present behaviour: the flags are keyword-only booleans; None and 0 never clear.
        self.assertTrue(self.alarm().clear(condition_verified=None).active)
        self.assertTrue(self.alarm().clear(condition_verified=0).active)


class NonFiniteTest(unittest.TestCase):
    """JSON cannot carry NaN or infinity, so neither is a number for the checker, and neither can make a signal fresh."""

    def test_nan_and_infinity_are_not_numbers_but_the_largest_float_is(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            self.assertTrue(errors(value, {"type": "number"}), repr(value))
            self.assertTrue(errors(value, {"type": ["number", "null"]}), repr(value))
        self.assertEqual(errors(1.7976931348623157e308, {"type": "number"}), [])
        self.assertEqual(errors(10**400, {"type": "number"}), [])

    def test_a_reading_that_is_not_finite_is_refused_even_when_valid(self):
        vectors = json.loads((ROOT / "schemas" / "conformance" / "telemetry.json").read_text(encoding="utf-8"))["valid"]
        reading = next(item for item in vectors if item.get("quality") == "VALID" and isinstance(item.get("value"), (int, float)))
        self.assertEqual(errors(reading, load_schema("telemetry")), [])
        for value in (float("nan"), float("inf"), float("-inf")):
            self.assertTrue(errors({**reading, "value": value}, load_schema("telemetry")), repr(value))

    def test_a_boolean_major_is_a_bad_schema_never_a_bad_version(self):
        for major in (0, 1):
            envelope = copy.deepcopy(ENVELOPE)
            envelope["protocol_version"]["major"] = True
            self.assertEqual(check_envelope(envelope, major=major, boot_id="boot-a"), ErrorCode.BAD_SCHEMA)

    def test_a_signal_with_an_infinite_age_or_limit_never_holds(self):
        inf, nan = float("inf"), float("nan")
        self.assertFalse(Signal(True, inf, inf).holds())
        self.assertFalse(Signal(True, 5, inf).holds())
        self.assertFalse(Signal(True, inf, 100).holds())
        self.assertFalse(Signal(True, -inf, 100).holds())
        self.assertFalse(Signal(True, 0, nan).holds())
        self.assertFalse(Signal(True, nan, nan).holds())

    def test_a_signal_with_a_boolean_age_or_limit_never_holds(self):
        self.assertFalse(Signal(True, True, 100).holds())
        self.assertFalse(Signal(True, False, 100).holds())
        self.assertFalse(Signal(True, 0, True).holds())

    def test_a_signal_with_a_whole_float_age_still_holds(self):
        self.assertTrue(Signal(True, 99.5, 100).holds())
        self.assertTrue(Signal(True, 100.0, 100).holds())

    def test_a_condition_that_is_not_finite_blocks_the_transmit_permission(self):
        signals = {c: Signal(True, 0, 100) for c in TxCondition}
        signals[TxCondition.WATCHDOG_OK] = Signal(True, float("inf"), float("inf"))
        self.assertEqual(tx_blockers(signals), (TxCondition.WATCHDOG_OK,))


class FileEndingsTest(unittest.TestCase):
    SUFFIXES = {".py", ".json", ".yaml", ".md", ".toml", ".sh", ".bat"}
    SKIP = {".git", "__pycache__", "images"}

    def files(self):
        for path in sorted(ROOT.rglob("*")):
            if path.is_file() and path.suffix in self.SUFFIXES and not self.SKIP.intersection(path.relative_to(ROOT).parts):
                yield path

    def test_every_text_file_ends_with_exactly_one_line_break(self):
        checked = 0
        for path in self.files():
            data = path.read_bytes()
            checked += 1
            self.assertTrue(data.endswith(b"\n"), f"{path.relative_to(ROOT)} has no final line break")
            self.assertFalse(data.endswith(b"\n\n"), f"{path.relative_to(ROOT)} ends with a blank line")
        self.assertGreater(checked, 40)

    def test_the_contract_and_conformance_documents_use_plain_line_feeds_and_no_byte_order_mark(self):
        for path in self.files():
            if path.suffix not in {".json", ".yaml", ".py", ".md"}:
                continue
            data = path.read_bytes()
            self.assertNotIn(b"\r", data, f"{path.relative_to(ROOT)} has carriage returns")
            self.assertFalse(data.startswith(b"\xef\xbb\xbf"), f"{path.relative_to(ROOT)} has a byte order mark")


if __name__ == "__main__":
    unittest.main()
