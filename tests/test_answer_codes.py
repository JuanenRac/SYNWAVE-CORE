# =============================================================================
# SYNWAVE - tests/test_answer_codes.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Every code of the list of answers is either named by a route of the server contract or set apart with its reason."""
import re
import unittest

from synwave_core.responses import HTTP_STATUS, ApiCode
from test_openapi import document, operations, walk


def resolve(contract: dict, reference: str):
    node = contract
    for part in reference.removeprefix("#/").split("/"):
        node = node[part]
    return node


def named_by_routes(contract: dict) -> dict[str, set[str]]:
    """code -> the statuses of the routes whose answer (or own description) names it."""
    found: dict[str, set[str]] = {}
    for method, path, item in operations(contract):
        for status, answer in item["responses"].items():
            if status[0] == "2":
                continue
            if "$ref" in answer:
                answer = resolve(contract, answer["$ref"])
            for node in walk(answer):
                if isinstance(node, str):
                    for name in re.findall(r"[A-Z]+(?:_[A-Z]+)*", node):
                        found.setdefault(name, set()).add(status)
        for name in re.findall(r"[A-Z]+(?:_[A-Z]+)*", item.get("description", "")):
            found.setdefault(name, set())
    return {code.value: found[code.value] for code in ApiCode if code.value in found}


class AnswerCodesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = document()
        cls.catalogue = cls.contract["components"]["schemas"]["ApiErrorCode"]
        cls.reserved = cls.catalogue["x-synwave-reserved-codes"]
        cls.named = named_by_routes(cls.contract)

    def test_every_code_has_a_route_or_is_set_apart(self):
        self.assertEqual({code.value for code in ApiCode} - set(self.named), set(self.reserved))

    def test_a_reserved_code_says_why_and_exists(self):
        for code, reason in self.reserved.items():
            self.assertIn(ApiCode(code), HTTP_STATUS)
            self.assertTrue(reason.strip(), code)

    def test_a_route_that_names_a_code_in_an_answer_uses_its_status(self):
        for code, statuses in self.named.items():
            if statuses:
                self.assertIn(str(HTTP_STATUS[ApiCode(code)]), statuses, code)


if __name__ == "__main__":
    unittest.main()
