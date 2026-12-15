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
    baseline = REPO / "reference/default_modern"
    for shape in shapes.shapes(SKIN):
        for n in shape.variants:
            name = shape.file_for(n)
            xml = shapes.render(SKIN, shape, TOKENS, n)
            etree.fromstring(xml.encode("ascii"))
            ours = set(re.findall(r"<ScreenID>([^<]+)</ScreenID>", xml))
            source = baseline / name
            if not source.exists():
                source = baseline / shape.file_for(0)  # a Variant of ours: Daybreak's main file has the controls
            daybreak = re.sub(r"<!--.*?-->", "", source.read_text(encoding="latin-1"), flags=re.S)
            theirs = set(re.findall(r"<ScreenID>([^<]+)</ScreenID>", daybreak))
            assert theirs <= ours, f"{name} lost {sorted(theirs - ours)}"


def _top_of(xml, item):
    block = re.search(rf'<(\w+) item="{item}">.*?</\1>', xml, re.S).group(0)
    return int(re.search(r"<TopAnchorOffset>(-?\d+)", block).group(1))


def test_buff_strip_sits_above_or_below_a_fixed_height_panel():
    def render(n):
        return shapes.render(SKIN, _player(), TOKENS, n)

    assert _top_of(render(3), "PW_BuffWindow") < _top_of(render(3), "PlayerSubWindow")   # buffs on top
    assert _top_of(render(1), "PW_BuffWindow") > _top_of(render(1), "PlayerSubWindow")   # buffs on bottom
    assert re.search(r"<DecalSize>\s*<CX>0</CX>", render(5))                              # no buffs
    for n in (1, 3, 5):
        xml = render(n)
        for item in ("PlayerSubWindow", "PW_BuffWindow"):
            block = re.search(rf'<Screen item="{item}">.*?</Screen>', xml, re.S).group(0)
            assert "AnchorToTop>false</" not in block.replace("<AnchorToTop>false</AnchorToTop>", ""), item
        sizes = re.search(r"<MinVSize>(\d+)</MinVSize>.*?<MaxVSize>(\d+)</MaxVSize>", xml, re.S).groups()
        assert sizes[0] == sizes[1]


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


def test_each_control_has_one_parent():
    """A control listed under two Screens is placed relative to the last one (the tick bar bug)."""
    for shape in shapes.shapes(SKIN):
        for n in shape.variants:
            xml = shapes.render(SKIN, shape, TOKENS, n)
            pieces = [p.split(":")[-1] for p in re.findall(r"<Pieces>([^<]+)</Pieces>", xml)]
            dupes = {p for p in pieces if pieces.count(p) > 1}
            assert not dupes, f"{shape.file_for(n)}: {sorted(dupes)}"


def test_player_and_target_are_the_same_height():
    """People park them side by side; their buff strips and panels should line up."""
    by_name = {s.name: s for s in shapes.shapes(SKIN)}

    def height(shape, n):
        xml = shapes.render(SKIN, shape, TOKENS, n)
        screen = re.search(r'<Screen item="(?:Player|Target)Window">.*?</Screen>', xml, re.S).group(0)
        return int(re.search(r"<Size>\s*<CX>\d+</CX>\s*<CY>(\d+)</CY>", screen).group(1))

    for n in by_name["player"].variants:
        assert height(by_name["player"], n) == height(by_name["target"], n), f"Variant {n}"


def test_profiles_carry_our_window_sizes():
    ini = "[PlayerWindow]\r\nXPos=1\r\nWidth=400\r\nHeight=300\r\n[PlayerWindow_1]\r\nWidth=400\r\nHeight=300\r\n"
    out = shapes.set_saved_size(ini, "PlayerWindow", (336, 200))
    assert out == "[PlayerWindow]\r\nXPos=1\r\nWidth=336\r\nHeight=200\r\n[PlayerWindow_1]\r\nWidth=400\r\nHeight=300\r\n"
    assert shapes.set_saved_size(ini, "Missing", (1, 1)) == ini


def test_min_height_excludes_the_window_frame():
    """MinVSize measures inside the frame and title bar; the client adds them on top.

    So it can be at most the window's height less the frame: a window may open taller than its minimum.

    A MinVSize equal to the whole window's height left the casting bar about 24px
    taller than designed in game, with no way to drag it shorter.
    """
    chrome = {"WDT_Rounded": 24, "WDT_RoundedNoTitle": 8}  # 4px frame, 16px title
    transparent = 6  # Transparent templates: 1px top, 5px bottom
    for shape in shapes.shapes(SKIN):
        for n in shape.variants:
            xml = shapes.render(SKIN, shape, TOKENS, n)
            for screen in re.findall(r"<Screen item=.*?</Screen>", xml, re.S):
                min_v = re.search(r"<MinVSize>(\d+)</MinVSize>", screen)
                if not min_v or "<MaxVSize>" not in screen:
                    continue  # scrolling windows: any height down to MinVSize
                cy = int(re.search(r"<Size>\s*<CX>\d+</CX>\s*<CY>(\d+)</CY>", screen).group(1))
                template = re.search(r"<DrawTemplate>(\w+)</DrawTemplate>", screen).group(1)
                border = chrome.get(template, transparent if "Transparent" in template else None)
                assert border is not None, f"{shape.name} {n}: unknown frame {template}"
                assert int(min_v.group(1)) <= cy - border, f"{shape.name} Variant {n}"
