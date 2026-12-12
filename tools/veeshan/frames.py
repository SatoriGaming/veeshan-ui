"""Veeshan window frames: our own frame pieces, drawn from Design Tokens.

Daybreak's frame pieces are irregular slices of shared atlases, so repainting them
in place would tie our look to their geometry. Instead each frame *style* is
painted once on a small virtual window, cut into the 12 border slots and 3 title
bar slots a WindowDrawTemplate uses, packed into ``veeshan_frames.tga``, and
described in a generated ``EQUI_VeeshanFrames.xml``. The build then points the
chosen Baseline templates' slots at those pieces (see ``apply_frames``).
"""

from __future__ import annotations

import math
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from .atlas import Piece, pack as pack_images
from .tokens import RGB, Tokens

ATLAS = "veeshan_frames.tga"
XML_FILE = "EQUI_VeeshanFrames.xml"
ATLAS_SIZE = 128
BORDER_SLOTS = (
    "TopLeft", "Top", "TopRight", "RightTop", "Right", "RightBottom",
    "BottomRight", "Bottom", "BottomLeft", "LeftTop", "Left", "LeftBottom",
)
TITLE_SLOTS = ("Left", "Middle", "Right")
SUPERSAMPLE = 4


@dataclass(frozen=True)
class FrameStyle:
    name: str
    layers: tuple[RGB, ...]          # outermost first
    radius: int
    title_fill: RGB | None = None
    title_rule: RGB | None = None
    title_height: int = 16
    fill: RGB | None = None          # a flat background in place of the template's texture

    @property
    def fill_texture(self) -> str:
        return f"veeshan_fill_{self.name}.tga"

    @property
    def thickness(self) -> int:
        return len(self.layers)

    @property
    def corner(self) -> int:
        return max(self.thickness, self.radius + 1 if self.radius else 1)


def load_styles(spec: dict, tokens: Tokens) -> dict[str, FrameStyle]:
    styles = {}
    for name, s in spec.get("style", {}).items():
        layers = tuple(tokens.color(t) for t in s["layers"])
        radius = int(tokens.get(s["radius"])) if isinstance(s.get("radius"), str) else int(s.get("radius", 0))
        title = s.get("title")
        styles[name] = FrameStyle(
            name,
            layers,
            radius,
            tokens.color(title["fill"]) if title else None,
            tokens.color(title["rule"]) if title else None,
            int(title.get("height", 16)) if title else 16,
            tokens.color(s["fill"]) if s.get("fill") else None,
        )
    return styles


def _depth(px: float, py: float, size: int, radius: int) -> float:
    """Distance inward from the edge of a rounded ``size``×``size`` window."""
    cx = min(px, size - px)
    cy = min(py, size - py)
    if radius and cx < radius and cy < radius:
        return radius - math.hypot(radius - cx, radius - cy)
    return min(cx, cy)


def paint_border(style: FrameStyle) -> Image.Image:
    """The style painted on a (2c+1)² virtual window; interior left transparent."""
    c = style.corner
    size = 2 * c + 1
    img = Image.new("RGBA", (size, size))
    px = img.load()
    n = SUPERSAMPLE
    for y in range(size):
        for x in range(size):
            acc = [0.0, 0.0, 0.0, 0.0]
            for sy in range(n):
                for sx in range(n):
                    d = _depth(x + (sx + 0.5) / n, y + (sy + 0.5) / n, size, style.radius)
                    if 0 <= d < style.thickness:
                        r, g, b = style.layers[int(d)]
                        acc[0] += r
                        acc[1] += g
                        acc[2] += b
                        acc[3] += 1
            if acc[3]:
                k = acc[3]
                px[x, y] = (round(acc[0] / k), round(acc[1] / k), round(acc[2] / k), round(255 * k / n / n))
    return img


