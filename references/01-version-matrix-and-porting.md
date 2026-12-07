# 01 · Version Matrix and Porting

> This file answers three questions: **which loader, Java version and mappings each MC version uses**, **how to run each loader's porting pipeline**, and **how to name branches, tags and artifacts**. Use it for P7 or when adding an MC version.

---

## 1. Matrix

### 1.1 Forge line (1.12.2 → 1.21.3)

| Minecraft | Forge | Java | Mapping / build notes | Case-study status |
| --- | --- | --- | --- | --- |
| 1.12.2 | 14.23.5.2859 | 8 | ForgeGradle 3 + `mappings channel: 'snapshot', version: '20171003-1.12'` | Released (historical artifact spelling `dropmultipler`) |
| 1.13.2 | 25.0.223 | 8 | FG3; 1.13 resource/registry changes | Released |
| 1.14 / 1.14.1 / 1.14.2 | 26.0.x | 8 | FG3; `mods.toml` introduced | Released (Fabric for 1.14/1.14.1; Forge from 1.14.2) |
| 1.14.3 / 1.14.4 | 27.0.60 / 28.2.30 | 8 | Same | Released |
| 1.15 / 1.15.1 / 1.15.2 | 29.0.4 / 30.0.51 / 31.2.62 | 8 | Same | Released |
| 1.16.1 / 1.16.2 / 1.16.3 / 1.16.4 / 1.16.5 | 32.0.108 / 33.0.61 / 34.1.42 / 35.1.37 / 36.2.42 | 8 | Old patch versions may need an MCP snapshot fix | Released (1.16.1–1.16.4 initially failed; fixed with patch scripts) |
| 1.17.1 | 37.1.1 | 17 | First Java 17 line; official mappings | Released |
| 1.18 / 1.18.1 / 1.18.2 | 38.0.17 / 39.1.2 / 40.3.12 | 17 | Same | Released |
| 1.19 / 1.19.1 / 1.19.2 / 1.19.3 / 1.19.4 | 41.1.0 / 42.0.9 / 43.5.2 / 44.1.23 / 45.4.5 | 17 | Same | Released |
| 1.20 / 1.20.1 | 46.0.14 / 47.4.29 | 17 | FG7; `official` mappings; no data components yet | Released (1.20.1 is the primary line) |
| 1.20.2 / 1.20.3 / 1.20.4 | 48.1.0 / 49.0.2 / 49.2.13 | 17 | Minor `mods.toml`/resource changes | Released |
| 1.20.6 | 50.2.15 | 21 | First Java 21 line; **remove `reobfJar` on 1.20.5+** | Released |
| 1.21 / 1.21.1 | 51.0.33 / 52.1.21 | 21 | `ResourceLocation` construction changes | Released |
| 1.21.3 | 53.1.16 | 21 | Last commonly used Forge line | Released |

> Forge does not ship a 1.21.4+ line. Use NeoForge from 1.21.4 onward.

### 1.2 NeoForge line (1.21.4 → 26.3)

| Minecraft | NeoForge | Java | Notes | Case-study status |
| --- | --- | --- | --- | --- |
| 1.21.4 | 21.4.123 | 21 | NeoGradle; `neoforge.mods.toml` | Released |
| 1.21.5 | 21.5.101 | 21 | Same | Released |
| 1.21.6 | 21.6.20-beta | 21 | Beta loader; state it in release notes | Released |
| 1.21.7 | 21.7.25-beta | 21 | Same | Released |
| 1.21.8 | 21.8.57 | 21 | Same | Released |
| 1.21.9 | 21.9.16-beta | 21 | Same | Released |
| 1.21.10 | 21.10.64 | 21 | Same | Released |
| 1.21.11 | 21.11.48 | 21 | Same | Released |
| 26.1 / 26.1.1 | 26.1.0.19-beta / 26.1.1.15-beta | 25 | Gradle 9 + JDK 25; `Identifier` replaces `ResourceLocation` | Released |
| 26.1.2 | 26.1.2.126 | 25 | Stable 26.1 patch; template baseline | Released |
| 26.2 / 26.3 | 26.2.0.93 / 26.3.0.102 | 25 | Same | Released |

