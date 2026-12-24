# =============================================================================
# SYNWAVE - tools/export_model.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Writes schemas/conformance/model.json from the Python model, and from it the shared names of the other languages.

schemas/generated/ holds the same lists as code (TypeScript, Python and C++). The other repositories copy these files as
they are instead of writing lists of their own. It also holds what comes out of schemas/catalog/frame.json, the one
file of definitions of the FPGA link: a C++ header, a SystemVerilog package and the test vectors; docs/FRAME.md too.

    python tools/export_model.py            # writes the files
    python tools/export_model.py --check    # exit 1 when a file is out of date
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
from synwave_core.model import model  # noqa: E402
from shared_code import GENERATORS  # noqa: E402
import frame_code  # noqa: E402
from synwave_core.frame import load_frame  # noqa: E402

TARGET = ROOT / "schemas" / "conformance" / "model.json"
GENERATED = ROOT / "schemas" / "generated"


def render() -> str:
    return json.dumps(model(), indent=2) + "\n"


def outputs() -> dict[Path, str]:
    """Every generated file and the text it must have."""
    data = model()
    frame = load_frame()
    cases = json.loads((ROOT / "schemas" / "catalog" / "frame-cases.json").read_text(encoding="utf-8"))["cases"]
    return {TARGET: render(), **{GENERATED / name: generate(data) for name, generate in GENERATORS.items()},
            GENERATED / "frame.hpp": frame_code.cpp(frame), GENERATED / "synwave_frame_pkg.sv": frame_code.systemverilog(frame),
            GENERATED / "frame-vectors.txt": frame_code.vectors(frame, cases), ROOT / "docs" / "FRAME.md": frame_code.document(frame)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    stale = [path for path, text in outputs().items() if not path.is_file() or path.read_text(encoding="utf-8") != text]
    if check:
        names = ", ".join(path.name for path in stale)
        print("MODEL=PASS" if not stale else f"MODEL=FAIL out of date: {names}; run python tools/export_model.py")
        return 1 if stale else 0
    for path, text in outputs().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"MODEL=WRITTEN changed={len(stale)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
