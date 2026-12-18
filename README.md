# Veeshan UI

A custom interface skin for **EverQuest Legends**: dark, compact and easy to read, and kept current with every Game Release.

**Current release: [v1.4.0](../../releases/latest), up to date with Rulers of Kunark** (Game Release 2026-12-16).

![Veeshan UI in game at 3440x1440](docs/images/overview.jpg)

## What you get

- **One look everywhere.** Every window gets the Veeshan palette, frames, buttons, checkboxes and scrollbars, so windows Veeshan hasn't redesigned still match.
- **Unit frames.** Player and target windows the same height, built to sit side by side. Big, bold health, mana and endurance numbers; level and class tucked into the header; a target of target row with its level and class.
- **Group and extended target.** Compact health bars in the same style, with pets in their own color so they read apart from players.
- **Buffs and songs.** Bigger icons, names beside them, and time left on each icon that turns orange under a minute and red under 15 seconds.
- **Casting bar.** A wide, clean bar with the spell name.
- **Inventory.** The equipment page laid out around its edges with every stat group visible at once, so it never scrolls.
- **Bank.** Your banker, money and buttons in a column, with the bag slots beside them.
- **Pet window.** Taller health and target bars, with buffs clear of the frame.
- **Map.** A parchment or slate background, switched with one click.
- **Target ring.** The 3D ring under your target redrawn as a herringbone of leaves pointing in at it, flowing faster the tougher the con.
- **Cursors.** Gold pointer, move and resize cursors with a dark edge; red to attack, grey when out of reach.
- **Combat Overlay.** Daybreak's Aggro Meter redrawn as a thin strip for the middle of the screen: target health, its cast bar and your aggro.
- **Ready for Rulers of Kunark.** The new Combat Text options (Text, Anchors and Motion tabs), floating text anchors, the pet buff timer and counter options, and Alt + right-click slider entry all load cleanly in the Veeshan look.
- **Easy to read.** Consider colors follow your Options › Interface › Colors settings, and gauge numbers get a drop shadow.

Your windows stay where you put them: Veeshan UI changes how windows look, not where your character keeps them.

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
| **M3 — Redesigned Windows** | New layouts for unit frames, buffs, casting, inventory, bank, pet and more |
| **v1.0.0** | The first full release |

After v1.0.0, each Game Release gets a matching Veeshan release:

| Release | Game Release | Notes |
|---|---|---|
| **v1.4.0** | 2026-12-16, Rulers of Kunark | Gold Veeshan cursors (red to attack, grey out of reach), and a herringbone leaf pattern for the 3D target ring |
| **v1.3.0** | 2026-12-16, Rulers of Kunark | Map window: clearer light and dark backgrounds, and a one-click button to switch between them |
| **v1.2.2** | 2026-12-16, Rulers of Kunark | Updated for the December 16 patch: the Rewards window says when there is nothing to claim |
| **v1.2.1** | 2026-12-15, Rulers of Kunark | Updated for the December 15 patch: Source column in the Actions window's spell list, Auto Show Crawl Progress option, more room for damage values in item tooltips |
| **v1.2.0** | 2026-12-08, Rulers of Kunark | Larger player, target and pet windows with bigger buffs (12 to a row), stacked XP and AA, target bars aligned with the player's; Extended Targets wraps into columns as you resize it; larger Spell and Song Effects; inventory slot and deity box fixes |
| **v1.1.1** | 2026-12-08, Rulers of Kunark | Wider quest tracker (Task Overlay) so steps fit on one line, player and target HP bars in the pet's deeper red |
| **v1.1.0** | 2026-12-08, Rulers of Kunark | Redesigned Auction House, dragon-scale 3D target ring (smaller, speed by con), resizable Options window, cleaner empty hotbar slots |
| **v1.0.2** | 2026-12-08, Rulers of Kunark | White player and target text, % on XP and AA, highlighted active pet commands, clearer casting and endurance bars |
| **v1.0.1** | 2026-12-08, Rulers of Kunark | New Combat Text options and floating text anchors, pet buff options, slider value entry |
| **v1.0.0** | 2026-12-01 | First full release |

## Developing

Veeshan UI is built, not hand-copied. The repo keeps Daybreak's stock skin unchanged in `reference/default_modern/` and only the files Veeshan changes in `skin/`. A build combines the two into a complete skin, so windows we haven't touched always match the current game.

```
reference/default_modern/     Daybreak's skin, exactly as shipped (one git tag per Game Release)
baseline.toml        which Game Release reference/default_modern/ came from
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
