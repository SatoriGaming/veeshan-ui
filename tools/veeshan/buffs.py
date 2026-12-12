"""The buff list Shape: Spell Effects and Song Effects, every static-list Variant.

Generated from ``skin/windows/buffs.toml`` (ADR-0001). The client builds one row
per buff from the template button, and fills the name labels by EQType. Slot
numbers are drawn under where the icon goes, so they only show in empty slots.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .tokens import RGB, Tokens

SPEC = Path("windows") / "buffs.toml"
NL = "\r\n"


@dataclass(frozen=True)
class Design:
    icon: int
    icon_gap: int
    row_gap: int
    width: int
    name_font: int
    name_height: int
    number_font: int
    number_width: int
    number_height: int
    name_color: RGB
    number_color: RGB
    timer_font: int = 2
    resizable_column: int = 150
    resizable: tuple[int, ...] = ()
    timer_align: str = "center"   # left, center or right, along the bottom of the icon

    TIMER_ALIGNS = ("left", "center", "right")

    @property
    def pitch(self) -> int:
        return self.icon + self.row_gap

    @property
    def text_from_side(self) -> int:
        """Where names start, measured from the icon's side of the window."""
        return self.icon + self.icon_gap + 2


@dataclass(frozen=True)
class Window:
    name: str
    file: str
    prefix: str
    screen_prefix: str
    title: str
    names: str
    rows: int
    name_eqtype: int
    location: tuple[int, int]


@dataclass(frozen=True)
class Variant:
    number: int
    side: str        # "left" or "right": where the icon is
    numbering: str   # "partial", "none" or "full"

    @property
    def menu(self) -> str:
        return self.side.upper()

    def file_suffix(self) -> str:
        return "" if self.number == 0 else str(self.number)


@dataclass(frozen=True)
class Spec:
    design: Design
    windows: tuple[Window, ...]
    variants: tuple[Variant, ...]
    default_variant: int

    def files(self) -> list[str]:
        return [w.file.format(n=v.file_suffix()) for w in self.windows for v in self.variants]


def load(path: Path, tokens: Tokens) -> Spec:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    d = dict(data["design"])
    default_variant = int(d.pop("default_variant"))
    d["resizable"] = tuple(d.get("resizable", ()))
    for key in ("name_color", "number_color"):
        d[key] = tokens.color(d[key])
    design = Design(**d)
    if design.timer_align not in Design.TIMER_ALIGNS:
        raise SystemExit(f"buffs.toml: timer_align must be one of {', '.join(Design.TIMER_ALIGNS)}")
    windows = tuple(
        Window(name, w["file"], w["prefix"], w["screen_prefix"], w["title"], w["names"], int(w["rows"]),
               int(w["name_eqtype"]), tuple(w["location"]))
        for name, w in data["window"].items()
    )
    variants = tuple(Variant(int(n), v["side"], v["numbering"]) for n, v in data["variants"].items())
    for v in variants:
        if v.side not in ("left", "right") or v.numbering not in ("partial", "none", "full"):
            raise SystemExit(f"buffs.toml: Variant {v.number} has side {v.side!r}, numbering {v.numbering!r}")
    if default_variant not in {v.number for v in variants}:
        raise SystemExit(f"buffs.toml: default_variant {default_variant} is not a listed Variant")
    return Spec(design, windows, variants, default_variant)


# --- XML ---------------------------------------------------------------------


def _color(tag: str, c: RGB, indent: str) -> list[str]:
    r, g, b = c
    return [f"{indent}<{tag}>", f"{indent}\t<R>{r}</R>", f"{indent}\t<G>{g}</G>", f"{indent}\t<B>{b}</B>", f"{indent}</{tag}>"]


def _bool(v: bool) -> str:
    return "true" if v else "false"


def _number_text(i: int, numbering: str) -> str:
    n = i + 1
    if numbering == "full" or (numbering == "partial" and (n == 1 or n % 5 == 0)):
        return str(n)
    return ""


