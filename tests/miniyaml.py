# =============================================================================
# SYNWAVE - tests/miniyaml.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A reader for the small subset of YAML that openapi/synwave-server.yaml uses, so that the tests need no package.

Block mappings and lists, double-quoted or plain scalars, numbers, booleans, null, and flow lists and maps of scalars on one line.
Anything else (anchors, multi-line scalars, tags, comments inside a line) is refused instead of read wrongly.
"""
from __future__ import annotations

import re

KEY = re.compile(r'^("[^"]*"|[^\s"\[\]{}#&*!|>\'%@`,][^\s"]*?):(?: (.*))?$')


class YamlSubsetError(ValueError):
    pass


def scalar(text: str):
    text = text.strip()
    if text.startswith('"'):
        if not text.endswith('"') or len(text) < 2 or '"' in text[1:-1] or "\\" in text:
            raise YamlSubsetError(f"unsupported quoted scalar: {text[:40]}")
        return text[1:-1]
    if text.startswith("["):
        if not text.endswith("]"):
            raise YamlSubsetError(f"unsupported flow list: {text[:40]}")
        inner = text[1:-1].strip()
        return [scalar(item) for item in inner.split(",")] if inner else []
    if text.startswith("{"):
        if not text.endswith("}"):
            raise YamlSubsetError(f"unsupported flow map: {text[:40]}")
        inner = text[1:-1].strip()
        result = {}
        for item in inner.split(",") if inner else []:
            name, _, value = item.partition(":")
            result[name.strip()] = scalar(value)
        return result
    if text[:1] in "&*!|>'%@`":
        raise YamlSubsetError(f"unsupported scalar: {text[:40]}")
    if text in ("true", "false"):
        return text == "true"
    if text in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    return text


def load(text: str):
    lines = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise YamlSubsetError("tabs are not allowed")
        lines.append([len(raw) - len(raw.lstrip(" ")), raw.strip()])
    if not lines:
        raise YamlSubsetError("empty document")
    value, position = block(lines, 0, lines[0][0])
    if position != len(lines):
        raise YamlSubsetError(f"unexpected indentation near: {lines[position][1][:40]}")
    return value


def block(lines: list, position: int, indent: int):
    if lines[position][1].startswith("- ") or lines[position][1] == "-":
        return sequence(lines, position, indent)
    return mapping(lines, position, indent)


def mapping(lines: list, position: int, indent: int):
    result: dict = {}
    while position < len(lines) and lines[position][0] == indent and not lines[position][1].startswith("- "):
        match = KEY.match(lines[position][1])
        if match is None:
            raise YamlSubsetError(f"not a key: {lines[position][1][:60]}")
        key = match.group(1)
        key = key[1:-1] if key.startswith('"') else key
        if key in result:
            raise YamlSubsetError(f"duplicate key: {key}")
        rest = match.group(2)
        position += 1
        if rest is None or rest.strip() == "":
            if position < len(lines) and lines[position][0] > indent:
                result[key], position = block(lines, position, lines[position][0])
            else:
                result[key] = None
        else:
            result[key] = scalar(rest)
    return result, position


def sequence(lines: list, position: int, indent: int):
    result: list = []
    while position < len(lines) and lines[position][0] == indent and lines[position][1].startswith("- "):
        rest = lines[position][1][2:]
        if KEY.match(rest):
            lines[position] = [indent + 2, rest]
            item, position = mapping(lines, position, indent + 2)
            result.append(item)
        else:
            result.append(scalar(rest))
            position += 1
    return result, position
