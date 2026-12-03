import pytest

from veeshan.layout import LayoutRule, adjust, apply_layout

XML = (
    '<TabBox item="Tabs">\r\n\t<RightAnchorOffset>115</RightAnchorOffset>\r\n</TabBox>\r\n'
    '<Screen item="Wnd">\r\n\t<Location>\r\n\t\t<X>1</X>\r\n\t</Location>\r\n\t<Size>\r\n\t\t<CX>504</CX>\r\n\t</Size>\r\n</Screen>\r\n'
    '<TabBox item="Other">\r\n\t<RightAnchorOffset>115</RightAnchorOffset>\r\n</TabBox>\r\n'
)


def test_adjust_changes_only_the_named_element():
    out, n = adjust(XML, LayoutRule("Tabs", "RightAnchorOffset", "115", "120"))
    assert n == 1
    assert '<TabBox item="Tabs">\r\n\t<RightAnchorOffset>120</RightAnchorOffset>' in out
    assert '<TabBox item="Other">\r\n\t<RightAnchorOffset>115</RightAnchorOffset>' in out


def test_adjust_skips_an_element_whose_value_moved():
    out, n = adjust(XML, LayoutRule("Wnd", "CX", "500", "509"))
    assert n == 0 and out == XML


def test_a_rule_that_matches_nothing_stops_the_build(tmp_path):
    (tmp_path / "EQUI_A.xml").write_bytes(XML.encode())
    spec = tmp_path / "layout.toml"
    spec.write_text('[[adjust]]\nelement = "Wnd"\ntag = "CX"\nfrom = 504\nto = 509\n')
    assert apply_layout(spec, tmp_path) == 1
    assert b"<CX>509</CX>" in (tmp_path / "EQUI_A.xml").read_bytes()
    with pytest.raises(SystemExit, match="no longer 504"):
        apply_layout(spec, tmp_path)


def test_elements_pattern_changes_every_matching_element():
    rule = LayoutRule("Tabs|Other", "RightAnchorOffset", "115", "120", pattern=True)
    out, n = adjust(XML, rule)
    assert n == 2 and out.count("<RightAnchorOffset>120</RightAnchorOffset>") == 2


def test_a_rule_can_name_a_value_inside_a_parent_tag():
    xml = ('<Button item="B"><Size><CX>40</CX><CY>40</CY></Size>'
           '<DecalSize><CX>36</CX><CY>36</CY></DecalSize></Button>')
    out, n = adjust(xml, LayoutRule("B", "DecalSize/CX", "36", "40"))
    assert n == 1
    assert "<Size><CX>40</CX><CY>40</CY></Size>" in out and "<DecalSize><CX>40</CX><CY>36</CY></DecalSize>" in out
