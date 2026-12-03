"""Bag Layout: first-open positions for bag windows in the Resolution Profiles.

See skin/bags.toml. Positions are written as XRef=left/YRef=top percentages of
the profile's screen size, the form the client stores itself.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from .shapes import window_size

SECTION = r"(?m)^\[{}\]\r?$"


def _section(ini: str, name: str) -> tuple[int, int] | None:
    m = re.search(SECTION.format(re.escape(name)), ini)
    if not m:
        return None
    end = re.search(r"(?m)^\[", ini[m.end():])
    return m.end(), (m.end() + end.start() if end else len(ini))


def place(ini: str, name: str, x: int, y: int, screen: tuple[int, int], template: str = "BagInv1") -> str:
    """Set ``[name]`` to open at pixel (x, y), adding the section (copied from ``template``) if missing."""
    nl = "\r\n" if "\r\n" in ini else "\n"
    values = {
        "XRef": "left",
        "YRef": "top",
        "XPos": f"{100 * x / screen[0]:.6f}%",
        "YPos": f"{100 * y / screen[1]:.6f}%",
    }
    span = _section(ini, name)
    if span is None:
        src = _section(ini, template)
        body = ini[src[0]:src[1]] if src else nl
        body = re.sub(r"(?m)^(Width|Height)=.*\n", "", body)  # the template's size is not this window's
        if not body.endswith(nl):
            body += nl
        # A section's body starts at the "\n" of its header line, after any "\r".
        ini = ini.rstrip("\r\n") + nl + f"[{name}]" + nl[:-1] + body
        span = _section(ini, name)
    start, stop = span
    body = ini[start:stop]
    for key, value in values.items():
        body, n = re.subn(rf"(?m)^{key}=.*?(\r?)$", lambda m: f"{key}={value}{m.group(1)}", body, count=1)
        if not n:  # body starts with the header's line break; add the key right after it
            body = nl + f"{key}={value}" + body
    return ini[:start] + body + ini[stop:]


def grid(count: int, x0: int, y0: int, columns: int, pitch: tuple[int, int]) -> list[tuple[int, int]]:
    return [(x0 + (i % columns) * pitch[0], y0 + (i // columns) * pitch[1]) for i in range(count)]


def layout(
    spec: dict, screen: tuple[int, int], inventory: tuple[int, int], bank: tuple[int, int]
) -> dict[str, tuple[int, int]]:
    """Every window's top-left pixel, by profile section name.

    ``inventory`` and ``bank`` are those windows' sizes in pixels.
    """
    L = spec["layout"]
    w, h = screen
    pitch = (L["pitch_x"], L["pitch_y"])

    def room(x: int) -> int:  # bag columns that fit from x to the right margin
        return max(1, (w - L["margin"] - x) // pitch[0])

    inv = (round(L["left"] * w), round(L["top"] * h))
    out = {"InventoryWindow": inv}
    x = inv[0] + inventory[0] + L["gap"]
    for i, pos in enumerate(grid(L["inventory_bags"], x, inv[1], room(x), pitch), 1):
        out[f"BagInv{i}"] = pos

    top = min(inv[1] + inventory[1] + L["gap"], h - L["margin"] - bank[1])
    left = max(0, min(inv[0], w - L["margin"] - bank[0]))  # a wide bank shifts left to stay on screen
    out["BigBankWnd"] = out["BankWnd"] = (left, top)
    x = left + bank[0] + L["gap"]
    if x + pitch[0] > w - L["margin"]:
        x = left  # no room beside the bank: its bags open over it (the bank shows their contents anyway)
    n = L["bank_bags"]
    columns = min(L["bank_columns"], room(x))
    while columns < room(x) and top + -(-n // columns) * pitch[1] > h - L["margin"]:
        columns += 1  # widen the rows rather than run off the bottom of the screen
    lowest = h - L["margin"] - pitch[1]  # a small screen (720p) can't fit every row: stack the last ones
    for i, (bx, by) in enumerate(grid(n, x, top, columns, pitch), 1):
        out[f"BagBank{i}"] = (bx, min(by, lowest))
    return out


def apply_bags(spec_path: Path, out_dir: Path) -> int:
    """Write the Bag Layout into every Resolution Profile; returns how many profiles changed."""
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    inventory = window_size(_read(out_dir / "EQUI_InventoryWindow.xml"), "InventoryWindow")
    # BankWnd and BigBankWnd open in the same place; leave room for the larger.
    banks = [window_size(_read(out_dir / f"EQUI_{w}.xml"), w) for w in ("BigBankWnd", "BankWnd")]
    bank = (max(w for w, _ in banks), max(h for _, h in banks))
    changed = 0
    for name, screen in spec["screen"].items():
        path = out_dir / f"{name}.ini"
        if not path.exists():
            raise SystemExit(f"bags.toml: no Resolution Profile {path.name}")
        text = _read(path)
        new = text
        for section, (x, y) in layout(spec, tuple(screen), inventory, bank).items():
            new = place(new, section, x, y, tuple(screen))
        if new != text:
            path.write_bytes(new.encode("latin-1"))
            changed += 1
    return changed


def _read(path: Path) -> str:
    return path.read_bytes().decode("latin-1")
