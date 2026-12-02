"""Layout Adjustments: small spacing fixes to Windows we don't own.

Each rule changes one value of one element (by item name) from an expected old
value to a new one, in every skin file where that element has that value. If a
Game Release changes the old value, the rule matches nothing and the build stops,
so a stale fix is never silently applied to a layout Daybreak reworked.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LayoutRule:
    element: str
    tag: str
    old: str
    new: str
    files: str = "*.xml"


def load(path: Path) -> list[LayoutRule]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return [
        LayoutRule(r["element"], r["tag"], str(r["from"]), str(r["to"]), r.get("files", "*.xml"))
        for r in data.get("adjust", [])
    ]


def adjust(text: str, rule: LayoutRule) -> tuple[str, int]:
    """Apply one rule to one file's text; returns the new text and how many elements changed."""
    block_re = re.compile(rf'<(?P<t>\w+) item="{re.escape(rule.element)}">.*?</(?P=t)>', re.S)
    value_re = re.compile(rf"(<{rule.tag}>\s*){re.escape(rule.old)}(\s*</{rule.tag}>)")
    changed = 0

    def block(m: re.Match) -> str:
        nonlocal changed
        body = m.group(0)
        first = re.search(rf"<{rule.tag}>\s*([^<]*?)\s*</{rule.tag}>", body)
        if not first or first.group(1) != rule.old:
            return body
        changed += 1
        return value_re.sub(rf"\g<1>{rule.new}\g<2>", body, count=1)

    return block_re.sub(block, text), changed


def apply_layout(spec_path: Path, out_dir: Path) -> int:
    total = 0
    for rule in load(spec_path):
        hits = 0
        for path in sorted(out_dir.glob(rule.files)):
            text = path.read_bytes().decode("latin-1")
            new, n = adjust(text, rule)
            if n:
                path.write_bytes(new.encode("latin-1"))
                hits += n
        if not hits:
            raise SystemExit(
                f"layout.toml: {rule.element} {rule.tag} is no longer {rule.old} in {rule.files}. "
                "Daybreak changed this layout; review the adjustment."
            )
        total += hits
    return total
