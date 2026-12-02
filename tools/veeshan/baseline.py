"""Import a Daybreak Game Release's default_modern as the new Baseline."""

from __future__ import annotations

import filecmp
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .build import owned_files
from .check import added_controls, load_control_map, write_control_map
from .config import Repo

RELEASE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REQUIRED_HEADER = """Required Controls: Controls the client is known to look up by name.
A Redesigned Window that leaves one out fails `veeshan check`.
Grown automatically by `veeshan import-baseline` (Controls Daybreak adds) and
`veeshan check-log --learn` (Controls named in a real UIErrors.txt)."""


@dataclass
class UpgradeReport:
    release: str
    previous: str | None
    added_files: list[str] = field(default_factory=list)
    removed_files: list[str] = field(default_factory=list)
    changed_files: list[str] = field(default_factory=list)
    owned_changed: list[str] = field(default_factory=list)
    owned_removed: list[str] = field(default_factory=list)
    new_controls: dict[str, set[str]] = field(default_factory=dict)

    def markdown(self) -> str:
        prev = self.previous or "none (first import)"
        out = [
            f"# Baseline {self.release}",
            "",
            f"Previous Baseline: {prev}.",
            "",
            "## Owned Files Daybreak changed",
            "",
            "Review each against the Baseline diff and carry the change into `skin/files/`.",
            "",
        ]
        out += [f"- `{f}`" for f in self.owned_changed] or ["None."]
        if self.owned_removed:
            out += ["", "## Owned Files Daybreak removed", ""]
            out += [f"- `{f}`" for f in self.owned_removed]
        out += ["", "## New Controls (now Required)", ""]
        out += [
            f"- **{w}**: " + ", ".join(f"`{c}`" for c in sorted(cs))
            for w, cs in sorted(self.new_controls.items())
        ] or ["None."]
        out += ["", "## Baseline files", ""]
        out += [f"- Added: {len(self.added_files)}", f"- Removed: {len(self.removed_files)}",
                f"- Changed: {len(self.changed_files)}"]
        for title, files in (("Added", self.added_files), ("Removed", self.removed_files)):
            if files:
                out += ["", f"### {title}", ""] + [f"- `{f}`" for f in files]
        if self.previous:
            out += ["", f"Full diff: `git diff baseline-{self.previous} baseline-{self.release} -- baseline/`"]
        return "\n".join(out) + "\n"


def _files(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def compare(repo: Repo, old: Path, new: Path, release: str, previous: str | None) -> UpgradeReport:
    report = UpgradeReport(release, previous)
    old_files = _files(old) if old.exists() else set()
    new_files = _files(new)
    report.added_files = sorted(new_files - old_files) if old_files else []
    report.removed_files = sorted(old_files - new_files)
    report.changed_files = sorted(
        f for f in old_files & new_files if not filecmp.cmp(old / f, new / f, shallow=False)
    )
    owned = {p.as_posix() for p in owned_files(repo)}
    report.owned_changed = sorted(owned & set(report.changed_files))
    report.owned_removed = sorted(owned & set(report.removed_files))
    if old_files:
        report.new_controls = added_controls(old, new)
    return report


def _git(repo: Repo, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo.root, check=True)


def import_baseline(repo: Repo, source: Path, release: str, commit: bool = True) -> UpgradeReport:
    if not RELEASE.match(release):
        raise SystemExit(f"--release must look like YYYY-MM-DD, got {release!r}")
    source = source.resolve()
    if not (source / "EQUI.xml").exists():
        raise SystemExit(f"{source} doesn't look like a skin folder (no EQUI.xml).")
    if source == repo.baseline.resolve():
        raise SystemExit("Point at a fresh copy of default_modern, not at baseline/ itself.")

    previous = repo.baseline_release()
    report = compare(repo, repo.baseline, source, release, previous)

    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "baseline"
        shutil.copytree(source, staged, ignore=shutil.ignore_patterns(".DS_Store", "Thumbs.db"))
        if repo.baseline.exists():
            shutil.rmtree(repo.baseline)
        shutil.move(staged, repo.baseline)
    repo.baseline_meta.write_text(
        f'# The Daybreak Game Release that baseline/ was copied from.\nrelease = "{release}"\n',
        encoding="utf-8",
    )

    if report.new_controls:
        required = load_control_map(repo.required_controls)
        for window, controls in report.new_controls.items():
            required.setdefault(window, set()).update(controls)
        write_control_map(repo.required_controls, required, REQUIRED_HEADER)

    repo.upgrades.mkdir(parents=True, exist_ok=True)
    report_path = repo.upgrades / f"{release}.md"
    report_path.write_text(report.markdown(), encoding="utf-8")

    if commit:
        paths = ["baseline", "baseline.toml", str(report_path.relative_to(repo.root))]
        if repo.required_controls.exists():
            paths.append(str(repo.required_controls.relative_to(repo.root)))
        _git(repo, "add", "--all", "--", *paths)
        _git(repo, "commit", "-m", f"Import Baseline {release}")
        _git(repo, "tag", f"baseline-{release}")
    return report
