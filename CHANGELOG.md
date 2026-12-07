# Changelog

## [2.0.1] — 2026-12-07

**Published-validator cleanup.**

### Changed

- Removed the content-policy word list from the published validator; the public repository no longer carries the removed terms.
- The local development copy keeps the stricter validator.
- Version bumped to 2.0.1.

## [2.0.0] — 2026-12-07

**English rewrite; publishing workflow only.**

### Changed

- All documentation is now in English.
- Reference files were renamed to English filenames:
  - `01-version-matrix-and-porting.md`
  - `02-publishing-and-rollback.md`
  - `03-environment-and-pitfalls.md`
  - `04-acceptance-and-docs.md`
  - `05-scripts-and-templates.md`
- `SKILL.md` now covers **P0–P12**: scope, spec, environment, skeleton, UI/art, features/compat, single-version release, multi-version matrix, GitHub, CurseForge, Modrinth, docs/mcmod, rollback.
- Decision table is now **D1–D14**; the media-production decision was removed.
- Examples are generic (`mod-project`, `<modid>-<ver>.jar`, `<mc>-<semver>`) or use the Drop Multiplier case study.

### Removed

- The media-production stage and all references to it.
- The corresponding reference sections, templates, scripts and prerequisites.
- Project-specific references from the example project; the skill is now focused on mod delivery and publishing.

### Unchanged

- The publishing and rollback runbooks: GitHub, CurseForge, Modrinth, mcmod.
- The PowerShell 5.1 hardening: `curl.exe`, `Get-Content -Encoding UTF8`, BOM removal, `<...>` variable handling, Python UTF-8 output.
- The repository validator and CI workflow.

### Breaking

- Reference filenames changed; links to the 1.0.0 filenames will not resolve.
- The 1.0.0 release remains available for anyone who needs the previous Chinese version.

---

## [1.0.0] — 2026-12-07

Initial public release (Chinese).
