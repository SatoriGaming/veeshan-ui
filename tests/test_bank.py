import re
from pathlib import Path

from veeshan import shapes
from veeshan.tokens import Tokens

SKIN = Path(__file__).resolve().parents[1] / "skin"
TOKENS = Tokens.load(SKIN / "tokens.toml")
BANKS = [("bank", "BIGB", 24), ("bank_small", "BW", 16)]


def _bank(name):
    shape = next(s for s in shapes.shapes(SKIN) if s.name == name)
    return shape.design, shapes.render(SKIN, shape, TOKENS, 0)


def _element(xml, item):
    return re.search(rf'<(\w+) item="{re.escape(item)}">.*?</\1>', xml, re.S).group(0)


def _pieces(xml, item):
    return re.findall(r"<Pieces>(?:\w+:)?([^<]+)</Pieces>", _element(xml, item))


def test_bag_slots_are_pieces_of_the_window_itself():
    """Bag contents in the window, on a Page or in a sub-Screen, never showed in game; only bag slots remain."""
    for name, p, bags in BANKS:
        d, xml = _bank(name)
        window = _pieces(xml, d["window"])
        assert "<Pieces>Screen:" not in xml and "<TileLayoutBox" not in xml and "<Page" not in xml
        for b in range(bags):
            assert f"{p}_BankSlot{b}" in window
            assert f"<EQType>inventory/Bank {b}</EQType>" in xml
        assert f"inventory/Bank {bags}<" not in xml and "inventory/Bank 0/" not in xml
        for b in range(d["shared_slots"]):
            assert f"{p}_SharedBankSlot{b}" in window


def test_everything_fits_the_fixed_size_window():
    for name, p, _ in BANKS:
        d, xml = _bank(name)
        screen = _element(xml, d["window"])
        assert "<Style_Sizable>false</Style_Sizable>" in screen
        width, height = shapes.window_size(xml, d["window"])
        inner_w = width - 2 * d["frame"]
        inner_h = height - 2 * d["frame"] - d["title"]
        rights = [int(r) for r in re.findall(r"<RightAnchorOffset>(\d+)</RightAnchorOffset>", xml)]
        bottoms = [int(b) for b in re.findall(r"<BottomAnchorOffset>(\d+)</BottomAnchorOffset>", xml)]
        slots = [(int(x) + int(w), int(y) + int(h)) for x, y, w, h in re.findall(
            r"<InvSlot item=.*?<X>(\d+)</X>\s*<Y>(\d+)</Y>.*?<CX>(\d+)</CX>\s*<CY>(\d+)</CY>", xml, re.S)]
        assert max(rights + [r for r, _ in slots]) <= inner_w - d["pad"], name
        assert max(bottoms + [b for _, b in slots]) <= inner_h - d["pad"], name
        assert max(rights) + d["side_gap"] <= min(
            int(x) for x, w in re.findall(r"<InvSlot item=.*?<X>(\d+)</X>.*?<CX>(\d+)</CX>", xml, re.S) if w != "0"), name
