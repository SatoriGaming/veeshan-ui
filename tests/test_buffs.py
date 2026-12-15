import re
from pathlib import Path

import pytest
from lxml import etree

from veeshan import buffs
from veeshan.tokens import Tokens

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def spec():
    return buffs.load(REPO / "skin" / buffs.SPEC, Tokens.load(REPO / "skin" / "tokens.toml"))


def _render(spec, window, number):
    w = next(x for x in spec.windows if x.name == window)
    v = next(x for x in spec.variants if x.number == number)
    return buffs.render(spec, w, v)


def test_every_variant_is_well_formed_crlf_ascii(spec):
    for w in spec.windows:
        for v in spec.variants:
            xml = buffs.render(spec, w, v)
            etree.fromstring(xml.encode("ascii"))
            assert "\n" not in xml.replace("\r\n", "")


def test_files_match_daybreak_variant_names(spec):
    names = spec.files()
    assert "EQUI_BuffWindow.xml" in names and "EQUI_BuffWindow12.xml" in names
    assert "EQUI_ShortDurationBuffWindow14.xml" in names and len(names) == 12
    assert sorted(buffs.files(REPO / "skin")) == sorted(names)


def test_one_label_per_row_with_consecutive_eqtypes(spec):
    xml = _render(spec, "ShortDurationBuffWindow", 12)
    assert [int(t) for t in re.findall(r"<EQType>(\d+)</EQType>", xml)] == list(range(600, 615))
    assert "<ScreenID>SDBuff14Label</ScreenID>" in xml and "<Text>Song Effects</Text>" in xml


def test_numbering(spec):
    def texts(n):
        return re.findall(r"<ScreenID>Buff\d+Number</ScreenID>.*?<Text>(\d*)</Text>", _render(spec, "BuffWindow", n), re.S)

    assert [t for t in texts(12) if t] == ["1", "5", "10", "15", "20", "25", "30"]
    assert not any(texts(13))
    assert texts(14)[:3] == ["1", "2", "3"]


def test_left_and_right_mirror_the_icon(spec):
    left, right = _render(spec, "BuffWindow", 12), _render(spec, "BuffWindow", 0)
    assert "<MenuName>LEFT - Static List, Spell Names, Partial Numbering</MenuName>" in left
    for xml in (left, right):
        button = re.search(r"<Button .*?</Button>", xml, re.S).group(0)
        assert f"<CX>{spec.design.icon}</CX>" in button and "<TextAlignCenter>true</TextAlignCenter>" in button
    assert "<AlignRight>true</AlignRight>" in right and "<AlignRight>true</AlignRight>" not in left


def test_rows_line_up_across_icons_names_and_numbers(spec):
    d = spec.design
    xml = _render(spec, "BuffWindow", 12)
    spacing = dict(re.findall(r'<TileLayoutBox item="BW_(\w+)">.*?<Spacing>(\d+)</Spacing>', xml, re.S))
    assert int(spacing["Buttons"]) + d.icon == d.pitch
    assert int(spacing["Label"]) + d.name_height == d.pitch
    assert int(spacing["Number"]) + d.number_height == d.pitch


def test_default_variant_only_touches_the_default_section():
    ini = "[default]\r\nBuffWindow=0\r\nShortDurationBuffWindow=0\r\n[BuffWindow]\r\nBuffWindow=0\r\n"
    w = buffs.Window("BuffWindow", "", "", "", "", "", 1, 0, (0, 0))
    out = buffs.set_default_variant(ini, (w,), 12)
    assert out == "[default]\r\nBuffWindow=12\r\nShortDurationBuffWindow=0\r\n[BuffWindow]\r\nBuffWindow=0\r\n"


def test_windows_stay_under_1024px_tall(spec):
    """At 1136px the Spell Effects window came up empty in game (Daybreak's tallest window is 925px)."""
    for window in spec.windows:
        for v in spec.variants:
            xml = _render(spec, window.name, v.number)
            screen = re.search(rf'<Screen item="{window.name}">.*?</Screen>', xml, re.S).group(0)
            assert int(re.search(r"<Size>\s*<CX>\d+</CX>\s*<CY>(\d+)</CY>", screen).group(1)) <= 1024, (window.name, v.number)


def test_resizable_variants_grow_to_our_icon_and_keep_every_row(spec):
    d = spec.design
    for w in spec.windows:
        for n in d.resizable:
            base = (REPO / "reference/default_modern" / w.file.format(n=n)).read_bytes().decode("latin-1")
            out = buffs.enlarge_resizable(base, d, w)
            etree.fromstring(out.encode("latin-1"))
            button = re.search(rf'item\s*=\s*"{w.prefix}_Player_Buff_Template">.*?</Button>', out, re.S).group(0)
            assert re.search(rf"<DecalSize>\s*<CX>{d.icon}</CX>\s*<CY>{d.icon}</CY>", button), (w.name, n)
            rows = re.findall(rf'item\s*=\s*"{w.prefix}_Buff\d+_LabelScreen">.*?<CY>(\d+)</CY>', out, re.S)
            assert len(rows) == w.rows and set(rows) == {str(d.pitch)}, (w.name, n)
            # icon column + names = one column, so the three tile boxes stay in step
            spacing = int(re.search(rf'item\s*=\s*"{w.prefix}_Buttons">.*?<SecondarySpacing>(\d+)<', out, re.S).group(1))
            assert spacing + d.icon + 4 == d.resizable_column, (w.name, n)
