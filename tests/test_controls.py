import re

from PIL import Image

from veeshan.atlas import pack
from veeshan.controls import (
    ATLAS,
    Rule,
    draw_button,
    draw_check,
    draw_glyph,
    draw_thumb,
    plan,
    repoint,
    state_of,
)

FILL, LINE, MARK = (25, 18, 11), (125, 86, 49), (248, 214, 140)

ANIMS = (
    '<?xml version="1.0" encoding="us-ascii" ?>\r\n<XML ID="EQInterfaceDefinitionLanguage">\r\n'
    '\t<TextureInfo item="pieces.tga">\r\n\t\t<Size>\r\n\t\t\t<CX>32</CX>\r\n\t\t\t<CY>32</CY>\r\n\t\t</Size>\r\n\t</TextureInfo>\r\n'
    '\t<Ui2DAnimation item="A_BtnNormal">\r\n\t\t<Cycle>true</Cycle>\r\n\t\t<Frames>\r\n\t\t\t<Texture>pieces.tga</Texture>\r\n'
    "\t\t\t<Location>\r\n\t\t\t\t<X>4</X>\r\n\t\t\t\t<Y>6</Y>\r\n\t\t\t</Location>\r\n"
    "\t\t\t<Size>\r\n\t\t\t\t<CX>20</CX>\r\n\t\t\t\t<CY>8</CY>\r\n\t\t\t</Size>\r\n\t\t</Frames>\r\n\t</Ui2DAnimation>\r\n"
    '\t<Ui2DAnimation item="A_Other">\r\n\t\t<Frames>\r\n\t\t\t<Texture>pieces.tga</Texture>\r\n'
    "\t\t\t<Location>\r\n\t\t\t\t<X>1</X>\r\n\t\t\t\t<Y>1</Y>\r\n\t\t\t</Location>\r\n"
    "\t\t\t<Size>\r\n\t\t\t\t<CX>2</CX>\r\n\t\t\t\t<CY>2</CY>\r\n\t\t\t</Size>\r\n\t\t</Frames>\r\n\t</Ui2DAnimation>\r\n"
    "</XML>\r\n"
)


def test_state_comes_from_the_name():
    assert state_of("A_BtnPressedFlyby") == "pressed_flyby"
    assert state_of("A_CheckBoxPressedDisabled_Double") == "pressed_disabled"
    assert state_of("A_CheckBoxNormalDisabled") == "disabled"
    assert state_of("A_VSBUpFlyby") == "flyby"
    assert state_of("A_VSBThumbTop") == "normal"


def test_button_is_drawn_at_the_original_size():
    im = draw_button(48, 24, {"fill": FILL, "line": LINE})
    assert im.size == (48, 24)
    assert im.getpixel((0, 0))[:3] == LINE and im.getpixel((24, 12))[:3] == FILL


def test_close_x_is_pixel_exact_inside_the_original_box():
    im = draw_glyph(12, 12, (3, 4, 9, 9), "x", MARK)
    rows = ["".join("#" if im.getpixel((x, y))[3] else "." for x in range(3, 9)) for y in range(4, 9)]
    assert rows == ["##..##", ".####.", "..##..", ".####.", "##..##"]


def test_arrow_stays_inside_the_original_box():
    im = draw_glyph(12, 22, (2, 5, 10, 17), "up", MARK)
    x0, y0, x1, y1 = im.getchannel("A").getbbox()
    assert x0 >= 2 and y0 >= 5 and x1 <= 10 and y1 <= 17


def test_thumb_slices_keep_size_and_orientation():
    assert draw_thumb(12, 4, "top", {"fill": FILL, "line": LINE}).size == (12, 4)
    left = draw_thumb(4, 12, "left", {"fill": FILL, "line": LINE})
    assert left.size == (4, 12)
    # The rounded end is the leftmost column: no fill there, only line.
    assert all(left.getpixel((0, y))[:3] != FILL for y in range(12))


def test_checked_box_has_a_mark_and_unchecked_does_not():
    look = {"well": FILL, "line": LINE, "mark": MARK}
    assert MARK not in [p[:3] for p in draw_check(16, 16, (0, 0, 16, 16), look, False).get_flattened_data()]
    assert any(p[3] and p[0] > 200 for p in draw_check(16, 16, (0, 0, 16, 16), look, True).get_flattened_data())


def test_pack_grows_to_a_power_of_two():
    atlas, pieces = pack({"a": Image.new("RGBA", (10, 40)), "b": Image.new("RGBA", (10, 40), (1, 2, 3, 255))}, 16, "t")
    assert atlas.size == (16, 128) and pieces[1].y == 41


def test_repoint_moves_only_listed_animations_and_declares_the_atlas_once():
    out = repoint(ANIMS, {"A_BtnNormal": (30, 2)}, (256, 512))
    btn = re.search(r'<Ui2DAnimation item="A_BtnNormal">.*?</Ui2DAnimation>', out, re.S).group(0)
    assert f"<Texture>{ATLAS}</Texture>" in btn and "<X>30</X>" in btn and "<Y>2</Y>" in btn and "<CX>20</CX>" in btn
    other = re.search(r'<Ui2DAnimation item="A_Other">.*?</Ui2DAnimation>', out, re.S).group(0)
    assert "<Texture>pieces.tga</Texture>" in other
    assert out.count(f'<TextureInfo item="{ATLAS}">') == 1 and "<CY>512</CY>" in out
    assert repoint(out, {"A_BtnNormal": (30, 2)}, (256, 512)).count("TextureInfo item") == 2
    assert "\n" not in out.replace("\r\n", "")


