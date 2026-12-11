"""The 3D target ring: our pattern texture, and Daybreak's TargetIndicator.ini pointed at it (see skin/ring.toml)."""

from __future__ import annotations

import math
import re
import tomllib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

INI = "TargetIndicator.ini"
SIZE = 256
SS = 4  # supersampling


def draw_arrows(d: dict) -> Image.Image:
    """White arrows on black (the ring is drawn additively, so black is clear), tiling both ways.

    Arrows point left: toward the target.
    """
    if SIZE % d["rows"] or SIZE % d["around"]:
        raise SystemExit(f"ring.toml: rows and around must divide {SIZE} so the texture tiles")
    step_x, step_y = SIZE // d["rows"], SIZE // d["around"]
    # Drawn with a margin of one copy all round, then cropped, so edges and glow wrap.
    im = Image.new("L", (SIZE * 3, SIZE * 3))
    big = Image.new("L", (SIZE * SS, SIZE * SS))
    pen = ImageDraw.Draw(big)
    for ox in (-SIZE, 0, SIZE):
        for oy in (-SIZE, 0, SIZE):
            for i in range(d["rows"]):
                for j in range(d["around"]):
                    x = ox + i * step_x + (step_x - d["reach"]) / 2
                    y = oy + (j + 0.5) * step_y
                    arm = x + d["reach"]
                    points = [(arm, y - d["spread"]), (x, y), (arm, y + d["spread"])]
                    pen.line([(px * SS, py * SS) for px, py in points], fill=255, width=d["stroke"] * SS, joint="curve")
    tile = big.resize((SIZE, SIZE), Image.Resampling.BOX)
    for ox in range(3):
        for oy in range(3):
            im.paste(tile, (ox * SIZE, oy * SIZE))
    soft = im.filter(ImageFilter.GaussianBlur(d["glow"])).point(lambda v: v * 6 // 10)
    out = ImageChops.lighter(im, soft).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))
    return out.convert("RGB")


def draw_scales(d: dict) -> Image.Image:
    """Overlapping dragon scales, tips to the left (toward the target), tiling both ways."""
    rows, around = d["rows"], d["around"]
    if SIZE % rows or SIZE % around or rows % 2:
        raise SystemExit(f"ring.toml: scale rows and around must divide {SIZE}, and rows be even, so the texture tiles")
    step_x, step_y = SIZE // rows, SIZE // around
    long, half = d["overlap"] * step_x, step_y * 0.58  # a little wider than its place, so neighbours meet

    def light(x: float, y: float) -> int:
        # The outermost scale covering this spot lies on top. Each is half an ellipse,
        # rounded toward the target; every other row is shifted half a scale.
        for row in range(math.ceil((x + long) / step_x), math.floor(x / step_x) - 1, -1):
            cx = row * step_x
            if x > cx:
                continue
            shift = 0.5 * (row % 2)
            col = round(y / step_y - 0.5 - shift)
            cy = (col + 0.5 + shift) * step_y
            r = math.hypot((x - cx) / long, (y - cy) / half)
            if r <= 1:
                return 255 if r > 1 - d["rim"] else round(d["face"] * (0.25 + 0.75 * (r / (1 - d["rim"])) ** 3))
        return 0

    w, h = step_x * 2, step_y  # the smallest piece that repeats
    big = Image.new("L", (w * SS, h * SS))
    big.putdata([light((i + 0.5) / SS, (j + 0.5) / SS) for j in range(h * SS) for i in range(w * SS)])
    cell = big.resize((w, h), Image.Resampling.BOX)
    out = Image.new("L", (SIZE, SIZE))
    for x in range(0, SIZE, w):
        for y in range(0, SIZE, h):
            out.paste(cell, (x, y))
    return out.convert("RGB")


PATTERNS = {"arrows": draw_arrows, "scales": draw_scales}


def set_value(ini: str, section: str, key: str, value: str) -> str:
    """Set ``key`` in one ``[section]``; both must be there already."""
    pat = rf"(^\[{re.escape(section)}\][^\[]*?^{re.escape(key)}=)[^\r\n]*"
    new, n = re.subn(pat, rf"\g<1>{value}", ini, count=1, flags=re.M)
    if not n:
        raise SystemExit(f"ring.toml: {INI} has no {key} in [{section}]")
    return new


def apply_ring(spec_path: Path, out_dir: Path) -> None:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    pattern = spec["pattern"]
    if pattern not in PATTERNS:
        raise SystemExit(f"ring.toml: unknown pattern {pattern!r}; use one of {sorted(PATTERNS)}")
    PATTERNS[pattern](spec[pattern]).save(out_dir / f"{spec['texture']}.tga", format="TGA")
    path = out_dir / INI
    ini = path.read_bytes().decode("latin-1")
    for section, speed in spec["speed"].items():
        ini = set_value(ini, section, "Texture", spec["texture"])
        ini = set_value(ini, section, "TextureScale", str(spec["texture_scale"]))
        ini = set_value(ini, section, "TextureSpeed", f"{speed:.5f}")
    path.write_bytes(ini.encode("latin-1"))
