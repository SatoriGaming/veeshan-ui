import re
import tomllib
from pathlib import Path

import pytest

from veeshan.map import BACKGROUNDS, LABELS, _block, draw_sheet, rearrange
from veeshan.tokens import Tokens

ROOT = Path(__file__).parent.parent
SPEC = tomllib.loads((ROOT / "skin/windows/map.toml").read_text(encoding="utf-8"))
CASES = [(name, start) for name in ("default", "compact", "minimal") for start in ("light", "dark")]


def _num(text, item, tag):
    return int(re.search(rf"<{tag}>(-?\d+)<", _block(text, item).group(0)).group(1))


@pytest.mark.parametrize("name,start", CASES)
def test_switch_sits_under_the_map_and_keeps_a_clickable_corner(name, start):
    layout = SPEC[name]
    before = (ROOT / "reference/default_modern" / layout[start]).read_bytes().decode("latin-1")
    text = rearrange(before, SPEC, layout, start, (255, 255, 255))
    other = "dark" if start == "light" else "light"

    button = _block(text, SPEC["button"]["item"]).group(0)
    assert f"<Normal>{BACKGROUNDS[start]}</Normal>" in button
    assert f"<Pressed>{BACKGROUNDS[other]}</Pressed>" in button

    pieces = re.findall(r"<Pieces>(?:\w+:)?(\w+)</Pieces>", _block(text, "MapViewWnd").group(0))
    old = re.findall(r"<Pieces>(?:\w+:)?(\w+)</Pieces>", _block(before, "MapViewWnd").group(0))
    assert [p for p in pieces if p != SPEC["button"]["item"]] == old
    assert pieces.index(SPEC["button"]["item"]) < pieces.index("MVW_MapRenderArea")

    # The whole button is clear of everything drawn over the switch.
    left, top = layout["box"][0] + layout["cell_at"][0], layout["box"][1] + layout["cell_at"][1]
    right, bottom = left + layout["cell"][0], top + layout["cell"][1]
    assert bottom <= _num(text, "MVW_MapRenderArea", "TopAnchorOffset")
    if name == "default":
        assert right <= _num(text, "MVW_MapTopBar", "LeftAnchorOffset")
    if name == "compact":
        assert left >= _num(text, "MVW_MapToolBar", "RightAnchorOffset")
    if name == "minimal":
        assert left >= _num(text, "MapDragBox", "RightAnchorOffset")

    for item in LABELS:
        assert "<FontShadow>true</FontShadow>" in _block(text, item).group(0)


def test_icons_fit_the_texture():
    sheet = draw_sheet(SPEC, Tokens.load(ROOT / "skin/tokens.toml"))
    rows = set()
    for name in ("default", "compact", "minimal"):
        w, h = SPEC[name]["cell"]
        assert w * 4 <= sheet.width and SPEC[name]["sheet_y"] + h <= sheet.height
        rows.add((SPEC[name]["sheet_y"], h))
    (y0, h0), (y1, _) = sorted(rows)
    assert y0 + h0 <= y1
