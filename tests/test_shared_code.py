# =============================================================================
# SYNWAVE - tests/test_shared_code.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import export_model  # noqa: E402
from synwave_core.model import model  # noqa: E402
from synwave_core.permissions import DEFAULT_PERMISSIONS, Permission  # noqa: E402
from synwave_core.states import Role  # noqa: E402


def shared_module() -> dict:
    scope: dict = {}
    text = (ROOT / "schemas" / "generated" / "shared.py").read_text(encoding="utf-8")
    ast.parse(text)
    exec(compile(text, "shared.py", "exec"), scope)  # noqa: S102 - a file of this repository
    return scope


class SharedCodeTest(unittest.TestCase):
    def test_the_committed_files_are_up_to_date(self):
        for path, text in export_model.outputs().items():
            self.assertEqual(path.read_text(encoding="utf-8"), text, f"{path.name}: run python tools/export_model.py")

    def test_the_python_copy_reads_as_the_model(self):
        scope, data = shared_module(), model()
        for name, values in data["enums"].items():
            self.assertEqual([member.value for member in scope[name]], values, name)
        self.assertEqual({str(code): {"http": http, "retryable": again} for code, (http, again) in scope["API_ANSWERS"].items()},
                         data["responses"]["api_errors"])
        self.assertEqual({str(p): [str(r) for r in roles] for p, roles in scope["DEFAULT_PERMISSIONS"].items()},
                         data["permissions"])
        for name, table in data["transitions"].items():
            constant = {"ConfigState": "CONFIG", "TransmitterState": "TRANSMITTER", "ProfileState": "PROFILE"}[name]
            self.assertEqual({str(s): [str(n) for n in after] for s, after in scope[f"{constant}_TRANSITIONS"].items()}, table)

    def test_every_enum_has_a_name_in_each_language(self):
        files = {name: (ROOT / "schemas" / "generated" / name).read_text(encoding="utf-8")
                 for name in ("shared.ts", "shared.py", "shared.hpp")}
        for name, values in model()["enums"].items():
            for value in values:
                for file, text in files.items():
                    self.assertIn(f'"{value}"', text, f"{file} lacks {name}.{value}")


class PermissionTest(unittest.TestCase):
    def test_every_permission_has_its_roles(self):
        self.assertEqual(set(DEFAULT_PERMISSIONS), set(Permission))
        for permission, roles in DEFAULT_PERMISSIONS.items():
            self.assertEqual(len(roles), len(set(roles)), permission)

    def test_the_auditor_reads_the_audit_and_nothing_else(self):
        self.assertEqual([p for p, roles in DEFAULT_PERMISSIONS.items() if Role.AUDITOR in roles], [Permission.AUDIT])

    def test_clearing_a_fault_is_not_for_operators(self):
        self.assertNotIn(Role.OPERATOR, DEFAULT_PERMISSIONS[Permission.CLEAR_FAULT])
        self.assertEqual(DEFAULT_PERMISSIONS[Permission.ARM], (Role.OPERATOR,))
        self.assertEqual(DEFAULT_PERMISSIONS[Permission.TRANSMIT], (Role.OPERATOR,))

    def test_only_the_administrator_raises_the_level_ceiling(self):
        self.assertEqual(DEFAULT_PERMISSIONS[Permission.LEVEL_CEILING], (Role.ADMINISTRATOR,))


if __name__ == "__main__":
    unittest.main()
