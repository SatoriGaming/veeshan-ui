"""The 3D target ring: our arrow texture, and Daybreak's TargetIndicator.ini pointed at it (see skin/ring.toml)."""

from __future__ import annotations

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


def set_value(ini: str, section: str, key: str, value: str) -> str:
    """Set ``key`` in one ``[section]``; both must be there already."""
    pat = rf"(^\[{re.escape(section)}\][^\[]*?^{re.escape(key)}=)[^\r\n]*"
    new, n = re.subn(pat, rf"\g<1>{value}", ini, count=1, flags=re.M)
    if not n:
        raise SystemExit(f"ring.toml: {INI} has no {key} in [{section}]")
    return new


def apply_ring(spec_path: Path, out_dir: Path) -> None:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    draw_arrows(spec["arrows"]).save(out_dir / f"{spec['texture']}.tga", format="TGA")
    path = out_dir / INI
    ini = path.read_bytes().decode("latin-1")
    for section, speed in spec["speed"].items():
        ini = set_value(ini, section, "Texture", spec["texture"])
        ini = set_value(ini, section, "TextureScale", str(spec["texture_scale"]))
        ini = set_value(ini, section, "TextureSpeed", f"{speed:.5f}")
    path.write_bytes(ini.encode("latin-1"))
