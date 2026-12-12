"""Pet window: resize the pet status row in Daybreak's own file (see skin/windows/pet.toml).

The client clones the pet panel and lays out the buttons, so the file stays
Daybreak's. The status row gets taller bars; the status box, buff area, panel
and window grow by the same amount so the buffs keep their room.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

from .inventory import _block, _edit, setting, size
from .tokens import Tokens

OLD_STATUS = 32  # Daybreak's status row: its target bar ends 32px down
OLD_SLOT = 23  # Daybreak's buff button: a 21px icon and a 1px edge


def _int(text: str, item: str, tag: str) -> int:
    m = re.search(rf"<{tag}>(-?\d+)</{tag}>", _block(text, item).group(0))
    if not m:
        raise SystemExit(f"pet.toml: {item} has no <{tag}>")
    return int(m.group(1))


def _flag(text: str, item: str, tag: str) -> bool:
    return f"<{tag}>true</{tag}>" in _block(text, item).group(0)


def _add(text: str, item: str, tag: str, delta: int) -> str:
    return setting(text, item, tag, str(_int(text, item, tag) + delta))


def _box(text: str, item: str, top: int, height: int) -> str:
    text = setting(text, item, "TopAnchorOffset", str(top))
    return setting(text, item, "BottomAnchorOffset", str(top + height))


def status_height(d: dict) -> int:
    return d["top"] + d["hp_height"] + d["row_gap"] + d["target_height"]


def rearrange(text: str, d: dict) -> str:
    hp_t, hp_h = d["top"], d["hp_height"]
    tg_t, tg_h = hp_t + hp_h + d["row_gap"], d["target_height"]
    text = _box(text, "PIW_PetRowGauge", hp_t, hp_h)
    text = _box(text, "PIW_PetCellName", hp_t, hp_h)
    text = _box(text, "PIW_PetCellPct", hp_t, hp_h)
    text = _box(text, "PIW_PetControlCheck", hp_t + (hp_h - d["checkbox"]) // 2, d["checkbox"])
    text = _box(text, "PIW_PetClose", hp_t + (hp_h - d["close"]) // 2, d["close"])
    text = _box(text, "PIW_PetCellTargetIndicator", tg_t + (tg_h - d["indicator"]) // 2, d["indicator"])
    text = _box(text, "PIW_PetCellTarget", tg_t, tg_h)

    grow = status_height(d) - OLD_STATUS
    has_buffs = re.search(r'item="PIW_PetBuffArea"', text) is not None
    buff_grow = 0
    if has_buffs:
        # Bigger icons: the same rows, each taller by as much as an icon grew.
        area = _block(text, "PIW_PetBuffArea").group(0)
        top, bottom = (int(re.search(rf"<{t}>(-?\d+)<", area).group(1)) for t in ("TopAnchorOffset", "BottomAnchorOffset"))
        rows = round(abs(top - bottom) / OLD_SLOT)
        buff_grow = rows * (d["buff_icon"] + 2 - OLD_SLOT)
        text = size(text, "PIW_PetBuff_Template", d["buff_icon"] + 2, d["buff_icon"] + 2)
        text = _edit(text, "PIW_PetBuff_Template", lambda b: re.sub(
            r"(<DecalSize>\s*<CX>)\d+(</CX>\s*<CY>)\d+", rf"\g<1>{d['buff_icon']}\g<2>{d['buff_icon']}", b, count=1))
        text = setting(text, "PIW_PetBuff_Template", "Font", str(d["buff_font"]))
    panel_grow = grow + (d["buff_gap"] + buff_grow if has_buffs else 0)
    if not _flag(text, "PIW_PetStatus", "TopAnchorToTop"):
        # Buffs on top: the status row is measured up from the panel's bottom, the buffs above it.
        text = _add(text, "PIW_PetStatus", "TopAnchorOffset", grow)
        text = _add(text, "PIW_PetBuffArea", "TopAnchorOffset", grow + d["buff_gap"] + buff_grow)
        text = _add(text, "PIW_PetBuffArea", "BottomAnchorOffset", grow + d["buff_gap"])
    elif has_buffs:
        # Buffs on bottom: the status row is measured down from the top, the buffs below it.
        text = _add(text, "PIW_PetStatus", "BottomAnchorOffset", grow)
        text = _add(text, "PIW_PetBuffArea", "TopAnchorOffset", grow + d["buff_gap"])
        text = _add(text, "PIW_PetBuffArea", "BottomAnchorOffset", grow + d["buff_gap"] + buff_grow)
    # No buffs: the status row fills the panel, which grows below.
    if has_buffs:
        text = setting(text, "PIW_PetBuffArea", "LeftAnchorOffset", str(d["buff_left"]))

    # Daybreak's backing reaches 1-2px past the window's sides and bottom; our frame
    # is drawn at its edge, so the right border was cut off. Keep it inside.
    for tag in ("LeftAnchorOffset", "RightAnchorOffset", "BottomAnchorOffset"):
        text = setting(text, "PetInfoBacking", tag, "0")

    m = re.search(r"<Size>\s*<CX>(\d+)</CX>\s*<CY>(\d+)</CY>", _block(text, "PIW_PetPanel").group(0))
    text = size(text, "PIW_PetPanel", int(m.group(1)), int(m.group(2)) + panel_grow)
    m = re.search(r"<Size>\s*<CX>(\d+)</CX>\s*<CY>(\d+)</CY>", _block(text, "PetInfoWindow").group(0))
    text = size(text, "PetInfoWindow", d["width"], int(m.group(2)) + panel_grow)
    return _add(text, "PetInfoWindow", "MinVSize", panel_grow)


_COMMAND = re.compile(r'<Button item="PIW_Pet\d+_Button">.*?</Button>', re.S)


def style_commands(text: str, on: tuple[int, int, int], template: str | None = None) -> str:
    """The command buttons (Attack, Back, ...): the active one's text in ``on``, and its art from ``template``.

    The client checks the button of the command in effect; a checked button
    draws its text in the pressed colour (the restyle adds one) and its
    template's Pressed art.
    """
    r, g, b = on

    def one(m: re.Match[str]) -> str:
        body = m.group(0)
        if template:
            body = re.sub(r"<Template>[^<]*</Template>", f"<Template>{template}</Template>", body, count=1)
        body, n = re.subn(
            r"(<PressedColor>\s*<R>)\d+(</R>\s*<G>)\d+(</G>\s*<B>)\d+(</B>)",
            rf"\g<1>{r}\g<2>{g}\g<3>{b}\g<4>", body, count=1,
        )
        if not n:
            raise SystemExit("pet.toml: a pet command button has no <PressedColor> (the restyle adds it)")
        return body

    new, n = _COMMAND.subn(one, text)
    if not n:
        raise SystemExit("pet.toml: Daybreak's pet window has no PIW_Pet<n>_Button command buttons")
    return new


def apply_pet(spec_path: Path, out_dir: Path, tokens: Tokens | None = None) -> list[str]:
    spec = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    buttons = spec.get("buttons", {})
    on = buttons.get("on_text")
    done = []
    for name in spec["rearrange"]["files"]:
        path = out_dir / name
        text = rearrange(path.read_bytes().decode("latin-1"), spec["design"])
        if on and tokens:
            text = style_commands(text, tokens.color(on), buttons.get("template"))
        path.write_bytes(text.encode("latin-1"))
        done.append(name)
    return done
