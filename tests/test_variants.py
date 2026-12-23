# =============================================================================
# SYNWAVE - tests/test_variants.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from synwave_core.variants import DacModule, Limits, PaProfile, PaRow, Refusal, Request, VariantProfile, check, load

VECTORS = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "conformance" / "variants.json")
                     .read_text(encoding="utf-8"))
LIMITS = Limits(**VECTORS["variant_limits"])
CAPABILITIES = Limits(**VECTORS["capabilities"])
PA = PaProfile(tuple(PaRow(**row) for row in VECTORS["pa_rows"]), released=True)
PRO = VariantProfile(DacModule.PRO, LIMITS, released=True, both_bands=True)


class VariantRulesTest(unittest.TestCase):
    def test_the_conformance_cases(self):
        for case in VECTORS["cases"]:
            request = Request(case["fm"], case["dab"], case.get("average_power_w"), case.get("useful_modules"))
            read = None if case["module_read"] is None else DacModule(case["module_read"])
            has_pa = case.get("pa", False)
            found = check(request, read, VariantProfile(DacModule(case["variant"]), LIMITS, True, case["both_bands"]),
                          CAPABILITIES, PA if has_pa else None, has_pa=has_pa)
            self.assertEqual([r.value for r in found], case["refusals"], case["why"])

    def test_a_missing_figure_refuses(self):
        request = Request(1, 0)
        self.assertEqual(check(request, DacModule.PRO, None, CAPABILITIES), (Refusal.PROFILE_MISSING,))
        self.assertEqual(check(request, DacModule.PRO, PRO, CAPABILITIES, None, has_pa=True), (Refusal.PROFILE_MISSING,))
        self.assertIn(Refusal.CHANNEL_COUNT_TOO_HIGH, check(request, DacModule.PRO, PRO, None))
        self.assertIn(Refusal.CHANNEL_COUNT_TOO_HIGH, check(request, DacModule.PRO, PRO, Limits(None, 2)))
        self.assertEqual(check(Request(0, 1), DacModule.PRO, PRO, Limits(None, 2)), ())

    def test_the_smallest_maximum_wins(self):
        self.assertIn(Refusal.CHANNEL_COUNT_TOO_HIGH, check(Request(2, 0), DacModule.PRO, PRO, Limits(1, 2)))

    def test_an_unreleased_profile_needs_service(self):
        draft = VariantProfile(DacModule.PRO, LIMITS)
        self.assertEqual(check(Request(1, 0), DacModule.PRO, draft, CAPABILITIES), (Refusal.PROFILE_NOT_RELEASED,))
        self.assertEqual(check(Request(1, 0), DacModule.PRO, draft, CAPABILITIES, service=True), ())

    def test_bad_numbers_are_refused(self):
        for request in (Request(-1, 2), Request(True, 0), Request(1.5, 0)):
            self.assertEqual(check(request, DacModule.PRO, PRO, CAPABILITIES), (Refusal.BAD_REQUEST,))
        for power in (None, float("nan"), -1):
            request = Request(2, 0, power, 7)
            self.assertIn(Refusal.BAD_REQUEST, check(request, DacModule.PRO, PRO, CAPABILITIES, PA, has_pa=True))


class PrivateFileTest(unittest.TestCase):
    """The figures of a unit come from a file outside the repository; the ones written here are invented."""

    def read(self, document):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "figures.json"
            path.write_text(document if isinstance(document, str) else json.dumps(document), encoding="utf-8")
            return load(path)

    def test_without_a_file_there_is_no_profile(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            figures = load()
        self.assertEqual((figures.variants, figures.pa), ({}, None))
        found = check(Request(1, 0), DacModule.PRO, figures.variants.get(DacModule.PRO), CAPABILITIES)
        self.assertEqual(found, (Refusal.PROFILE_MISSING,))

    def test_the_file_named_in_the_environment_is_read(self):
        document = {"variants": {"ECO": {"max_fm": 2, "max_dab": 1, "released": True}},
                    "pa": {"released": True, "rows": VECTORS["pa_rows"]}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "figures.json"
            path.write_text(json.dumps(document), encoding="utf-8")
            with mock.patch.dict(os.environ, {"SYNWAVE_VARIANTS_FILE": str(path)}):
                figures = load()
        profile = figures.variants[DacModule.ECO]
        self.assertEqual((profile.limits, profile.released, profile.both_bands), (Limits(2, 1), True, False))
        self.assertEqual(figures.pa, PA)

    def test_a_file_that_is_not_understood_raises(self):
        for document in ("not json", [], {"other": 1}, {"variants": {"NEW": {}}}, {"variants": {"ECO": {"max_fm": -1}}},
                         {"variants": {"ECO": {"max_fn": 1}}}, {"pa": {"rows": [{**VECTORS["pa_rows"][0], "fm": "2"}]}}):
            with self.assertRaises((ValueError, TypeError), msg=repr(document)):
                self.read(document)
        with self.assertRaises(OSError):
            load("no-such-file.json")


if __name__ == "__main__":
    unittest.main()
