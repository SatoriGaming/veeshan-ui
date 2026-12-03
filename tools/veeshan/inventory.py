"""Inventory: rearrange Daybreak's Equipment page in place (see skin/windows/inventory.toml).

Unlike a Shape, the window stays Daybreak's file: only positions and sizes of
named elements change, so new stats or buttons Daybreak adds keep working.
Every element named here must exist, or the build stops.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path


def _block(text: str, item: str) -> re.Match:
    m = re.search(rf'<(\w+) item="{re.escape(item)}">.*?</\1>', text, re.S)
    if not m:
        raise SystemExit(f"inventory.toml: Daybreak's inventory has no {item}; review the rearrangement.")
    return m


def _edit(text: str, item: str, fn) -> str:
    m = _block(text, item)
    return text[: m.start()] + fn(m.group(0)) + text[m.end():]


def _pair(body: str, outer: str, a: str, b: str, va: int, vb: int) -> str:
    pat = rf"(<{outer}>\s*<{a}>)-?\d+(</{a}>\s*<{b}>)-?\d+(</{b}>)"
    # Daybreak sometimes comments out a line inside; allow a comment between X and Y.
    pat_c = rf"(<{outer}>\s*<{a}>)-?\d+(</{a}>\s*(?:<!--.*?-->\s*)?<{b}>)-?\d+(</{b}>)"
    new, n = re.subn(pat_c, rf"\g<1>{va}\g<2>{vb}\g<3>", body, count=1, flags=re.S)
    if not n:
        raise SystemExit(f"inventory.toml: no <{outer}> in {body[:60]!r}")
    return new


def at(text: str, item: str, x: int, y: int, w: int | None = None, h: int | None = None) -> str:
    def fn(body: str) -> str:
        body = _pair(body, "Location", "X", "Y", x, y)
        if w is not None:
            body = _pair(body, "Size", "CX", "CY", w, h)
        return body
    return _edit(text, item, fn)


def setting(text: str, item: str, tag: str, value: str | None) -> str:
    """Set ``<tag>`` in ``item`` (it must be there already), or remove it when value is None."""
    def fn(body: str) -> str:
        pat = rf"\r?\n[ \t]*<{tag}>[^<]*</{tag}>" if value is None else rf"(<{tag}>)[^<]*(</{tag}>)"
        new, n = re.subn(pat, "" if value is None else rf"\g<1>{value}\g<2>", body, count=1)
        if not n:
            raise SystemExit(f"inventory.toml: {item} has no <{tag}>")
        return new
    return _edit(text, item, fn)


def window_size(text: str, w: int, h: int) -> str:
    return _edit(text, "InventoryWindow", lambda b: _pair(b, "Size", "CX", "CY", w, h))


def anchor(text: str, item: str, tag: str, value: int) -> str:
    return setting(text, item, tag, str(value))


def rearrange(text: str, d: dict) -> str:
    pad, slot, pitch, gap = d["pad"], d["slot"], d["pitch"], d["gap"]
    side = max(len(d["left"]), len(d["right"]))
    stats_x = pad + slot + gap
    right_x = stats_x + d["stats_width"] + gap
    page_w = right_x + slot + pad

    # Stat groups down the middle: Daybreak's three boxes, one under the other.
    row, gg = d["row"], d["group_gap"]
    y = pad
    for box, rows in (("IW_Stats", d["rows"]), ("IW_Stats2", 6), ("IW_Stats3", 4)):
        text = at(text, box, stats_x, y, d["stats_width"], rows * row)
        y += rows * row + gg
    bottom_y = max(pad + side * pitch, y) + gap // 2
    page_h = bottom_y + slot + pad

    # The equipment screen covers the page, see-through, with the slots around its edge.
    text = at(text, "IW_Equipment", 0, 0, page_w, page_h)
    text = setting(text, "IW_Equipment", "DrawTemplate", None)
    for i, n in enumerate(d["left"]):
        text = at(text, f"InvSlot{n}", pad, pad + i * pitch)
    for i, n in enumerate(d["right"]):
        text = at(text, f"InvSlot{n}", right_x, pad + i * pitch)
    for i, n in enumerate(d["bottom"]):
        text = at(text, f"InvSlot{n}", stats_x + i * pitch, bottom_y)

    # The class picture (also the "drop here to equip" target) fills the rest of the bottom row.
    cv_x = stats_x + len(d["bottom"]) * pitch + gap
    cv_w = right_x - gap - cv_x
    text = at(text, "IW_CharacterView", cv_x, bottom_y, cv_w, slot)
    text = at(text, "ClassAnim", (cv_w - 21) // 2, 0, 21, slot)

    # The page fits its contents, so it needs no scrollbar.
    text = setting(text, "IW_InvPage", "Style_VScroll", "false")

    # Window: the tab area holds the page; the right-hand column keeps its width.
    client_w = page_w + d["right_column"]
    client_h = d["tabs"] + page_h + d["money"]
    text = anchor(text, "IW_Subwindows", "RightAnchorOffset", d["right_column"])
    text = window_size(text, client_w + 2 * d["frame"], client_h + 2 * d["frame"] + d["title"])
    # Bag slots sit in the right-hand column, at Daybreak's 14px in from its edge.
    live = re.sub(r"<!--.*?-->", "", _block(text, "IW_Slots").group(0), flags=re.S)
    old_y = int(re.search(r"<Location>\s*<X>-?\d+</X>\s*<Y>(-?\d+)</Y>", live).group(1))
    return at(text, "IW_Slots", client_w - d["right_column"] + 14, old_y)


def apply_inventory(spec_path: Path, out_dir: Path) -> list[str]:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    done = []
    for name in spec["rearrange"]["files"]:
        path = out_dir / name
        text = path.read_bytes().decode("latin-1")
        path.write_bytes(rearrange(text, spec["design"]).encode("latin-1"))
        done.append(name)
    return done
