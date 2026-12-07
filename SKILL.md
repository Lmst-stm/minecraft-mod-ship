---
name: minecraft-mod-ship
description: >-
  End-to-end delivery and publishing workflow for Minecraft Java mods: scoping,
  spec, Forge/NeoForge/Fabric multi-version matrix, build and acceptance gates,
  GitHub Release, CurseForge/Modrinth/mcmod publishing, and rollback. Every stage
  lists inputs, outputs, decision points, gates, and copy-paste commands.
---

# Minecraft Mod Delivery and Publishing (minecraft-mod-ship)

> This is not a Forge/Fabric API reference. It is a repeatable release pipeline:
> every stage has inputs, outputs, a gate, and a rollback path.
>
> Case study: Drop Multiplier, a Forge 1.12.2–1.21.3, NeoForge 1.21.4–26.3,
> Fabric 1.14–1.21.11 mod published to GitHub, CurseForge, Modrinth and mcmod.
> All "verified" values and evidence paths come from that real release history.

---

## 0. How to use this skill

1. Find your current stage in the table in §2.
2. Execute only that stage's card in §4.
3. Do not enter the next stage until the gate passes. Publishing stages (P8–P10)
   never accept "upload first, test later".
4. When reusing this skill for another mod, change only the parameter table in §1.
5. For publishing or rollback details, go straight to
   [references/02-publishing-and-rollback.md](references/02-publishing-and-rollback.md).
6. For a script's purpose and arguments, see
   [references/05-scripts-and-templates.md](references/05-scripts-and-templates.md).

Three hard rules apply to every stage:

- **Build and test before publishing.** If the server or client test fails, do not publish.
- **Every release has three artifacts:** a git tag, a release jar, and a
  CHANGELOG/Release Notes entry.
- **Every publishing action is idempotent.** Record uploaded objects in a state
  file; a rerun only fills gaps and never uploads the same file twice.

### 0.1 PowerShell 5.1 conventions (verified on Windows)

The reference environment is Windows PowerShell 5.1 (Desktop). These details
decide whether a command runs as written:

| Trap | What happens | Correct form |
| --- | --- | --- |
| `curl` is an alias | `curl -X PATCH ...` becomes `Invoke-WebRequest`; `-X/-H/-d` are rejected | Use `curl.exe` (verified 8.22.0) or `Invoke-RestMethod` |
| `Get-Content` defaults to ANSI | A UTF-8 file without a BOM is read as mojibake | `Get-Content ... -Encoding UTF8` |
| `<...>` is reserved syntax | `git rev-parse <tag>` raises a parser error | Assign first: `$tag = "v1.0.0"`, then use `$tag` |
| Python stdout defaults to GBK | Chinese log lines from Python scripts are garbled | `$env:PYTHONIOENCODING = "utf-8"` plus `[Console]::OutputEncoding` |
| Native stderr is shown as an error | The red text may still have `$LASTEXITCODE = 0` | Judge by exit code and output, not by colour |
| Piping to `Select-Object -First` | Can turn `$LASTEXITCODE` into `-1` (broken pipe) | Do not use that pipeline to decide success |

Start every new PowerShell session with:

```powershell
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
```

---

## 1. Project parameter table (fill this first when reusing the skill)

| Parameter | Example value | Replace with |
| --- | --- | --- |
| Workspace | `D:\work\mc-mod` | Your working directory |
| Single-version project | `mod-project/` | Your mod project |
| Multi-version source | `D:\mod-source\dropmultiplier\<mc>\dropmultiplier` | Your source tree |
| Multi-version workspace | `work/` (`repo/`, `v<mc>/`, `tools/`) | Reuse the same layout |
| modid / package | `examplemod` / `com.example.examplemod`; case study `dropmultiplier` / `lmstmyh.dropmultiplier` | `[a-z][a-z0-9_]{1,63}` |
| First release | MC 1.20.1 / Forge 47.4.29 / Java 17 | See the matrix in ref 01 |
| Version scheme | Single version `0.<milestone>.<iteration>`; multi-version `<mc>-<semver>` | One scheme per project |
| Git repository | `Lmst-stm/Drop-Multiplier` (case study) | Your `owner/repo` |
| Artifact directory | `dist/<modid>-<ver>.jar`; multi-version archive in `.../Libs/` | Keep every release jar |
| CurseForge | project id `1524177` (case study) | Create the project first |
| Modrinth | slug `drop-multiplier`, project id `UM4RSf5D` | Create a draft project first |
| Credentials (never committed) | `work/cf-token.txt`, `work/modrinth-token.txt`, `work/.gh_token` | See §8 |
| Network proxy | `http://127.0.0.1:7993` | Confirm your local proxy port |
| JDK | 8: `C:\Program Files\Java\jdk1.8.0_361`; 17: `C:\Program Files\Java\jdk-17`; 21: `D:\Java\jdk-21.0.13+9`; 25: `D:\Java\jdk-25.0.5+8` | Pick by MC version (ref 01) |
| Gradle cache | `.gradle-home/` (single) or `D:\dma-gradle-home` (multi) | Must be writable outside the sandbox |

