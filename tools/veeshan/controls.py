"""Veeshan control art: buttons, title-bar buttons, scrollbars, checkboxes, tabs.

Unlike frames (see ``frames.py``), control art keeps Daybreak's geometry. Every
Baseline animation matched in ``skin/controls.toml`` is redrawn at its own size,
packed into ``veeshan_controls.tga``, and the animation is pointed at the new
piece in place. Size and hotspot stay the same, so every template and window that
uses the animation picks up the new look with no other change.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

from .atlas import pack
from .tokens import RGB, Tokens

ATLAS = "veeshan_controls.tga"
ATLAS_WIDTH = 256
SS = 4  # supersampling for drawn shapes

STATES = ("pressed_flyby", "pressed_disabled", "pressed", "flyby", "disabled", "normal")
_STATE_WORDS = (
    ("PressedFlyby", "pressed_flyby"),
    ("PressedDisabled", "pressed_disabled"),
    ("Pressed", "pressed"),
    ("Flyby", "flyby"),
    ("Disabled", "disabled"),
)

_ANIM = re.compile(r'<Ui2DAnimation item="(?P<name>[^"]+)">(?P<body>.*?)</Ui2DAnimation>', re.S)
_FRAME = re.compile(
    r"<Texture>(?P<tex>[^<]+)</Texture>\s*<Location>\s*<X>(?P<x>-?\d+)</X>\s*<Y>(?P<y>-?\d+)</Y>\s*</Location>"
    r"\s*<Size>\s*<CX>(?P<w>\d+)</CX>\s*<CY>(?P<h>\d+)</CY>"
)


def state_of(name: str) -> str:
    for word, state in _STATE_WORDS:
        if word in name:
            return state
    return "normal"


@dataclass(frozen=True)
class Source:
    """One Baseline animation frame: where its art is and what it looks like."""

    name: str
    texture: str
    x: int
    y: int
    w: int
    h: int
    image: Image.Image  # the original pixels, RGBA

    @property
    def content(self) -> tuple[int, int, int, int]:
        """Bounding box of the visible pixels, or the whole piece if it is empty."""
        return self.image.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox() or (0, 0, self.w, self.h)


ANIMATIONS = "EQUI_Animations.xml"


def baseline_sources(
    skin_dir: Path, pattern: re.Pattern[str], files: tuple[str, ...] = (ANIMATIONS,)
) -> dict[str, Source]:
    """Single-frame animations in ``files`` whose names match ``pattern``.

    Most animations live in EQUI_Animations.xml; a few windows (the hotbars)
    declare their own.
    """
    text = "".join((skin_dir / f).read_bytes().decode("latin-1") for f in files)
    textures: dict[str, Image.Image] = {}
    found = {}
    for m in _ANIM.finditer(text):
        name = m.group("name")
        frames = list(_FRAME.finditer(m.group("body")))
        if not pattern.search(name) or len(frames) != 1:
            continue
        f = frames[0]
        tex = f.group("tex")
        if tex not in textures:
            path = skin_dir / tex
            textures[tex] = Image.open(path).convert("RGBA") if path.exists() else None
        x, y, w, h = (int(f.group(k)) for k in "xywh")
        src = textures[tex]
        image = src.crop((x, y, x + w, y + h)) if src else Image.new("RGBA", (w, h))
        found[name] = Source(name, tex, x, y, w, h, image)
    return found


# --- drawing ---------------------------------------------------------------


def _rgba(c: RGB | None, a: int = 255):
    return None if c is None else c + (a,)


def _canvas(w: int, h: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (w * SS, h * SS))
    return im, ImageDraw.Draw(im)


def _down(im: Image.Image, w: int, h: int) -> Image.Image:
    return im.resize((w, h), Image.Resampling.BOX)


def draw_button(w: int, h: int, look: dict) -> Image.Image:
    """A flat face with a 1px line, an optional inner line and a top sheen.

    Without a fill the face is clear: a frame drawn over whatever is beneath.
    """
    im = Image.new("RGBA", (w, h), _rgba(look.get("fill")) or (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if look.get("sheen") and h > 4:
        d.line((1, 1, w - 2, 1), fill=_rgba(look["sheen"]))
    d.rectangle((0, 0, w - 1, h - 1), outline=_rgba(look["line"]))
    if look.get("inner") and w > 4 and h > 4:
        d.rectangle((1, 1, w - 2, h - 2), outline=_rgba(look["inner"]))
    if look.get("inset") and look.get("fill") and w > 8 and h > 8:
        # Shadowbox: the face sunk under the rim, darkest along its top and left edges.
        x0 = y0 = 2 if look.get("inner") else 1
        for i, k in enumerate((0.75, 0.45, 0.2)):
            c = tuple(round(f + (s - f) * k) for f, s in zip(look["fill"], look["inset"]))
            d.line((x0 + i, y0 + i, w - 1 - x0, y0 + i), fill=_rgba(c))
            d.line((x0 + i, y0 + i, x0 + i, h - 1 - y0), fill=_rgba(c))
    return im


def draw_glyph(w: int, h: int, box: tuple[int, int, int, int], shape: str, color: RGB) -> Image.Image:
    """A title-bar or scrollbar symbol drawn inside ``box`` (the original's visible area)."""
    im, d = _canvas(w, h)
    x0, y0, x1, y1 = (v * SS for v in box)
    bw, bh = x1 - x0, y1 - y0
    c = _rgba(color)
    # Pillow fills shapes up to and including their far edge, hence the -1s.
    cx, cy = (x0 + x1 - 1) / 2, (y0 + y1 - 1) / 2
    if shape == "x":
        # Small X's only read when pixel-exact: two 2px diagonals, no smoothing.
        im = Image.new("RGBA", (w, h))
        bx0, by0, bx1, by1 = box
        s = min(bx1 - bx0 - 1, by1 - by0)
        ox, oy = bx0 + (bx1 - bx0 - s - 1) // 2, by0 + (by1 - by0 - s) // 2
        for i in range(s):
            for col in (i, i + 1, s - i, s - 1 - i):
                im.putpixel((ox + col, oy + i), c)
        return im
    elif shape == "bar":
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=c)
    elif shape in ("up", "down", "left", "right"):
        vertical = shape in ("up", "down")
        across = (bw if vertical else bh) - 1            # the arrow's base
        along = min(bh if vertical else bw, across * 0.7)  # its height
        half = across / 2
        if vertical:
            tip, base = (cy - along / 2, cy + along / 2) if shape == "up" else (cy + along / 2, cy - along / 2)
            pts = [(cx, tip), (cx - half, base), (cx + half, base)]
        else:
            tip, base = (cx - along / 2, cx + along / 2) if shape == "left" else (cx + along / 2, cx - along / 2)
            pts = [(tip, cy), (base, cy - half), (base, cy + half)]
        d.polygon(pts, fill=c)
    else:
        raise SystemExit(f"controls.toml: unknown glyph shape {shape!r}")
    return _down(im, w, h)


