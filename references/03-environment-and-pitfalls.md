# 03 · Environment and Pitfalls

> This file groups the problems actually hit by the project into build, runtime, data, platform and network categories. Each entry is **symptom → cause → fix**. Check here before changing code.

---

## 0. PowerShell 5.1 quick reference (verified on Windows)

The reference environment is Windows PowerShell 5.1 (Desktop). These behaviours decide whether a command runs as written:

| Symptom | What was observed | Fix |
| --- | --- | --- |
| `curl` is an alias | `Get-Command curl` → `Alias / Invoke-WebRequest`; `curl -X PATCH` rejects the flags | Use `curl.exe` (verified 8.22.0) or `Invoke-RestMethod` |
| `Get-Content` defaults to ANSI | A UTF-8 file without a BOM reads as mojibake | `Get-Content ... -Encoding UTF8` |
| Python stdout defaults to GBK | `sys.stdout.encoding = gbk`; non-ASCII log lines are garbled | `$env:PYTHONIOENCODING = "utf-8"` plus `[Console]::OutputEncoding` |
| `<...>` is reserved syntax | `git rev-parse <tag>` raises a parser error | Assign `$tag = "v1.0.0"` and use `$tag` |
| Native stderr is shown as an error | Red text may still have `$LASTEXITCODE = 0` | Judge by exit code and output |
| `2>&1 \| Select-Object -First` | Can turn `$LASTEXITCODE` into `-1` (broken pipe) | Do not use it to decide success |

Start every new session with:

```powershell
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
```

Verified working commands:

- `tools\dev-gradle.cmd --version` → Gradle 9.8.2 (piping to `Select-Object` can make the exit code `-1`; run it directly).
- `Get-FileHash .\dist\*.jar -Algorithm SHA256` → wildcard expansion works.
- Paths with spaces/non-ASCII: `Copy-Item ... "test file.jar"` and `Get-FileHash` work.
- `git tag "v1.0.0+1.20.1"` and `git push origin ":refs/tags/v1.0.0+1.20.1"` → work (verified in a local bare repository).
- `gh release view/download "v1.0.0+1.20.1"` → works; the downloaded hash matches the asset digest.
- `python work\cf_upload.py` dry run → exit code 0; the final line is the pending/total count.

Current environment notes:

- `pypdf` is optional; the validator uses only the standard library.
- Modrinth `--check` returning `401 invalid_credentials` means the PAT needs to be replaced; do not continue.
- `work/repo` may contain a token in `git remote -v`; restore a plain URL and rotate the token if it does (never print the token).

---

## 1. Windows sandbox environment

### 1.1 Why default paths fail

The sandbox only allows writes inside the workspace. Gradle defaults to `C:\Users\<user>\.gradle`, and the game defaults to `%APPDATA%\.minecraft`, both outside the workspace. Redirect them:

| Variable | Value | Purpose |
| --- | --- | --- |
| `GRADLE_USER_HOME` | `<repo>\.gradle-home` (single) or `D:\dma-gradle-home` (multi) | Keep the Gradle cache writable |
| `APPDATA` | `.devhome/AppData/Roaming` | Keep game assets/config inside the project |
| `JAVA_HOME` | `C:\Program Files\Java\jdk-17` (single) | Pin the JDK; avoid auto-download |
| `JAVA_TOOL_OPTIONS` | `-Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8` | Non-ASCII paths and javac argfiles |
| `org.gradle.java.installations.paths` | absolute paths for 8/17/21/25 | Let Gradle find local JDKs |

A per-project wrapper encapsulates this:

```bat
set "JAVA_HOME=C:\Program Files\Java\jdk-17"
set "GRADLE_USER_HOME=%ROOT%\.gradle-home"
set "JAVA_TOOL_OPTIONS=-Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8"
set "APPDATA=%ROOT%\.devhome\AppData\Roaming"
cd /d "%ROOT%\<project>"
call gradlew.bat --no-daemon --console=plain %*
```

### 1.2 Keep machine-specific settings out of the repository

- Keep the repository `gradle.properties` clean (version, mappings, mod properties).
- Put local paths, proxy and JDK paths in `.gradle-home/gradle.properties` (user-level, ignored).
- Ignore `.devhome/`, `.gradle-home/`, `.preview/`, `.srcref/` and `libs/`.

---

## 2. Network and proxy

### 2.1 Environment facts

- System proxy: `http://127.0.0.1:7993`; GitHub, CurseForge, Modrinth and the release tooling all need it.
- Some TLS connections drop (`GOAWAY`/EOF); a rerun usually resumes.
- DNS may be poisoned; use the proxy/DoH to reach the real IP.

### 2.2 Build mirrors

| Purpose | Configuration | Location |
| --- | --- | --- |
| Gradle distribution | `https://mirrors.cloud.tencent.com/gradle/gradle-<ver>-bin.zip` | `gradle/wrapper/gradle-wrapper.properties` |
| Maven dependencies | `https://maven.aliyun.com/repository/public/`, `/central/` | `build.gradle` / `settings.gradle` |
| Forge plugins/dependencies | `https://maven.minecraftforge.net/` | `pluginManagement` + `buildscript` |
| Proxy | `systemProp.http.proxyHost=127.0.0.1`, `systemProp.http.proxyPort=7993` (https likewise) | local `gradle.properties` |

`process_version.py`'s `patch()` performs these replacements; copy them when porting manually.

---

## 3. Build pitfalls