---

## 2. Stage overview (P0–P12)

| Stage | Goal | Input | Output | Gate | Detail |
| --- | --- | --- | --- | --- | --- |
| **P0 Scope** | Pick one mechanic you can explain in one sentence | Market data, competitors, audience | Scope note: pitch, differentiator, first version, licence | One-sentence pitch; at least two coverable MC versions; no asset/licence risk | §4 P0 |
| **P1 Spec** | Turn the idea into an acceptance-tested spec | Scope note, reference skills, templates | Spec: registry list, data model, algorithms, acceptance cases, risks, estimate | Registry items countable; every acceptance case executable in game; every risk has a response | §4 P1 |
| **P2 Environment (M0)** | Empty project builds and reaches the main menu | MDK, JDK, proxy | Buildable project + environment notes | `build` passes; `runClient` reaches the main menu; zero ERROR lines | §4 P2 |
| **P3 Skeleton (M1–M2)** | Registry, data model, block/UI work | Spec §3–§7 | Placeable block, openable UI, craftable item | Unit tests pass; server starts without loot/registry errors; client shows no missing model | §4 P3 |
| **P4 UI/Sync/Art (M3)** | Core interaction feels right and looks acceptable | Ratio model, UI design, palette | 5% sliders, live preview, textures/models | Totals stay at 100; preview updates live; no missing texture; manual click-through passes | §4 P4 |
| **P5 Features/Compat (M4–M6)** | Depth, soft dependencies, survival acquisition | Trait rules, compatible mods, recipes | Trait system, JEI, recipes, extra materials | All unit tests pass; no crash without the optional mod; compat branch is isolated | §4 P5 |
| **P6 Single-version release** | Turn a finished build into a traceable version | Completed features, changelog draft | Tag + dist jar + CHANGELOG + manifest | Version numbers match in five places; jar metadata matches `gradle.properties` | §4 P6 |
| **P7 Multi-version matrix** | Same gameplay across MC versions/loaders | Source tree, matrix, JDKs | Per-version branches, jars, test results | build PASS; server PASS; client PASS (or an explicit `build-only` with a reason) | §4 P7 |
| **P8 GitHub release** | Source, branches, tags and Release are traceable | Verified jar, tag, notes, token | GitHub Release + assets | Release downloadable; asset hash matches local; tag points to the right commit | §4 P8 |
| **P9 CurseForge** | Primary distribution channel | CF token, project id, jar, proxy | fileId + state file + upload report | HTTP 200 + fileId; MC/loader correct; page visible | §4 P9 |
| **P10 Modrinth** | Secondary distribution channel | MR token (email verified), project, jar | version id + state file + report | 200; game_versions/loaders correct; Fabric API dependency present | §4 P10 |
| **P11 Docs/community** | README and mcmod pages are accurate | English/Chinese intro, screenshots, logo, licence | README/version table, mcmod page | Short intro within limit; version table matches manifest; links reachable | §4 P11 |
| **P12 Rollback** | Stop the bleeding after a bad release | Manifest, tags, state files | Rollback record + fixed version | Old version downloadable; bad version hidden/removed; announcement published | §4 P12 |

---

## 3. Key decisions (D1–D14)