def cut_border(style: FrameStyle) -> dict[str, Image.Image]:
    img = paint_border(style)
    c = style.corner
    a, b, e = 0, c, c + 1  # column/row starts: corner, middle (1px), far corner
    boxes = {
        "TopLeft": (a, a, c, c), "Top": (b, a, e, c), "TopRight": (e, a, e + c, c),
        "Left": (a, b, c, e), "Right": (e, b, e + c, e),
        "BottomLeft": (a, e, c, e + c), "Bottom": (b, e, e, e + c), "BottomRight": (e, e, e + c, e + c),
    }
    pieces = {slot: img.crop(box) for slot, box in boxes.items()}
    for side in ("Left", "Right"):
        pieces[f"{side}Top"] = pieces[side]
        pieces[f"{side}Bottom"] = pieces[side]
    return pieces


def cut_title(style: FrameStyle) -> dict[str, Image.Image]:
    if style.title_fill is None:
        return {}
    img = Image.new("RGBA", (2, style.title_height), style.title_fill + (255,))
    for x in range(2):
        img.putpixel((x, style.title_height - 1), style.title_rule + (255,))
    return {slot: img for slot in TITLE_SLOTS}


def pack(styles: dict[str, FrameStyle]) -> tuple[Image.Image, list[Piece]]:
    """Every style's border and title pieces in one atlas."""
    named: dict[str, Image.Image] = {}
    for style in styles.values():
        named |= {f"VA_{style.name}_{s}": im for s, im in cut_border(style).items()}
        named |= {f"VA_{style.name}_Title{s}": im for s, im in cut_title(style).items()}
    return pack_images(named, ATLAS_SIZE, ATLAS, height=ATLAS_SIZE)


FILL_SIZE = 8


def animations_xml(pieces: list[Piece], fills: tuple[str, ...] = ()) -> str:
    nl = "\r\n"
    out = [
        '<?xml version="1.0" encoding="us-ascii" ?>',
        '<XML ID="EQInterfaceDefinitionLanguage">',
        '\t<Schema xmlns="EverQuestData" xmlns:dt="EverQuestDataTypes" />',
        "\t<!-- Generated by `veeshan build` from skin/frames.toml. Do not edit. -->",
        f'\t<TextureInfo item="{ATLAS}">',
        f"\t\t<Size>{nl}\t\t\t<CX>{ATLAS_SIZE}</CX>{nl}\t\t\t<CY>{ATLAS_SIZE}</CY>{nl}\t\t</Size>",
        "\t</TextureInfo>",
    ]
    for tex in fills:
        out += [
            f'\t<TextureInfo item="{tex}">',
            f"\t\t<Size>{nl}\t\t\t<CX>{FILL_SIZE}</CX>{nl}\t\t\t<CY>{FILL_SIZE}</CY>{nl}\t\t</Size>",
            "\t</TextureInfo>",
        ]
    for p in pieces:
        out += [
            f'\t<Ui2DAnimation item="{p.name}">',
            "\t\t<Cycle>true</Cycle>",
            "\t\t<Frames>",
            f"\t\t\t<Texture>{ATLAS}</Texture>",
            f"\t\t\t<Location>{nl}\t\t\t\t<X>{p.x}</X>{nl}\t\t\t\t<Y>{p.y}</Y>{nl}\t\t\t</Location>",
            f"\t\t\t<Size>{nl}\t\t\t\t<CX>{p.w}</CX>{nl}\t\t\t\t<CY>{p.h}</CY>{nl}\t\t\t</Size>",
            f"\t\t\t<Hotspot>{nl}\t\t\t\t<X>0</X>{nl}\t\t\t\t<Y>0</Y>{nl}\t\t\t</Hotspot>",
            "\t\t\t<Duration>1000</Duration>",
            "\t\t</Frames>",
            "\t</Ui2DAnimation>",
        ]
    out.append("</XML>")
    return nl.join(out) + nl


def _replace_slots(section: str, style: str, slots: tuple[str, ...], prefix: str) -> str:
    for slot in slots:
        section = re.sub(rf"(<{slot}>)\s*[^<]*?\s*(</{slot}>)", rf"\g<1>VA_{style}_{prefix}{slot}\g<2>", section)
    return section


