# =============================================================================
# SYNWAVE - tools/export_model.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Writes schemas/conformance/model.json from the Python model.

    python tools/export_model.py            # writes the file
    python tools/export_model.py --check    # exit 1 when the file is out of date
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from synwave_core.model import model  # noqa: E402

TARGET = ROOT / "schemas" / "conformance" / "model.json"


def render() -> str:
    return json.dumps(model(), indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        current = TARGET.read_text(encoding="utf-8") if TARGET.is_file() else ""
        print("MODEL=PASS" if current == render() else "MODEL=FAIL run python tools/export_model.py")
        return 0 if current == render() else 1
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(render(), encoding="utf-8", newline="\n")
    print(f"MODEL=WRITTEN {TARGET.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
