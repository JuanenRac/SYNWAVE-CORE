# =============================================================================
# SYNWAVE - tests/test_alarms.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import unittest

from synwave_core.alarms import Alarm, Severity, events_missed


def alarm(latched: bool = False) -> Alarm:
    return Alarm("a-1", "EXAMPLE", Severity.CRITICAL, "simulator", latched=latched)


class AlarmTest(unittest.TestCase):
    def test_acknowledging_does_not_clear(self):
        seen = alarm().acknowledge("operator-1")
        self.assertTrue(seen.active)
        self.assertEqual(seen.acknowledged_by, "operator-1")
        with self.assertRaises(ValueError):
            alarm().acknowledge("")

    def test_clearing_needs_the_cause_gone(self):
        self.assertTrue(alarm().clear(condition_verified=False).active)
        self.assertFalse(alarm().clear(condition_verified=True).active)

    def test_a_latched_alarm_also_needs_authorisation(self):
        self.assertTrue(alarm(latched=True).clear(condition_verified=True).active)
        self.assertTrue(alarm(latched=True).clear(condition_verified=False, authorised=True).active)
        self.assertFalse(alarm(latched=True).clear(condition_verified=True, authorised=True).active)


class SequenceTest(unittest.TestCase):
    def test_gaps_and_reboots(self):
        self.assertEqual(events_missed("boot-a", 4, "boot-a", 5), 0)
        self.assertEqual(events_missed("boot-a", 4, "boot-a", 8), 3)
        self.assertEqual(events_missed("boot-a", 4, "boot-a", 4), 0)
        self.assertIsNone(events_missed("boot-a", 4, "boot-b", 1))
        self.assertIsNone(events_missed(None, None, "boot-a", 1))

if __name__ == "__main__":
    unittest.main()
