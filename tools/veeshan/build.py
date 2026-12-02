"""Build the complete skin: the Baseline, with Owned Files laid over it."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from .config import BASELINE_SKIN_NAME, SKIN_NAME, Repo

_UISKIN = re.compile(rb"^(UISkin=)" + re.escape(BASELINE_SKIN_NAME.encode()) + rb"(\r?)$", re.M)


def owned_files(repo: Repo) -> list[Path]:
    """Owned Files as paths relative to the skin folder."""
    root = repo.owned_files
    if not root.exists():
        return []
    return sorted(
        p.relative_to(root) for p in root.rglob("*") if p.is_file() and p.name != ".gitkeep"
    )


def build(repo: Repo, out: Path | None = None) -> Path:
    if not (repo.baseline / "EQUI.xml").exists():
        raise SystemExit("baseline/ has no EQUI.xml. Run `veeshan import-baseline` first.")
    out = out or repo.build_dir
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(repo.baseline, out)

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