> In 26.x the loader version is no longer the MC version. Use the `versionRange` in `neoforge.mods.toml` as the source of truth.

### 1.3 Fabric line (1.14 → 1.21.11)

| Minecraft | Fabric API | Java | Notes |
| --- | --- | --- | --- |
| 1.14 / 1.14.1 / 1.14.2 / 1.14.3 / 1.14.4 | 0.28.5+1.14 | 8 | Backport from the template; adjust Loom per MC |
| 1.15 / 1.15.1 / 1.15.2 | 0.28.5+1.15 | 8 | Same |
| 1.16.1 / 1.16.2 / 1.16.3 / 1.16.4 / 1.16.5 | 0.42.0+1.16 | 8 | Same |
| 1.17 / 1.17.1 | 0.46.6+1.17 | 17 | Same |
| 1.18 / 1.18.1 / 1.18.2 | 0.46.6+1.18 / 0.77.0+1.18.2 | 17 | 1.18 server test failed once; mark separately |
| 1.19 / 1.19.1 / 1.19.2 / 1.19.3 / 1.19.4 | 0.87.2+1.19.x | 17 | Same |
| 1.20.1 / 1.20.2 / 1.20.3 / 1.20.4 / 1.20.5 / 1.20.6 | 0.9x+1.20.x | 17 / 21 | 1.20.5+ uses Java 21 |
| 1.21 / 1.21.1 / 1.21.2 / 1.21.3 | 0.102.0+1.21 → 0.114.1+1.21.3 | 21 | Template baseline: `work/fabric_1_21_1` |
| 1.21.4 → 1.21.11 | 0.119.4+1.21.4 → 0.136.1+1.21.8+ | 21 | 1.21.5+ needs a Mixin accessor rewrite |
| 26.x | matching 26.x API | 25 | New template; same era as NeoForge 26 |

> Fabric uses Fabric Loader 0.20.1 in this case study, Mojang mappings + Loom. It does not use Forge's `mods.toml`.

### 1.4 Java selection rule (hard rule)

```text
1.12.2 – 1.16.5  → Java 8
1.17   – 1.20.4  → Java 17
1.20.6 – 1.21.x  → Java 21
26.x             → Java 25
```

Do not compile an old MC with a newer JDK (class-version mismatch), and do not compile a new MC with an older JDK (missing APIs/bytecode). Gradle itself may run on a newer JVM when a toolchain compiles for the target.

---

## 2. Branch, tag and artifact naming

| Object | Rule | Example |
| --- | --- | --- |
| Branch (Forge/NeoForge) | Exact MC version | `1.20.1`, `1.21.11`, `26.1` |
| Branch (Fabric) | `fabric-<mc>` to avoid collisions | `fabric-1.21.1` |
| Tag | `v<semver>+<mc>`; add the loader when the same MC has two loaders | `v1.0.0+1.20.1`, `v1.0.0+fabric-1.21.1` |
| Artifact (Forge) | `<modid>-<mc>-<semver>.jar` | `dropmultiplier-1.20.1-1.0.0.jar` |
| Artifact (NeoForge) | `<modid>-<mc>-<semver>-neoforge.jar` | `dropmultiplier-1.21.10-1.0.0-neoforge.jar` |
| Artifact (Fabric) | `<modid>-<mc>-<semver>-fabric.jar` | `dropmultiplier-1.21.1-1.0.0-fabric.jar` |
| Historical spelling | Early 1.12.2 artifacts used `dropmultipler` (one fewer `i`) | Parsers must accept both spellings |

- Branches are **orphan branches**: each contains one complete project and does not share history. `prep_version.py` regenerates the README.
- Publishing force-pushes the branch (`refs/heads/<mc>:refs/heads/<mc>`). **Record the previous commit SHA in the manifest before forcing**, or rollback depends on the reflog/GitHub UI.
- `+` is legal in a git ref but is encoded as `%2B` in URLs (e.g. `v1.0.1%2B1.15.1`). This is expected.

---

## 3. Forge pipeline (`work/tools/process_version.py`)

### 3.1 What it does (nine steps)

