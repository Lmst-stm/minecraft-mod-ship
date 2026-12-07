# 05 · Scripts and Templates

> These scripts already worked in the case study. Reuse them before writing new ones.
> Each entry lists **purpose / input / output / invocation / notes**.

---

## 1. Build and development

### 1.1 `tools/dev-gradle.cmd`

- **Purpose:** per-project Gradle wrapper that pins the JDK, Gradle cache, APPDATA and UTF-8 options.
- **Input:** a Gradle task (`build`, `test`, `runClient`, `runServer`).
- **Output:** task result; logs under `run/logs/` and `build/`.
- **Invocation:** `tools\dev-gradle.cmd build`
- **Notes:** adjust `JAVA_HOME` and the `cd /d "%ROOT%\<project>"` line for your project.

### 1.2 `tools/gen-textures.ps1`

- **Purpose:** generate 16×16 item/block textures from a palette and shape functions (automatic outline and shading).
- **Input:** palette/shape definitions inside the script.
- **Output:** `<project>/src/main/resources/assets/<modid>/textures/{item,block,gui}/*.png`.
- **Invocation:** `powershell -ExecutionPolicy Bypass -File tools\gen-textures.ps1`
- **Notes:** these are stylised placeholders; hand-draw final art. Do not copy assets from other mods.

### 1.3 `tools/gen-parts.ps1`

- **Purpose:** generate grey tool parts (head/handle/binding) for runtime tinting.
- **Input:** 16×16 character art inside the script (`#` outline, `l/m/d` grey levels, `.` transparent).
- **Output:** `assets/<modid>/textures/item/part/*.png`.
- **Invocation:** `powershell -ExecutionPolicy Bypass -File tools\gen-parts.ps1`
- **Notes:** grey parts + `ItemColor` tinting; change the shape by editing the character art.

---

## 2. Multi-version pipeline

### 2.1 `work/tools/process_version.py`

- **Purpose:** end-to-end pipeline for one MC version (copy → patch → build → server/client tests → branch/tag/Release).
- **Input:** `--mc`, `--src`, `--java`, `--forge`; optional `--src-java`, `--skip-tests`, `--no-push`, `--publish-only`.
- **Output:** `work/v<mc>/` project, `build/libs/*.jar`, `work/rel-<mc>.md`, remote branch/tag/Release.
- **Invocation:**

```powershell
$env:PYTHONIOENCODING = "utf-8"
$mc = "1.20.1"
$src = "D:\mod-source\dropmultiplier\$mc\dropmultiplier"
$java = "C:\Program Files\Java\jdk-17"

python work\tools\process_version.py --mc $mc --src $src --java $java --forge 47.4.29
```

- **Notes:** tests failing return 2 and block publishing; `publish()` force-pushes the branch, so record the previous SHA first.

### 2.2 `work/tools/queue.py`

- **Purpose:** run multiple versions in sequence and resume from `results.json`.
- **Input:** `jobs-*.json` (`[{"mc","src","java","extra":[...]}]`).
- **Output:** `work/results.json`, `work/queue-<mc>.log`.
- **Invocation:** `python work\tools\queue.py work\jobs-fabric-23.json`
- **Notes:** versions with `rc=0` are skipped; read `queue-<mc>.log` after a failure.

### 2.3 `work/tools/prep_version.py`

- **Purpose:** create/update an orphan branch for one MC version, regenerate the README, commit/push/tag.
- **Input:** `--mc`, `--src`, `--forge`, `--modver`, `--repo`, `--manifest`, `--status`, `--push`.
- **Output:** branch, regenerated `README.md`, tag.
- **Invocation:** normally called by `process_version.py`; use it alone to rebuild a branch.
- **Notes:** it clears every non-`.git` file in the worktree; run it only in the target repository copy.

### 2.4 `work/tools/neo_pipeline.py` / `work/tools/neo26_batch.py`

- **Purpose:** NeoForge 1.21.4–1.21.11 / 26.x batch build and `runServer` log polling.
- **Input:** baseline `neo_1_21_4` / `neo_26_1`, MC, NeoForge version, JDK.
- **Output:** `work/neo_<mc>/` or `work/neo26_<mc>/`, build result, server log.
- **Invocation:** `python work\tools\neo26_batch.py` after editing the job list.
- **Notes:** 26.x needs JDK 25 + Gradle 9; `versionRange` in `neoforge.mods.toml` must cover the target MC.

### 2.5 `work/tools/fabric_build.py`

- **Purpose:** Fabric batch build by copying `fabric_1_21_1` and replacing Loom/API/Java/accessor settings.
- **Input:** MC list, Fabric API version, Loom version, JDK.
- **Output:** `work/fabric_build/<mc>/`, `-fabric.jar`, `work/fabric_results.json`.
- **Invocation:** edit the matrix inside the script, then `python work\tools\fabric_build.py`.
- **Notes:** 1.21.5+ needs the `ExperienceOrb` accessor rewrite; 1.18 server test failed once.

### 2.6 `work/tools/sync_readmes.py`

- **Purpose:** regenerate README on every version branch with the full supported-version table.
- **Input:** `work/.gh_token`, repository name, `FORGE` version map.
- **Output:** README updates on each branch.
- **Invocation:** `python work\tools\sync_readmes.py`
- **Notes:** uses the GitHub API; read the token from a file, never from the command line.

