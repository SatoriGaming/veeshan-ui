"""Auction House window: rearrange Daybreak's own file (see skin/windows/auction.toml)."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from PIL import Image

from .inventory import _block, _edit
from .shapes import set_saved_size
from .tokens import RGB, Tokens

WINDOW = "BazaarSearchWnd"
LINE = "VeeshanLine"
_PLACE = re.compile(
    r"\r?\n[ \t]*<(AutoStretch|RelativePosition|(?:Top|Bottom|Left|Right)Anchor(?:ToTop|ToLeft|Offset))>[^<]*</\1>"
)


def _tf(x: bool) -> str:
    return "true" if x else "false"


def anchors(box: list[int]) -> str:
    """Anchor tags for [left, top, right, bottom]; negatives (and a right or bottom of 0) hang from the far edge."""
    left, top, right, bottom = box
    tags = [
        ("RelativePosition", "true"), ("AutoStretch", "true"),
        ("LeftAnchorToLeft", _tf(left >= 0)), ("TopAnchorToTop", _tf(top >= 0)),
        ("RightAnchorToLeft", _tf(right > 0)), ("BottomAnchorToTop", _tf(bottom > 0)),
        ("LeftAnchorOffset", abs(left)), ("TopAnchorOffset", abs(top)),
        ("RightAnchorOffset", abs(right)), ("BottomAnchorOffset", abs(bottom)),
    ]
    return "".join(f"\r\n\t\t<{t}>{v}</{t}>" for t, v in tags)


def _color(rgb: RGB) -> str:
    r, g, b = rgb
    return f"\r\n\t\t<TextColor>\r\n\t\t\t<R>{r}</R>\r\n\t\t\t<G>{g}</G>\r\n\t\t\t<B>{b}</B>\r\n\t\t</TextColor>"


def place(text: str, item: str, box: list[int]) -> str:
    def fn(body: str) -> str:
        new, n = re.subn(r"(<ScreenID>[^<]*</ScreenID>)", lambda m: m.group(1) + anchors(box), _PLACE.sub("", body), count=1)
        if not n:
            raise SystemExit(f"auction.toml: {item} has no <ScreenID>")
        return new
    return _edit(text, item, fn)


def recolor(text: str, item: str, rgb: RGB) -> str:
    def fn(body: str) -> str:
        body = re.sub(r"\r?\n[ \t]*<TextColor>.*?</TextColor>", "", body, flags=re.S)
        return re.sub(r"(<ScreenID>[^<]*</ScreenID>)", lambda m: m.group(1) + _color(rgb), body, count=1)
    return _edit(text, item, fn)


def retext(text: str, item: str, new: str) -> str:
    return _edit(text, item, lambda b: re.sub(r"<Text>[^<]*</Text>", f"<Text>{new}</Text>", b, count=1))


def dropdown(text: str, item: str, height: int) -> str:
    """How far a combobox opens; its list stretches to fit the box, as Daybreak's newer ones do."""
    def fn(body: str) -> str:
        body = re.sub(r"\r?\n[ \t]*<AutoStretchList>[^<]*</AutoStretchList>", "", body)
        new, n = re.subn(
            r"<ListHeight>\d+</ListHeight>",
            f"<ListHeight>{height}</ListHeight>\r\n\t\t<AutoStretchList>true</AutoStretchList>", body, count=1)
        if not n:
            raise SystemExit(f"auction.toml: {item} has no <ListHeight>")
        return new
    return _edit(text, item, fn)


def set_columns(text: str, widths: list[int]) -> str:
    def fn(body: str) -> str:
        found = len(re.findall(r"<Width>\d+</Width>", body))
        if found != len(widths):
            raise SystemExit(f"auction.toml: Daybreak's result list has {found} columns, not {len(widths)}; review them.")
        it = iter(widths)
        return re.sub(r"<Width>\d+</Width>", lambda _: f"<Width>{next(it)}</Width>", body)
    return _edit(text, "BZR_ItemList", fn)