| # | Decision | Options | Choice in the case study | Evidence | When to revisit |
| --- | --- | --- | --- | --- | --- |
| D1 | Scope | Broad content vs one mechanic | **One mechanic + one command/block** | Drop Multiplier is one multiplier command; it is playable immediately | Add content only for a concrete modpack request |
| D2 | First version/loader | Latest vs most-used modpack version | **1.20.1 Forge first**, then expand both directions | 1.20.1 has the largest modpack base; Forge is the most stable ecosystem | Switch if the audience is explicitly on 1.21.x/NeoForge |
| D3 | Data model | One item per material vs one item + NBT | **One item + NBT payload** | Constant registry size; adding a material is a JSON file; no creative-tab explosion | Split items when separate icons/recipes are required |
| D4 | Material data | Hardcoded vs datapack JSON | **`data/<ns>/materials/*.json`** | Missing fields are skipped without crashing; packs can rebalance | Hardcode only for a tiny fixed set |
| D5 | Preview | Network round-trip vs local computation | **Client computes with the same pure logic** | Zero-latency dragging; server validates and persists | Move authority to the server if the two sides diverge |
| D6 | Compatibility | Hard dependency vs reflection/`compileOnly` | **Soft dependency with safe degradation** | The mod works without Tinkers/JEI; API drift is isolated | Upgrade to a hard dependency only when the API is stable and required |
| D7 | Multi-version strategy | One branch with many sources vs one branch per MC | **One orphan branch per MC version** | Each branch holds one clean project; README/version tables are regenerated | Use a single branch only for a very small version set |
| D8 | Loader split | Forge only vs Forge + NeoForge + Fabric | **Forge ≤1.20.6; NeoForge ≥1.21.4; Fabric separate** | Forge stops after 1.20.6; NeoForge becomes mainstream at 1.21.4; Fabric has its own audience | Re-evaluate when the loader ecosystem changes |
| D9 | Java version | Always latest vs per-MC | **1.12.2–1.16.5 → 8; 1.17–1.20.4 → 17; 1.20.6–1.21.x → 21; 26.x → 25** | Matches the Forge/NeoForge toolchains; higher class versions break older MC | Update when upstream requirements change |
| D10 | Mappings/reobf | official vs MCP snapshot vs Yarn | **official for FG7; MCP snapshot on old Forge; no `reobfJar` on 1.20.5+** | Old snapshots may be missing; 1.20.5+ no longer needs reobf | Fix per ref 01 when compilation fails |
| D11 | Publish order | CurseForge first vs GitHub first | **GitHub → CurseForge → Modrinth → mcmod** | GitHub is the source of truth; CF/MR retries are idempotent | Parallelise only if platform review is slow, but GitHub must be first |
| D12 | CF upload implementation | Node undici vs Python urllib | **Python urllib + local proxy** | Cloudflare challenges Node TLS fingerprints; Python handshakes pass | Switch back if the Node fingerprint issue is fixed |
| D13 | MR version/dependency | Free-form vs fixed format | **`<semver>-<mc>-<loader>`; Fabric requires Fabric API** | Easy to search; Fabric builds fail without the API | Keep the format stable |
| D14 | Rollback strategy | Delete immediately vs hide first | **draft/archived/unlisted first, then replace, delete last** | Deletion is irreversible and users may already have downloaded | Delete only when downloads are known to be zero |

---

## 4. Stage execution cards

### P0 Scope

- **Trigger:** starting a new mod, or choosing a major direction.
- **Input:** market data under `data/` (Modrinth categories, keyword probes, curated lists); target audience; competitor list.
- **Steps:**
  1. Use `data/fetch_top.py`, `data/stats.py`, `data/analyze.py` to see which categories have volume and which are saturated.
  2. Pick **one** mechanic you can explain in one sentence.
  3. Write three differentiators (lighter, more configurable, more compatible, better docs, more versions).
  4. Choose the first MC/loader (default 1.20.1 Forge) and list the planned version range.
  5. Write a one-page scope: pitch, differentiators, first version, licence, and what you will not build.
- **Output:** `docs/SCOPE.md`.
- **Gate:** one-sentence pitch; at least two coverable MC versions; no asset/licence risk.
- **Failure/rollback:** stop here if the idea is disproven; keep the research data, do not start code.

### P1 Spec

- **Trigger:** scope is fixed and you are about to write code.
- **Input:** scope note; reference skills; similar open-source mods.
- **Steps:**
  1. Fill the spec: fixed decisions, hard constraints, directory layout, registry list, data model, core algorithm, UI, acceptance cases, risks, estimate.
  2. Choose modid/package/licence. The modid must match `[a-z][a-z0-9_]{1,63}` and the `@Mod` constant.
  3. Choose the version scheme and artifact naming (§7.2).
  4. Create the git repository and `.gitignore` (build output, caches, logs, credentials, large third-party files).
- **Output:** `docs/SPEC.md`, `.gitignore`, `README.md` skeleton.
- **Gate:** registry items countable; every acceptance case executable in game; every risk has a response.
- **Failure/rollback:** keep the old spec with a "superseded" note; do not change requirements verbally.

### P2 Environment (M0)