### 2.7 `work/tools/seed_libs.py`

- **Purpose:** pre-populate the local Gradle cache for an MC version to reduce download failures.
- **Input:** MC version.
- **Output:** `D:\dma-gradle-home` cache entries and a log.
- **Invocation:** `python work\tools\seed_libs.py 1.21.11`
- **Notes:** affects only the local cache; nothing is committed.

### 2.8 `work/tools/dmtest.py` / `real_server_test.py` / `real_client_test.py`

- **Purpose:** start a real server/client and decide PASS/FAIL from the log.
- **Input:**
  - `dmtest.py`: `build|server|client` + project directory + JDK (optional `--minutes`, `--skip-assets`, `--mainmenu-only`, `--log`).
  - `real_server_test.py`: `<mc> <forge> <jar> <javahome> [--dir DIR] [--minutes N]`.
  - `real_client_test.py`: `<project-dir> <jar> <javahome> <mc> [--minutes N]`.
- **Output:** test log, exit code (0 pass / 1 fail / 2 timeout).
- **Invocation:**

```powershell
$proj = "work\v1_20_1"   # example: replace with your project directory
$java = "C:\Program Files\Java\jdk-17"
$jar = "$proj\build\libs\dropmultiplier-1.20.1-1.0.0.jar"

python work\tools\dmtest.py server $proj $java --minutes 15 --skip-assets --log "$proj\server-test.log"
python work\tools\dmtest.py client $proj $java --minutes 10 --log "$proj\client-test.log"
python work\tools\real_server_test.py 1.20.1 47.4.29 $jar $java
python work\tools\real_client_test.py $proj $jar $java 1.20.1
```

- **Notes:** `runServer` does not exit; judge by the `Done` log line, then send `stop`. `real_client_test.py` works around the ForgeGradle 1.20.5+ “constructed 0 mods” dev-run issue.

---

## 3. Publishing

### 3.1 `work/cf_upload.py`

- **Purpose:** batch CurseForge upload (Python urllib + proxy + 403 backoff).
- **Input:** `work/cf-token.txt`, jar directory, `work/rel-<mc>.md`, `SKIP_ON_CF`.
- **Output:** `work/cf-upload-state.json`, `work/cf-upload-report.md`.
- **Invocation:** `python work\cf_upload.py` (dry run) → `python work\cf_upload.py --apply`.
- **Notes:** do not use the Node version (TLS fingerprint blocked by Cloudflare); the token is `X-Api-Token`.

### 3.2 `work/cf-upload.mjs`

- **Purpose:** historical Node uploader.
- **When to use:** only if the Node TLS-fingerprint issue is fixed; otherwise use the Python version.
- **Notes:** it was challenged by Cloudflare in this environment.

### 3.3 `work/retry_upload.py`

- **Purpose:** retry wrapper for CurseForge 403 challenges.
- **Input:** number of rounds and delay in seconds.
- **Output:** runs `cf_upload.py --apply` until nothing is pending or the rounds run out.
- **Invocation:** `python work\retry_upload.py 10 90`

### 3.4 `work/cfupload_remote.py` / `work/wait_and_upload.py`

- **Purpose:** remote / delayed upload fallback when the network is unstable.
- **Input:** `cfupload_remote.py` takes a token plus one or more jar paths; `wait_and_upload.py` reads the token and jar directory.
- **Output:** upload result; `wait_and_upload.py` probes for 15 s and only calls `cf_upload.py --apply` after a 200.
- **Invocation:** `python work\cfupload_remote.py <token> <file1.jar> ...`; `python work\wait_and_upload.py`.

### 3.5 `work/mr_upload.py`

- **Purpose:** batch Modrinth upload (draft project creation, state dedupe, Fabric API dependency).
- **Input:** `work/modrinth-token.txt`, project slug/id, jar directory.
- **Output:** `work/mr-upload-state.json`, `work/mr-upload-report.md`.
- **Invocation:** `--check` → `--create-draft` → `--apply`.
- **Notes:** the account email must be verified; the PAT needs write permission.

### 3.6 `work/mr_remote.py`

- **Purpose:** upload to Modrinth from a remote host when the local network fails.
- **Input:** token, project id, jar directory.
- **Output:** one JSON line per file (success/skip/failure).
- **Invocation:** `python work\mr_remote.py <token> <project_id> "<dir>"`.
- **Notes:** dedupes by `version_number`.

---

## 4. New-project copy checklist

Copy these into a new project:

1. `tools/dev-gradle.cmd` → adjust the project directory/JDK.
2. `.gitignore` → keep build/cache/credential/large-file rules.
3. `work/tools/process_version.py` + `prep_version.py` + `queue.py` → change repository, project id and paths.
4. `work/cf_upload.py` + `retry_upload.py` → change `PROJECT_ID`, jar directory and token path.
5. `work/mr_upload.py` + `mr_remote.py` → change `PROJECT_SLUG`, `FABRIC_API_ID` and token path.
6. `work/tools/dmtest.py` → generic; reuse directly.
7. `tools/gen-textures.ps1` / `gen-parts.ps1` → change palette/shape/resource paths.

**Do not copy:** `.gradle-home/`, `.devhome/`, `work/v*` build directories, `libs/`, or token files.
