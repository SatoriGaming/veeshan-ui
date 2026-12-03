import re
from pathlib import Path

from veeshan import shapes
from veeshan.tokens import Tokens

SKIN = Path(__file__).resolve().parents[1] / "skin"
TOKENS = Tokens.load(SKIN / "tokens.toml")


def _bank(name):
    shape = next(s for s in shapes.shapes(SKIN) if s.name == name)
    return shape, shapes.render(SKIN, shape, TOKENS, 0)


def test_every_element_fits_inside_the_window():
    for name in ["bank", "bank_small"]:
        shape, xml = _bank(name)
        d = shape.design
        inner = shapes.window_size(xml, d["window"])[0] - 2 * d["frame"]
        rights = [int(r) for r in re.findall(r"<RightAnchorOffset>(\d+)</RightAnchorOffset>", xml)]
        boxes = [int(x) + int(w) for x, w in re.findall(
            r'<TileLayoutBox item=.*?<X>(\d+)</X>.*?<CX>(\d+)</CX>', xml, re.S)]
        assert max(rights + boxes) <= inner, name


def test_each_bag_shows_its_contents_by_slot_address():
    for name, prefix, bags in [("bank", "BIGB", 24), ("bank_small", "BW", 16)]:
        _, xml = _bank(name)
        for b in range(bags):
            assert f"<EQType>inventory/Bank {b}/59</EQType>" in xml
            assert f"<Pieces>{prefix}_Bag{b}</Pieces>" in xml
        assert f"inventory/Bank {bags}/" not in xml


def test_a_sizable_bank_sets_both_maximums():
    """Daybreak always sets MaxHSize and MaxVSize together; with only MaxHSize the bank vanished on resize."""
    for name in ["bank", "bank_small"]:
        shape, xml = _bank(name)
        screen = re.search(r"<Screen item=.*?</Screen>", xml, re.S).group(0)
        assert "<MaxHSize>" in screen and "<MaxVSize>" in screen, name
