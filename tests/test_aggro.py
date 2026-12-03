import re
from pathlib import Path

from veeshan import shapes
from veeshan.tokens import Tokens

SKIN = Path(__file__).resolve().parents[1] / "skin"


def _overlay():
    shape = next(s for s in shapes.shapes(SKIN) if s.name == "aggro")
    return shape.design, shapes.render(SKIN, shape, Tokens.load(SKIN / "tokens.toml"), 0)


def test_overlay_shows_target_health_cast_and_aggro():
    _, xml = _overlay()
    for eqtype in (6, 29, 187, 1008, 149, 305, 303, 307):
        assert f"<EQType>{eqtype}</EQType>" in xml, eqtype


def test_overlay_height_is_fixed_and_every_row_fits():
    d, xml = _overlay()
    screen = re.search(r'<Screen item="AggroMeterWnd">.*?</Screen>', xml, re.S).group(0)
    inner = int(re.search(r"<MinVSize>(\d+)<", screen).group(1))
    assert f"<MaxVSize>{inner}</MaxVSize>" in screen
    bottoms = [int(b) for b in re.findall(r"<BottomAnchorOffset>(\d+)</BottomAnchorOffset>", xml)]
    assert max(bottoms) <= inner - d["pad"]