| Symptom | Cause | Fix |
| --- | --- | --- |
| `zip END header not found` | A previous build left a truncated sources jar | Delete the cached file and re-download |
| First download `GOAWAY`/timeout | Network/proxy instability | Rerun; it resumes |
| Groovy parse error | Build script has a UTF-8 BOM | Remove the BOM |
| `MalformedInputException` | Non-ASCII path + javac argfile encoding | `JAVA_TOOL_OPTIONS=-Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8` |
| `:renameJar` fails | Needs a JDK 8 toolchain | Register `org.gradle.java.installations.paths`; disable auto-download |
| Configuration-cache error | Plugin incompatible with configuration cache | Use `--no-configuration-cache` or disable it |
| Out of memory | Wrong `-Xmx` | Use `-Xmx2G` for multi-version; MDK default for single |
| Plugin resolution hangs | Slow plugin portal | Add the Forge Maven to `pluginManagement` |
| 1.20.5+ `reobfJar` error | Newer Forge no longer needs it | Remove `finalizedBy reobfJar` |
| Missing old `snapshot` mapping | That MC has no such MCP version | Find the newest snapshot for the MC (`fix_mappings()`) |
| Java version mismatch | Wrong JDK | Follow the Java rule in ref 01 |

---

## 4. Runtime pitfalls

| Symptom | Cause | Fix |
| --- | --- | --- |
| UI crashes on open / client reads an empty buffer | `player.openMenu(provider)` does not send the position | Use `NetworkHooks.openScreen(serverPlayer, provider, pos)` |
| `NoSuchMethodError` (Tinkers/Mantle) | Released jars are SRG-mapped; dev is official | Do not run them in dev; verify in a production client or remap |
| Missing model/texture | Incomplete resources | Add blockstate/model/item model/PNG/lang; check the client log |
| Server loot error | Missing loot table | Add `data/<ns>/loot_tables/blocks/<block>.json` |
| Duplicate/missing registration | Wrong `DeferredRegister` order/naming | Check that the registry is attached to the mod bus in `@Mod` |
| Datapack material ignored | Listener not registered / wrong path | Check `data/<ns>/materials/*.json` and the reload listener |
| Client/server values diverge | Two implementations of the same formula | Share one pure-logic module |
| Tool NBT lost | Stack copied without NBT | Read/write NBT explicitly; use `ItemStack.copy()` |
| Crash without the optional mod | Hard class reference | Reflection + try/catch + degradation, or `compileOnly` + runtime detection |
| Access Transformer has no effect | Not declared in `mods.toml` | Add the AT declaration for the target loader |
| Stale GLM resources | The version has no GLM class | Delete `data/*/loot_modifiers/*` and `global_loot_modifiers.json` |

---

## 5. Data and encoding pitfalls

| Symptom | Cause | Fix |
| --- | --- | --- |
| Comments/text are garbled | File is not UTF-8 or has a BOM | Use UTF-8 without BOM; set `JAVA_TOOL_OPTIONS` |
| PowerShell reads text as mojibake | PS 5.1 `Get-Content` defaults to ANSI | Add `-Encoding UTF8`; write with `[IO.File]::WriteAllText(..., UTF8Encoding($false))` |
| JSON parse error | Trailing comma/comment | Validate with a JSON formatter; datapack JSON does not allow comments |
| Old save NBT fails | Field changes across versions | Provide defaults; create a new compound when missing |
| Config entries disappear | Type/path changed | 1.12.2 uses `config/*.cfg`; 1.13+ uses `config/*-server.toml` (`SERVER` type) |
| Multiplier has no effect | Disabled / whitelist / existing container | Run `/dropmultiplier info`; only newly generated loot is affected |

---

## 6. Platform pitfalls

| Symptom | Cause | Fix |
| --- | --- | --- |
| CF 403 `Just a moment...` | Cloudflare challenge on Node TLS fingerprint | Use Python `cf_upload.py`; back off; confirm the proxy |
| CF 401 | Token expired | Replace the token (`X-Api-Token`, not `X-Api-Key`) |
| CF 400 game version | `gameVersionNames` includes an unknown MC | Query `/game/versions` and use an existing name |
| MR 401 `verify your email` | Account email not verified | Verify it in Modrinth |
| MR 422 duplicate | `version_number` exists | Skip or bump |
| GH tag already exists | Re-releasing the same tag | Confirm the commit; delete/re-push only if intentional |
| GH asset 404 | Upload interrupted / name mismatch | `gh release upload <tag> <jar> --clobber` |
| `+` becomes `%2B` in URLs | URL encoding | Normal; do not edit the link by hand |
| Upload timeout | Proxy/network | Retry; stagger large uploads |

---

## 7. Debug order

1. **Read the log:** `run/logs/latest.log`, `build.log`, `queue-<mc>.log`.
2. **Read the versions:** `gradle.properties`, `mods.toml`/`neoforge.mods.toml`/`fabric.mod.json`, jar contents.
3. **Inspect the jar:** `jar tf` for classes/resources; `unzip -p ... META-INF/mods.toml`.
4. **Check mappings:** `official`/`snapshot`/`yarn` must match the loader.
5. **Check the network:** proxy, mirror, platform response body (not just the status code).
6. **Check state files:** whether CF/MR already uploaded, and whether the fileId/version id is correct.
7. **Minimal reproduction:** clean instance with only this mod; add dependencies one by one.

---

## 8. Evidence from the case study

- `work/cf_upload.py` header: Node undici TLS fingerprint gets 403 from Cloudflare; Python urllib works.
- `work/cf-upload-report.md`: upload records and fileIds.
- `work/mr-upload-report.md`: version records and version ids.
- `work/results.json`, `work/fabric_results.json`: per-version build/test outcomes.
