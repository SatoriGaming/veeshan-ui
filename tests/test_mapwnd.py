import re
from pathlib import Path

import pytest

from veeshan.mapwnd import rearrange

BASE = (Path(__file__).resolve().parents[1] / "baseline/EQUI_MapViewWnd.xml").read_bytes().decode("latin-1")


def test_map_renders_beside_the_search_list():
    out = rearrange(BASE)
    layout = re.search(r'<HorizontalLayoutBox item="MVW_SearchLayout">.*?</HorizontalLayoutBox>', out, re.S).group(0)
    assert re.findall(r"<Pieces>([^<]+)</Pieces>", layout) == ["MVW_SearchList", "Screen:MVW_MapRenderArea"]
    window = re.search(r'<Screen item="MapViewWnd">.*?</Screen>', out, re.S).group(0)
    assert "MVW_MapRenderArea" not in window  # one parent only


def test_a_changed_map_window_stops_the_build():
    with pytest.raises(SystemExit, match="MVW_Spacer"):
        rearrange(BASE.replace("<Pieces>MVW_Spacer</Pieces>", ""))