def point_templates(templates_xml: str, assignments: dict[str, str], styles: dict[str, FrameStyle]) -> tuple[str, list[str]]:
    """Point each assigned WindowDrawTemplate's Border (and Titlebar) slots at our pieces."""
    missing = []
    for template, style_name in assignments.items():
        style = styles[style_name]
        block_re = re.compile(rf'<WindowDrawTemplate item="{re.escape(template)}">.*?</WindowDrawTemplate>', re.S)
        m = block_re.search(templates_xml)
        if not m:
            missing.append(template)
            continue
        block = m.group(0)
        block = re.sub(r"<Border>.*?</Border>", lambda b: _replace_slots(b.group(0), style.name, BORDER_SLOTS, ""), block, flags=re.S)
        if style.fill is not None:
            block, n = re.subn(r"<Background>[^<]*</Background>", f"<Background>{style.fill_texture}</Background>", block, count=1)
            if not n:
                raise SystemExit(f"frames.toml: {template} has no <Background> for style {style.name}'s fill")
        if style.title_fill is not None:
            block = re.sub(r"<Titlebar>.*?</Titlebar>", lambda t: _replace_slots(t.group(0), style.name, TITLE_SLOTS, "Title"), block, flags=re.S)
        templates_xml = templates_xml[: m.start()] + block + templates_xml[m.end():]
    return templates_xml, missing


def copy_templates(templates_xml: str, copies: dict[str, str]) -> str:
    """Add new WindowDrawTemplates, each a copy of a Baseline one placed right after it."""
    for new, source in copies.items():
        m = re.search(rf'<WindowDrawTemplate item="{re.escape(source)}">.*?</WindowDrawTemplate>', templates_xml, re.S)
        if not m:
            raise SystemExit(f"frames.toml: {new} copies {source}, which is not in the Baseline")
        nl = "\r\n" if "\r\n" in templates_xml else "\n"
        block = m.group(0).replace(f'item="{source}"', f'item="{new}"', 1)
        templates_xml = f"{templates_xml[: m.end()]}{nl}\t{block}{templates_xml[m.end():]}"
    return templates_xml


def apply_frames(spec_path: Path, tokens: Tokens, out_dir: Path) -> list[str]:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    styles = load_styles(spec, tokens)
    assignments = spec.get("templates", {})
    for template, style in assignments.items():
        if style not in styles:
            raise SystemExit(f"frames.toml: {template} uses unknown style {style!r}")

    atlas, pieces = pack(styles)
    atlas.save(out_dir / ATLAS, format="TGA")
    filled = [s for s in styles.values() if s.fill is not None]
    for s in filled:
        Image.new("RGB", (FILL_SIZE, FILL_SIZE), s.fill).save(out_dir / s.fill_texture, format="TGA")
    (out_dir / XML_FILE).write_bytes(animations_xml(pieces, tuple(s.fill_texture for s in filled)).encode("ascii"))

    equi = out_dir / "EQUI.xml"
    text = equi.read_bytes().decode("latin-1")
    if XML_FILE not in text:
        text, n = re.subn(
            r"(?m)^([ \t]*)<Include>EQUI_Animations\.xml</Include>([ \t]*)(\r?\n)",
            lambda m: f"{m.group(0)}{m.group(1)}<Include>{XML_FILE}</Include>{m.group(3)}",
            text,
            count=1,
        )
        if not n:
            raise SystemExit("EQUI.xml has no EQUI_Animations.xml include to put the frames after")
        equi.write_bytes(text.encode("latin-1"))

    templates = out_dir / "EQUI_Templates.xml"
    text = copy_templates(templates.read_bytes().decode("latin-1"), spec.get("copies", {}))
    new, missing = point_templates(text, assignments, styles)
    if missing:
        raise SystemExit(f"frames.toml: templates not in the Baseline: {', '.join(missing)}")
    templates.write_bytes(new.encode("latin-1"))
    return sorted(assignments)
