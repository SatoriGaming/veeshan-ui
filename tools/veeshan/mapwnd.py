"""Map: the label search list sits beside the map instead of over it.

Daybreak's search list is in a HorizontalLayoutBox with a spacer, drawn over the
map render area. Here the render area becomes the box's last piece: the box lays
the list and the map side by side, so the map gives up the list's width while a
search is showing and takes the full width when the list is hidden.
"""

from __future__ import annotations

import re
from pathlib import Path

from .inventory import _block, _edit

FILES = "EQUI_MapViewWnd*.xml"


def _pieces(body: str, old: str, new: str | None) -> str:
    pat = rf"(\r?\n[ \t]*)<Pieces>{re.escape(old)}</Pieces>[ \t]*"
    repl = (lambda m: f"{m.group(1)}<Pieces>{new}</Pieces>") if new else ""
    out, n = re.subn(pat, repl, body, count=1)
    if not n:
        raise SystemExit(f"Map: no <Pieces>{old}</Pieces>; Daybreak changed the map window.")
    return out


def rearrange(text: str) -> str:
    text = _edit(text, "MVW_SearchLayout", lambda b: _pieces(b, "MVW_Spacer", "Screen:MVW_MapRenderArea"))
    text = _edit(text, "MVW_SearchLayout", lambda b: b.replace(
        "<Spacing>", "<ResizeLast>true</ResizeLast>\r\n\t\t<Spacing>", 1))
    _block(text, "MVW_MapRenderArea")
    return _edit(text, "MapViewWnd", lambda b: _pieces(b, "Screen:MVW_MapRenderArea", None))


def apply_map(out_dir: Path) -> list[str]:
    done = []
    for path in sorted(out_dir.glob(FILES)):
        text = path.read_bytes().decode("latin-1")
        path.write_bytes(rearrange(text).encode("latin-1"))
        done.append(path.name)
    return done  # none in a minimal test Baseline
