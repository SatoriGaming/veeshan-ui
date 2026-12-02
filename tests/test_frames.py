from veeshan.frames import (
    BORDER_SLOTS,
    FrameStyle,
    animations_xml,
    cut_border,
    cut_title,
    pack,
    point_templates,
)

OUTER, EDGE, RAISED = (54, 32, 17), (162, 114, 64), (25, 18, 11)
WINDOW = FrameStyle("window", (OUTER, EDGE, EDGE), 3, RAISED, OUTER, 16)
INNER = FrameStyle("inner", (OUTER,), 0)


def test_border_pieces_have_consistent_thickness_and_layers():
    p = cut_border(WINDOW)
    assert set(p) == set(BORDER_SLOTS)
    assert p["TopLeft"].size == (4, 4)
    assert p["Top"].size == (1, 4) and p["Left"].size == (4, 1)
    # Straight edges read outer, bronze, bronze, then transparent interior.
    col = [p["Top"].getpixel((0, y)) for y in range(4)]
    assert col[0][:3] == OUTER and col[1][:3] == EDGE and col[2][:3] == EDGE and col[3][3] == 0
    row = [p["Right"].getpixel((x, 0)) for x in range(4)]
    assert row[3][:3] == OUTER and row[0][3] == 0
    # The rounded corner's outermost pixel is clear.
    assert p["TopLeft"].getpixel((0, 0))[3] < 64


def test_inner_style_is_a_single_line():
    p = cut_border(INNER)
    assert p["TopLeft"].size == (1, 1) and p["Top"].getpixel((0, 0)) == OUTER + (255,)


def test_title_has_fill_and_bottom_rule():
    t = cut_title(WINDOW)["Middle"]
    assert t.size == (2, 16)
    assert t.getpixel((0, 0))[:3] == RAISED and t.getpixel((0, 15))[:3] == OUTER
    assert cut_title(INNER) == {}


def test_pack_shares_identical_pieces_and_writes_every_name():
    atlas, pieces = pack({"window": WINDOW, "inner": INNER})
    names = {p.name for p in pieces}
    assert "VA_window_LeftTop" in names and "VA_window_TitleMiddle" in names and "VA_inner_Top" in names
    by = {p.name: p for p in pieces}
    assert (by["VA_window_Left"].x, by["VA_window_Left"].y) == (by["VA_window_LeftTop"].x, by["VA_window_LeftTop"].y)
    xml = animations_xml(pieces)
    assert xml.count("<Ui2DAnimation") == len(pieces) and "\r\n" in xml


def test_point_templates_rewrites_only_assigned_slots():
    xml = (
        '<WindowDrawTemplate item="WDT_A">\r\n<Background>bg.tga</Background>\r\n'
        "<Border>\r\n<TopLeft>A_X</TopLeft>\r\n<Top>A_Y</Top>\r\n<OverlapLeft>0</OverlapLeft>\r\n</Border>\r\n"
        "<Titlebar>\r\n<Left>A_T</Left>\r\n</Titlebar>\r\n<CloseBox>\r\n<Normal>A_C</Normal>\r\n</CloseBox>\r\n"
        "</WindowDrawTemplate>\r\n"
        '<WindowDrawTemplate item="WDT_B">\r\n<Border>\r\n<Top>A_Y</Top>\r\n</Border>\r\n</WindowDrawTemplate>'
    )
    out, missing = point_templates(xml, {"WDT_A": "window", "WDT_Nope": "window"}, {"window": WINDOW})
    assert missing == ["WDT_Nope"]
    assert "<TopLeft>VA_window_TopLeft</TopLeft>" in out and "<Top>VA_window_Top</Top>" in out
    assert "<Left>VA_window_TitleLeft</Left>" in out
    assert "<Normal>A_C</Normal>" in out and "<OverlapLeft>0</OverlapLeft>" in out
    assert out.endswith('<WindowDrawTemplate item="WDT_B">\r\n<Border>\r\n<Top>A_Y</Top>\r\n</Border>\r\n</WindowDrawTemplate>')
