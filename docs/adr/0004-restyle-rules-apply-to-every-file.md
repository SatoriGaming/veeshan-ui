# Restyle Rules change every file at build time, including files we don't own

The global restyle needs ~1,350 text colors and ~300 gauge colors changed across ~120 Window files. Owning all those files would bring back the stale-fork problem (ADR-0002). Instead, `skin/restyle.toml` maps exact Baseline values (e.g. text `240,240,240`, HP fill `150,0,0`) to Design Tokens, and the build rewrites just those numbers in every file with a textual substitution that keeps Daybreak's formatting byte for byte. Generated textures (`skin/textures.toml`) follow the same idea: they replace a Baseline texture under its own name, size and alpha, so no XML has to point at them.

## Consequences

- A built file can differ from the Baseline even when we don't own it. To see Daybreak's original, look in `reference/default_modern/`, not `dist/`.
- A new Baseline color that Daybreak adds stays Daybreak's until a rule maps it. The upgrade review should skim new colors.
- Owned Files are restyled too, so a file copied from the Baseline keeps the Veeshan colors before it's redesigned.
