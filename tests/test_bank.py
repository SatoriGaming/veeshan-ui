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


def test_bags_sit_in_a_bag_area_that_is_a_piece_of_the_window():
    """InvSlots in a Screen inside a TileLayoutBox, or in a TileLayoutBox inside another, never showed in game."""
    for name, p, bags in BANKS:
        d, xml = _bank(name)
        assert f"<Pieces>TabBox:{p}_BagArea</Pieces>" in _element(xml, d["window"])
        assert f"<Pages>Page:{p}_BagPage</Pages>" in _element(xml, f"{p}_BagArea")
        assert "<Pieces>Screen:" not in xml
        window = _pieces(xml, f"{p}_BagPage")
        for b in range(bags):
            assert f"{p}_BankSlot{b}" in window and f"{p}_Bag{b}" in window
            assert _pieces(xml, f"{p}_Bag{b}") == [f"{p}_Bag{b}_Slot{s}" for s in range(60)]
            assert f"<EQType>inventory/Bank {b}/59</EQType>" in xml
        assert f"inventory/Bank {bags}/" not in xml
        boxes = re.findall(r'<TileLayoutBox item="([^"]+)">', xml)
        for box in boxes:
            assert not any(piece in boxes for piece in _pieces(xml, box)), box


def test_everything_fits_the_full_width_and_a_narrower_window_scrolls_its_bags():
    """Bags can't reflow, so a bank dragged smaller scrolls its Bag Area; the controls stay put."""
    for name, p, _ in BANKS:
        d, xml = _bank(name)
        screen = _element(xml, d["window"])
        width = shapes.window_size(xml, d["window"])[0]
        assert f"<MaxHSize>{width}</MaxHSize>" in screen
        assert int(re.search(r"<MinHSize>(\d+)</MinHSize>", screen).group(1)) < width
        area = _element(xml, f"{p}_BagPage")
        for axis in "HV":
            assert f"<Style_{axis}Scroll>true</Style_{axis}Scroll>" in area, name
            assert f"<Style_{axis}Scroll>" not in screen, name
        inner = width - 2 * d["frame"]
        area_x = int(re.search(r"<LeftAnchorOffset>(\d+)</LeftAnchorOffset>", _element(xml, f"{p}_BagArea")).group(1))
        rights = [int(r) for r in re.findall(r"<RightAnchorOffset>(\d+)</RightAnchorOffset>", xml)]
        assert max(rights) <= area_x, name  # the controls stay clear of the Bag Area
        boxes = [int(x) + int(w) for x, w in re.findall(
            r'<TileLayoutBox item=.*?<X>(\d+)</X>.*?<CX>(\d+)</CX>', xml, re.S)]
        assert area_x + max(boxes) + d["scrollbar"] <= inner, name


def test_a_sizable_bank_sets_both_maximums():
    """Daybreak always sets MaxHSize and MaxVSize together; with only MaxHSize the bank vanished on resize."""
    for name, _, _ in BANKS:
        d, xml = _bank(name)
        screen = _element(xml, d["window"])
        assert "<MaxHSize>" in screen and "<MaxVSize>" in screen, name


def test_tile_boxes_are_referenced_with_their_type():
    """On a Page, a bare TileLayoutBox name failed to load the skin ("referenced but NEVER declared")."""
    for name, _, _ in BANKS:
        _, xml = _bank(name)
        boxes = re.findall(r'<TileLayoutBox item="([^"]+)">', xml)
        for box in boxes:
            assert f"<Pieces>{box}</Pieces>" not in xml, (name, box)
            assert f"<Pieces>TileLayoutBox:{box}</Pieces>" in xml, (name, box)