- **Trigger:** new machine or new project.
- **Input:** matching MDK; JDK; writable directories; proxy.
- **Steps:**
  1. Download the MDK (e.g. `forge-1.20.1-47.x-mdk`) and unpack it into the project.
  2. Configure `tools\dev-gradle.cmd`: `JAVA_HOME`, `GRADLE_USER_HOME`, `APPDATA`, UTF-8 options.
  3. Remove UTF-8 BOMs from build scripts and sources (Groovy fails on BOM).
  4. `tools\dev-gradle.cmd build` until `BUILD SUCCESSFUL`.
  5. `tools\dev-gradle.cmd runClient` and reach the main menu.
  6. Check `run/logs/latest.log`: zero `ERROR`, resource reload complete.
  7. Keep machine-specific settings in `.gradle-home/gradle.properties` (user-level, never committed).
- **Output:** buildable project; `docs/M0-ENVIRONMENT.md`.
- **Gate:** build passes + main menu + zero ERROR.
- **Failures:**
  - `zip END header not found` → delete the truncated cached sources jar and re-download.
  - First download `GOAWAY`/timeout → rerun; it resumes.
  - `MalformedInputException` → add `JAVA_TOOL_OPTIONS=-Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8`.
  - `:renameJar` needs JDK 8 → register `org.gradle.java.installations.paths` and disable auto-download.
- **Rollback:** touch only caches and local settings; deleting `.gradle-home/` returns to a clean state.

### P3 Skeleton (M1–M2)

- **Trigger:** M0 passes.
- **Input:** spec §3–§7; material stats; registry list.
- **Steps:**
  1. Create packages: `registry/`, `material/`, `ratio/`, `item/`, `block/`, `menu/`, `event/`, `compat/`.
  2. Register block/item/block entity/menu/creative tab (7 entries for the MVP).
  3. Write material JSON under `data/<ns>/materials/*.json`; skip missing fields without crashing.
  4. Write pure logic (`RatioMath`, `RatioProfile`) with no MC dependency; write unit tests first.
  5. Write NBT read/write, tooltip, durability bar.
  6. Add the block entity, menu and basic UI; expose items in the creative tab.
  7. Run `build`, `test`, `runServer`, `runClient`.
- **Output:** v0.1.0 (single-material tools) + v0.2.0 (block/UI); unit tests; server self-check log.
- **Gate:** unit tests pass; server starts without loot/registry errors; client shows no missing model; creative tab works.
- **Failures:**
  - UI crashes on open → use `NetworkHooks.openScreen(serverPlayer, provider, pos)`; do not use bare `player.openMenu`.
  - Missing loot table → add `data/<ns>/loot_tables/blocks/<block>.json`.
  - Missing model/texture → add blockstate/model/item model, then check the client log.
- **Rollback:** revert to the previous commit for registry changes; datapack JSON can be reverted independently.

### P4 UI/Sync/Art (M3)

- **Trigger:** M2 is usable and the core interaction is next.
- **Input:** ratio model; UI sketch; palette.
- **Steps:**
  1. `RatioProfile`: 5% steps, three parts × up to four materials; dragging redistributes the remainder so the total is always 100.
  2. Send state through `ContainerData` (14 ints in the case study); send edits back with `clickMenuButton`.
  3. Compute the preview locally with the same `RatioMath`; do not round-trip on every drag.
  4. Generate 16×16 placeholder textures with `tools/gen-textures.ps1`; replace them with hand-drawn art later.
  5. Split tool icons into grey parts and tint them at runtime (`ItemColor`/`AlloyItemColors` pattern).
  6. Run `build`, `test`, `runClient`; perform the manual click-through checklist.
- **Output:** v0.3.0 (sliders + preview) and v0.3.1 (style alignment); unit tests; preview PNGs.
- **Gate:** total always 100; preview live; no missing texture/model; manual drag/craft passes.
- **Failures:**
  - Client reads an empty buffer → verify `openScreen` passes `pos`.
  - Transparent/black textures → check RGBA and model layers.
  - Clipped UI → align panel and texture dimensions (e.g. 320×220).
- **Rollback:** tag before a UI rewrite; revert only `menu/`, `client/` and `assets/` if the data model is unchanged.

### P5 Features/Compat (M4–M6)

- **Trigger:** the core interaction is stable.
- **Input:** trait rules; compatible mods (Tinkers/JEI); recipe table; survival acquisition path.
- **Steps:**
  1. `TraitRegistry`: threshold traits (material total ≥25%) and alloy traits (two materials reach their minimum shares).
  2. Fix aggregation weights: weight by part slots, not by raw slot percentages.
  3. Soft dependencies: reflection detection + safe degradation; use `compileOnly` where possible and keep jars in `libs/` (never committed).
  4. Extend materials across the progression chain (wood/stone/iron/gold/diamond/obsidian/netherite); add recipes so survival players can obtain the core block.
  5. Balance with unit tests and server self-check logs; run once without the optional mod and once with it.
  6. Record known limitations (e.g. released Tinkers jars are SRG-mapped and cannot run directly in a dev client).
