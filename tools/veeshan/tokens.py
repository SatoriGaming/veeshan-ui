"""Design Tokens: named visual values read from skin/tokens.toml."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

RGB = tuple[int, int, int]


def hex_to_rgb(value: str) -> RGB:
    v = value.strip().lstrip("#")
    if len(v) != 6:
        raise ValueError(f"expected #rrggbb, got {value!r}")
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)


@dataclass(frozen=True)
class Tokens:
    data: dict

    @classmethod
    def load(cls, path: Path) -> Tokens:
        return cls(tomllib.loads(path.read_text(encoding="utf-8")))

    def get(self, name: str):
        """Look up a dotted token name such as ``text.body``."""
        node = self.data
        for part in name.split("."):
            if not isinstance(node, dict) or part not in node:
                raise KeyError(f"unknown Design Token {name!r}")
            node = node[part]
        return node

    def color(self, name: str) -> RGB:
        return hex_to_rgb(self.get(name))