def _tile(item: str, screen_id: str | None, offsets: dict[str, int], right_to_left: bool, spacing: int,
          secondary: int, anchor_left: bool, first_template: bool, pieces: list[str]) -> list[str]:
    out = [f'\t<TileLayoutBox item="{item}">']
    if screen_id:
        out.append(f"\t\t<ScreenID>{screen_id}</ScreenID>")
    out += [
        "\t\t<RelativePosition>true</RelativePosition>",
        "\t\t<AutoStretch>true</AutoStretch>",
    ]
    out += [f"\t\t<{k}AnchorOffset>{v}</{k}AnchorOffset>" for k, v in offsets.items()]
    out += [
        "\t\t<BottomAnchorToTop>false</BottomAnchorToTop>",
        f"\t\t<RightAnchorToLeft>{_bool(right_to_left)}</RightAnchorToLeft>",
        "\t\t<Style_Transparent>true</Style_Transparent>",
        f"\t\t<Spacing>{spacing}</Spacing>",
        f"\t\t<SecondarySpacing>{secondary}</SecondarySpacing>",
        "\t\t<HorizontalFirst>false</HorizontalFirst>",
        "\t\t<AnchorToTop>true</AnchorToTop>",
        f"\t\t<AnchorToLeft>{_bool(anchor_left)}</AnchorToLeft>",
        f"\t\t<FirstPieceTemplate>{_bool(first_template)}</FirstPieceTemplate>",
        "\t\t<SnapToChildren>false</SnapToChildren>",
    ]
    out += [f"\t\t<Pieces>{p}</Pieces>" for p in pieces]
    out.append("\t</TileLayoutBox>")
    return out


