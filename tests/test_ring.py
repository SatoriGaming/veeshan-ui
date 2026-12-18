from veeshan.ring import SIZE, draw_arrows, draw_scales, scale_value, set_value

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


def test_scales_tile_with_lit_faces_and_dark_gaps():
    im = draw_scales({"rows": 8, "around": 8, "overlap": 1.7, "gap": 0.2, "face": 60}).convert("L")
    w, h = im.width // 4, im.height // 8  # two rows by one scale
    assert im.crop((0, 0, w, h)).tobytes() == im.crop((w * 3, h * 7, w * 4, h * 8)).tobytes()
    # alternate rows are the same row shifted half a scale
    half_w, half_h = w // 2, h // 2
    assert im.crop((0, 0, half_w, half_h)).tobytes() == im.crop((half_w, half_h, w, h)).tobytes()
    lo, hi = im.getextrema()
    assert lo == 0 and hi > 220


def test_a_distance_scales_in_its_own_section_only():
    ini = "[Easy]\r\nFadeEnd=20\r\n[Deadly]\r\nFadeEnd=20\r\n"
    assert scale_value(ini, "Deadly", "FadeEnd", 0.75) == "[Easy]\r\nFadeEnd=20\r\n[Deadly]\r\nFadeEnd=15\r\n"


def test_herringbone_tiles_and_leaves_point_left():
    from veeshan.ring import SCALES_SIZE, draw_herringbone
    im = draw_herringbone({"rows": 4, "around": 8, "slant": 0.7, "stroke": 3, "glow": 0}).convert("L")
    n = SCALES_SIZE
    assert im.size == (n, n)
    # one leaf (two wedges) repeats round the ring, and one row repeats outward
    assert im.crop((0, 0, n // 4, n // 4)).tobytes() == im.crop((n // 4, n // 4, n // 2, n // 2)).tobytes()
    # below a leaf spine, the vein starts further left (nearer the target) than above the next spine
    sy = n // 8
    def lit(y):
        return [x for x in range(n // 4) if im.getpixel((x, y)) > 128]
    assert lit(10)[0] < lit(sy - 10)[0]
