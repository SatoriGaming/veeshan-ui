import re
from pathlib import Path

from lxml import etree

from veeshan import shapes
from veeshan.tokens import Tokens

REPO = Path(__file__).resolve().parents[1]
SKIN = REPO / "skin"
TOKENS = Tokens.load(SKIN / "tokens.toml")


def _player():
    return next(s for s in shapes.shapes(SKIN) if s.name == "player")


def test_player_variants_cover_daybreaks_numbers():
    assert sorted(_player().variants) == list(range(7))
    assert _player().file_for(0) == "EQUI_PlayerWindow.xml" and _player().file_for(4) == "EQUI_PlayerWindow4.xml"


def test_every_player_variant_renders_well_formed_crlf_ascii():
    for n in _player().variants:
        xml = shapes.render(SKIN, _player(), TOKENS, n)
        etree.fromstring(xml.encode("ascii"))
        assert "\n" not in xml.replace("\r\n", "") and "\r\n\r\n\r\n" not in xml


def test_target_variants_cover_daybreaks_numbers():
    target = next(s for s in shapes.shapes(SKIN) if s.name == "target")
    assert sorted(target.variants) == list(range(7))


def test_every_shape_keeps_every_daybreak_screen_id():
    baseline = REPO / "baseline"
    for shape in shapes.shapes(SKIN):
        for n in shape.variants:
            name = shape.file_for(n)
            xml = shapes.render(SKIN, shape, TOKENS, n)
            etree.fromstring(xml.encode("ascii"))
            ours = set(re.findall(r"<ScreenID>([^<]+)</ScreenID>", xml))
            daybreak = re.sub(r"<!--.*?-->", "", (baseline / name).read_text(encoding="latin-1"), flags=re.S)
            theirs = set(re.findall(r"<ScreenID>([^<]+)</ScreenID>", daybreak))
            assert theirs <= ours, f"{name} lost {sorted(theirs - ours)}"


def test_buff_placement_follows_the_variant():
    def buff_window(n):
        xml = shapes.render(SKIN, _player(), TOKENS, n)
        return re.search(r'<Screen item="PW_BuffWindow">.*?</Screen>', xml, re.S).group(0)

    assert "<BottomAnchorToTop>true</BottomAnchorToTop>" in buff_window(3)     # top strip
    assert "<TopAnchorToTop>false</TopAnchorToTop>" in buff_window(1)          # bottom strip
    none = shapes.render(SKIN, _player(), TOKENS, 5)
    assert re.search(r"<DecalSize>\s*<CX>0</CX>", none)


def test_large_indicator_is_thicker():
    def left(n):
        xml = shapes.render(SKIN, _player(), TOKENS, n)
        block = re.search(r'<StaticAnimation item="A_AttackIndicatorAnimLeft">.*?</StaticAnimation>', xml, re.S).group(0)
        return int(re.search(r"<RightAnchorOffset>(\d+)", block).group(1))

    assert left(4) - left(3) == 2


def test_colors_accept_tokens_and_hex():
    xml = shapes.render(SKIN, _player(), TOKENS, 0)
    hp = re.search(r'<Gauge item="Player_HP">.*?<FillTint>\s*<R>(\d+)</R>\s*<G>(\d+)</G>\s*<B>(\d+)</B>', xml, re.S)
    assert tuple(int(x) for x in hp.groups()) == TOKENS.color("gauge.hp")
    assert "<R>108</R>" in xml  # the rune purple given as #6c286c
