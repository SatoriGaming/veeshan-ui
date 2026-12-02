"""Find UI Errors before the client does, by comparing a built skin with its Baseline.

The client looks up only some of a Window's Controls by name, and the XML doesn't
say which. So a missing Control is an *error* only when it's a Required Control
(learned from real UIErrors.txt logs, or added by Daybreak in a Game Release);
otherwise it's a *warning*, silenced by listing it in ``skin/dropped-controls.toml``.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .skinxml import includes, parse_file

ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True, order=True)
class Problem:
    severity: str
    file: str
    window: str
    kind: str  # missing-file | missing-include | missing-window | missing-control
    name: str

    def __str__(self) -> str:
        match self.kind:
            case "missing-file":
                msg = "file is in the Baseline but not in the build"
            case "missing-include":
                msg = f"<Include>{self.name}</Include> from the Baseline is missing or has no file"
            case "missing-window":
                msg = f"Window {self.name} is missing"
            case _:
                msg = f"Could not find child {self.name} in window {self.window}"
        return f"{self.severity:7} {self.file}: {msg}"


ControlMap = dict[str, set[str]]


def load_control_map(path: Path) -> ControlMap:
    """Read a ``{Window: controls = [...]}`` TOML file (required or dropped Controls)."""
    if not path.exists():
        return {}
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return {window: set(entry.get("controls", [])) for window, entry in data.items()}


def write_control_map(path: Path, controls: ControlMap, header: str) -> None:
    lines = [f"# {line}" if line else "#" for line in header.splitlines()]
    for window in sorted(controls):
        if not controls[window]:
            continue
        lines += ["", f"[{window}]", "controls = ["]
        lines += [f'    "{name}",' for name in sorted(controls[window])]
        lines.append("]")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def check(
    baseline_dir: Path,
    build_dir: Path,
    required: ControlMap | None = None,
    dropped: ControlMap | None = None,
    only_files: set[str] | None = None,
) -> list[Problem]:
    """Every Baseline file, Include, Window and Control should still exist in the build.

    ``only_files`` limits the Control comparison (e.g. to Owned Files). A file that is
    byte-identical to the Baseline can't lose Controls, so this only saves time.
    """
    required = required or {}
    dropped = dropped or {}
    problems: list[Problem] = []

    built_includes = includes(build_dir)
    for inc in includes(baseline_dir):
        # Some includes (SIDL.xml) aren't shipped in the skin; the client finds them in
        # uifiles/default. Only Baseline-shipped files must be present.
        if not (baseline_dir / inc).exists():
            continue
        if inc not in built_includes or not (build_dir / inc).exists():
            problems.append(Problem(ERROR, "EQUI.xml", "", "missing-include", inc))

    for other in sorted(baseline_dir.iterdir()):
        if other.is_file() and not (build_dir / other.name).exists():
            problems.append(Problem(ERROR, other.name, "", "missing-file", other.name))

    for base_path in sorted(baseline_dir.glob("*.xml")):
        name = base_path.name
        built_path = build_dir / name
        if not built_path.exists() or (only_files is not None and name not in only_files):
            continue
        base, built = parse_file(base_path), parse_file(built_path)
        for window in base.windows():
            if window not in built.elements:
                problems.append(Problem(ERROR, name, window, "missing-window", window))
                continue
            must = required.get(window, set())
            allowed = dropped.get(window, set())
            for control in base.controls(window) - built.controls(window):
                if control in must:
                    problems.append(Problem(ERROR, name, window, "missing-control", control))
                elif control not in allowed:
                    problems.append(Problem(WARNING, name, window, "missing-control", control))

    return sorted(problems)


def added_controls(old_dir: Path, new_dir: Path) -> ControlMap:
    """Controls present in a new Baseline's Windows that the old Baseline didn't have."""
    added: ControlMap = {}
    for new_path in sorted(new_dir.glob("*.xml")):
        old_path = old_dir / new_path.name
        if not old_path.exists():
            continue  # a brand-new Window file; nothing of ours can be built on it yet
        new, old = parse_file(new_path), parse_file(old_path)
        for window in new.windows():
            if window not in old.elements:
                continue
            fresh = new.controls(window) - old.controls(window)
            if fresh:
                added.setdefault(window, set()).update(fresh)
    return added
