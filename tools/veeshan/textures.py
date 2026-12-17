"""Generated textures: skin art drawn from Design Tokens at build time.

Each generated texture keeps the Baseline file's name, size and alpha channel, so
no XML has to change to use it.
"""

from __future__ import annotations

import random
import tomllib
from pathlib import Path

from PIL import Image

from .tokens import RGB, Tokens


def surface(base: Path, color: RGB, noise: int, seed: str) -> Image.Image:
    """The Baseline texture's alpha, filled with ``color`` plus faint deterministic grain."""
    src = Image.open(base).convert("RGBA")
    w, h = src.size
    rng = random.Random(seed)
    rgb = Image.new("RGB", (w, h))
    px = rgb.load()
    for y in range(h):
        for x in range(w):
            d = rng.randint(-noise, noise) if noise else 0
            px[x, y] = tuple(max(0, min(255, c + d)) for c in color)
    out = rgb.convert("RGBA")
    out.putalpha(src.getchannel("A"))
    return out


def save_like(img: Image.Image, base: Path, out: Path) -> None:
    """Write ``img`` in the same format and compression as the Baseline file."""
    info = Image.open(base).info
    kwargs = {}
    if base.suffix.lower() == ".tga" and info.get("compression"):
        kwargs["compression"] = info["compression"]
    img.save(out, format=Image.open(base).format, **kwargs)


def generate(spec_path: Path, tokens: Tokens, baseline: Path, out_dir: Path) -> list[str]:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    made: list[str] = []
    noise = int(spec.get("noise", 0))
    entries = [(name, token, noise) for name, token in spec.get("surface", {}).items()]
    entries += [(name, token, 0) for name, token in spec.get("flat", {}).items()]
    for name, token, grain in entries:
        base = baseline / name
        if not base.exists():
            raise SystemExit(f"textures.toml: {name} is not in the Baseline")
        save_like(surface(base, tokens.color(token), grain, seed=name), base, out_dir / name)
        made.append(name)
    return made
