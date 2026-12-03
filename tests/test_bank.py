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


def _width(xml, item):
    return int(re.search(r"<CX>(\d+)</CX>", _element(xml, item)).group(1))


def _pieces(xml, item):
    return re.findall(r"<Pieces>(?:\w+:)?([^<]+)</Pieces>", _element(xml, item))


def test_bag_slots_and_contents_are_pieces_of_the_window_itself():
    """InvSlots nested in a sub-Screen, or in a TileLayoutBox inside another, never showed in game."""
    for name, p, bags in BANKS:
        d, xml = _bank(name)
        window = _pieces(xml, d["window"])
        assert "<Pieces>Screen:" not in xml
        for b in range(bags):
            assert f"{p}_BankSlot{b}" in window and f"{p}_Bag{b}" in window
            assert _pieces(xml, f"{p}_Bag{b}") == [f"{p}_Bag{b}_Slot{s}" for s in range(60)]
            assert f"<EQType>inventory/Bank {b}/59</EQType>" in xml
        assert f"inventory/Bank {bags}/" not in xml
        boxes = re.findall(r'<TileLayoutBox item="([^"]+)">', xml)
        for box in boxes:
            assert not any(piece in boxes for piece in _pieces(xml, box)), box


def test_everything_fits_the_full_width_and_a_narrower_window_scrolls():
    """Bags can't reflow, so a bank dragged narrower or shorter scrolls to what it hides."""
    for name, p, _ in BANKS:
        d, xml = _bank(name)
        screen = _element(xml, d["window"])
        width = shapes.window_size(xml, d["window"])[0]
        assert f"<MaxHSize>{width}</MaxHSize>" in screen
        assert int(re.search(r"<MinHSize>(\d+)</MinHSize>", screen).group(1)) < width
        for axis in "HV":
            assert f"<Style_{axis}Scroll>true</Style_{axis}Scroll>" in screen, name
        inner = width - 2 * d["frame"]
        rights = [int(r) for r in re.findall(r"<RightAnchorOffset>(\d+)</RightAnchorOffset>", xml)]
        boxes = [int(x) + int(w) for x, w in re.findall(
            r'<TileLayoutBox item=.*?<X>(\d+)</X>.*?<CX>(\d+)</CX>', xml, re.S)]
        assert max(rights + boxes) <= inner, name


def test_a_sizable_bank_sets_both_maximums():
    """Daybreak always sets MaxHSize and MaxVSize together; with only MaxHSize the bank vanished on resize."""
    for name, _, _ in BANKS:
        d, xml = _bank(name)
        screen = _element(xml, d["window"])
        assert "<MaxHSize>" in screen and "<MaxVSize>" in screen, name
