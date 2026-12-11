"""Layout Adjustments: small spacing fixes to Windows we don't own.

Each rule changes one value of one element (by item name, or every element whose
name matches ``elements``, a regular expression) from an expected old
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
    pattern: bool = False  # element is a regular expression over item names


def load(path: Path) -> list[LayoutRule]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return [
        LayoutRule(
            r.get("element") or r["elements"], r["tag"], str(r["from"]), str(r["to"]),
            r.get("files", "*.xml"), "elements" in r,
        )
        for r in data.get("adjust", [])
    ]


def adjust(text: str, rule: LayoutRule) -> tuple[str, int]:
    """Apply one rule to one file's text; returns the new text and how many elements changed.

    ``tag`` may name a value inside a parent tag, as "DecalSize/CX".
    """
    name = f"(?:{rule.element})" if rule.pattern else re.escape(rule.element)
    block_re = re.compile(rf'<(?P<t>\w+) item\s*=\s*"{name}">.*?</(?P=t)>', re.S)
    parent, _, tag = rule.tag.rpartition("/")
    value_re = re.compile(rf"(<{tag}>\s*){re.escape(rule.old)}(\s*</{tag}>)")
    changed = 0

    def inner(body: str) -> str:
        nonlocal changed
        first = re.search(rf"<{tag}>\s*([^<]*?)\s*</{tag}>", body)
        if not first or first.group(1) != rule.old:
            return body
        changed += 1
        return value_re.sub(rf"\g<1>{rule.new}\g<2>", body, count=1)

    def block(m: re.Match) -> str:
        body = m.group(0)
        if not parent:
            return inner(body)
        return re.sub(rf"<{parent}>.*?</{parent}>", lambda p: inner(p.group(0)), body, count=1, flags=re.S)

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
