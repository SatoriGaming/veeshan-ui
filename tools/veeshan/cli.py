"""`veeshan` command line: build, check, deploy and maintain the skin."""

from __future__ import annotations

import argparse
import sys
from importlib.metadata import version as pkg_version
from pathlib import Path

from . import uilog
from .baseline import REQUIRED_HEADER, import_baseline
from .build import build, owned_files, redesigned_files
from .check import ERROR, check, load_control_map, write_control_map
from .config import Repo
from .darkmaps import make_dark_copy
from .deploy import deploy, package
from .skinxml import parse_file
from .tokens import Tokens


def _run_check(repo: Repo, verbose: bool) -> int:
    owned = {name for name in redesigned_files(repo) if name.lower().endswith(".xml")}
    problems = check(
        repo.baseline,
        repo.build_dir,
        required=load_control_map(repo.required_controls),
        dropped=load_control_map(repo.dropped_controls),
        only_files=owned,
    )
    errors = [p for p in problems if p.severity == ERROR]
    warnings = [p for p in problems if p.severity != ERROR]
    for p in errors + (warnings if verbose else []):
        print(p)
    if warnings and not verbose:
        print(f"{len(warnings)} warning(s): Baseline Controls left out of Owned Files "
              "(run `veeshan check -v` to list them, or acknowledge them in "
              "skin/dropped-controls.toml).")
    print(f"check: {len(errors)} error(s), {len(warnings)} warning(s), "
          f"{len(owned)} Owned XML file(s) compared.")
    return 1 if errors else 0


def cmd_build(repo: Repo, args: argparse.Namespace) -> int:
    out = build(repo)
    print(f"built {out.relative_to(repo.root)} on Baseline {repo.baseline_release()} "
          f"with {len(owned_files(repo))} Owned File(s) and {len(redesigned_files(repo)) - len(owned_files(repo))} generated Variant(s)")
    return 0 if args.no_check else _run_check(repo, args.verbose)


def cmd_check(repo: Repo, args: argparse.Namespace) -> int:
    if not (repo.build_dir / "EQUI.xml").exists():
        build(repo)
    return _run_check(repo, args.verbose)


def cmd_deploy(repo: Repo, args: argparse.Namespace) -> int:
    build(repo)
    if _run_check(repo, verbose=False):
        print("Not deploying: fix the errors above first.")
        return 1
    target = deploy(repo, Path(args.eql_path) if args.eql_path else None)
    print(f"deployed to {target}\nIn game: /loadskin veeshan_ui")
    return 0


def cmd_dark_maps(repo: Repo, args: argparse.Namespace) -> int:
    eql = Path(args.eql_path) if args.eql_path else repo.eql_path()
    background = Tokens.load(repo.skin / "tokens.toml").color("map.dark")
    target, count = make_dark_copy(eql / "maps" / args.pack, background)
    print(f"{count} map file(s) written to {target}\nIn game: pick {target.name} in the map window's dropdown")
    return 0


def cmd_package(repo: Repo, args: argparse.Namespace) -> int:
    build(repo)
    if _run_check(repo, verbose=False):
        return 1
    print(f"packaged {package(repo, args.version or 'v' + pkg_version('veeshan-ui'))}")
    return 0


def cmd_import(repo: Repo, args: argparse.Namespace) -> int:
    report = import_baseline(repo, Path(args.source) if args.source else None, args.release, commit=not args.no_commit)
    print(report.markdown())
    print(f"Report saved to docs/upgrades/{args.release}.md")
    return 0


def _window_files(build_dir: Path) -> dict[str, str]:
    where: dict[str, str] = {}
    for path in sorted(build_dir.glob("*.xml")):
        for window in parse_file(path).windows():
            where.setdefault(window, path.name)
    return where


def cmd_check_log(repo: Repo, args: argparse.Namespace) -> int:
    errors = uilog.parse(Path(args.log))
    if not errors:
        print("No UI Errors. Clean load.")
        return 0
    owned = {p.name for p in owned_files(repo)}
    where = _window_files(repo.build_dir) if (repo.build_dir / "EQUI.xml").exists() else {}
    by_window: dict[str, list[uilog.UIError]] = {}
    for e in errors:
        by_window.setdefault(e.window, []).append(e)
    for window, items in sorted(by_window.items()):
        file = where.get(window, "?")
        tag = "Owned" if file in owned else "Baseline"
        print(f"{window or '(other)'}  [{file}, {tag}]")
        for e in items:
            print(f"    {e.control or e.raw}")
    if args.learn:
        required = load_control_map(repo.required_controls)
        for e in errors:
            if e.control:
                required.setdefault(e.window, set()).add(e.control)
        write_control_map(repo.required_controls, required, REQUIRED_HEADER)
        print(f"Recorded {sum(1 for e in errors if e.control)} Required Control(s).")
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="veeshan", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("build", help="build dist/veeshan_ui and check it")
    p.add_argument("--no-check", action="store_true")
    p.add_argument("-v", "--verbose", action="store_true", help="list warnings too")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("check", help="check the build against the Baseline")
    p.add_argument("-v", "--verbose", action="store_true", help="list warnings too")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("deploy", help="build, check, and copy into the game's uifiles")
    p.add_argument("--eql-path", help="EverQuest Legends install folder (overrides config)")
    p.set_defaults(func=cmd_deploy)

    p = sub.add_parser("dark-maps", help="copy a map pack with its dark lines lightened, for the dark map")
    p.add_argument("pack", nargs="?", default="Brewall", help="folder in the game's maps folder (default: Brewall)")
    p.add_argument("--eql-path", help="EverQuest Legends install folder (overrides config)")
    p.set_defaults(func=cmd_dark_maps)

    p = sub.add_parser("package", help="build, check, and zip for a GitHub Release")
    p.add_argument("--version", help="e.g. v0.1.0 (defaults to pyproject version)")
    p.set_defaults(func=cmd_package)

    p = sub.add_parser("import-baseline", help="import a Game Release's default_modern")
    p.add_argument("source", nargs="?",
                   help="a default_modern folder to copy in (default: what's already in reference/default_modern)")
    p.add_argument("--release", required=True, help="Game Release date, YYYY-MM-DD")
    p.add_argument("--no-commit", action="store_true", help="don't commit or tag")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("check-log", help="summarise a UIErrors.txt from the client")
    p.add_argument("log", help="path to UIErrors.txt")
    p.add_argument("--learn", action="store_true", help="record its Controls as Required")
    p.set_defaults(func=cmd_check_log)

    args = parser.parse_args(argv)
    return args.func(Repo.find(), args)


if __name__ == "__main__":
    sys.exit(main())
