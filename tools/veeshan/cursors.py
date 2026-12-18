"""Mouse cursors in the Veeshan palette (see skin/cursors.toml).

The client reads nine .cur files from the skin folder. Each is drawn here as a
32x32 32-bit Windows cursor with its own hotspot, so no XML refers to them.
"""

from __future__ import annotations

import math
import struct
import tomllib
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .tokens import RGB, Tokens, hex_to_rgb

N = 32
SS = 8  # supersampling

Point = tuple[float, float]

POINTER = [(1, 1), (1, 21), (6, 16.5), (9.5, 24.5), (12.5, 23.2), (9, 15.3), (15.5, 15.3)]


def _poly(pen: ImageDraw.ImageDraw, pts: list[Point]) -> None:
    pen.polygon([(x * SS, y * SS) for x, y in pts], fill=255)


def _bar(pen: ImageDraw.ImageDraw, a: Point, b: Point, width: float) -> None:
    pen.line([(a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS)], fill=255, width=round(width * SS))


def _arrow(pen: ImageDraw.ImageDraw, c: Point, angle: float, length: float, head: float = 4.5, shaft: float = 2.2) -> None:
    """A double-headed arrow through ``c``; ``angle`` in degrees, 0 = left-right."""
    dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    px, py = -dy, dx
    h = length / 2
    for s in (1, -1):
        tip = (c[0] + s * dx * h, c[1] + s * dy * h)
        base = (tip[0] - s * dx * head * 1.2, tip[1] - s * dy * head * 1.2)
        _poly(pen, [tip, (base[0] + px * head, base[1] + py * head), (base[0] - px * head, base[1] - py * head)])
    _bar(pen, (c[0] - dx * (h - 2), c[1] - dy * (h - 2)), (c[0] + dx * (h - 2), c[1] + dy * (h - 2)), shaft)


def _sword(pen: ImageDraw.ImageDraw) -> None:
    """A short sword below and right of the pointer, point up and right."""
    _poly(pen, [(29.5, 13.5), (27.6, 17.6), (20.2, 25), (18.8, 23.6), (26.2, 16.2)])  # blade
    _bar(pen, (16.6, 21.6), (21.6, 26.6), 2.0)  # guard
    _bar(pen, (19.0, 24.6), (15.8, 27.8), 2.0)  # grip
    pen.ellipse([(14.2 * SS, 27.0 * SS), (17.0 * SS, 29.8 * SS)], fill=255)  # pommel


def _mask(draw) -> Image.Image:
    big = Image.new("L", (N * SS, N * SS))
    draw(ImageDraw.Draw(big))
    return big


def _render(body: Image.Image, top: RGB, bottom: RGB, outline: RGB, shadow: int,
            extra: Image.Image | None = None, extra_color: RGB | None = None) -> Image.Image:
    """Shape masks (supersampled) to a finished 32x32 cursor: shadow, outline, gradient fill."""
    shape = body if extra is None else ImageChops.lighter(body, extra)
    edge = shape.filter(ImageFilter.MaxFilter(2 * SS - 1))  # about 1px outline
    out = Image.new("RGBA", (N * SS, N * SS), (0, 0, 0, 0))
    shade = edge.filter(ImageFilter.GaussianBlur(SS)).point(lambda v: v * shadow // 255)
    out.paste(Image.new("RGBA", out.size, (0, 0, 0, 255)), (SS, SS * 2), ImageChops.offset(shade, 0, 0))
    out.paste(Image.new("RGBA", out.size, (*outline, 255)), (0, 0), edge)
    grad = Image.new("RGBA", out.size)
    gp = ImageDraw.Draw(grad)
    for y in range(out.height):
        t = y / (out.height - 1)
        gp.line([(0, y), (out.width, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
    inner = body.filter(ImageFilter.MinFilter(3))
    out.paste(grad, (0, 0), inner)
    if extra is not None and extra_color is not None:
        out.paste(Image.new("RGBA", out.size, (*extra_color, 255)), (0, 0), extra.filter(ImageFilter.MinFilter(3)))
    return out.resize((N, N), Image.Resampling.LANCZOS)


def cur_bytes(img: Image.Image, hotspot: tuple[int, int]) -> bytes:
    """A one-image 32-bit .cur: BGRA rows bottom up, then a 1-bit AND mask."""
    img = img.convert("RGBA")
    w, h = img.size
    px = img.load()
    xor = b"".join(bytes((b, g, r, a)) for y in reversed(range(h)) for x in range(w) for r, g, b, a in [px[x, y]])
    row = ((w + 31) // 32) * 4
    mask = bytearray()
    for y in reversed(range(h)):
        bits = bytearray(row)
        for x in range(w):
            if px[x, y][3] == 0:
                bits[x // 8] |= 0x80 >> (x % 8)
        mask += bits
    header = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(xor) + len(mask), 0, 0, 0, 0)
    data = header + xor + bytes(mask)
    return (struct.pack("<HHH", 0, 2, 1)
            + struct.pack("<BBBBHHII", w, h, 0, 0, hotspot[0], hotspot[1], len(data), 22) + data)


def draw_all(spec: dict, tokens: Tokens) -> dict[str, tuple[Image.Image, tuple[int, int]]]:
    def col(v: str) -> RGB:
        return hex_to_rgb(v) if v.startswith("#") else tokens.color(v)

    outline, shadow = col(spec["outline"]), spec["shadow"]

    def look(name: str) -> tuple[RGB, RGB]:
        return col(spec[name]["top"]), col(spec[name]["bottom"])

    normal = look("normal")
    pointer = _mask(lambda p: _poly(p, POINTER))
    small = _mask(lambda p: _poly(p, [(x * 0.8, y * 0.8) for x, y in POINTER]))
    out = {"arrow.cur": (_render(pointer, *normal, outline, shadow), (1, 1))}
    for name, key in (("attack.cur", "attack"), ("attacktoofar.cur", "too_far")):
        out[name] = (_render(small, *look(key), outline, shadow, _mask(_sword), col(spec[key]["blade"])), (1, 1))
    out["move.cur"] = (_render(_mask(lambda p: (_arrow(p, (12, 12), 0, 22), _arrow(p, (12, 12), 90, 22))),
                               *normal, outline, shadow), (12, 12))
    for name, angle in (("ew.cur", 0), ("ns.cur", 90), ("nwse.cur", 45), ("nesw.cur", 135)):
        length = 22 if angle % 90 == 0 else 24
        out[name] = (_render(_mask(lambda p, a=angle, n=length: _arrow(p, (12, 12), a, n)),
                             *normal, outline, shadow), (12, 12))

    def beam(p: ImageDraw.ImageDraw) -> None:
        _bar(p, (6, 3), (6, 21), 2.0)
        for y in (2.6, 21.4):
            _bar(p, (3, y), (9, y), 2.0)
    out["ibeam.cur"] = (_render(_mask(beam), *normal, outline, shadow), (6, 12))
    return out


def apply_cursors(spec_path: Path, tokens: Tokens, out_dir: Path) -> list[str]:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    made = []
    for name, (img, hot) in draw_all(spec, tokens).items():
        (out_dir / name).write_bytes(cur_bytes(img, hot))
        made.append(name)
    return made
