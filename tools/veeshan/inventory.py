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


def size(text: str, item: str, w: int, h: int) -> str:
    return _edit(text, item, lambda b: _pair(b, "Size", "CX", "CY", w, h))


def window_size(text: str, w: int, h: int) -> str:
    return _edit(text, "InventoryWindow", lambda b: _pair(b, "Size", "CX", "CY", w, h))


def anchor(text: str, item: str, tag: str, value: int) -> str:
    return setting(text, item, tag, str(value))


def rearrange(text: str, d: dict) -> str:
    pad, slot, pitch, gap = d["pad"], d["slot"], d["pitch"], d["gap"]
    side = max(len(d["left"]), len(d["right"]))
    stats_x = pad + slot + gap
    right_x = stats_x + d["stats_width"] + gap
    page_w = right_x + slot + d["right_pad"]

    # Stat groups down the middle: Daybreak's three boxes, one under the other.
    row, gg = d["row"], d["group_gap"]
    y = pad
    for box, rows in (("IW_Stats", d["rows"]), ("IW_Stats2", 6), ("IW_Stats3", 4)):
        text = at(text, box, stats_x, y, d["stats_width"], rows * row)
        y += rows * row + gg
    bottom_y = max(pad + side * pitch, y) + gap // 2
    page_h = bottom_y + slot + d["bottom_pad"]

    # The equipment screen covers the page, see-through, with the slots around its edge.
    text = at(text, "IW_Equipment", 0, 0, page_w, page_h)
    text = setting(text, "IW_Equipment", "DrawTemplate", None)
    # The client draws a slot's background at its picture's size: use our bigger pictures.
    for n in [*d["left"], *d["right"], *d["bottom"]]:
        text = _edit(text, f"InvSlot{n}", lambda b: re.sub(
            r"<Background>A_(Inv\w+)</Background>", rf"<Background>{d['slot_art']}\1</Background>", b, count=1))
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
    text = setting(text, "IW_CharacterView", "DrawTemplate", d["slot_frame"])

    # The page fits its contents, so it needs no scrollbar.
    text = setting(text, "IW_InvPage", "Style_VScroll", "false")

    # Window: the tab area holds the page; the right-hand column keeps its width.
    client_w = page_w + d["right_column"]
    client_h = d["tabs"] + page_h + d["money"]
    text = anchor(text, "IW_Subwindows", "RightAnchorOffset", d["right_column"])
    text = window_size(text, client_w + 2 * d["frame"], client_h + 2 * d["frame"] + d["title"])
    # Bag slots: centred under the Destroy button, which centres the right-hand column.
    live = re.sub(r"<!--.*?-->", "", _block(text, "IW_Slots").group(0), flags=re.S)
    old_y = int(re.search(r"<Location>\s*<X>-?\d+</X>\s*<Y>(-?\d+)</Y>", live).group(1))
    destroy = _block(text, "IW_Destroy").group(0)
    left = int(re.search(r"<LeftAnchorOffset>(\d+)<", destroy).group(1))
    right = int(re.search(r"<RightAnchorOffset>(\d+)<", destroy).group(1))
    centre = client_w - (left + right) / 2
    bags_w = 2 * slot + d["bag_spacing"]
    text = at(text, "IW_Slots", round(centre - bags_w / 2), old_y)

    # Pet page: the two stat columns spread to the page's width, Pet Illusion over the second.
    inner = page_w - d["pet_pad"] - d["pet_right_pad"]
    spread = inner - 2 * d["pet_column"]
    text = size(text, "IWM_PetStatsScreen", inner, 190)
    text = size(text, "IW_PetInv", inner, 190)
    text = setting(text, "IW_PetInv", "SecondarySpacing", str(spread))
    second = d["pet_pad"] + d["pet_column"] + spread
    text = at(text, "IWM_PetIllusionLabel", second + 2, 132)
    return at(text, "IWM_PetIllusionComboBox", second, 150)


def apply_inventory(spec_path: Path, out_dir: Path) -> list[str]:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    done = []
    for name in spec["rearrange"]["files"]:
        path = out_dir / name
        text = path.read_bytes().decode("latin-1")
        path.write_bytes(rearrange(text, spec["design"]).encode("latin-1"))
        done.append(name)
    return done