def clip(text: str, item: str, box: list[int], frame: str) -> tuple[str, str]:
    """Put a dropdown inside a bordered box that cuts off its border and its last 12px.

    Its open list then ends at the box's right edge. Returns the box's XML too;
    it must come after the dropdown's and take its place in the window.
    """
    left, top, right, bottom = box

    def fn(body: str) -> str:
        spot = (
            "\r\n\t\t<RelativePosition>true</RelativePosition>"
            "\r\n\t\t<Location>\r\n\t\t\t<X>-1</X>\r\n\t\t\t<Y>-1</Y>\r\n\t\t</Location>"
            f"\r\n\t\t<Size>\r\n\t\t\t<CX>{right - left + 12}</CX>\r\n\t\t\t<CY>{bottom - top}</CY>\r\n\t\t</Size>"
        )
        return re.sub(r"(<ScreenID>[^<]*</ScreenID>)", lambda m: m.group(1) + spot, _PLACE.sub("", body), count=1)

    screen = (
        f'\t<Screen item="{item}_Box">\r\n\t\t<ScreenID>{item}_Box</ScreenID>{anchors(box)}'
        f"\r\n\t\t<DrawTemplate>{frame}</DrawTemplate>\r\n\t\t<Style_Transparent>false</Style_Transparent>"
        "\r\n\t\t<Style_Titlebar>false</Style_Titlebar>\r\n\t\t<Style_Closebox>false</Style_Closebox>\r\n\t\t<Style_Minimizebox>false</Style_Minimizebox>"
        f"\r\n\t\t<Style_Border>true</Style_Border>\r\n\t\t<Pieces>{item}</Pieces>\r\n\t</Screen>\r\n"
    )
    return _edit(text, item, fn), screen


def head_column(text: str, index: int, words: str) -> str:
    """Put a heading on a result column Daybreak leaves blank."""
    def fn(body: str) -> str:
        col = list(re.finditer(r"<Columns>.*?</Columns>", body, re.S))[index]
        new, n = re.subn(r"<Heading></Heading>", f"<Heading>{words}</Heading>", col.group(0))
        if n != 1:
            raise SystemExit(f"auction.toml: Daybreak's result column {index} is no longer blank; review it.")
        return body[: col.start()] + new + body[col.end():]
    return _edit(text, "BZR_ItemList", fn)


