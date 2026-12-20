# =============================================================================
# SYNWAVE - tests/test_profiles.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import unittest

from synwave_core.profiles import ProfileState, RuleResult, can_move, editable, passes


class ProfileTest(unittest.TestCase):
    def test_validation_goes_through_validating(self):
        self.assertFalse(can_move(ProfileState.DRAFT, ProfileState.VALIDATED))
        self.assertTrue(can_move(ProfileState.VALIDATING, ProfileState.VALIDATED))
        self.assertTrue(can_move(ProfileState.VALIDATED, ProfileState.VALIDATING))
        self.assertFalse(any(can_move(ProfileState.ARCHIVED, state) for state in ProfileState))

    def test_only_a_draft_is_edited(self):
        self.assertEqual([state for state in ProfileState if editable(state)], [ProfileState.DRAFT])

    def test_a_block_or_a_missing_evaluation_does_not_pass(self):
        self.assertTrue(passes([RuleResult.PASS, RuleResult.WARNING, RuleResult.NOT_APPLICABLE]))
        self.assertFalse(passes([RuleResult.PASS, RuleResult.BLOCK]))
        self.assertFalse(passes([RuleResult.PASS, RuleResult.NOT_EVALUATED]))
        self.assertFalse(passes([]))

if __name__ == "__main__":
    unittest.main()
