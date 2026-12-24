# =============================================================================
# SYNWAVE - src/synwave_core/schema.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A small JSON Schema checker for the schemas of this repository, without dependencies.

It knows only the keywords those schemas use and refuses any other, so a rule is never skipped in silence.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from functools import lru_cache
from pathlib import Path

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
KEYWORDS = {"$schema", "title", "description", "type", "required", "properties", "additionalProperties", "enum", "const",
            "minLength", "minimum", "maximum", "items", "format", "if", "then"}
_TYPES = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool, "null": type(None)}


class SchemaError(ValueError):
    """The schema itself uses something this checker does not implement."""


@lru_cache(maxsize=None)
def load_schema(name: str) -> dict:
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))


def _is(value: object, kind: str) -> bool:
    if kind in ("integer", "number"):
        if isinstance(value, bool) or (isinstance(value, float) and not math.isfinite(value)):
            return False
    return isinstance(value, _TYPES[kind])


def _date_time(value: str) -> bool:
    try:
        return "T" in value and datetime.fromisoformat(value).tzinfo is not None
    except ValueError:
        return False


def errors(value: object, schema: dict, where: str = "$") -> list[str]:
    """Every way in which `value` does not satisfy `schema`; empty when it does."""
    unknown = set(schema) - KEYWORDS
    if unknown:
        raise SchemaError(f"unsupported keywords: {', '.join(sorted(unknown))}")
    if "type" in schema:
        kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is(value, kind) for kind in kinds):
            return [f"{where}: not of type {' or '.join(kinds)}"]
    found: list[str] = []
    if "const" in schema and value != schema["const"]:
        found.append(f"{where}: must be {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        found.append(f"{where}: {value!r} is not an allowed value")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            found.append(f"{where}: too short")
        if "format" in schema:
            if schema["format"] != "date-time":
                raise SchemaError(f"unsupported format: {schema['format']}")
            if not _date_time(value):
                found.append(f"{where}: not a date and time with a time zone")
    if "minimum" in schema and _is(value, "number") and value < schema["minimum"]:
        found.append(f"{where}: below {schema['minimum']}")
    if "maximum" in schema and _is(value, "number") and value > schema["maximum"]:
        found.append(f"{where}: above {schema['maximum']}")
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            found += errors(item, schema["items"], f"{where}[{index}]")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        found += [f"{where}: {key} is missing" for key in schema.get("required", []) if key not in value]
        for key, item in value.items():
            if key in properties:
                found += errors(item, properties[key], f"{where}.{key}")
            elif schema.get("additionalProperties") is False:
                found.append(f"{where}: {key} is not a known field")
    if "if" in schema and not errors(value, schema["if"], where):
        found += errors(value, schema.get("then", {}), where)
    return found