| Step | Function | Action | Failure symptom |
| --- | --- | --- | --- |
| 1 | `copy_src` | Copy the source tree, excluding `build/.gradle/run/logs/.git`, `*.zip`, `*.log` | Missing files at build time |
| 2 | `patch` | Point the wrapper at a mirror; add Aliyun Maven; add UTF-8; set `-Xmx2G`; add proxy | Slow downloads / encoding errors |
| 3 | `fix_plugin_repos` | Add `maven.minecraftforge.net` to `pluginManagement` | Plugin resolution hangs |
| 4 | `bump_version` | Update `forge_version`; increment the patch in `mod_version`; update build.gradle coordinates | Version mismatch |
| 5 | `fix_java` | Set `JavaLanguageVersion.of(<major>)` | Wrong class version |
| 6 | `fix_mappings` | If an old MCP snapshot is missing, pick the newest snapshot for that MC | Mapping errors |
| 7 | `fix_reobf` | Remove `finalizedBy reobfJar` on 1.20.5+ | reobf build error |
| 8 | `gradle build` | No daemon; log to `build/log` | rc=1 |
| 9 | `run_tests` + `publish` | `dmtest.py server` (15 min) + `client` (10 min, one retry); publish only if both pass | rc=2 (no publish) |

### 3.2 Single-version command

```powershell
$mc = "1.20.1"
$src = "D:\mod-source\dropmultiplier\$mc\dropmultiplier"
$java = "C:\Program Files\Java\jdk-17"

python work\tools\process_version.py `
  --mc $mc `
  --src $src `
  --java $java `
  --forge 47.4.29
```

Options:

| Option | Purpose |
| --- | --- |
| `--skip-tests` | Build only; never publish from this run |
| `--no-push` | Build/test without pushing or publishing |
| `--src-java <dir>` | Replace `src/main/java` with a donor project (common for cross-version ports) |
| `--publish-only <jar>` | Skip build/test and publish a jar that was already verified |

### 3.3 Batch and resume

```powershell
# jobs-<batch>.json:
# [{"mc":"1.15","src":"...","java":"C:\\Program Files\\Java\\jdk1.8.0_361","extra":["--skip-tests"]}]
python work\tools\queue.py work\jobs-fabric-23.json
```

- `queue.py` writes `rc/minutes/tail` to `work/results.json` after each version and skips versions with `rc=0`.
- If one version fails, read `queue-<mc>.log`, fix it, and rerun that version alone.

### 3.4 Publish step (`publish()`)

1. `prep_version.py`: switch to the orphan branch → clean the worktree → copy the project → regenerate README → commit.
2. `git push -f origin refs/heads/<mc>:refs/heads/<mc>`.
3. `git tag -f v<semver>+<mc>` and `git push -f origin refs/tags/<tag>`.
4. Write `work/rel-<mc>.md` with build/server/client results.
5. `gh release create <tag> <jar> -R <repo> --title ... --notes-file ...`.

> `publish()` is called only when both `srv` and `cli` are true. A `build-only` status is never published.

---

## 4. NeoForge pipeline

### 4.1 1.21.4–1.21.11 (`work/tools/neo_pipeline.py`)

- Baseline: `work/neo_1_21_4` (verified).
- Copy the baseline → change the NeoForge version in `build.gradle` → update `version` and `versionRange` in `META-INF/neoforge.mods.toml`.
- `runServer` does not exit on its own. The script polls `run/logs/latest.log`, waits for `Done`, sends `stop`, then judges PASS/FAIL.
- For beta loaders, record the exact loader version and status in `manifest.json`.

### 4.2 26.x (`work/tools/neo26_batch.py`)

- Baseline: `work/neo_26_1` (26.1.2, Gradle 9 + JDK 25).
- Differences from 1.21.x: `Identifier` replaces `ResourceLocation`; `versionRange` uses `[26.x,)`; Gradle 9 requires JDK 25.
- `job_loot_api`: `new` or `old`, switching the `LootItemCondition[]` constructor shape.

### 4.3 NeoForge checklist

