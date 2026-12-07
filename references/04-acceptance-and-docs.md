# 04 · Acceptance and Docs

> This file answers “how do I prove it works” and “how do I document the release”. Run §1 before every release, then §2 manually. §3 contains the release-note and community templates.

---

## 0. Session setup (PowerShell 5.1)

```powershell
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
```

The acceptance and publishing scripts use only the Python standard library; no extra packages are required.

---

## 1. Automated acceptance (required before release)

### 1.1 Build

```powershell
# Single-version wrapper
tools\dev-gradle.cmd build

# Multi-version project (inside the project directory)
.\gradlew.bat build --no-daemon --console=plain
```

Gate:

- [ ] `BUILD SUCCESSFUL`
- [ ] `build/libs/<modid>-<ver>.jar` exists
- [ ] No `error:` / `FAILURE` in the log

### 1.2 Unit tests

```powershell
tools\dev-gradle.cmd test
```

Gate:

- [ ] All tests pass
- [ ] Fix tests before skipping them

### 1.3 Server

```powershell
tools\dev-gradle.cmd runServer
```

Gate:

- [ ] Log contains `Done (...)`
- [ ] No mod exception / missing registry / loot error
- [ ] Commands work (RCON or console)

For multi-version projects:

```powershell
$proj = "work\v1_20_1"   # example: replace with your project directory
$java = "C:\Program Files\Java\jdk-17"
python work\tools\dmtest.py server $proj $java --minutes 15 --skip-assets --log "$proj\server-test.log"
```

### 1.4 Client

```powershell
tools\dev-gradle.cmd runClient
```

Gate:

- [ ] Reaches the main menu
- [ ] No `ERROR`, no `missing model/texture`
- [ ] Resource reload completes (`Sound engine started`)

### 1.5 Release gate

```text
build PASS
  AND unit tests PASS
  AND server PASS (Done)
  AND client PASS (main menu, no ERROR)
  AND jar metadata version == gradle.properties version
```

If any item fails, **do not publish**. `process_version.py` returns 2 when server/client fail, which enforces this gate.

---

## 2. Manual acceptance checklist

### 2.1 Generic 1.20.1 Forge mod

Use a clean 1.20.1 Forge 47.4.29 instance with only this mod.

**A. Starts**

- [ ] Launcher reaches the main menu; `latest.log` has no ERROR/crash
- [ ] The creative tab appears

**B. Can craft**

- [ ] The creative tab contains the core block/items
- [ ] Placing the block and right-clicking opens the UI
- [ ] Editing values updates the preview live
- [ ] The craft button produces an item whose tooltip matches the configuration

**C. Can use**

- [ ] Mining speed/damage/durability match the configured values
- [ ] Durability decreases correctly
- [ ] Two different configurations produce visibly different results

**D. Persists**

- [ ] Leaving and re-entering the world preserves configuration/durability/wear
- [ ] Dropping and picking the item up preserves its data
- [ ] Switching the main hand preserves data

**E. Compatibility**

- [ ] Without the optional mod: starts normally; built-in content works
- [ ] With the optional mod: the compat branch does not crash (SRG/official notes in ref 03)

### 2.2 Drop Multiplier (case study, 1.20.1)

- [ ] `/dropmultiplier info` shows multiplier/switch/scope
- [ ] `/dropmultiplier 2.5` multiplies mob drops (rounded up)
- [ ] `/dropmultiplier toggle` / `reset` work
- [ ] Block drops scale
- [ ] Newly generated loot scales (existing containers are not retroactively changed)
- [ ] XP orbs scale
- [ ] Whitelist/blacklist work
- [ ] `.` toggles the multiplier (rebindable)
- [ ] Server-only install still applies the server multiplier
- [ ] Re-entering the world preserves config/multiplier

---

## 3. CHANGELOG / Release Notes / mcmod templates

### 3.1 CHANGELOG entry

```markdown
## [<ver>] — <YYYY-MM-DD HH:mm>

**<one-line theme>**

- <change 1>
- <change 2>
- Known limitation: <...>
- Version <ver>, `dist/<modid>-<ver>.jar`
```

### 3.2 Release Notes (GitHub/CF/MR)

```markdown
## <mod> <modver>

- Minecraft **<mc>**, <Loader> **<loaderVer>**
- <change 1>
- <change 2>

### Build & test
| Check | Result |
| `gradlew build` | PASS |
| Dedicated server | PASS (reached Done) |
| Client | PASS (main menu) |
| Release jar | `<jar>` |

### Install
1. Minecraft <mc> + <Loader> <loaderVer>
2. Put the jar into `mods/` on client and server
3. Use `<command>` in game
```

### 3.3 mcmod intro structure

```markdown
# <mod name> — mcmod page

## Short intro (within the platform limit)
## One-line summary
## Features
## Usage (commands/keys/config)
## Config table (key/default/description)
## How the values are calculated
## Compatibility
## Supported versions (MC/loader/status table)
## FAQ
## Links and licence
```

Requirements:

- The version table matches `manifest.json`.
- The short intro fits the platform limit.
- All links are reachable.
- The licence is stated (Drop Multiplier uses All Rights Reserved).

---

## 4. Artifact naming and archive

| Artifact | Location | Naming |
| --- | --- | --- |
| Single-version jar | `dist/` | `<modid>-<ver>.jar` |
| Multi-version jar | `.../Libs/` | `<modid>-<mc>-<semver>[-loader].jar` |
| Release notes | `work/rel-<mc>.md` | One per MC |
| Manifest | Archive directory | `RELEASE-MANIFEST.json` |
| Upload state | `work/` | `cf-upload-state.json`, `mr-upload-state.json` |
| Upload report | `work/` | `cf-upload-report.md`, `mr-upload-report.md` |

Archive rules:

- **Keep every version:** tag + jar + changelog entry; do not overwrite `dist/`.
- Large files (jars) do not go into git; use the archive directory or Release assets.
- State files live in `work/`; never commit tokens.
