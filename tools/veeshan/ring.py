"""The 3D target ring: our pattern texture, and Daybreak's TargetIndicator.ini pointed at it (see skin/ring.toml)."""

from __future__ import annotations

import math
import re
import tomllib
import zlib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

INI = "TargetIndicator.ini"
SIZE = 256
SCALES_SIZE = 512  # finer: the texture wraps just once around the ring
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
    """Overlapping dragon scales, points toward the target, tiling both ways.

    Lit faces with dark gaps: bright outlines alone read as a spider
    web in game, and points outward read as a flower.
    """
    rows, around = d["rows"], d["around"]
    if rows % 2:
        raise SystemExit("ring.toml: scale rows must be even so the texture tiles")

    def light(x: float, y: float) -> int:
        # In scale widths. The lowest row covering this spot lies on top; every
        # other row is shifted half a scale.
        for row in range(math.floor(x - d["overlap"]), math.floor(x) + 1):
            shift = 0.5 * (row % 2)
            side = abs((y - shift) % 1 - 0.5) / 0.56  # a little wider than its place, so neighbours meet
            out = (x - row) / d["overlap"]
            r = out**2 + side**1.5 if out >= 0 else 2
            if r <= 1:
                k = r / (1 - d["gap"])
                return 0 if k > 1 else round(d["face"] + (255 - d["face"]) * k**2)
        return 0

    n = 64  # pixels per scale while drawing; two rows are the smallest piece that repeats
    cell = Image.new("L", (n * 2, n))
    cell.putdata([light((i + 0.5) / n, (j + 0.5) / n) for j in range(n) for i in range(n * 2)])
    big = Image.new("L", (n * rows, n * around))
    for x in range(0, big.width, cell.width):
        for y in range(0, big.height, cell.height):
            big.paste(cell, (x, y))
    big = big.resize((SCALES_SIZE, SCALES_SIZE), Image.Resampling.BOX)
    return big.transpose(Image.Transpose.FLIP_LEFT_RIGHT).convert("RGB")  # drawn pointing right


def draw_herringbone(d: dict) -> Image.Image:
    """Spines around the ring with slanted veins between them, the slant flipping each
    wedge so every other spine reads as a leaf pointing at the target (left)."""
    rows, around = d["rows"], d["around"]
    if around % 2:
        raise SystemExit("ring.toml: herringbone around must be even so the texture tiles")
    n = SCALES_SIZE
    sx, sy = n / rows, n / around
    big = Image.new("L", (n * SS, n * SS))
    pen = ImageDraw.Draw(big)

    def line(a: tuple[float, float], b: tuple[float, float]) -> None:
        pen.line([(a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS)], fill=255, width=round(d["stroke"] * SS))

    reach = d["slant"] * sx
    for oy in (-n, 0, n):  # a copy above and below, so lines crossing the edge wrap
        for j in range(around):
            y = oy + j * sy
            line((-n, y), (2 * n, y))  # spine
            for i in range(-rows, 2 * rows + 1):
                x = i * sx
                if j % 2 == 0:
                    line((x, y), (x + reach, y + sy))  # from this spine, out and down
                else:
                    line((x + reach, y), (x, y + sy))  # down to the next spine
    im = big.resize((n, n), Image.Resampling.BOX)
    soft = im.filter(ImageFilter.GaussianBlur(d["glow"])).point(lambda v: v // 2)
    return ImageChops.lighter(im, soft).convert("RGB")


PATTERNS = {"arrows": draw_arrows, "scales": draw_scales, "herringbone": draw_herringbone}


REACH = ("OpaqueStart", "OpaqueEnd", "FadeStart", "FadeEnd")  # the ring's four circles, inner to outer


def scale_value(ini: str, section: str, key: str, by: float) -> str:
    """Multiply the number at ``key`` in one ``[section]``."""
    m = re.search(rf"^\[{re.escape(section)}\][^\[]*?^{re.escape(key)}=([\d.]+)", ini, re.M)
    if not m:
        raise SystemExit(f"ring.toml: {INI} has no {key} in [{section}]")
    return set_value(ini, section, key, f"{float(m.group(1)) * by:g}")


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
    art = PATTERNS[pattern](spec[pattern])
    # The game keeps ring textures in memory by name, so new art needs a new name.
    texture = f"{spec['texture']}{zlib.crc32(art.tobytes()):08x}"
    art.save(out_dir / f"{texture}.tga", format="TGA")
    path = out_dir / INI
    ini = path.read_bytes().decode("latin-1")
    for section, speed in spec["speed"].items():
        ini = set_value(ini, section, "Texture", texture)
        ini = set_value(ini, section, "TextureScale", str(spec["texture_scale"]))
        ini = set_value(ini, section, "TextureSpeed", f"{speed:.5f}")
        for key in REACH:
            ini = scale_value(ini, section, key, spec["size"])
    path.write_bytes(ini.encode("latin-1"))
