import re
import tomllib
from pathlib import Path

from veeshan.pet import rearrange, status_height

ROOT = Path(__file__).resolve().parents[1]
SPEC = tomllib.loads((ROOT / "skin" / "windows" / "pet.toml").read_text(encoding="utf-8"))
D = SPEC["design"]


def _variant(name):
    before = (ROOT / "reference/default_modern" / name).read_bytes().decode("latin-1")
    return before, rearrange(before, D)


def _el(text, item):
    m = re.search(rf'<(\w+) item="{item}">(.*?)</\1>', text, re.S)
    return m and m.group(2)


def _v(text, item, tag):
    return int(re.search(rf"<{tag}>(-?\d+)</{tag}>", _el(text, item)).group(1))


def _cy(text, item):
    return int(re.search(r"<Size>\s*<CX>\d+</CX>\s*<CY>(\d+)</CY>", _el(text, item)).group(1))


def test_status_row_pieces_fit_its_height():
    h = status_height(D)
    for name in SPEC["rearrange"]["files"]:
        _, after = _variant(name)
        for item in ["PIW_PetRowGauge", "PIW_PetCellName", "PIW_PetCellPct", "PIW_PetControlCheck",
                     "PIW_PetClose", "PIW_PetCellTargetIndicator", "PIW_PetCellTarget"]:
            assert 0 <= _v(after, item, "TopAnchorOffset") < _v(after, item, "BottomAnchorOffset") <= h, (name, item)
        assert _v(after, "PIW_PetCellTarget", "BottomAnchorOffset") == h


def test_panel_window_and_buffs_grow_together():
    """The status row, buff area, panel and window grow by the same amount, so the buffs keep their height."""
    for name in SPEC["rearrange"]["files"]:
        before, after = _variant(name)
        grow = _cy(after, "PIW_PetPanel") - _cy(before, "PIW_PetPanel")
        assert grow > 0
        assert _cy(after, "PetInfoWindow") - _cy(before, "PetInfoWindow") == grow, name
        assert _v(after, "PetInfoWindow", "MinVSize") - _v(before, "PetInfoWindow", "MinVSize") == grow, name
        if _el(before, "PIW_PetBuffArea"):
            top, bottom = (_v(after, "PIW_PetBuffArea", t) for t in ("TopAnchorOffset", "BottomAnchorOffset"))
            old = [_v(before, "PIW_PetBuffArea", t) for t in ("TopAnchorOffset", "BottomAnchorOffset")]
            rows = abs(old[0] - old[1]) // 23
            assert abs(top - bottom) == rows * (D["buff_icon"] + 2), name  # the same rows of bigger icons
            assert f"<CX>{D['buff_icon']}</CX>" in _el(after, "PIW_PetBuff_Template"), name
            assert _v(after, "PIW_PetBuffArea", "LeftAnchorOffset") >= 0, name  # clear of the frame
            status = _v(after, "PIW_PetStatus", "TopAnchorOffset" if "1" not in name else "BottomAnchorOffset")
            gap = (bottom - status) if "1" not in name else (top - status)
            assert gap >= 2 + D["buff_gap"], name


def test_window_is_wider():
    for name in SPEC["rearrange"]["files"]:
        _, after = _variant(name)
        assert re.search(rf"<Size>\s*<CX>{D['width']}</CX>", _el(after, "PetInfoWindow")), name


def test_backing_stays_inside_the_window():
    """Daybreak's -1/-2 offsets pushed our frame's right border off the window."""
    for name in SPEC["rearrange"]["files"]:
        _, after = _variant(name)
        for tag in ("LeftAnchorOffset", "RightAnchorOffset", "BottomAnchorOffset"):
            assert _v(after, "PetInfoBacking", tag) == 0, (name, tag)


def test_the_active_command_button_has_gold_text():
    from veeshan.pet import style_commands

    button = (
        '\t<Button item="PIW_Pet3_Button">\r\n\t\t<Style_Checkbox>true</Style_Checkbox>\r\n'
        "\t\t<PressedColor>\r\n\t\t\t<R>1</R>\r\n\t\t\t<G>2</G>\r\n\t\t\t<B>3</B>\r\n\t\t</PressedColor>\r\n"
        "\t\t<Template>BDT_SmallNormal</Template>\r\n\t</Button>\r\n"
    )
    out = style_commands(button, (248, 214, 140), "BDT_VeeshanHeld")
    assert "<R>248</R>" in out and "<G>214</G>" in out and "<B>140</B>" in out
    assert "<Template>BDT_VeeshanHeld</Template>" in out
