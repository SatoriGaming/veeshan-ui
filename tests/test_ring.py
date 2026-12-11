from veeshan.ring import SIZE, draw_arrows, set_value

ARROWS = {"rows": 4, "around": 8, "reach": 22, "spread": 12, "stroke": 9, "glow": 4}
INI = "[Easy]\r\nTexture=A\r\nTextureSpeed=1\r\n\r\n[Deadly]\r\nTexture=A\r\nTextureSpeed=1\r\n"


def test_a_value_changes_in_its_own_section_only():
    out = set_value(INI, "Deadly", "TextureSpeed", "3")
    assert out == INI[: INI.rindex("1")] + "3\r\n"


def test_texture_key_is_not_confused_with_texture_speed():
    out = set_value(INI, "Easy", "Texture", "VeeshanRing")
    assert out.startswith("[Easy]\r\nTexture=VeeshanRing\r\nTextureSpeed=1\r\n")


def test_arrows_tile_and_point_left():
    im = draw_arrows(ARROWS).convert("L")
    assert im.size == (SIZE, SIZE)
    assert im.getextrema() == (0, 255) or im.getextrema()[1] == 255
    # every row and column of arrows is the same, so the texture repeats without a seam
    assert im.crop((0, 0, 64, 32)).tobytes() == im.crop((192, 224, 256, 256)).tobytes()
    # the tip (middle of the cell) is further left than the arm ends
    def first(y):
        return next(x for x in range(64) if im.getpixel((x, y)) > 200)
    assert first(16) < first(5)
