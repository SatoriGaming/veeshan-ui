"""Copy a build into the game's uifiles folder, and zip it for GitHub Releases."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from .config import SKIN_NAME, Repo


def deploy(repo: Repo, eql_path: Path | None = None) -> Path:
    eql = eql_path or repo.eql_path()
    uifiles = eql / "uifiles"
    if not uifiles.is_dir():
        raise SystemExit(
            f"No uifiles folder at {uifiles}.\n"
            "Set eql_path in veeshan.local.toml, or copy dist/veeshan_ui into uifiles yourself."
        )
    if not (repo.build_dir / "EQUI.xml").exists():
        raise SystemExit("Nothing to deploy. Run `veeshan build` first.")
    target = uifiles / SKIN_NAME
    if target.exists():
        shutil.rmtree(target)  # only ever our own skin folder, so no stale files linger
    shutil.copytree(repo.build_dir, target)
    return target


def package(repo: Repo, version: str) -> Path:
    if not (repo.build_dir / "EQUI.xml").exists():
        raise SystemExit("Nothing to package. Run `veeshan build` first.")
    out = repo.dist / f"{SKIN_NAME}-{version}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(repo.build_dir.rglob("*")):
            if path.is_file():
                zf.write(path, Path(SKIN_NAME) / path.relative_to(repo.build_dir))
    return out
