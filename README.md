# Veeshan UI

A custom interface skin for **EverQuest Legends**: dark, compact and easy to read, and kept current with every Game Release.

> **Status: early development (M0).** The current build is Daybreak's stock `default_modern` skin repackaged under the Veeshan name, which proves the build pipeline works. The Veeshan look arrives in later milestones (see [Roadmap](#roadmap)).

## Install

1. Download `veeshan_ui-<version>.zip` from the [latest release](../../releases/latest).
2. Extract it into your EverQuest Legends `uifiles` folder, so you end up with:
   ```
   C:\Users\Public\Daybreak Game Company\Installed Games\EverQuest Legends\uifiles\veeshan_ui\
   ```
3. In game, type `/loadskin veeshan_ui`. Or pick **Veeshan UI** from the skin options.

Every release notes the **Baseline** (the Daybreak Game Release) it was built on. If the game has been patched since, you might see a `UIErrors.txt` in your game folder until a new Veeshan release comes out. Please open an issue and attach the file.

## Roadmap

| Milestone | What you get |
|---|---|
| **M0 — Scaffold** | Build, check and deploy tooling; Baseline tracking; CI and release zips |
| **M1 — Design Tokens** | The Veeshan palette and a visual preview |
| **M2 — Global restyle** | Every window takes on the Veeshan look |
| **M3 — Redesigned Windows** | New layouts for unit frames, buffs, casting, inventory and more |
| **M4 — Resolution Profiles** | 1440 (incl. ultrawide), 4K and 1080 layouts, and **v1.0.0** |

## Developing

Veeshan UI is built, not hand-copied. The repo keeps Daybreak's stock skin unchanged in `baseline/` and only the files Veeshan changes in `skin/`. A build combines the two into a complete skin, so windows we haven't touched always match the current game.

```
baseline/            Daybreak's default_modern, exactly as shipped (one git tag per Game Release)
baseline.toml        which Game Release baseline/ came from
skin/files/          Owned Files: Veeshan's versions of skin files, replacing the Baseline's
skin/required-controls.toml   Controls the client is known to look up by name
skin/dropped-controls.toml    Controls a Redesigned Window deliberately leaves out
tools/veeshan/       the `veeshan` command
docs/adr/            why things are the way they are
docs/upgrades/       a report for every Baseline import
GLOSSARY.md          the project's vocabulary. Start here.
```

You need [uv](https://docs.astral.sh/uv/) and git. Then:

```sh
uv sync                    # install the tooling
uv run veeshan build       # build dist/veeshan_ui and check it for UI Errors
uv run veeshan deploy      # build, check, copy into the game's uifiles (Windows)
uv run pytest              # run the tooling's tests
```

Maintenance tasks (new Game Releases, reading `UIErrors.txt`, making a release) are covered in [docs/maintaining.md](docs/maintaining.md).

## Credits and license

Visual inspiration: SpinUI / SpinUI Reloaded.

Veeshan UI's own files and tooling are MIT-licensed (see [LICENSE](LICENSE)). EverQuest Legends and the stock `default_modern` skin are the property of Daybreak Game Company. Veeshan UI is a fan project and is not affiliated with or endorsed by Daybreak.
