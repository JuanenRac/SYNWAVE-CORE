# =============================================================================
# SYNWAVE - src/synwave_core/timing.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The times and limits of the reference, single frequency networks, the resume after a power cut and the standby unit.

No figure is kept in the repository: they are read with `load` from a private file of the installation. A figure that
is missing permits nothing: no time without a reference, no resume, no takeover and no return.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, fields
from pathlib import Path

# Environment variable that names the private file read by `load`.
FILE_VARIABLE = "SYNWAVE_TIMING_FILE"


@dataclass(frozen=True)
class Timing:
    """Seconds, hertz and counts; None is unknown."""

    holdover_fm_s: float | None = None
    holdover_dab_s: float | None = None
    error_fm_hz: float | None = None
    error_dab_hz: float | None = None
    max_resumes: int | None = None
    resume_window_s: float | None = None
    stable_return_s: float | None = None
    max_returns: int | None = None
    return_window_s: float | None = None
    peer_lost_s: float | None = None
    sfn_resync_frames: int | None = None

    def holdover_s(self, has_dab: bool) -> float | None:
        return self.holdover_dab_s if has_dab else self.holdover_fm_s

    def error_hz(self, has_dab: bool) -> float | None:
        return self.error_dab_hz if has_dab else self.error_fm_hz


NO_TIMING = Timing()


def load(path: str | Path | None = None) -> Timing:
    """Reads `path`, or the file named by SYNWAVE_TIMING_FILE. No file named: no figures.

    A file that is named and cannot be read or understood raises, so that nothing goes on with half of it.
    """
    path = path or os.environ.get(FILE_VARIABLE)
    if not path:
        return NO_TIMING
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(document, dict) or set(document) - {field.name for field in fields(Timing)}:
        raise ValueError("the timing file has an entry that is not understood")
    for name, value in document.items():
        whole = name.startswith("max_") or name.endswith("_frames")
        if isinstance(value, bool) or not isinstance(value, int if whole else (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"the timing file has a {name} that is not valid")
    return Timing(**document)
