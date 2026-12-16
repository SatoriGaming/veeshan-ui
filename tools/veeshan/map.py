"""Map window: a one-click light/dark background, added to Daybreak's own files (see skin/windows/map.toml)."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from PIL import Image, ImageDraw

from .controls import draw_button
from .inventory import _block, _edit, setting
from .tokens import RGB, Tokens

TEXTURE = "veeshan_map_switch.tga"
SHEET = (128, 64)
BACKGROUNDS = {"light": "A_MapPieceLightSolid", "dark": "A_MapPieceDarkSolid"}
LABELS = ("MRA_ZoneLabel", "MRA_LocXLabel", "MRA_LocXCoords", "MRA_LocYLabel",
          "MRA_LocYCoords", "MRA_LocZLabel", "MRA_LocZCoords")
ICONS = ("light", "light_hover", "dark", "dark_hover")  # left to right in the texture


def _shift(text: str, item: str, tag: str, by: int) -> str:
    m = re.search(rf"<{tag}>(-?\d+)</{tag}>", _block(text, item).group(0))
    if not m:
        raise SystemExit(f"map.toml: {item} has no <{tag}>")
    return setting(text, item, tag, str(int(m.group(1)) + by))


def draw_icon(size: int, moon: bool, color: RGB) -> Image.Image:
    """A crescent moon or a rayed sun, drawn large and scaled down."""
    k = 8
    n = size * k
    mask = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(mask)
    if moon:
        d.ellipse((n * .12, n * .12, n * .88, n * .88), fill=255)
        d.ellipse((n * .36, n * .02, n * 1.02, n * .68), fill=0)
    else:
        for i in range(4):  # four bars through the centre: eight rays
            ray = Image.new("L", (n, n), 0)
            ImageDraw.Draw(ray).rectangle((n * .455, n * .03, n * .545, n * .97), fill=255)
            mask.paste(255, (0, 0), ray.rotate(45 * i))
        d.ellipse((n * .22, n * .22, n * .78, n * .78), fill=0)
        d.ellipse((n * .29, n * .29, n * .71, n * .71), fill=255)
    out = Image.new("RGBA", (size, size), (*color, 255))
    out.putalpha(mask.resize((size, size), Image.LANCZOS))
    return out


def _layouts(spec: dict) -> list[dict]:
    return [v for k, v in spec.items() if k != "button"]


def draw_cell(b: dict, layout: dict, name: str, tokens: Tokens) -> Image.Image:
    """One framed button with its moon or sun, on the bar's color."""
    hover = name.endswith("_hover")
    margin = layout.get("margin")
    cell = Image.new("RGBA", tuple(layout["cell"]), (*tokens.color(margin), 255) if margin else (0, 0, 0, 0))
    x, y, w, h = layout["face"]
    look = {k: tokens.color(v) for k, v in b["hover" if hover else "normal"].items()}
    cell.paste(draw_button(w, h, look), (x, y))
    n = layout["icon_size"]
    icon = draw_icon(n, name.startswith("light"), tokens.color(b["icon_hover" if hover else "icon"]))
    cell.alpha_composite(icon, (x + (w - n) // 2, y + (h - n) // 2))
    return cell


def draw_sheet(spec: dict, tokens: Tokens) -> Image.Image:
    sheet = Image.new("RGBA", SHEET, (0, 0, 0, 0))
    for layout in _layouts(spec):
        for i, name in enumerate(ICONS):
            sheet.paste(draw_cell(spec["button"], layout, name, tokens), (i * layout["cell"][0], layout["sheet_y"]))
    return sheet


def _art(layout: dict) -> list[str]:
    w, h = layout["cell"]
    out = [f'<TextureInfo item="{TEXTURE}">',
           f"\t<Size><CX>{SHEET[0]}</CX><CY>{SHEET[1]}</CY></Size>", "</TextureInfo>"]
    for i, name in enumerate(ICONS):
        out += [f'<Ui2DAnimation item="A_VeeshanMap_{name}">', "\t<Cycle>false</Cycle>", "\t<Frames>",
                f"\t\t<Texture>{TEXTURE}</Texture>",
                f"\t\t<Location><X>{i * w}</X><Y>{layout['sheet_y']}</Y></Location>",
                f"\t\t<Size><CX>{w}</CX><CY>{h}</CY></Size>",
                "\t\t<Hotspot><X>0</X><Y>0</Y></Hotspot>", "\t</Frames>", "</Ui2DAnimation>"]
    return out


def _button(b: dict, layout: dict, start: str) -> list[str]:
    other = "dark" if start == "light" else "light"
    left, top, right, bottom = layout["box"]
    x, y = layout["cell_at"]
    template = []
    for state, bg, hover in (("Normal", start, ""), ("Pressed", other, ""), ("Flyby", start, "_hover"),
                             ("PressedFlyby", other, "_hover"), ("Disabled", start, "")):
        template.append((f"<{state}>{BACKGROUNDS[bg]}</{state}>",
                         f"<{state}Decal>A_VeeshanMap_{bg}{hover}</{state}Decal>"))
    return [
        f'<Button item="{b["item"]}">',
        f"\t<ScreenID>{b['item']}</ScreenID>",
        "\t<RelativePosition>true</RelativePosition>",
        "\t<AutoStretch>true</AutoStretch>",
        "\t<LeftAnchorToLeft>true</LeftAnchorToLeft>",
        "\t<TopAnchorToTop>true</TopAnchorToTop>",
        "\t<RightAnchorToLeft>false</RightAnchorToLeft>",
        "\t<BottomAnchorToTop>false</BottomAnchorToTop>",
        f"\t<LeftAnchorOffset>{left}</LeftAnchorOffset>",
        f"\t<TopAnchorOffset>{top}</TopAnchorOffset>",
        f"\t<RightAnchorOffset>{right}</RightAnchorOffset>",
        f"\t<BottomAnchorOffset>{bottom}</BottomAnchorOffset>",
        "\t<Style_Transparent>false</Style_Transparent>",
        "\t<Style_Checkbox>true</Style_Checkbox>",
        f"\t<TooltipReference>{b['tooltip']}</TooltipReference>",
        "\t<ButtonDrawTemplate>",
        *[f"\t\t{t[0]}" for t in template],
        *[f"\t\t{t[1]}" for t in template],
        "\t</ButtonDrawTemplate>",
        f"\t<DecalOffset><X>{x}</X><Y>{y}</Y></DecalOffset>",
        f"\t<DecalSize><CX>{layout['cell'][0]}</CX><CY>{layout['cell'][1]}</CY></DecalSize>",
        "</Button>",
    ]


def _label(body: str, color: RGB) -> str:
    new, n = re.subn(
        r"<TextColor>.*?</TextColor>",
        "<TextColor>\r\n\t\t\t<R>%d</R>\r\n\t\t\t<G>%d</G>\r\n\t\t\t<B>%d</B>\r\n\t\t</TextColor>"
        "\r\n\t\t<FontShadow>true</FontShadow>" % tuple(color), body, count=1, flags=re.S)
    if not n:
        raise SystemExit("map.toml: a map label has no <TextColor>; review the window.")
    return new


def rearrange(text: str, spec: dict, layout: dict, start: str, text_color: RGB) -> str:
    b = spec["button"]
    if f"<Animation>{BACKGROUNDS[start]}</Animation>" not in text:
        raise SystemExit(f"map.toml: the {start} layout no longer uses {BACKGROUNDS[start]}; review the window.")
    if gap := layout.get("gap"):
        text = _shift(text, "MVW_MapTopBar", "LeftAnchorOffset", gap)
        text = _shift(text, "MVW_SearchBox", "RightAnchorOffset", -gap)
        for item in ("MVW_SearchButton", "MVW_SearchClearButton"):
            text = _shift(text, item, "LeftAnchorOffset", -gap)
            text = _shift(text, item, "RightAnchorOffset", -gap)
    if strip := layout.get("strip"):
        text = setting(text, "MVW_MapRenderArea", "TopAnchorOffset", str(strip))
    for item in LABELS:
        text = _edit(text, item, lambda body: _label(body, text_color))

    # First among the window's pieces, so the map area and the bars sit on top of it.
    def first_piece(body: str) -> str:
        return re.sub(r"(<Pieces>MVW_Subwindows</Pieces>)", rf"\1\r\n\t\t<Pieces>{b['item']}</Pieces>", body, count=1)
    new = _edit(text, "MapViewWnd", first_piece)
    if new == text:
        raise SystemExit("map.toml: MapViewWnd no longer starts with MVW_Subwindows; review the window.")
    at = new.index('<Screen item="MapViewWnd">')
    added = "".join(f"{line}\r\n\t" for line in _art(layout) + _button(b, layout, start))
    return new[:at] + added + new[at:]


def apply_map(spec_path: Path, out_dir: Path, tokens: Tokens) -> list[str]:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    color = tokens.color(spec["button"]["text"])
    done = []
    for layout in _layouts(spec):
        for start in ("light", "dark"):
            path = out_dir / layout[start]
            text = path.read_bytes().decode("latin-1")
            path.write_bytes(rearrange(text, spec, layout, start, color).encode("latin-1"))
            done.append(path.name)
    draw_sheet(spec, tokens).save(out_dir / TEXTURE, format="TGA")
    return done
