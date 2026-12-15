"""Repo layout and per-machine settings."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

SKIN_NAME = "veeshan_ui"
BASELINE_SKIN_NAME = "default_modern"
OS_JUNK = (".DS_Store", "Thumbs.db")
DEFAULT_EQL_PATH = r"C:\Users\Public\Daybreak Game Company\Installed Games\EverQuest Legends"


@dataclass(frozen=True)
class Repo:
    root: Path

    @classmethod
    def find(cls, start: Path | None = None) -> Repo:
        here = (start or Path.cwd()).resolve()
        for candidate in (here, *here.parents):
            if (candidate / "baseline.toml").exists() or (candidate / "pyproject.toml").exists():
                if (candidate / "skin").is_dir():
                    return cls(candidate)
        raise SystemExit("Not inside the Veeshan UI repo (no skin/ folder found).")

    @property
    def baseline(self) -> Path:
        return self.root / "reference" / BASELINE_SKIN_NAME

    @property
    def baseline_meta(self) -> Path:
        return self.root / "baseline.toml"

    @property
    def skin(self) -> Path:
        return self.root / "skin"

    @property
    def owned_files(self) -> Path:
        return self.skin / "files"

    @property
    def required_controls(self) -> Path:
        return self.skin / "required-controls.toml"

    @property
    def dropped_controls(self) -> Path:
        return self.skin / "dropped-controls.toml"

    @property
    def dist(self) -> Path:
        return self.root / "dist"

    @property
    def build_dir(self) -> Path:
        return self.dist / SKIN_NAME

    @property
    def upgrades(self) -> Path:
        return self.root / "docs" / "upgrades"

    def baseline_release(self) -> str | None:
        if not self.baseline_meta.exists():
            return None
        return tomllib.loads(self.baseline_meta.read_text(encoding="utf-8")).get("release")

    def eql_path(self) -> Path:
        """The EverQuest Legends install folder, overridable in veeshan.local.toml."""
        local = self.root / "veeshan.local.toml"
        if local.exists():
            value = tomllib.loads(local.read_text(encoding="utf-8")).get("eql_path")
            if value:
                return Path(value)
        return Path(DEFAULT_EQL_PATH)
