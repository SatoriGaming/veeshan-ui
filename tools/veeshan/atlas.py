"""Pack Generated Texture pieces into one atlas image."""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image


@dataclass(frozen=True)
class Piece:
    name: str
    x: int
    y: int
    w: int
    h: int


def _key(im: Image.Image) -> bytes:
    return im.size[0].to_bytes(2, "big") + im.size[1].to_bytes(2, "big") + im.tobytes()


def pack(named: dict[str, Image.Image], width: int, label: str, height: int | None = None) -> tuple[Image.Image, list[Piece]]:
    """Shelf-pack pieces 1px apart, sharing identical images.

    The atlas is ``width`` wide. Its height is ``height`` if given, otherwise the
    smallest power of two that fits, since the client expects power-of-two textures.
    """
    placed: dict[bytes, tuple[int, int]] = {}
    spots: list[tuple[Image.Image, int, int]] = []
    pieces: list[Piece] = []
    x = y = shelf = 0
    for name, im in named.items():
        key = _key(im)
        if key not in placed:
            w, h = im.size
            if w > width:
                raise SystemExit(f"{label}: piece {name} is wider than {width}px")
            if x + w > width:
                x, y, shelf = 0, y + shelf + 1, 0
            placed[key] = (x, y)
            spots.append((im, x, y))
            x, shelf = x + w + 1, max(shelf, h)
        px, py = placed[key]
        pieces.append(Piece(name, px, py, *im.size))

    used = y + shelf
    if height is None:
        height = 1
        while height < used:
            height *= 2
    if used > height:
        raise SystemExit(f"{label}: pieces don't fit in {width}x{height}px")
    atlas = Image.new("RGBA", (width, height))
    for im, px, py in spots:
        atlas.paste(im, (px, py))
    return atlas, pieces