def render(spec: Spec, window: Window, variant: Variant) -> str:
    d, w, v = spec.design, window, variant
    left = v.side == "left"
    p, sp = w.prefix, w.screen_prefix
    # Centres, measured from the icon's own side of the window.
    icon_mid = d.icon // 2
    number_from_side = icon_mid - d.number_width // 2
    text_from_side = d.text_from_side
    name_width = d.width - text_from_side - 2

    out = [
        '<?xml version="1.0" encoding="us-ascii"?>',
        '<XML ID="EQInterfaceDefinitionLanguage">',
        '\t<Schema xmlns="EverQuestData" xmlns:dt="EverQuestDataTypes" />',
        f"\t<!-- Generated by `veeshan build` from skin/windows/buffs.toml "
        f"(Variant {v.number}: icon {v.side}, {v.numbering} numbering). Do not edit. -->",
    ]
    for i in range(w.rows):
        out += [
            f'\t<Label item="{p}_Buff{i}_Number">',
            f"\t\t<ScreenID>{sp}{i}Number</ScreenID>",
            "\t\t<RelativePosition>true</RelativePosition>",
            f"\t\t<Font>{d.number_font}</Font>",
            f"\t\t<Size>{NL}\t\t\t<CX>{d.number_width}</CX>{NL}\t\t\t<CY>{d.number_height}</CY>{NL}\t\t</Size>",
            f"\t\t<Text>{_number_text(i, v.numbering)}</Text>",
            *_color("TextColor", d.number_color, "\t\t"),
            "\t\t<NoWrap>true</NoWrap>",
            "\t\t<AlignCenter>true</AlignCenter>",
            "\t\t<AlignRight>false</AlignRight>",
            "\t\t<FontShadow>true</FontShadow>",
            "\t</Label>",
        ]
    for i in range(w.rows):
        out += [
            f'\t<Label item="{p}_Buff{i}_Label">',
            f"\t\t<ScreenID>{sp}{i}Label</ScreenID>",
            f"\t\t<EQType>{w.name_eqtype + i}</EQType>",
            f"\t\t<Font>{d.name_font}</Font>",
            "\t\t<RelativePosition>true</RelativePosition>",
            f"\t\t<Size>{NL}\t\t\t<CX>{name_width}</CX>{NL}\t\t\t<CY>{d.name_height}</CY>{NL}\t\t</Size>",
            "\t\t<Text></Text>",
            *_color("TextColor", d.name_color, "\t\t"),
            "\t\t<NoWrap>true</NoWrap>",
            "\t\t<AlignCenter>false</AlignCenter>",
            f"\t\t<AlignRight>{_bool(not left)}</AlignRight>",
            "\t\t<FontShadow>true</FontShadow>",
            "\t</Label>",
        ]
    out += [
        f'\t<Button item="{p}_Player_Buff_Template">',
        "\t\t<ScreenID>Player_Buff_Template</ScreenID>",
        "\t\t<RelativePosition>true</RelativePosition>",
        f"\t\t<Font>{d.timer_font}</Font>",
        # Exactly icon-sized: a wider button shows its background beside the icon.
        f"\t\t<Size>{NL}\t\t\t<CX>{d.icon}</CX>{NL}\t\t\t<CY>{d.icon}</CY>{NL}\t\t</Size>",
        # The button's text is the time left, drawn on the icon. (SIDL order: before Template.)
        f"\t\t<TextAlignCenter>{_bool(d.timer_align == 'center')}</TextAlignCenter>",
        f"\t\t<TextAlignRight>{_bool(d.timer_align == 'right')}</TextAlignRight>",
        "\t\t<Template>BDT_PlayerBuff</Template>",
        f"\t\t<DecalOffset>{NL}\t\t\t<X>0</X>{NL}\t\t\t<Y>0</Y>{NL}\t\t</DecalOffset>",
        f"\t\t<DecalSize>{NL}\t\t\t<CX>{d.icon}</CX>{NL}\t\t\t<CY>{d.icon}</CY>{NL}\t\t</DecalSize>",
        "\t</Button>",
    ]
    number_offsets = (
        {"Top": (d.icon - d.number_height) // 2, "Left": number_from_side, "Right": number_from_side + d.number_width}
        if left
        else {"Top": (d.icon - d.number_height) // 2, "Left": 0, "Right": number_from_side}
    )
    out += _tile(f"{p}_Number", None, number_offsets, left, d.pitch - d.number_height, 0, left, False,
                 [f"{p}_Buff{i}_Number" for i in range(w.rows)])
    name_offsets = (
        {"Top": (d.icon - d.name_height) // 2, "Left": text_from_side, "Right": 2}
        if left
        else {"Top": (d.icon - d.name_height) // 2, "Left": 2, "Right": text_from_side}
    )
    out += _tile(f"{p}_Label", None, name_offsets, False, d.pitch - d.name_height, 0, left, False,
                 [f"{p}_Buff{i}_Label" for i in range(w.rows)])
    out += _tile(f"{p}_Buttons", "Buff_Buttons", {"Top": 0, "Left": 0, "Right": 0, "Bottom": 0}, False,
                 d.row_gap, 2, left, True, [f"{p}_Player_Buff_Template"])

    height = w.rows * d.pitch + 26  # title bar and a little room below the last row
    x, y = w.location
    # "No numbering" keeps the number column with empty labels, as Daybreak does.
    tiles = [
        f"TileLayoutBox:{p}_Number",
        f"TileLayoutBox:{p}_Label",
        f"TileLayoutBox:{p}_Buttons",
    ]
    out += [
        f'\t<Screen item="{w.name}">',
        f"\t\t<Text>{w.title}</Text>",
        "\t\t<RelativePosition>false</RelativePosition>",
        f"\t\t<MenuName>{v.menu} - Static List, {w.names}, {v.numbering.capitalize()} Numbering</MenuName>",
        "\t\t<ClickThroughEmptyBuffs>true</ClickThroughEmptyBuffs>",
        f"\t\t<Location>{NL}\t\t\t<X>{x}</X>{NL}\t\t\t<Y>{y}</Y>{NL}\t\t</Location>",
        f"\t\t<Size>{NL}\t\t\t<CX>{d.width}</CX>{NL}\t\t\t<CY>{height}</CY>{NL}\t\t</Size>",
        "\t\t<KeepOnScreen>true</KeepOnScreen>",
        f"\t\t<KeepOnScreenOffset>{NL}\t\t\t<X>0</X>{NL}\t\t\t<Y>0</Y>{NL}\t\t</KeepOnScreenOffset>",
        "\t\t<Style_VScroll>false</Style_VScroll>",
        "\t\t<Style_HScroll>false</Style_HScroll>",
        "\t\t<Style_Transparent>true</Style_Transparent>",
        "\t\t<DrawTemplate>WDT_Rounded</DrawTemplate>",
        "\t\t<Style_Titlebar>true</Style_Titlebar>",
        "\t\t<Style_Closebox>true</Style_Closebox>",
        "\t\t<Style_Minimizebox>true</Style_Minimizebox>",
        "\t\t<Style_Border>false</Style_Border>",
        "\t\t<Style_Sizable>false</Style_Sizable>",
        "\t\t<Escapable>false</Escapable>",
        *[f"\t\t<Pieces>{t}</Pieces>" for t in tiles],
        "\t</Screen>",
        "</XML>",
    ]
    return NL.join(out) + NL


_DEFAULT_LINE = r"(?m)^({key}=)\d+(\r?)$"


def set_default_variant(ini_text: str, windows: tuple[Window, ...], number: int) -> str:
    """Point new characters at ``number`` for each window, in a Resolution Profile's [default] section."""
    head, sep, rest = ini_text.partition("[default]")
    if not sep:
        return ini_text
    end = re.search(r"(?m)^\[", rest)
    section, tail = (rest[: end.start()], rest[end.start():]) if end else (rest, "")
    for w in windows:
        section = re.sub(_DEFAULT_LINE.format(key=re.escape(w.name)), rf"\g<1>{number}\g<2>", section)
    return head + sep + section + tail


# --- resizable Variants: Daybreak's files, enlarged in place --------------------

def _el(text: str, item: str, fn) -> str:
    m = re.search(rf'<(\w+) item\s*=\s*"{re.escape(item)}">.*?</\1>', text, re.S)
    if not m:
        raise SystemExit(f"buffs.toml: Daybreak's resizable buff window has no {item}; review it.")
    return text[: m.start()] + fn(m.group(0)) + text[m.end():]


def _pair(body: str, tag: str, a: str, b: str, x: int, y: int) -> str:
    new, n = re.subn(rf"(<{tag}>\s*<{a}>)\s*-?\d+\s*(</{a}>\s*<{b}>)\s*-?\d+\s*(</{b}>)", rf"\g<1>{x}\g<2>{y}\g<3>", body, count=1)
    if not n:
        raise SystemExit(f"buffs.toml: a resizable buff element has no <{tag}>")
    return new


def _tag(body: str, tag: str, value: int) -> str:
    new, n = re.subn(rf"(<{tag}>)\s*-?\d+\s*(</{tag}>)", rf"\g<1>{value}\g<2>", body, count=1)
    if not n:
        raise SystemExit(f"buffs.toml: a resizable buff element has no <{tag}>")
    return new


def enlarge_resizable(text: str, d: Design, w: Window) -> str:
    """Daybreak's resizable list: three column-first tile boxes (numbers, names, icons)
    side by side, each column ``W`` wide. Every size grows to our icon, row and fonts.
    """
    p, s, h, col = w.prefix, d.icon, d.pitch, d.resizable_column
    button = s + 4                     # Daybreak: a 23px icon in a 27px button
    name_at = s + 2                    # names start just past the icon (Daybreak: 25)
    right = "<AnchorToLeft>false</AnchorToLeft>" in re.search(
        rf'<TileLayoutBox item\s*=\s*"{p}_Buttons">.*?</TileLayoutBox>', text, re.S).group(0)
    name_y = (h - d.name_height) // 2
    num_x, num_y = max(s // 2 - 5, 0), (h - d.number_height) // 2

    text = _el(text, f"{p}_Player_Buff_Template", lambda b: _tag(_pair(_pair(
        b, "Size", "CX", "CY", button, h), "DecalSize", "CX", "CY", s, s), "Font", d.timer_font))
    text = _el(text, f"{p}_Buttons", lambda b: _tag(b, "SecondarySpacing", col - button))
    text = _el(text, f"{p}_Label", lambda b: _tag(_tag(
        b, "RightAnchorOffset" if right else "LeftAnchorOffset", name_at), "SecondarySpacing", name_at))
    for i in range(w.rows):
        text = _el(text, f"{p}_Buff{i}_LabelScreen", lambda b: _pair(b, "Size", "CX", "CY", col - name_at, h))
        text = _el(text, f"{p}_Buff{i}_Label", lambda b: _tag(_pair(_pair(
            b, "Location", "X", "Y", 0 if right else 5, name_y), "Size", "CX", "CY", col - name_at - 5, d.name_height),
            "Font", d.name_font))
        text = _el(text, f"{p}_Buff{i}_NumberScreen", lambda b: _pair(b, "Size", "CX", "CY", col, h))
        text = _el(text, f"{p}_Buff{i}_Number", lambda b: _tag(_pair(_pair(
            b, "Location", "X", "Y", 0 if right else num_x, num_y), "Size", "CX", "CY", col - num_x, h - num_y),
            "Font", d.number_font))
    return _el(text, w.name, lambda b: _tag(b, "MinHSize", col + 10))


def generate(skin: Path, tokens: Tokens, out_dir: Path) -> list[str]:
    path = skin / SPEC
    if not path.exists():
        return []
    spec = load(path, tokens)
    written = []
    for w in spec.windows:
        for v in spec.variants:
            name = w.file.format(n=v.file_suffix())
            (out_dir / name).write_bytes(render(spec, w, v).encode("ascii"))
            written.append(name)
    for w in spec.windows:
        for n in spec.design.resizable:
            path = out_dir / w.file.format(n="" if n == 0 else n)
            path.write_bytes(enlarge_resizable(path.read_bytes().decode("latin-1"), spec.design, w).encode("latin-1"))
    for ini in out_dir.glob("default*.ini"):
        text = ini.read_bytes().decode("latin-1")
        new = set_default_variant(text, spec.windows, spec.default_variant)
        if new != text:
            ini.write_bytes(new.encode("latin-1"))
    return written


def files(skin: Path) -> list[str]:
    """The Variant files the generator writes, without needing tokens."""
    path = skin / SPEC
    if not path.exists():
        return []
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return [
        w["file"].format(n="" if int(n) == 0 else n) for w in data["window"].values() for n in data["variants"]
    ]
