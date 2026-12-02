from veeshan.skinxml import includes, parse_file

from conftest import window_xml, write_skin


def test_controls_are_screen_ids_reached_through_pieces_and_pages(tmp_path):
    skin = write_skin(tmp_path, {"EQUI_W.xml": window_xml("W", ["A", "B"], ["Deco"], page=["C"])})
    f = parse_file(skin / "EQUI_W.xml")
    assert f.windows() == ["W"]
    # Decorations without a ScreenID are never looked up by the client.
    assert f.controls("W") == {"A", "B", "C", "P", "Tabs"}


def test_includes_lists_equi_composite(tmp_path):
    skin = write_skin(tmp_path, {"EQUI_W.xml": window_xml("W", []), "EQUI_X.xml": window_xml("X", [])})
    assert includes(skin) == ["EQUI_W.xml", "EQUI_X.xml"]


def test_nested_screens_are_not_windows(tmp_path):
    xml = (
        '<?xml version="1.0"?><XML>'
        '<Screen item="Inner"><ScreenID>Inner</ScreenID></Screen>'
        '<Screen item="Outer"><Pieces>Screen:Inner</Pieces></Screen></XML>'
    )
    (tmp_path / "f.xml").write_text(xml)
    f = parse_file(tmp_path / "f.xml")
    assert f.windows() == ["Outer"]
    assert f.controls("Outer") == {"Inner"}