def rearrange(text: str, d: dict, tokens: Tokens) -> str:
    # Every control Daybreak shows must have a place here, or a new one would land on top of ours.
    pieces = re.findall(r"<Pieces>([^<]+)</Pieces>", _block(text, WINDOW).group(0))
    missing = set(pieces) - set(d["boxes"]) - set(d["labels"])
    if missing:
        raise SystemExit(f"auction.toml: no place for {', '.join(sorted(missing))}")

    for item, box in d["boxes"].items():
        text = place(text, item, box)
    for item, (box, words) in d["labels"].items():
        text = recolor(place(text, item, box), item, tokens.color(d["label_color"]))
        if words:
            text = retext(text, item, words)
    text = set_columns(text, d["columns"])
    text, n = re.subn(r"<Header>Header_PlatCoin</Header>", f"<Heading>{d['price_heading']}</Heading>", text)
    if n != 1:
        raise SystemExit("auction.toml: Daybreak's price column no longer has the platinum coin heading; review it.")
    text = head_column(text, 7, d["buy_heading"])
    for item in d["boxes"]:
        combo = item.endswith("Combobox")
        if combo or item.endswith("Input"):
            frame = d["combo_template" if combo else "field_template"]
            text = _edit(text, item, lambda b: re.sub(
                r"<DrawTemplate>[^<]*</DrawTemplate>", f"<DrawTemplate>{frame}</DrawTemplate>", b, count=1))
        if combo:
            button = d["combo_button"] + ("Slim" if item in d["slim"] else "Wide" if item in d["clipped"] else "")
            text = _edit(text, item, lambda b: re.sub(
                r"<Button>[^<]*</Button>", f"<Button>{button}</Button>", b, count=1))
    for item, height in d["list_height"].items():
        text = dropdown(text, item, height)
    for item in d["buttons"]["items"]:
        text = recolor(text, item, tokens.color(d["heading_color"]))
        text = _edit(text, item, lambda b: re.sub(
            r"<Template>[^<]*</Template>", f"<Template>{d['buttons']['template']}</Template>", b, count=1))

    # Our headings and dividers go just before the window itself.
    ours = (
        f'\t<TextureInfo item="{LINE}.tga">\r\n\t\t<Size>\r\n\t\t\t<CX>8</CX>\r\n\t\t\t<CY>8</CY>\r\n\t\t</Size>\r\n\t</TextureInfo>\r\n'
        f'\t<Ui2DAnimation item="A_{LINE}">\r\n\t\t<Cycle>true</Cycle>\r\n\t\t<Frames>\r\n\t\t\t<Texture>{LINE}.tga</Texture>\r\n'
        "\t\t\t<Location>\r\n\t\t\t\t<X>0</X>\r\n\t\t\t\t<Y>0</Y>\r\n\t\t\t</Location>\r\n"
        "\t\t\t<Size>\r\n\t\t\t\t<CX>8</CX>\r\n\t\t\t\t<CY>8</CY>\r\n\t\t\t</Size>\r\n\t\t</Frames>\r\n\t</Ui2DAnimation>\r\n"
    )
    for item, (box, words) in d["headings"].items():
        ours += (
            f'\t<Label item="{item}">\r\n\t\t<ScreenID>{item}</ScreenID>{anchors(box)}{_color(tokens.color(d["heading_color"]))}'
            f"\r\n\t\t<Text>{words}</Text>\r\n\t\t<NoWrap>true</NoWrap>\r\n\t\t<FontShadow>true</FontShadow>\r\n\t</Label>\r\n"
        )
    for item, box in d["lines"].items():
        ours += (
            f'\t<StaticAnimation item="{item}">\r\n\t\t<ScreenID>{item}</ScreenID>{anchors(box)}'
            f"\r\n\t\t<Animation>A_{LINE}</Animation>\r\n\t</StaticAnimation>\r\n"
        )

    for item in d["clipped"]:
        text, box = clip(text, item, d["boxes"][item], d["combo_template"])
        ours += box

    def window(body: str) -> str:
        for (w, h), x, y in ((d["min_size"], "MinHSize", "MinVSize"),):
            body = re.sub(rf"<{x}>\d+<", f"<{x}>{w}<", re.sub(rf"<{y}>\d+<", f"<{y}>{h}<", body))
        w, h = d["size"]
        body = re.sub(r"(<Size>\s*<CX>)\d+(</CX>\s*<CY>)\d+", rf"\g<1>{w}\g<2>{h}", body, count=1)
        extra = "".join(f"\t\t<Pieces>{p}</Pieces>\r\n" for p in [*d["lines"], *d["headings"]])
        i = body.index("<Pieces>")
        i = body.rindex("\n", 0, i) + 1
        for item in d["clipped"]:
            body = body.replace(f"<Pieces>{item}</Pieces>", f"<Pieces>{item}_Box</Pieces>")
        return body[:i] + extra + body[i:]

    text = _edit(text, WINDOW, window)
    i = text.rindex("\n", 0, _block(text, WINDOW).start()) + 1
    return text[:i] + ours + text[i:]


def apply_auction(spec_path: Path, out_dir: Path, tokens: Tokens) -> None:
    d = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    path = out_dir / d["file"]
    path.write_bytes(rearrange(path.read_bytes().decode("latin-1"), d, tokens).encode("latin-1"))
    Image.new("RGB", (8, 8), tokens.color(d["line_color"])).save(out_dir / f"{LINE}.tga", format="TGA")
    for ini in out_dir.glob("default*.ini"):
        text = ini.read_bytes().decode("latin-1")
        ini.write_bytes(set_saved_size(text, WINDOW, tuple(d["size"])).encode("latin-1"))