- **Output:** v0.4.0–v0.7.0; traits, compat layer, recipes.
- **Gate:** all unit tests pass; no crash without the dependency; compat branch isolated; survival can obtain the core block.
- **Failures:**
  - `NoSuchMethodError` from Tinkers/Mantle → released jars are SRG-mapped, dev is official; verify in a production client or remap first.
  - Compat API drift → wrap the whole compat path in try/catch and degrade; never affect the main path.
- **Rollback:** keep the compat layer in its own commit; revert that commit if it breaks.

### P6 Single-version release

- **Trigger:** features complete and P3–P5 gates pass.
- **Input:** `gradle.properties`, `CHANGELOG.md`, `README.md`, `dist/`.
- **Steps:**
  1. Bump `mod_version` in `gradle.properties`.
  2. Add a new top entry to `CHANGELOG.md` (version, date, changes, known limitations).
  3. Update the README version table/current status.
  4. `tools\dev-gradle.cmd build`.
  5. Copy `build/libs/<modid>-<ver>.jar` to `dist/`; keep every version, do not overwrite.
  6. Compute `sha256` and record it in the release manifest (§7.4).
  7. `git add` + `git commit` (`feat(mX): ...`, `fix: ...`, `chore(release): ...`).
  8. `git tag v<ver>`.
  9. `git push` + `git push --tags`.
  10. Write `RELEASE-MANIFEST.json`.
- **Output:** tag + `dist/` jar + CHANGELOG entry + manifest.
- **Gate:** version matches in `gradle.properties`, `mods.toml`/`neoforge.mods.toml`/`fabric.mod.json`, CHANGELOG, README and Release title.
- **Failure/rollback:** if versions disagree, do not publish; rebuild. If the jar version is wrong, check `processResources` expansion.
- **Rollback:** delete the local/remote tag, revert the commit, keep the bad jar in `dist/` as evidence, then publish a patch version; never reuse the version number.

### P7 Multi-version matrix

- **Trigger:** the single version is stable and you need more MC/loader coverage.
- **Input:** source tree (donor), `work/matrix.json`, `work/manifest.json`, JDK paths.
- **Steps:**
  1. Pick a donor: 1.12.2 mainline for old Forge, a modern donor for current versions, and `work/fabric_1_21_1` for Fabric.
  2. Single version:
     ```powershell
     $mc = "1.20.1"
     $src = "D:\mod-source\dropmultiplier\$mc\dropmultiplier"
     $java = "C:\Program Files\Java\jdk-17"
     python work\tools\process_version.py --mc $mc --src $src --java $java --forge 47.4.29
     ```
  3. Batch: `python work\tools\queue.py work\jobs-fabric-23.json` (replace with your batch file; resumes from `results.json`).
  4. Read `results.json`: `rc=0` pass; `rc=1` build failure; `rc=2` test failure (do not publish).
  5. NeoForge: `neo_pipeline.py` / `neo26_batch.py`; Fabric: `fabric_build.py`.
  6. Each version produces a branch, tag and Release (P8); update `manifest.json` with MC/loader/modver/status/java.
- **Output:** one branch + jar + test result per MC; `manifest.json`.
- **Gate:** build PASS; server PASS; client PASS (or an explicit `build-only` with a reason).
- **Failures:**
  - Missing old MCP snapshot → `fix_mappings()` picks the newest snapshot for that MC.
  - 1.20.5+ `reobfJar` error → remove `finalizedBy reobfJar`.
  - Stale GLM resources → delete `*loot_modifiers*` when the GLM class is absent.
  - Test timeout → judge by the server/client log, not the process exit code.
- **Rollback:** a failed version is not published; keep the branch and mark it `failed` in `manifest.json`; never delete the donor.
- **Detail:** [references/01-version-matrix-and-porting.md](references/01-version-matrix-and-porting.md).

### P8 GitHub release