def test_plan_draws_each_matched_animation_from_its_rule(tmp_path):
    (tmp_path / "EQUI_Animations.xml").write_bytes(ANIMS.encode())
    Image.new("RGBA", (32, 32), (90, 90, 90, 255)).save(tmp_path / "pieces.tga")
    looks = {"button": {"normal": {"fill": FILL, "line": LINE}}}
    images = plan(tmp_path, [Rule(re.compile(r"^A_Btn"), "button", "button")], looks)
    assert list(images) == ["A_BtnNormal"] and images["A_BtnNormal"].size == (20, 8)


def test_slider_thumb_keeps_knob_and_groove_where_daybreak_had_them():
    from veeshan.controls import Source, draw_slider_thumb

    original = Image.new("RGBA", (40, 14))
    original.paste((0, 0, 0, 255), (0, 0, 12, 14))       # knob, full height
    original.paste((64, 64, 64, 255), (12, 3, 40, 11))    # groove, rows 3-10
    src = Source("A_SliderThumbNormal", "t.tga", 0, 0, 40, 14, original)
    look = {"fill": FILL, "line": LINE, "track": (8, 5, 3), "track_line": (74, 49, 26)}
    im = draw_slider_thumb(src, look)
    assert im.getpixel((0, 0))[:3] == LINE                 # knob edge
    assert im.getpixel((30, 0))[3] == 0                    # nothing above the groove
    assert im.getpixel((30, 3))[:3] == (74, 49, 26) and im.getpixel((30, 6))[:3] == (8, 5, 3)


def test_a_button_without_fill_is_a_clear_frame():
    im = draw_button(40, 40, {"line": LINE, "inner": MARK})
    assert im.getpixel((0, 0))[:3] == LINE and im.getpixel((1, 1))[:3] == MARK
    assert im.getpixel((20, 20))[3] == 0


def test_animations_in_window_files_are_drawn_and_repointed_without_redeclaring(tmp_path):
    (tmp_path / "EQUI_Animations.xml").write_bytes(ANIMS.replace("A_BtnNormal", "A_Unrelated").encode())
    (tmp_path / "EQUI_Wnd.xml").write_bytes(ANIMS.encode())
    Image.new("RGBA", (32, 32), (90, 90, 90, 255)).save(tmp_path / "pieces.tga")
    looks = {"button": {"normal": {"fill": FILL, "line": LINE}}}
    rules = [Rule(re.compile(r"^A_Btn"), "button", "button")]
    assert list(plan(tmp_path, rules, looks, ("EQUI_Animations.xml", "EQUI_Wnd.xml"))) == ["A_BtnNormal"]
    out = repoint(ANIMS, {"A_BtnNormal": (30, 2)}, (256, 512), declare=False)
    assert f"<Texture>{ATLAS}</Texture>" in out and f'<TextureInfo item="{ATLAS}">' not in out


def test_well_fills_the_slot_and_recolors_rim_and_label():
    from veeshan.controls import draw_well

    original = Image.new("RGBA", (6, 6), (43, 43, 48, 0))
    original.putpixel((0, 0), (61, 61, 61, 255))      # rim
    original.putpixel((2, 2), (255, 255, 255, 255))   # label
    im = draw_well(original, {"fill": FILL, "line": LINE, "text": MARK})
    assert im.getpixel((0, 0))[:3] == LINE and im.getpixel((2, 2))[:3] == MARK
    assert im.getpixel((4, 4)) == FILL + (255,)


def test_a_new_button_style_draws_some_states_and_borrows_the_rest():
    from veeshan.controls import declare_templates

    spec = [{"name": "Held", "size": [48, 24], "draw": ["Pressed", "PressedFlyby"], "borrow": "A_SmallBtn"}]
    anims, templates = declare_templates(ANIMS, "<XML>\r\n</XML>\r\n", spec)
    assert '<Ui2DAnimation item="A_VeeshanHeldPressed">' in anims
    assert '<Ui2DAnimation item="A_VeeshanHeldNormal">' not in anims
    assert '<ButtonDrawTemplate item="BDT_VeeshanHeld">' in templates
    assert "<Pressed>A_VeeshanHeldPressed</Pressed>" in templates
    assert "<Normal>A_SmallBtnNormal</Normal>" in templates
    assert templates.rstrip().endswith("</XML>")


def test_a_shadowbox_is_darkest_along_its_top_and_left():
    im = draw_button(48, 24, {"fill": FILL, "line": MARK, "inset": (0, 0, 0)})
    assert sum(im.getpixel((1, 12))[:3]) < sum(im.getpixel((24, 12))[:3])
    assert sum(im.getpixel((24, 1))[:3]) < sum(im.getpixel((24, 20))[:3])
