import pytest

from veeshan.darkmaps import CONTRAST, contrast, convert, lighten, make_dark_copy

BG = (60, 64, 72)


def test_black_becomes_white_and_everything_shows():
    assert lighten((0, 0, 0), BG) == (255, 255, 255)
    assert lighten((240, 240, 0), BG) == (240, 240, 0)
    for c in [(0, 0, 255), (128, 0, 0), (64, 64, 64), (128, 128, 128), (0, 100, 0), (130, 0, 200)]:
        assert contrast(lighten(c, BG), BG) >= CONTRAST
    r, g, b = lighten((128, 0, 0), BG)
    assert r > g and r > b  # still red


def test_only_colors_change():
    text = ("L -12.5, 3.0000, 0.0000,  -1.5, 4, 0, 0, 0, 0\r\n"
            "P 10.0, -20.0, 5.0,  0, 0, 0,  3,  Locked_Door_(Picklock_200+)\r\n"
            "\r\nsomething else 0, 0, 0\r\n")
    assert convert(text, BG) == (
        "L -12.5, 3.0000, 0.0000,  -1.5, 4, 0, 255, 255, 255\r\n"
        "P 10.0, -20.0, 5.0,  255, 255, 255,  3,  Locked_Door_(Picklock_200+)\r\n"
        "\r\nsomething else 0, 0, 0\r\n")


def test_copy_leaves_the_original_and_other_folders_alone(tmp_path):
    src = tmp_path / "maps" / "Brewall"
    src.mkdir(parents=True)
    (src / "sebilis.txt").write_bytes(b"L 0, 0, 0, 1, 1, 1, 0, 0, 0\r\n")
    target, count = make_dark_copy(src, BG)
    assert (target.name, count) == ("Brewall_Dark", 1)
    assert b"255, 255, 255" in (target / "sebilis.txt").read_bytes()
    assert (src / "sebilis.txt").read_bytes() == b"L 0, 0, 0, 1, 1, 1, 0, 0, 0\r\n"
    make_dark_copy(src, BG)  # its own copy can be remade

    (target / "veeshan-dark.generated").unlink()
    with pytest.raises(SystemExit):
        make_dark_copy(src, BG)
    with pytest.raises(SystemExit, match="Brewall"):
        make_dark_copy(tmp_path / "maps" / "Nope", BG)
