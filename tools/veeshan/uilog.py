"""Read the client's UIErrors.txt into structured UI Errors."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_MISSING_CHILD = re.compile(r"Could not find child (?P<control>\S+) in window (?P<window>\S+)")
_MISSING_PIECE = re.compile(r"ScreenPiece (?P<window>\S+) referenced but not found")
# Pet windows are cloned at runtime as PetInfoWindow_1, _2, ...
_INSTANCE = re.compile(r"_\d+$")


@dataclass(frozen=True, order=True)
class UIError:
    window: str
    control: str | None  # None when the whole Window is missing
    raw: str


def window_name(instance: str) -> str:
    return _INSTANCE.sub("", instance)


def parse(path: Path) -> list[UIError]:
    errors: set[UIError] = set()
    others: list[UIError] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if m := _MISSING_CHILD.search(line):
            errors.add(UIError(window_name(m["window"]), m["control"], m[0]))
        elif m := _MISSING_PIECE.search(line):
            errors.add(UIError(m["window"], None, m[0]))
        elif "Error:" in line:
            others.append(UIError("", None, line))
    # Collapse per-instance duplicates (PetInfoWindow_1 ... _3) onto one entry each.
    unique = {(e.window, e.control): e for e in sorted(errors)}
    return sorted(unique.values()) + others
