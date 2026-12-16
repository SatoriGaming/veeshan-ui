# Maintaining Veeshan UI

Terms in **bold** are defined in [GLOSSARY.md](../GLOSSARY.md).

## Day to day

| Task | Command |
|---|---|
| Build and check | `uv run veeshan build` (add `-v` to list warnings) |
| Put the build in the game | `uv run veeshan deploy`, then `/loadskin veeshan_ui` in game |
| Read the client's error log | `uv run veeshan check-log "<EQL folder>\UIErrors.txt"` |
| Make a map pack readable on the dark map | `uv run veeshan dark-maps Brewall` writes `maps\Brewall_Dark`; rerun it after updating the pack |
| Run the tooling's tests | `uv run pytest` |

`deploy` copies `dist/veeshan_ui` to `C:\Users\Public\Daybreak Game Company\Installed Games\EverQuest Legends\uifiles\veeshan_ui`, replacing whatever was there, so no stale files from older builds linger. It's only a copy: copying the folder by hand does the same thing. If the game is installed somewhere else, create `veeshan.local.toml` in the repo root:

```toml
eql_path = 'D:\Games\EverQuest Legends'
```

## When Daybreak ships a Game Release

1. Delete `reference/default_modern/` and put the updated client's copy (`<EQL folder>\uifiles\default_modern`) in its place. Copying over the top instead would keep files Daybreak has removed. Don't commit it yourself: the next step does.
2. Record it, using the date of the patch notes:
   ```sh
   uv run veeshan import-baseline --release 2026-12-15
   ```
   This compares the folder with the last committed one, writes `docs/upgrades/2026-12-15.md`, adds any new Controls to `skin/required-controls.toml`, and commits and tags `baseline-2026-12-15`.
3. Work through the upgrade report:
   - **Owned Files Daybreak changed**: see what changed with
     `git diff baseline-<previous> baseline-<new> -- reference/default_modern/<file>`
     (before 2026-12-15 the folder was `baseline/`)
     and carry the relevant parts into `skin/files/<file>`.
   - **New Controls (now Required)**: any Owned File missing one fails `veeshan build` until you add it.
4. Copy `<EQL folder>\uifiles\default\SIDL.xml` over `reference/SIDL.xml` too, and check `git diff` for new tags.
5. `uv run veeshan build`, then deploy, and load the skin in game.
6. Check `UIErrors.txt`. A clean load means the file is missing or empty.

## When the client reports UI Errors

```sh
uv run veeshan check-log UIErrors.txt           # grouped by Window, marked Owned or Baseline
uv run veeshan check-log UIErrors.txt --learn   # also record them as Required Controls
```

Errors in a **Baseline** Window mean the Baseline import is out of date or incomplete. Errors in an **Owned** Window mean our file is missing something the client needs. `--learn` makes sure `veeshan build` catches that Control from then on.

## Owning a file

To redesign a Window, copy its file from `reference/default_modern/` into `skin/files/` and edit it there. From then on, Veeshan owns the whole file (see [ADR-0002](adr/0002-full-skin-assembled-from-baseline.md)).

- Keep every Required Control.
- If you deliberately drop other Baseline Controls (`veeshan build -v` lists them), record them in `skin/dropped-controls.toml`:
  ```toml
  [TargetWindow]
  controls = ["TWDragBox1"]
  reason = "Dragging is handled by the title bar"
  ```
- Windows with many near-identical Variants are generated from one source per **Shape** (see [ADR-0001](adr/0001-generate-variants-from-shapes.md)). The generator arrives with the first Redesigned Window that needs it.

## Changing the look

- **A color, border or opacity everywhere:** edit `skin/tokens.toml`.
- **Which Baseline values become which token:** `skin/restyle.toml` (Restyle Rules). Only exact matches change.
- **Window borders and title bars:** `skin/frames.toml` (Frame Styles and which templates use them).
- **Buttons, title-bar buttons, scrollbars, checkboxes, radio buttons, tab lines, hotbar buttons:** `skin/controls.toml` (Control Looks and which Daybreak animations are redrawn with them; `files` lists windows that declare their own animations, such as the hotbars). After a Baseline import, skim the `EQUI_Animations.xml` diff for control animations Daybreak added or renamed; they keep Daybreak's art until a pattern matches them.
- **Which textures are generated:** `skin/textures.toml`. To replace one with hand-made art, drop a file with the same name into `skin/files/`; it wins.

- **A Redesigned Window generated from a Shape:** `skin/windows/<family>.toml` holds the design numbers and which Variant numbers to generate (ADR-0001). The buff windows live in `skin/windows/buffs.toml`. Other windows pair a `<name>.toml` (`[shape]`, `[design]`, `[colors]`, `[variants]`) with a Jinja template `<name>.xml.j2`, e.g. the player window. Generated files count as owned for `veeshan check`, so a Control Daybreak adds to one of those windows shows up as missing.
- **Where bag windows first open:** `skin/bags.toml` (Bag Layout), written into every Resolution Profile. Add a profile's screen size there when Daybreak adds a profile.
- **Spacing in a Window we don't own:** `skin/layout.toml` (Layout Adjustments). Each names the old value (`elements` takes a pattern to change a whole family, such as every spell gem label); if a Game Release changes it, the build stops with a message so you can re-check that window.

After a Baseline import, skim the diff for new colors Daybreak introduced. They stay Daybreak's until a Restyle Rule maps them.

## Making a release

1. Update `version` in `pyproject.toml` (semantic versioning: `0.x` until v1.0).
2. Commit, then `git tag v0.2.0 && git push --follow-tags`.
3. CI tests, builds and checks the skin, then publishes `veeshan_ui-v0.2.0.zip` to GitHub Releases, noting the Baseline it was built on.
