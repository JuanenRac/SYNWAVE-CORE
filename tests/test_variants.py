# =============================================================================
# SYNWAVE - tests/test_variants.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import unittest
from pathlib import Path

from synwave_core.variants import DacModule, Limits, PaProfile, PaRow, Refusal, Request, VariantProfile, check

VECTORS = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "conformance" / "variants.json")
                     .read_text(encoding="utf-8"))
LIMITS = Limits(**VECTORS["variant_limits"])
CAPABILITIES = Limits(**VECTORS["capabilities"])
PA = PaProfile(tuple(PaRow(**row) for row in VECTORS["pa_rows"]), released=True)
PRO = VariantProfile(DacModule.PRO, LIMITS, released=True)


class VariantRulesTest(unittest.TestCase):
    def test_the_conformance_cases(self):
        for case in VECTORS["cases"]:
            request = Request(case["fm"], case["dab"], case.get("average_power_w"), case.get("useful_modules"))
            read = None if case["module_read"] is None else DacModule(case["module_read"])
            has_pa = case.get("pa", False)
            found = check(request, read, VariantProfile(DacModule(case["variant"]), LIMITS, released=True),
                          CAPABILITIES, PA if has_pa else None, has_pa=has_pa)
            self.assertEqual([r.value for r in found], case["refusals"], case["why"])

    def test_a_missing_figure_refuses(self):
        request = Request(1, 0)
        self.assertEqual(check(request, DacModule.PRO, None, CAPABILITIES), (Refusal.PROFILE_MISSING,))
        self.assertEqual(check(request, DacModule.PRO, PRO, CAPABILITIES, None, has_pa=True), (Refusal.PROFILE_MISSING,))
        self.assertIn(Refusal.CHANNEL_COUNT_TOO_HIGH, check(request, DacModule.PRO, PRO, None))
        self.assertIn(Refusal.CHANNEL_COUNT_TOO_HIGH, check(request, DacModule.PRO, PRO, Limits(None, 5)))
        self.assertEqual(check(Request(0, 1), DacModule.PRO, PRO, Limits(None, 5)), ())

    def test_the_smallest_maximum_wins(self):
        self.assertIn(Refusal.CHANNEL_COUNT_TOO_HIGH, check(Request(5, 0), DacModule.PRO, PRO, Limits(4, 5)))

    def test_an_unreleased_profile_needs_service(self):
        draft = VariantProfile(DacModule.PRO, LIMITS)
        self.assertEqual(check(Request(1, 0), DacModule.PRO, draft, CAPABILITIES), (Refusal.PROFILE_NOT_RELEASED,))
        self.assertEqual(check(Request(1, 0), DacModule.PRO, draft, CAPABILITIES, service=True), ())

    def test_bad_numbers_are_refused(self):
        for request in (Request(-1, 2), Request(True, 0), Request(1.5, 0)):
            self.assertEqual(check(request, DacModule.PRO, PRO, CAPABILITIES), (Refusal.BAD_REQUEST,))
        for power in (None, float("nan"), -1):
            request = Request(4, 0, power, 2)
            self.assertIn(Refusal.BAD_REQUEST, check(request, DacModule.PRO, PRO, CAPABILITIES, PA, has_pa=True))


if __name__ == "__main__":
    unittest.main()
