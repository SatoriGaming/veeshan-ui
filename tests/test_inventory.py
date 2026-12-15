import re
import tomllib
from pathlib import Path

import pytest

from veeshan.inventory import rearrange

REPO = Path(__file__).resolve().parents[1]
SPEC = tomllib.loads((REPO / "skin/windows/inventory.toml").read_text(encoding="utf-8"))
BASE = (REPO / "reference/default_modern/EQUI_InventoryWindow.xml").read_bytes().decode("latin-1")


def _rect(xml, item):
    body = re.sub(r"<!--.*?-->", "", re.search(rf'<(\w+) item="{item}">.*?</\1>', xml, re.S).group(0), flags=re.S)
    v = dict(re.findall(r"<(X|Y|CX|CY)>(-?\d+)", body))
    return tuple(int(v[k]) for k in ("X", "Y", "CX", "CY"))


def test_slots_frame_the_stats_without_overlapping():
    out = rearrange(BASE, SPEC["design"])
    slots = [_rect(out, f"InvSlot{n}") for n in range(23)]
    boxes = [_rect(out, b) for b in ("IW_Stats", "IW_Stats2", "IW_Stats3", "IW_CharacterView")]
    rects = slots + boxes
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1], (a, b)
    page = _rect(out, "IW_Equipment")
    assert all(x + w <= page[2] and y + h <= page[3] for x, y, w, h in rects)
    assert "<Style_VScroll>false</Style_VScroll>" in re.search(r'<Page item="IW_InvPage">.*?</Page>', out, re.S).group(0)


def test_a_missing_element_stops_the_build():
    with pytest.raises(SystemExit, match="InvSlot22"):
        rearrange(BASE.replace('item="InvSlot22"', 'item="Gone"'), SPEC["design"])