- [ ] `gradlew build` produces a jar; `neoforge.mods.toml` `version` equals `<mc>-<semver>`
- [ ] `versionRange` covers the target MC
- [ ] `runServer` log contains `Done (...)`, no mod exception
- [ ] `runClient` reaches the main menu
- [ ] Artifact name contains `-neoforge`

---

## 5. Fabric pipeline (`work/tools/fabric_build.py`)

- Template: `work/fabric_1_21_1` (verified, Mojang mappings).
- Per MC: copy the template → change `fabric-loom`, `minecraft_version`, `fabric_version`, `mod_version` and the Java toolchain.
- 1.21.5+: change the `ExperienceOrb` accessor to `@Invoker("setValue")` and update the call site.
- Below 1.17: adjust old APIs/events and set `sourceCompatibility`/`targetCompatibility` to 1.8.
- Build then run `runServer`; Fabric metadata lives in `fabric.mod.json`, not `mods.toml`.

### 5.1 Fabric checklist

- [ ] `fabric.mod.json` `version` equals `<mc>-<semver>`
- [ ] `fabric_version` matches the MC (see §1.3)
- [ ] `runServer` passes (1.18 failed once; mark it explicitly)
- [ ] Artifact name contains `-fabric`
- [ ] Modrinth upload adds Fabric API dependency `P7dR8mSH`

---

## 6. Mapping / Java / reobf decision table

| Situation | Choice | Action |
| --- | --- | --- |
| Forge 1.20.1 (FG7) | `official` | `mapping_channel=official`, `mapping_version=1.20.1` |
| Forge ≤1.16.5 (FG3) | MCP snapshot | `mappings channel: 'snapshot', version: '<date>-<mc>'`; use the newest for that MC if missing |
| Forge ≥1.20.5 | No reobf needed | Remove `jar.finalizedBy reobfJar` and `reobfJar` references |
| NeoForge 1.21.4+ | Official mappings + NeoGradle | Do not apply ForgeGradle reobf |
| Fabric | Mojang mappings (template) or Yarn | Keep one mapping system per project |
| Old Java target | 8 | `sourceCompatibility/targetCompatibility = 1.8`, toolchain 8 |
| 1.17–1.20.4 | 17 | Toolchain 17 |
| 1.20.6–1.21.x | 21 | Toolchain 21 |
| 26.x | 25 | Toolchain 25 |

---

## 7. Common failure modes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Could not find ... snapshot:<ver>` | The MC has no such MCP snapshot | Let `fix_mappings()` pick the newest; or edit `build.gradle` |
| `NoSuchMethodError` / `NoClassDefFoundError` at runtime | Released mod jars are SRG-mapped; dev is official | Do not run released dependencies in dev; verify in a production client or remap first |
| `reobfJar` missing/failing | 1.20.5+ no longer needs it | Remove `finalizedBy reobfJar` |
| Stale `global_loot_modifiers` resources | The version has no GLM class | Delete `*loot_modifiers*` resources |
| 1.20.6+ built with JDK 17 | Java version too low | Use JDK 21 |
| 1.16.x built with JDK 17 | Class version too high | Use JDK 8 |
| Fabric 1.21.5+ compile error | `ExperienceOrb` field/method changed | Use an `@Invoker` accessor |
| Fabric 1.18 `server=false` | Server test timed out/crashed | Run `real_server_test.py` separately; mark `build-only` |
| Build hangs on downloads | Mirror/proxy | Tencent Gradle mirror + Aliyun Maven + proxy 7993 |
| Mojibake in Chinese paths | Encoding | `JAVA_TOOL_OPTIONS=-Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8` |

---

## 8. Per-version acceptance (P7 gate)

- [ ] `build/libs/*.jar` exists and the name follows §2
- [ ] Jar metadata version equals `<mc>-<semver>` (`mods.toml`, `neoforge.mods.toml` or `fabric.mod.json`)
- [ ] Server log contains `Done`, no mod exception
- [ ] Client reaches the main menu; no `missing model/texture`, no `ERROR`
- [ ] `manifest.json` has the entry (mc/loader/forge/modver/status/java)
- [ ] Failed versions are not published; mark them `failed` or `build-only` with a reason
