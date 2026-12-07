# minecraft-mod-ship

> An Agent Skill for the complete delivery and publishing workflow of Minecraft Java mods: scoping, spec, Forge/NeoForge/Fabric multi-version matrix, build and acceptance gates, GitHub Release, CurseForge/Modrinth/mcmod publishing, and rollback.

[![Validate](https://github.com/Lmst-stm/minecraft-mod-ship/actions/workflows/validate.yml/badge.svg)](https://github.com/Lmst-stm/minecraft-mod-ship/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-2.0.0-blue.svg)](CHANGELOG.md)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-8A2BE2)](SKILL.md)

---

## What it is

`minecraft-mod-ship` is an **Agent Skill**: one `SKILL.md` plus five reference files. An agent loads it when the task is to build, release, port, publish or roll back a Minecraft Java mod.

It is not a Forge/Fabric API reference. It is a repeatable release pipeline:

- **P0–P12**: scope → spec → M0 environment → skeleton → UI/art → features/compat → single-version release → multi-version matrix → GitHub → CurseForge → Modrinth → docs/mcmod → rollback.
- **14 key decisions** (D1–D14), each with the choice, evidence, and the condition that would justify changing it.
- **Execution cards**: trigger / input / steps (with copy-paste commands) / output / gate / failure and rollback.
- **Publishing and rollback in pairs**: GitHub, CurseForge, Modrinth and mcmod each have commands, verification and a rollback runbook.

## Why use it

- **Gate-driven**: a release is blocked when the server or client test fails.
- **Evidence-based**: built from a real multi-version mod release (Forge 1.12.2–1.21.3, NeoForge 1.21.4–26.3, Fabric 1.14–1.21.11), not hypothetical steps.
- **PowerShell 5.1 hardened**: `curl` alias, `Get-Content` encoding, `<...>` reserved syntax, and Python GBK output are already handled.
- **Portable**: reuse it for another mod by changing only the parameter table (modid, repository, platform IDs, JDK paths).

## Contents

| File | Content |
| --- | --- |
| [SKILL.md](SKILL.md) | Main workflow: P0–P12, D1–D14, execution cards, golden rules, quick paths, templates |
| [references/01-version-matrix-and-porting.md](references/01-version-matrix-and-porting.md) | MC→Forge/NeoForge/Fabric→Java→mappings matrix; three porting pipelines; branch/tag/artifact naming |
| [references/02-publishing-and-rollback.md](references/02-publishing-and-rollback.md) | GitHub / CurseForge / Modrinth / mcmod publishing, verification, state files, rollback decision tree |
| [references/03-environment-and-pitfalls.md](references/03-environment-and-pitfalls.md) | PowerShell 5.1, UTF-8/BOM, sandbox, proxy, build/runtime/platform/network pitfalls |
| [references/04-acceptance-and-docs.md](references/04-acceptance-and-docs.md) | Build/unit/server/client acceptance; manual checklists; CHANGELOG and mcmod templates |
| [references/05-scripts-and-templates.md](references/05-scripts-and-templates.md) | Reusable scripts: purpose, inputs, outputs, invocation |
| [scripts/validate_skill.py](scripts/validate_skill.py) | Repository self-check: frontmatter, links, fences, secret patterns, reference index |
| [.github/workflows/validate.yml](.github/workflows/validate.yml) | Runs the validator on every push/PR |

## Install

### DeepSeek Harness (DSH)

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.dsh\skills" | Out-Null
git clone https://github.com/Lmst-stm/minecraft-mod-ship.git "$HOME\.dsh\skills\minecraft-mod-ship"
```

DSH loads `~/.dsh/skills/<name>/SKILL.md` on the next turn or in a new session. The repository root **is** the skill directory: `SKILL.md` and `references/` sit at the top level.

### Claude Code / other Agent Skills

```bash
git clone https://github.com/Lmst-stm/minecraft-mod-ship.git ~/.claude/skills/minecraft-mod-ship
```

You can also symlink an existing checkout into the skills directory. The skill uses the generic `name` / `description` + `SKILL.md` format; **the commands are based on Windows PowerShell 5.1**, so other platforms need path and command adjustments.

## Usage

### Triggers

Mention any of these intents:

- "build / release / roll back a Minecraft mod"
- "ship a patch release for the 1.20.1 build"
- "port this mod to 1.21.4 / NeoForge / Fabric"
- "upload to CurseForge / Modrinth"
- "write the release notes and mcmod page"

### Quick paths

| Goal | Path |
| --- | --- |
| New mod to first Release | `P0 → P1 → P2 → P3 (MVP) → P6 → P8` |
| Patch release (~30 min) | `P6 (bump + changelog + build + dist + tag) → P8 → P9 → P10` |
| Add an MC version (~2 h) | `P7 (process_version.py) → results.json → P8 → P9 → P10` |
| Emergency rollback (~10 min) | `P12: severity → hide on platforms → record → fix → patch release` |

### Example

> "Use minecraft-mod-ship P6/P8 to ship a 1.0.1 patch for Drop Multiplier 1.20.1: build, run server/client tests, tag it, create the GitHub Release, then upload to CF and MR. Stop if the tests fail."

The agent follows the gates in `SKILL.md` and writes `RELEASE-MANIFEST.json` (commit, sha256, tag, fileId, version id) after publishing, so the release can be rolled back later.

## Repository layout

```text
minecraft-mod-ship/
├── SKILL.md
├── README.md
├── LICENSE
├── CHANGELOG.md
├── CONTRIBUTING.md
├── .gitignore
├── .github/workflows/validate.yml
├── scripts/validate_skill.py
└── references/
    ├── 01-version-matrix-and-porting.md
    ├── 02-publishing-and-rollback.md
    ├── 03-environment-and-pitfalls.md
    ├── 04-acceptance-and-docs.md
    └── 05-scripts-and-templates.md
```

## Requirements

- **Windows + PowerShell 5.1** (verified environment); Git and GitHub CLI (`gh`).
- **Python 3.11+** (the publishing scripts use only the standard library).
- **JDK**: 8 / 17 / 21 / 25, depending on the target MC version.
- **Platform credentials**: GitHub token, CurseForge API token, Modrinth PAT. Keep them local and never commit them.

## Validation

```powershell
python scripts/validate_skill.py
```

The CI workflow runs the same script on every push/PR. Checks:

- `SKILL.md` frontmatter (`name` / `description`)
- every relative Markdown link resolves
- balanced code fences
- no `ghp_*` / `github_pat_*` / AWS / Slack / private-key patterns
- every `references/*.md` file is mentioned by `SKILL.md`

## Limitations

- The command examples target Windows + PowerShell 5.1; Linux/macOS need path and shell adjustments.
- Platform credentials are not included; the repository contains no tokens.
- CurseForge sits behind Cloudflare; the upload script uses a local proxy `127.0.0.1:7993`. Change `PROXY` in `work/cf_upload.py` for another environment.
- Modrinth requires a verified account email before publishing.
- This is a workflow/publishing skill, not a replacement for API skills such as `minecraft-modding`, `minecraft-modder-neoforge` or `minecraft-modding-workbench`.

## Version

See [CHANGELOG.md](CHANGELOG.md). Current: **2.0.0**.

## License

[MIT](LICENSE) © 2026 Lmst-stm

## References

- [Agent Skills standard](https://agentskills.io)
- [anthropics/skills](https://github.com/anthropics/skills): self-contained skill directories with `SKILL.md`, README and licence.
- The real release history behind this skill: Drop Multiplier (Forge / NeoForge / Fabric).
