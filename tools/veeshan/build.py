"""Build the complete skin: the Baseline, with Owned Files laid over it."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from . import buffs, shapes
from .auction import apply_auction
from .bags import apply_bags
from .inventory import apply_inventory
from .pet import apply_pet
from .ring import apply_ring
from .controls import apply_controls
from .cursors import apply_cursors
from .frames import apply_frames
from .layout import apply_layout
from .map import apply_map
from .config import BASELINE_SKIN_NAME, OS_JUNK, SKIN_NAME, Repo
from .restyle import Rules, restyle_dir
from .textures import generate
from .tokens import Tokens

_UISKIN = re.compile(rb"^(UISkin=)" + re.escape(BASELINE_SKIN_NAME.encode()) + rb"(\r?)$", re.M)


def owned_files(repo: Repo) -> list[Path]:
    """Owned Files as paths relative to the skin folder."""
    root = repo.owned_files
    if not root.exists():
        return []
    return sorted(
        p.relative_to(root) for p in root.rglob("*") if p.is_file() and p.name != ".gitkeep"
    )


def redesigned_files(repo: Repo) -> list[str]:
    """Files written whole by Veeshan: Owned Files plus generated Variants."""
    return sorted({p.name for p in owned_files(repo)} | set(buffs.files(repo.skin)) | set(shapes.files(repo.skin)))


def build(repo: Repo, out: Path | None = None) -> Path:
    if not (repo.baseline / "EQUI.xml").exists():
        raise SystemExit("reference/default_modern has no EQUI.xml. Copy the game's default_modern folder there.")
    out = out or repo.build_dir
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(repo.baseline, out, ignore=shutil.ignore_patterns(*OS_JUNK))

    tokens_path = repo.skin / "tokens.toml"
    if tokens_path.exists():
        tokens = Tokens.load(tokens_path)
        if (repo.skin / "restyle.toml").exists():
            restyle_dir(out, Rules.load(repo.skin / "restyle.toml", tokens))
        if (repo.skin / "textures.toml").exists():
            generate(repo.skin / "textures.toml", tokens, repo.baseline, out)
        if (repo.skin / "frames.toml").exists():
            apply_frames(repo.skin / "frames.toml", tokens, out)
        if (repo.skin / "controls.toml").exists():
            apply_controls(repo.skin / "controls.toml", tokens, out)
        if (repo.skin / "cursors.toml").exists():
            apply_cursors(repo.skin / "cursors.toml", tokens, out)
        # Redesigned Windows generated from Shapes (ADR-0001).
        buffs.generate(repo.skin, tokens, out)
        shapes.generate(repo.skin, tokens, out)

    if (repo.skin / "layout.toml").exists():
        apply_layout(repo.skin / "layout.toml", out)
    if (repo.skin / "windows" / "inventory.toml").exists():
        apply_inventory(repo.skin / "windows" / "inventory.toml", out)
    if (repo.skin / "windows" / "pet.toml").exists():
        apply_pet(repo.skin / "windows" / "pet.toml", out, tokens if tokens_path.exists() else None)
    if tokens_path.exists() and (repo.skin / "windows" / "auction.toml").exists():
        apply_auction(repo.skin / "windows" / "auction.toml", out, tokens)
    if tokens_path.exists() and (repo.skin / "windows" / "map.toml").exists():
        apply_map(repo.skin / "windows" / "map.toml", out, tokens)
    if (repo.skin / "bags.toml").exists():
        apply_bags(repo.skin / "bags.toml", out)

    if (repo.skin / "ring.toml").exists():
        apply_ring(repo.skin / "ring.toml", out)

    # Owned Files last: a hand-made file always wins over a generated or restyled one.
    for rel in owned_files(repo):
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.owned_files / rel, target)

    # Resolution Profiles name the skin they belong to.
    for ini in out.glob("*.ini"):
        data = ini.read_bytes()
        new = _UISKIN.sub(rb"\g<1>" + SKIN_NAME.encode() + rb"\g<2>", data)
        if new != data:
            ini.write_bytes(new)
    return out
