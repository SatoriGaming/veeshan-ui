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


def test_each_bag_is_a_tile_box_of_its_slot_and_contents():
    """No sub-Screens: InvSlots inside a nested Screen never showed in game."""
    for name, p, bags in BANKS:
        _, xml = _bank(name)
        assert _pieces(xml, f"{p}_Bags")[:bags] == [f"{p}_Bag{b}" for b in range(bags)]
        assert "<Pieces>Screen:" not in xml
        for b in range(bags):
            pieces = _pieces(xml, f"{p}_Bag{b}")
            assert pieces[:3] == [f"{p}_Bag{b}_PadL", f"{p}_BankSlot{b}", f"{p}_Bag{b}_PadR"]
            assert pieces[3:] == [f"{p}_Bag{b}_Slot{s}" for s in range(60)]
            first_line = sum(_width(xml, i) for i in pieces[:3])
            assert first_line == _width(xml, f"{p}_Bag{b}")  # the contents start on the next line
            assert f"<EQType>inventory/Bank {b}/59</EQType>" in xml
        assert f"inventory/Bank {bags}/" not in xml


def test_the_default_width_shows_every_bag_in_one_row():
    for name, p, _ in BANKS:
        d, xml = _bank(name)
        cells = _pieces(xml, f"{p}_Bags")
        row = sum(_width(xml, c) for c in cells) + (len(cells) - 1) * d["bag_gap"]
        width = shapes.window_size(xml, d["window"])[0]
        assert row + d["scrollbar"] <= width - 2 * d["frame"] - 2 * d["pad"], name


def test_at_the_narrowest_both_top_rows_fit():
    for name, _, _ in BANKS:
        d, xml = _bank(name)
        screen = _element(xml, d["window"])
        min_w = int(re.search(r"<MinHSize>(\d+)</MinHSize>", screen).group(1))
        rights = [int(r) for r in re.findall(r"<RightAnchorOffset>(\d+)</RightAnchorOffset>", xml)]
        assert max(rights) + d["pad"] + 2 * d["frame"] <= min_w, name


def test_a_sizable_bank_sets_both_maximums():
    """Daybreak always sets MaxHSize and MaxVSize together; with only MaxHSize the bank vanished on resize."""
    for name, _, _ in BANKS:
        d, xml = _bank(name)
        screen = _element(xml, d["window"])
        assert "<MaxHSize>" in screen and "<MaxVSize>" in screen, name
