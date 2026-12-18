import io
import struct
from pathlib import Path

from PIL import Image

from veeshan.cursors import apply_cursors
from veeshan.tokens import Tokens

ROOT = Path(__file__).parent.parent
STOCK = sorted(p.name for p in (ROOT / "reference/default_modern").glob("*.cur"))


def test_every_stock_cursor_is_replaced_with_a_readable_cur(tmp_path):
    made = apply_cursors(ROOT / "skin/cursors.toml", Tokens.load(ROOT / "skin/tokens.toml"), tmp_path)
    assert sorted(made) == STOCK
    for name in made:
        data = (tmp_path / name).read_bytes()
        reserved, kind, count = struct.unpack("<HHH", data[:6])
        w, h, _, _, hx, hy, size, offset = struct.unpack("<BBBBHHII", data[6:22])
        assert (reserved, kind, count, w, h) == (0, 2, 1, 32, 32)
        assert offset + size == len(data)
        img = Image.open(io.BytesIO(data)).convert("RGBA")
        # the hotspot is on the drawn shape, not in empty space
        assert img.getpixel((hx, hy))[3] > 0, name
        assert img.getpixel((31, 0))[3] == 0, name