- **Trigger:** P6/P7 produced a verified jar.
- **Input:** jar, tag, `work/rel-<mc>.md`, `work/.gh_token`.
- **Steps:**
  1. Assign variables (avoid PowerShell's reserved `<...>` syntax):
     ```powershell
     $tag = "v1.0.0"   # example: replace with the new tag
     $jar = "D:\mod-archive\dropmultiplier-1.20.1-1.0.0.jar"
     $notes = "work\rel-1.20.1.md"
     $repo = "Lmst-stm/Drop-Multiplier"
     ```
  2. Confirm the tag points to the right commit: `git -C work/repo show $tag --stat --oneline`.
  3. Strip the BOM from the notes file:
     ```powershell
     $p = (Resolve-Path $notes).Path
     $t = [IO.File]::ReadAllText($p, [Text.Encoding]::UTF8)
     [IO.File]::WriteAllText($p, $t, (New-Object Text.UTF8Encoding($false)))
     ```
  4. Read and trim the token:
     ```powershell
     $env:GH_TOKEN = (Get-Content "work\.gh_token" -Raw -Encoding UTF8).Trim()
     ```
  5. Create the Release:
     ```powershell
     gh release create $tag $jar -R $repo --title "Drop Multiplier 1.0.0 (Minecraft 1.20.1)" --notes-file $notes
     ```
  6. Verify assets: `gh release view $tag -R $repo --json tagName,name,assets`; download and compare hashes.
  7. Record the release URL in the manifest.
- **Output:** GitHub Release + jar asset.
- **Gate:** Release downloadable; asset size/hash matches local; tag/branch point to the right commit; notes contain version/loader/install steps.
- **Failures:** tag already exists → confirm it is the same commit; asset upload fails → `gh release upload $tag $jar --clobber`; `+` in a URL becomes `%2B`, which is normal.
- **Rollback:** see [references/02-publishing-and-rollback.md](references/02-publishing-and-rollback.md) §2.

### P9 CurseForge

- **Trigger:** GitHub Release is complete.
- **Input:** `work/cf-token.txt`, project id, jar directory, `work/rel-<mc>.md`, proxy `127.0.0.1:7993`.
- **Steps:**
  0. Set UTF-8 for Python output: `$env:PYTHONIOENCODING = "utf-8"; [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)`.
  1. Dry run: `python work\cf_upload.py` (no upload; verified exit code 0; the last line is the pending/total count).
  2. Check: filename parses to MC/version/loader; CurseForge knows the MC version; not in `SKIP_ON_CF`.
  3. Upload: `python work\cf_upload.py --apply`.
  4. On Cloudflare 403: `python work\retry_upload.py 10 90`.
  5. Verify: a `fileId` is returned, written to `work/cf-upload-state.json`, and the report is updated.
  6. Check the web page: version, loader, MC, changelog, download.
- **Output:** CF fileId + state file + report.
- **Gate:** HTTP 200 + fileId; MC/loader correct; page visible and downloadable.
- **Failures:** 403 → backoff/Python (not Node undici); 401 → token expired; 400 → `gameVersionNames` includes an unknown MC; duplicate → check state first.
- **Rollback:** see [references/02-publishing-and-rollback.md](references/02-publishing-and-rollback.md) §3.

### P10 Modrinth

- **Trigger:** GitHub/CF are complete.
- **Input:** `work/modrinth-token.txt` (email verified), project id/slug, jar directory.
- **Steps:**
  1. Check: `python work\mr_upload.py --check`. Expect `user -> 200 <name>` and `project -> 200 ...`.
     If `user -> 401 invalid_credentials`, replace the PAT before continuing.
  2. Upload: `python work\mr_upload.py --apply`.
  3. Verify: a `version_id` is returned, written to `work/mr-upload-state.json`, and the report is updated.
  4. Check the web page: `game_versions`, `loaders`, `version_number`, Fabric dependency.
- **Output:** MR version id + state file + report.
- **Gate:** 200; game_versions/loaders correct; Fabric has Fabric API `P7dR8mSH`; version number unique.
- **Failures:** 401 `Please verify your email` → verify the account email; SSL EOF → the script retries; duplicate version_number → skip or bump.
- **Rollback:** see [references/02-publishing-and-rollback.md](references/02-publishing-and-rollback.md) §4.

### P11 Docs and community

- **Trigger:** at least one platform has a downloadable release.
- **Input:** `work/mcmod-intro.md`, screenshots, logo, licence, GitHub/CF/MR links.
- **Steps:**
  1. Write a short intro (within the platform limit, directly pasteable).
  2. Write the body: one-line summary, features, usage, config, algorithm, compatibility, supported versions, FAQ, links, licence.
  3. Align the version table with `manifest.json`; do not hand-maintain stale statuses.
  4. Update the mcmod page / README; check every link.
- **Output:** mcmod page / README.
- **Gate:** short intro within limit; version table current; links reachable; licence stated.
- **Rollback:** use the page edit history; do not delete and recreate a page (it loses comments/links).

### P12 Rollback and incident response

- **Trigger:** a release crashes, corrupts data, fails platform review, or receives user reports.
- **Input:** `RELEASE-MANIFEST.json`, git tags, platform state files (`cf-upload-state.json`, `mr-upload-state.json`).
- **Steps:**
  1. **Severity:** P0 crash/data corruption; P1 functional bug; P2 metadata/copy error.
  2. **Stop the bleeding:** P0/P1 hide the bad version (draft/archived/unlisted) or remove the file; P2 edit metadata.
  3. **Locate:** use the manifest to find the commit/jar/fileId/version id.
  4. **Fix:** branch from the last good tag; bump the patch version after fixing.
  5. **Republish:** P6 → P8 → P9 → P10; never reuse the bad version number.
  6. **Record:** write `rollback-<ver>.md` (time, cause, impact, rollback target, fix version).
  7. **Retrospective:** add the new pitfall to [references/03-environment-and-pitfalls.md](references/03-environment-and-pitfalls.md).
- **Output:** rollback record + fixed release.
- **Gate:** old version downloadable; bad version hidden; announcement published; manifest status `rolled_back`.
- **Rollback:** rollback can fail too, so **export the manifest and back up the jar before any delete**.
- **Detail:** [references/02-publishing-and-rollback.md](references/02-publishing-and-rollback.md) §6–§8.

---

## 5. Golden rules (8)

1. **Test before publishing.** Build, unit tests, server and client must pass; a failed server/client test blocks the release.
2. **Three artifacts per release.** Tag + jar + changelog; the version must agree in `gradle.properties`, mod metadata, CHANGELOG, README and Release title.
3. **Idempotent publishing.** One state file per platform; a rerun only fills gaps.
4. **Snapshot first.** Record commit, jar sha256 and tag before publishing; record platform IDs after.
5. **Hide before delete.** Prefer draft/archived/unlisted over delete; confirm users no longer depend on the file before deletion.
6. **Back up before irreversible actions.** Force push, tag deletion and platform file deletion all require a manifest and a jar backup.
7. **Never commit credentials.** Tokens live in `work/*.txt` or environment variables; `.gitignore` covers them.
8. **One manifest per release.** A release without a manifest is unfinished and cannot be rolled back reliably.

---

## 6. Quick paths

### 6.1 New mod to first GitHub Release

`P0 → P1 → P2 → P3 (MVP) → P6 → P8`

Minimum output: a project that reaches the main menu, one playable mechanic, a tag + jar + Release.

### 6.2 Patch release on an existing mod (~30 minutes)

`P6 (bump + changelog + build + dist + tag) → P8 → P9 → P10`

Use only a verified jar; the CF/MR state files skip versions that were already uploaded.

### 6.3 Add a new MC version (~2 hours, depending on downloads)

`P7 (single-version process_version.py) → results.json → P8 → P9 → P10`

Run with `--skip-tests` to get a build result first, then add server/client tests; do not publish if tests fail.

### 6.4 Emergency rollback (~10 minutes)

`P12: severity → hide on platforms (draft/archived/unlisted) → record → fix → patch release`

Hide first, then diagnose; do not delete files before you know the cause.

---

## 7. Reusable templates

### 7.1 Spec template

```markdown
# SPEC · <mod name>
- Version / date:
- Goal: <one sentence>
- Status: spec only / in progress / MVP done / released

## 0. Fixed decisions
| Item | Value |
| modid / package | |
| Core block/item | |
| First MC / loader / Java | |
| Version scheme | |
| Licence | |

## 1. Hard constraints
## 2. Directory layout
## 3. Registry list (countable)
## 4. Data model (JSON example)
## 5. Core algorithm (formula + edge cases)
## 6. UI/interaction
## 7. Acceptance cases (each executable in game)
## 8. Risks and open questions
## 9. Estimate (optimistic/realistic/pessimistic)
```

### 7.2 CHANGELOG entry

```markdown
## [<ver>] — <YYYY-MM-DD HH:mm>

**<one-line theme>**

- <change 1>
- <change 2>
- Known limitation: <...>
- Version <ver>, `dist/<modid>-<ver>.jar`
```

### 7.3 Release Notes (GitHub/CF/MR)

```markdown
## <mod> <modver>

- Minecraft **<mc>**, <Loader> **<loaderVer>**
- <change 1>
- <change 2>

### Build & test
| Check | Result |
| `gradlew build` | PASS |
| Dedicated server | PASS |
| Client | PASS |
| Release jar | `<jar>` |

### Install
1. Minecraft <mc> + <Loader> <loaderVer>
2. Put `<jar>` into `mods/` on client and server
3. Use `<command>` in game
```

### 7.4 RELEASE-MANIFEST.json (one per release)

```json
{
  "mod": "dropmultiplier",
  "mc": "1.20.1",
  "loader": "forge",
  "loader_version": "47.4.29",
  "mod_version": "1.0.0",
  "jar": "dist/dropmultiplier-1.20.1-1.0.0.jar",
  "sha256": "<sha256>",
  "git": {
    "repo": "Lmst-stm/Drop-Multiplier",
    "branch": "1.20.1",
    "tag": "v1.0.0+1.20.1",
    "commit": "<sha>"
  },
  "github_release": { "tag": "v1.0.0+1.20.1", "url": "" },
  "curseforge": { "project_id": 1524177, "file_id": 0 },
  "modrinth": { "project_id": "UM4RSf5D", "version_id": "" },
  "status": "published",
  "rolled_back": false,
  "notes": "work/rel-1.20.1.md"
}
```

Hash command (PowerShell):

```powershell
Get-FileHash "dist\dropmultiplier-1.20.1-1.0.0.jar" -Algorithm SHA256
```

### 7.5 Rollback announcement

```markdown
## <mod> <badver> rollback notice (<date>)

- Affected version: <badver> (<mc>/<loader>)
- Cause: <crash/data error/wrong file>
- Action: <badver> has been hidden/removed; use <lastgoodver>
- Fix: <fixver> is available; changelog: <link>
- Data impact: <none / backup required / config deletion required>
```

### 7.6 Commit message convention

| Prefix | Purpose | Example |
| --- | --- | --- |
| `feat(mX):` | New feature/milestone | `feat(m3): 5% ratio UI and live preview` |
| `fix:` | Bug fix | `fix: ignore rules were excluding mod datapack resources` |
| `chore(release):` | Release chores | `chore(release): v0.3.1 versioning and per-version archive` |
| `docs:` | Documentation | `docs: M1/M2 progress and manual acceptance checklist` |
| `art:` | Art assets | `art: align textures with the reference style` |

---

## 8. Credentials and security

| Credential | Location | Use | Notes |
| --- | --- | --- | --- |
| GitHub token | `work/.gh_token` | `gh release`, API | Never put it on the command line; use `GH_TOKEN` |
| CurseForge token | `work/cf-token.txt` | `X-Api-Token` for upload-file | Not the same as the v1 API `X-Api-Key` |
| Modrinth PAT | `work/modrinth-token.txt` | `Authorization: Bearer` | The account email must be verified |
| Git remote URL | `work/repo/.git/config` | push | Never embed a token in the remote URL; if `git remote -v` shows `https://user:token@...`, restore the plain URL and rotate the token |

`.gitignore` must cover: `work/cf-token.txt`, `work/modrinth-token.txt`, `work/.gh_token`, `.ghcfg/`, `.gitconfig`, build caches, logs, and large jars.

---

## 9. Reference navigation

| File | Content | Use when |
| --- | --- | --- |
| [references/01-version-matrix-and-porting.md](references/01-version-matrix-and-porting.md) | MC→loader→Java→mappings matrix; Forge/NeoForge/Fabric pipelines; branch/tag/artifact naming | P7 or adding an MC version |
| [references/02-publishing-and-rollback.md](references/02-publishing-and-rollback.md) | GitHub/CurseForge/Modrinth/mcmod commands, checks, state files, rollback runbooks, decision tree | P8–P10, P12 |
| [references/03-environment-and-pitfalls.md](references/03-environment-and-pitfalls.md) | PowerShell 5.1, UTF-8/BOM, sandbox, proxy, build/runtime/platform/network pitfalls | Build/publish failures |
| [references/04-acceptance-and-docs.md](references/04-acceptance-and-docs.md) | Build/unit/server/client acceptance; manual checklists; changelog/mcmod templates | Before every release |
| [references/05-scripts-and-templates.md](references/05-scripts-and-templates.md) | Reusable scripts: purpose, inputs, outputs, invocation | Reusing an existing script |

### Evidence index (verified in this workspace)

- Multi-version matrix: `work/matrix.json`, `work/manifest.json`, `work/results.json`,
  `work/modern_results.json`, `work/fabric_results.json`
- GitHub releases: `work/tools/process_version.py`, `work/tools/prep_version.py`,
  `work/tools/sync_readmes.py`, `work/push.log`, `work/rel-*.md`
- CurseForge: `work/cf_upload.py`, `work/cf-upload.mjs`, `work/retry_upload.py`,
  `work/cf-upload-state.json`, `work/cf-upload-report.md`
- Modrinth: `work/mr_upload.py`, `work/mr_remote.py`,
  `work/mr-upload-state.json`, `work/mr-upload-report.md`
- mcmod: `work/mcmod-intro.md`
