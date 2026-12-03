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


def test_each_bag_cell_holds_its_slot_and_contents():
    for name, p, bags in BANKS:
        _, xml = _bank(name)
        cells = _pieces(xml, f"{p}_Bags")
        assert cells[:bags] == [f"{p}_BagCell{b}" for b in range(bags)]
        for b in range(bags):
            assert _pieces(xml, f"{p}_BagCell{b}") == [f"{p}_BankSlot{b}", f"{p}_Bag{b}"]
            assert f"<EQType>inventory/Bank {b}/59</EQType>" in xml
        assert f"inventory/Bank {bags}/" not in xml


def test_the_default_width_shows_every_bag_in_one_row():
    for name, p, _ in BANKS:
        d, xml = _bank(name)
        cells = _pieces(xml, f"{p}_Bags")
        row = sum(_width(xml, c) for c in cells) + (len(cells) - 1) * d["bag_gap"]
        width = shapes.window_size(xml, d["window"])[0]
        assert row + d["scrollbar"] <= width - 2 * d["frame"] - 2 * d["pad"], name


def test_at_the_narrowest_the_buttons_fit_on_their_lines():
    for name, p, _ in BANKS:
        d, xml = _bank(name)
        room = d["min_width"] - 2 * d["frame"] - 2 * d["pad"]
        lines, x = 1, 0
        for item in _pieces(xml, f"{p}_Header"):
            w = _width(xml, item)
            assert w <= room, item
            if x and x + d["button_gap"] + w > room:
                lines, x = lines + 1, 0
            x += (d["button_gap"] if x else 0) + w
        assert lines <= d["header_rows"], name


def test_a_sizable_bank_sets_both_maximums():
    """Daybreak always sets MaxHSize and MaxVSize together; with only MaxHSize the bank vanished on resize."""
    for name, _, _ in BANKS:
        d, xml = _bank(name)
        screen = _element(xml, d["window"])
        assert "<MaxHSize>" in screen and "<MaxVSize>" in screen, name
