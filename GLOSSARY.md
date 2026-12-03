# Veeshan UI

An original custom interface skin for EverQuest Legends. It is built on Daybreak's current stock skin and designed from scratch, taking cues from SpinUI Reloaded without being derived from it.

## Language

### Skins

**Veeshan UI**:
The custom skin this project produces. It is a complete skin that the game client loads by name.
_Avoid_: Spin, the fork, the mod

**Baseline**:
Daybreak's `default_modern` skin as shipped with one specific Game Release. Every Veeshan UI build is built on exactly one Baseline.
_Avoid_: source, default, stock UI, upstream

**Reference Skin**:
SpinUI Reloaded. It is used only as inspiration for layout, palette and feel. Nothing in Veeshan UI inherits from it.
_Avoid_: base, parent, upstream, fork

**Game Release**:
A dated Daybreak update to EverQuest Legends (e.g. 2026-12-01) that may change the Baseline.
_Avoid_: patch (when talking about the UI's own versions), version

### Skin structure

**Window**:
A top-level in-game UI panel identified by its screen name (e.g. `MerchantWnd`, `PetInfoWindow`).
_Avoid_: screen, frame, panel

**Control**:
A named child element inside a Window that the client looks up by name (e.g. `FIW_EquippableCheckbox`). A missing Control is a UI Error.
_Avoid_: child, widget, element

**Variant**:
One of several numbered alternative layouts of the same Window (e.g. `PlayerWindow` variants 0–6). A Resolution Profile selects one Variant per Window.
_Avoid_: version, style, alt

**Resolution Profile**:
A per-resolution layout file that sets Window positions, alpha and Variant choices. Veeshan UI targets 1440 (primary: a 3440×1440 ultrawide uses the same profile as 2560×1440), 4K and 1080.
_Avoid_: layout ini, resolution

**Shape**:
A distinct layout that a group of near-identical Variants share (e.g. the 150×712 Buff Window). Veeshan UI designs Shapes, not individual Variant numbers.
_Avoid_: template (that's a Baseline XML concept), layout, style

**Required Control**:
A Control the client is known to look up by name, so leaving it out of a Window causes a UI Error. Known from client logs and from Controls Daybreak adds in a Game Release.
_Avoid_: mandatory control, essential child

**UI Error**:
An entry the client writes to `UIErrors.txt` when the loaded skin doesn't match what the client expects, usually a missing Control or Window.
_Avoid_: warning, load error

### Design

**Owned File**:
A skin file that Veeshan UI provides in place of the Baseline's version. Every file that isn't owned comes unchanged from the Baseline.
_Avoid_: override, patch, custom file

**Redesigned Window**:
A Window whose layout Veeshan UI owns and has designed itself.
_Avoid_: custom window, modded window

**Restyled Window**:
A Window that keeps the Baseline layout but takes on the Veeshan look through shared templates, textures and Design Tokens.
_Avoid_: themed window, default window

**Restyle Rule**:
A mapping from one exact Baseline value (a text color, a gauge fill, a profile setting) to a Design Token, applied to every file when the skin is built.
_Avoid_: patch, theme override, find-and-replace

**Generated Texture**:
A Baseline texture that the build redraws from Design Tokens, keeping its name, size and alpha so the XML still finds it.
_Avoid_: custom art, replacement image

**Frame Style**:
A named look for window borders and title bars (e.g. `window`, `inner`) that Veeshan draws itself and assigns to Baseline window templates.
_Avoid_: border skin, frame theme

**Layout Adjustment**:
A single spacing or size change to a Window Veeshan does not own, stated as "from this Baseline value to this one" so it stops applying if Daybreak changes that layout.
_Avoid_: tweak, patch, nudge

**Bag Layout**:
Where each inventory and bank bag's window first opens, arranged so that opening every bag gives a tidy grid beside the inventory or bank. It applies only until a character saves positions of its own.
_Avoid_: bag grid, big bag

**Bank Overview**:
The bank window showing every bank and shared bank bag's contents at once, each bag's items in a column under its bag slot, so bank bags rarely need opening one by one.
_Avoid_: one big bag (the bags stay separate; only their contents are shown together)

**Bag Area**:
The part of the Bank Overview that holds the bags. It scrolls when the window is smaller than the bags, while the banker's name, money and buttons stay in view beside it.

**Control Look**:
The colors one kind of control (button, symbol, checkbox, scrollbar thumb) takes in each of its states: normal, mouse-over, pressed or checked, and disabled.
_Avoid_: button theme, control skin

**Design Token**:
A named visual value (color, border width, font choice) that both the generated textures and the XML read from, so the look is defined in one place.
_Avoid_: theme variable, style constant
