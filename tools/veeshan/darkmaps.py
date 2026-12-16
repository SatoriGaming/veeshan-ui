"""Make a copy of a map pack that reads on the map's dark background.

Line and label colors live in the map files, not the skin, and most packs draw
walls in black. The copy goes in its own folder beside the original, where the
map's dropdown lists it. The original is only read.

Map files are text, one item per line:
    L x, y, z, x, y, z, r, g, b         a line
    P x, y, z, r, g, b, size, label     a label
"""

from __future__ import annotations

import colorsys
import re
import shutil
from pathlib import Path

from .tokens import RGB

MARKER = "veeshan-dark.generated"
CONTRAST = 3.0
_NUM = r"\s*-?[\d.]+(?:[eE][-+]?\d+)?\s*,"
_LINE = re.compile(rf"^(\s*L(?:{_NUM}){{6}})(\s*)(\d+)(\s*,\s*)(\d+)(\s*,\s*)(\d+)(.*)$", re.S)
_POINT = re.compile(rf"^(\s*P(?:{_NUM}){{3}})(\s*)(\d+)(\s*,\s*)(\d+)(\s*,\s*)(\d+)(.*)$", re.S)


def _luminance(c: RGB) -> float:
    r, g, b = ((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in (x / 255 for x in c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: RGB, b: RGB) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def lighten(color: RGB, background: RGB) -> RGB:
    """Black and dark greys flip to white and light greys; other colors keep their hue, lightened until they show."""
    color = tuple(min(255, c) for c in color)
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in color))
    if s < 0.15 and l < 0.5:
        l = 1 - l
    while True:
        out = tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, l, s))
        if l >= 1 or (_luminance(out) > _luminance(background) and contrast(out, background) >= CONTRAST):
            return out
        l = min(1.0, l + 0.02)


def convert(text: str, background: RGB) -> str:
    out = []
    for line in text.splitlines(keepends=True):
        m = _LINE.match(line) or _POINT.match(line)
        if m:
            head, s0, r, s1, g, s2, b, tail = m.groups()
            r, g, b = lighten((int(r), int(g), int(b)), background)
            line = f"{head}{s0}{r}{s1}{g}{s2}{b}{tail}"
        out.append(line)
    return "".join(out)


def make_dark_copy(source: Path, background: RGB) -> tuple[Path, int]:
    if not source.is_dir() or not any(source.glob("*.txt")):
        found = sorted(p.name for p in source.parent.iterdir() if p.is_dir()) if source.parent.is_dir() else []
        raise SystemExit(f"No map files in {source}." + (f" Map folders there: {', '.join(found)}" if found else ""))
    target = source.with_name(source.name + "_Dark")
    if target.exists():
        if not (target / MARKER).exists():
            raise SystemExit(f"{target} already exists and wasn't made by this command; rename or remove it first.")
        shutil.rmtree(target)
    target.mkdir()
    (target / MARKER).write_text("Made by `veeshan dark-maps`; replaced each time it runs.\n", encoding="utf-8")
    count = 0
    for path in sorted(source.glob("*.txt")):
        text = path.read_bytes().decode("latin-1")
        (target / path.name).write_bytes(convert(text, background).encode("latin-1"))
        count += 1
    return target, count