def draw_arrow_cell(w: int, h: int, look: dict) -> Image.Image:
    """A dropdown's arrow in a cell of its own, for a combobox with a 1px border.

    The client ends the open list 12px in from the box's outer edge, which is a
    12px piece's first column: the cell's line goes there to meet it. The cell is
    at most 12px wide; any more of the piece stays clear (see ``clipped`` in auction.py).
    """
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    cell = min(w, 12)
    d.rectangle((1, 0, cell - 1, h - 1), fill=_rgba(look["fill"]))
    d.line((0, 0, 0, h - 1), fill=_rgba(look["line"]))
    mid, half = (cell + 1) // 2, 3 if cell >= 10 else 2
    im.alpha_composite(draw_glyph(w, h, (mid - half, h // 2 - 3, mid + half + 1, h // 2 + 3), "down", look["color"]))
    return im


def tint(original: Image.Image, color: RGB) -> Image.Image:
    """The original's shape in one color: keeps its alpha and shading, swaps its hue."""
    gray = original.convert("L")
    lo, hi = gray.getextrema()
    span = max(hi - lo, 1)
    out = Image.new("RGBA", original.size)
    src, alpha = gray.load(), original.getchannel("A").load()
    px = out.load()
    for y in range(original.height):
        for x in range(original.width):
            k = 0.6 + 0.4 * (src[x, y] - lo) / span  # keep a little of the original shading
            px[x, y] = tuple(round(v * k) for v in color) + (alpha[x, y],)
    return out


def draw_well(original: Image.Image, look: dict) -> Image.Image:
    """An item slot: Daybreak's clear slot with a 1px rim and an optional pale label
    ("Head", "Ear"), given a solid fill, our rim color and our label color.
    """
    out = Image.new("RGBA", original.size)
    fill, line, text = (_rgba(look[k]) for k in ("fill", "line", "text"))
    out.putdata([
        fill if a == 0 else (text if (r + g + b) / 3 > 128 else line)
        for r, g, b, a in original.getdata()
    ])
    return out


def grow_well(well: Image.Image, by: int, look: dict) -> Image.Image:
    """A drawn item slot (``draw_well``) ``by`` px bigger all round: its label where it was, its rim at the new edge."""
    fill, line = _rgba(look["fill"]), _rgba(look["line"])
    w, h = well.width + 2 * by, well.height + 2 * by
    out = Image.new("RGBA", (w, h), fill)
    out.paste(well.convert("RGBA"), (by, by))
    out.putdata([fill if px == line else px for px in out.getdata()])
    ImageDraw.Draw(out).rectangle((0, 0, w - 1, h - 1), outline=line)
    return out


def draw_thumb(w: int, h: int, part: str, look: dict) -> Image.Image:
    """One slice of a scrollbar thumb: a bar 2px in from each long side, rounded at its ends."""
    horizontal = part in ("left", "right") or (part == "middle" and w < h)
    # Work vertically; rotate the result for horizontal thumbs.
    W, H = (h, w) if horizontal else (w, h)
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    inset = 2 if W >= 8 else 0
    left, right = inset, W - 1 - inset
    end = part in ("top", "bottom", "left", "right")
    for y in range(H):
        from_end = (y if part in ("top", "left") else H - 1 - y) if end else H
        if from_end == 0:
            d.line((left + 1, y, right - 1, y), fill=_rgba(look["line"]))
            continue
        d.line((left, y, right, y), fill=_rgba(look["fill"]))
        d.point((left, y), fill=_rgba(look["line"]))
        d.point((right, y), fill=_rgba(look["line"]))
        if look.get("sheen") and right - left > 2:
            d.point((left + 1, y), fill=_rgba(look["sheen"]))
    if horizontal:
        # Our "top" end becomes the left end.
        im = im.transpose(Image.Transpose.ROTATE_90).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return im


def draw_check(w: int, h: int, box: tuple[int, int, int, int], look: dict, checked: bool) -> Image.Image:
    """A square box in the original's visible area, with a check mark when checked."""
    x0, y0, x1, y1 = box
    s = min(x1 - x0, y1 - y0)
    x0, y0 = x0 + (x1 - x0 - s) // 2, y0 + (y1 - y0 - s) // 2
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.rectangle((x0, y0, x0 + s - 1, y0 + s - 1), fill=_rgba(look["well"]), outline=_rgba(look["line"]))
    if checked:
        big, bd = _canvas(w, h)
        k = SS
        pts = [
            ((x0 + s * 0.24) * k, (y0 + s * 0.52) * k),
            ((x0 + s * 0.43) * k, (y0 + s * 0.72) * k),
            ((x0 + s * 0.78) * k, (y0 + s * 0.30) * k),
        ]
        bd.line(pts, fill=_rgba(look["mark"]), width=round(s * 0.16 * k), joint="curve")
        im.alpha_composite(_down(big, w, h))
    return im


def draw_radio(w: int, h: int, box: tuple[int, int, int, int], look: dict, checked: bool) -> Image.Image:
    x0, y0, x1, y1 = box
    s = min(x1 - x0, y1 - y0)
    x0, y0 = x0 + (x1 - x0 - s) / 2, y0 + (y1 - y0 - s) / 2
    im, d = _canvas(w, h)
    k = SS
    d.ellipse((x0 * k, y0 * k, (x0 + s) * k - 1, (y0 + s) * k - 1), fill=_rgba(look["line"]))
    d.ellipse(((x0 + 1.5) * k, (y0 + 1.5) * k, (x0 + s - 1.5) * k - 1, (y0 + s - 1.5) * k - 1), fill=_rgba(look["well"]))
    if checked:
        m = s * 0.3
        d.ellipse(((x0 + m) * k, (y0 + m) * k, (x0 + s - m) * k - 1, (y0 + s - m) * k - 1), fill=_rgba(look["mark"]))
    return _down(im, w, h)


def _opaque_rows(im: Image.Image, x: int) -> list[int]:
    a = im.getchannel("A")
    return [y for y in range(im.height) if a.getpixel((x, y)) > 24]


def draw_track(w: int, h: int, rows: list[int], look: dict) -> Image.Image:
    """A slider's groove: fill with a line above and below, on the original's rows."""
    im = Image.new("RGBA", (w, h))
    if not rows:
        return im
    top, bottom = min(rows), max(rows)
    d = ImageDraw.Draw(im)
    d.rectangle((0, top, w - 1, bottom), fill=_rgba(look["track"]))
    d.line((0, top, w - 1, top), fill=_rgba(look["track_line"]))
    d.line((0, bottom, w - 1, bottom), fill=_rgba(look["track_line"]))
    return im


def draw_slider_thumb(src: Source, look: dict) -> Image.Image:
    """Daybreak's thumb image is the knob followed by the groove to its right.

    The knob is the run of opaque pixels on the top row; the groove keeps the
    rows the original used at its far right.
    """
    w, h = src.w, src.h
    alpha = src.image.getchannel("A")
    knob = next((x for x in range(w) if alpha.getpixel((x, 0)) <= 24), w)
    im = draw_track(w, h, _opaque_rows(src.image, w - 1), look)
    if knob:
        im.paste(draw_button(knob, h, look), (0, 0))
    return im


def draw_slider_fill(src: Source, look: dict) -> Image.Image:
    """The filled part of a slider: a left-to-right gradient on the original's rows."""
    w, h = src.w, src.h
    im = draw_track(w, h, _opaque_rows(src.image, w // 2), look)
    rows = _opaque_rows(src.image, w // 2)
    if not rows:
        return im
    a, b = look["from"], look["to"]
    d = ImageDraw.Draw(im)
    for x in range(w):
        k = x / max(w - 1, 1)
        c = tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))
        d.line((x, min(rows) + 1, x, max(rows) - 1), fill=_rgba(c))
    return im


# --- the spec --------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    match: re.Pattern[str]
    draw: str
    look: str
    shape: str | None = None


def _look_table(spec: dict, tokens: Tokens) -> dict[str, dict[str, dict]]:
    looks = {}
    for look, states in spec.get("look", {}).items():
        looks[look] = {
            state: {k: tokens.color(v) for k, v in colors.items()} for state, colors in states.items()
        }
        if "normal" not in looks[look]:
            raise SystemExit(f"controls.toml: look {look!r} needs a normal state")
    return looks


def _state_look(looks: dict, look: str, state: str) -> dict:
    table = looks[look]
    for s in (state, state.replace("pressed_", ""), "pressed" if state.startswith("pressed") else None, "normal"):
        if s and s in table:
            return table[s]
    return table["normal"]


def render(src: Source, rule: Rule, looks: dict) -> Image.Image:
    state = state_of(src.name)
    look = _state_look(looks, rule.look, state)
    checked = state.startswith("pressed")
    if rule.draw == "button":
        return draw_button(src.w, src.h, look)
    if rule.draw == "glyph":
        return draw_glyph(src.w, src.h, src.content, rule.shape or "", look["color"])
    if rule.draw == "arrow_cell":
        return draw_arrow_cell(src.w, src.h, look)
    if rule.draw == "tint":
        return tint(src.image, look["color"])
    if rule.draw == "well":
        return draw_well(src.image, look)
    if rule.draw == "thumb":
        part = (rule.shape or "").lower()
        return draw_thumb(src.w, src.h, part, look)
    if rule.draw == "check":
        return draw_check(src.w, src.h, src.content, look, checked)
    if rule.draw == "radio":
        return draw_radio(src.w, src.h, src.content, look, checked)
    if rule.draw == "slider_thumb":
        return draw_slider_thumb(src, look)
    if rule.draw == "slider_fill":
        return draw_slider_fill(src, look)
    if rule.draw == "slider_track":
        return draw_track(src.w, src.h, _opaque_rows(src.image, src.w // 2), look)
    raise SystemExit(f"controls.toml: unknown draw {rule.draw!r} for {src.name}")


def load_rules(spec: dict, looks: dict) -> list[Rule]:
    rules = []
    for p in spec.get("piece", []):
        rule = Rule(re.compile(p["match"]), p["draw"], p["look"], p.get("shape"))
        if rule.look not in looks:
            raise SystemExit(f"controls.toml: {p['match']} uses unknown look {rule.look!r}")
        rules.append(rule)
    return rules


def _shape_for(rule: Rule, name: str) -> Rule:
    """``shape = "$1"`` takes the shape from the match's first group (for thumbs)."""
    if rule.shape and rule.shape.startswith("$"):
        group = rule.match.search(name).group(int(rule.shape[1:]))
        return Rule(rule.match, rule.draw, rule.look, group)
    return rule


def plan(
    skin_dir: Path, rules: list[Rule], looks: dict, files: tuple[str, ...] = (ANIMATIONS,)
) -> dict[str, Image.Image]:
    """Every matched animation's new image, by animation name."""
    if not rules:
        return {}
    union = re.compile("|".join(f"(?:{r.match.pattern})" for r in rules))
    images = {}
    for name, src in baseline_sources(skin_dir, union, files).items():
        if not src.w or not src.h:
            continue  # Daybreak uses 0x0 pieces as "nothing here"
        rule = next(r for r in rules if r.match.search(name))
        images[name] = render(src, _shape_for(rule, name), looks)
    return images


def repoint(
    animations_xml: str,
    pieces: dict[str, tuple[int, int]],
    atlas_size: tuple[int, int],
    declare: bool = True,
) -> str:
    """Point each named animation at its spot in our atlas and, if ``declare``, declare the atlas."""

    def one(m: re.Match[str]) -> str:
        spot = pieces.get(m.group("name"))
        if spot is None:
            return m.group(0)
        x, y = spot
        body = re.sub(r"<Texture>[^<]+</Texture>", f"<Texture>{ATLAS}</Texture>", m.group("body"), count=1)
        body = re.sub(r"(<Location>\s*<X>)-?\d+(</X>\s*<Y>)-?\d+(</Y>)", rf"\g<1>{x}\g<2>{y}\g<3>", body, count=1)
        return m.group(0).replace(m.group("body"), body)

    out = _ANIM.sub(one, animations_xml)
    if declare and f'<TextureInfo item="{ATLAS}">' not in out:
        nl = "\r\n" if "\r\n" in out else "\n"
        w, h = atlas_size
        info = (
            f'\t<TextureInfo item="{ATLAS}">{nl}\t\t<Size>{nl}\t\t\t<CX>{w}</CX>{nl}\t\t\t<CY>{h}</CY>{nl}'
            f"\t\t</Size>{nl}\t</TextureInfo>{nl}"
        )
        i = out.find("\t<TextureInfo")
        if i < 0:
            i = out.find("<TextureInfo")
        if i < 0:
            raise SystemExit("EQUI_Animations.xml has no TextureInfo to put ours beside")
        out = out[:i] + info + out[i:]
    return out


TEMPLATES = "EQUI_Templates.xml"
TEMPLATE_STATES = ("Normal", "Flyby", "Pressed", "PressedFlyby", "Disabled")


def regrow(animations_xml: str, name: str, size: tuple[int, int], by: int) -> str:
    """Give one animation a new size, its hotspot ``by`` px in so it is drawn ``by`` px out from where it was."""
    w, h = size

    def one(m: re.Match[str]) -> str:
        if m.group("name") != name:
            return m.group(0)
        body = re.sub(r"(<Size>\s*<CX>)\d+(</CX>\s*<CY>)\d+", rf"\g<1>{w}\g<2>{h}", m.group("body"), count=1)
        body, n = re.subn(r"(<Hotspot>\s*<X>)-?\d+(</X>\s*<Y>)-?\d+", rf"\g<1>{by}\g<2>{by}", body, count=1)
        if not n:
            body = re.sub(r"(</Size>)", rf"\1<Hotspot><X>{by}</X><Y>{by}</Y></Hotspot>", body, count=1)
        return m.group(0).replace(m.group("body"), body)

    return _ANIM.sub(one, animations_xml)


def grow(images: dict[str, Image.Image], specs: list[dict], looks: dict) -> dict[str, tuple[Image.Image, int]]:
    """Drawn item slots made bigger in place: ``{match, by, look}``.

    Each matched picture grows ``by`` px on every side and its hotspot moves in by
    as much, so it is drawn round the slot's item icon instead of under it: the
    client draws the icon the slot's size, over the picture.
    """
    out = {}
    for g in specs:
        pattern, by, look = re.compile(g["match"]), g["by"], _state_look(looks, g["look"], "normal")
        found = {n: im for n, im in images.items() if pattern.search(n)}
        if not found:
            raise SystemExit(f"controls.toml: grow {g['match']} matches no drawn piece")
        for name, im in found.items():
            out[name] = (grow_well(im, by, look), by)
    return out


def declare_templates(animations_xml: str, templates_xml: str, specs: list[dict]) -> tuple[str, str]:
    """Button styles of our own: ``BDT_Veeshan<name>``.

    Each spec is ``{name, size = [w, h], draw = [states], borrow = "A_SmallBtn"}``.
    States in ``draw`` get new animations, ``A_Veeshan<name><State>``, as blank
    atlas spots that a ``[[piece]]`` rule then draws; the rest borrow the
    existing ``<borrow><State>`` animations.
    """
    nl = "\r\n" if "\r\n" in animations_xml else "\n"
    anims, bdts = [], []
    for t in specs:
        w, h = t["size"]
        base = f"A_Veeshan{t['name']}"
        drawn = set(t.get("draw", TEMPLATE_STATES))
        for state in TEMPLATE_STATES:
            if state not in drawn:
                continue
            anims.append(
                f'\t<Ui2DAnimation item="{base}{state}">{nl}\t\t<Cycle>true</Cycle>{nl}\t\t<Frames>{nl}'
                f"\t\t\t<Texture>{ATLAS}</Texture>{nl}\t\t\t<Location>{nl}\t\t\t\t<X>0</X>{nl}\t\t\t\t<Y>0</Y>{nl}"
                f"\t\t\t</Location>{nl}\t\t\t<Size>{nl}\t\t\t\t<CX>{w}</CX>{nl}\t\t\t\t<CY>{h}</CY>{nl}\t\t\t</Size>{nl}"
                f"\t\t\t<Hotspot>{nl}\t\t\t\t<X>0</X>{nl}\t\t\t\t<Y>0</Y>{nl}\t\t\t</Hotspot>{nl}"
                f"\t\t\t<Duration>1000</Duration>{nl}\t\t</Frames>{nl}\t</Ui2DAnimation>{nl}"
            )
        parts = "".join(
            f"\t\t<{s}>{base if s in drawn else t['borrow']}{s}</{s}>{nl}" for s in TEMPLATE_STATES
        )
        bdts.append(f'\t<ButtonDrawTemplate item="BDT_Veeshan{t["name"]}">{nl}{parts}\t</ButtonDrawTemplate>{nl}')

    def before_end(xml: str, add: list[str]) -> str:
        i = xml.rfind("</XML>")
        if i < 0:
            raise SystemExit("controls.toml: a file to add templates to has no </XML>")
        return xml[:i] + "".join(add) + xml[i:]

    return before_end(animations_xml, anims), before_end(templates_xml, bdts)


def apply_controls(spec_path: Path, tokens: Tokens, out_dir: Path) -> list[str]:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    looks = _look_table(spec, tokens)
    if spec.get("template"):
        a, t = (out_dir / ANIMATIONS), (out_dir / TEMPLATES)
        new_a, new_t = declare_templates(
            a.read_bytes().decode("latin-1"), t.read_bytes().decode("latin-1"), spec["template"]
        )
        a.write_bytes(new_a.encode("latin-1"))
        t.write_bytes(new_t.encode("latin-1"))
    # EQUI_Animations.xml first: it declares the atlas, and the client loads it before any window.
    files = (ANIMATIONS, *(f for f in spec.get("files", []) if f != ANIMATIONS))
    images = plan(out_dir, load_rules(spec, looks), looks, files)
    if not images:
        return []
    grown = grow(images, spec.get("grow", []), looks)
    if grown:
        a = out_dir / ANIMATIONS
        text = a.read_bytes().decode("latin-1")
        for name, (im, by) in grown.items():
            text = regrow(text, name, im.size, by)
            images[name] = im
        a.write_bytes(text.encode("latin-1"))
    atlas, pieces = pack(images, ATLAS_WIDTH, ATLAS)
    atlas.save(out_dir / ATLAS, format="TGA")
    spots = {p.name: (p.x, p.y) for p in pieces}
    for f in files:
        path = out_dir / f
        text = path.read_bytes().decode("latin-1")
        new = repoint(text, spots, atlas.size, declare=f == ANIMATIONS)
        if new != text:
            path.write_bytes(new.encode("latin-1"))
    return sorted(images)
