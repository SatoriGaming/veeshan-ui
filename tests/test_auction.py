import re
import tomllib
import xml.dom.minidom
from pathlib import Path

import pytest

from veeshan.auction import anchors, rearrange
from veeshan.tokens import Tokens

ROOT = Path(__file__).resolve().parents[1]
D = tomllib.loads((ROOT / "skin/windows/auction.toml").read_text(encoding="utf-8"))
TOKENS = Tokens.load(ROOT / "skin/tokens.toml")
BASE = (ROOT / "reference/default_modern" / D["file"]).read_bytes().decode("latin-1").replace("\r\n", "\n").replace("\n", "\r\n")
BOXES = {**D["boxes"], **{k: v[0] for k, v in {**D["labels"], **D["headings"]}.items()}}


def _rect(box, w, h):
    l, t, r, b = box
    return (l if l >= 0 else w + l, t if t >= 0 else h + t, r if r > 0 else w + r, b if b > 0 else h + b)


@pytest.mark.parametrize("size", [D["size"], D["min_size"]])
def test_nothing_overlaps_or_is_squashed(size):
    w, h = size[0] - 14, size[1] - 36  # inside the frame and title bar, at worst
    rects = {k: _rect(b, w, h) for k, b in BOXES.items() if k != "BZR_BuyButton"}
    for k, (l, t, r, b) in rects.items():
        assert 0 <= l < r <= w and 0 <= t < b <= h, (k, rects[k])
    names = list(rects)
    for i, a in enumerate(names):
        for c in names[i + 1:]:
            (l1, t1, r1, b1), (l2, t2, r2, b2) = rects[a], rects[c]
            assert r1 <= l2 or r2 <= l1 or b1 <= t2 or b2 <= t1, (a, c)


def test_every_control_and_tooltip_survives():
    out = rearrange(BASE, D, TOKENS)
    xml.dom.minidom.parseString(out.encode("latin-1"))
    pieces = lambda t: set(re.findall(r"<Pieces>([^<]+)<", t))
    assert pieces(out) == pieces(BASE) | set(D["headings"]) | set(D["lines"]) | {f"{c}_Box" for c in D["clipped"]}
    assert re.findall(r"<TooltipReference>[^<]*<", out) == re.findall(r"<TooltipReference>[^<]*<", BASE)
    for p in pieces(out):
        assert out.count(f'item="{p}"') == 1, p


def test_result_columns_fit_the_list():
    w = D["size"][0] - 14
    l, _, r, _ = _rect(D["boxes"]["BZR_ItemList"], w, 500)
    assert sum(D["columns"]) + 16 <= r - l  # and the scroll bar


def test_a_control_daybreak_adds_stops_the_build():
    with pytest.raises(SystemExit, match="BZR_New"):
        rearrange(BASE.replace("<Pieces>BZR_BuyButton<", "<Pieces>BZR_New</Pieces>\r\n<Pieces>BZR_BuyButton<"), D, TOKENS)


def test_negative_numbers_hang_from_the_far_edge():
    a = anchors([-78, 8, -10, 32])
    assert "<LeftAnchorToLeft>false<" in a and "<RightAnchorToLeft>false<" in a and "<LeftAnchorOffset>78<" in a
    assert "<BottomAnchorToTop>false<" in anchors([183, 42, 184, 0])


def test_every_dropdown_stretches_and_every_box_has_padding():
    out = rearrange(BASE, D, TOKENS)
    combos = re.findall(r"<Combobox item=.*?</Combobox>", out, re.S)
    edits = re.findall(r"<Editbox item=.*?</Editbox>", out, re.S)
    assert len(combos) == len(D["list_height"])
    assert all(c.count("<AutoStretchList>true<") == 1 for c in combos)
    assert all(f"<DrawTemplate>{D['field_template']}<" in x for x in edits)
    assert all(f"<DrawTemplate>{D['combo_template']}<" in x and f"<Button>{D['combo_button']}" in x for x in combos)


def test_price_and_buy_have_a_word_for_its_heading_and_columns_keep_their_order():
    out = rearrange(BASE, D, TOKENS)
    cols = re.findall(r"<Columns>.*?</Columns>", re.search(r'<Listbox item="BZR_ItemList">.*?</Listbox>', out, re.S).group(0), re.S)
    heads = [re.search(r"<Heading>([^<]*)<", c).group(1) for c in cols]
    assert heads == ["", "Item Name", "Exalt", "Qty", "Price", "", "Seller", D["buy_heading"], "Stat"]


def test_the_buy_button_fills_its_column():
    width = D["columns"][7]
    assert width - 8 <= D["boxes"]["BZR_BuyButton"][2] <= width
