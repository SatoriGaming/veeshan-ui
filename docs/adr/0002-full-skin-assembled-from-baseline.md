# Assemble the full skin from a committed Baseline plus Owned Files

The EQL client won't load a partial skin: every file must be present. Instead of committing a full hand-maintained copy (the way Spin went stale), the repo commits each Daybreak Baseline unchanged under `reference/default_modern/` (until 2026-12-15, `baseline/`), one commit and tag per Game Release, keeps only Veeshan's Owned Files under `skin/`, and builds the complete skin into `dist/veeshan_ui/`. Owned Files replace their Baseline counterpart whole; we never patch XML. On each Game Release, tooling reports which Owned Files Daybreak changed and which Baseline Controls our Windows are missing.

## Consequences

- The public repo and release zips redistribute Daybreak's stock files. This is common practice for EQ custom UIs, and accepted.
- Windows we never own pick up Game Release changes automatically on the next build.
