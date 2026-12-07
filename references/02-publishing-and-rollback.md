# 02 · Publishing and Rollback

> This is the runbook for P8–P10 and P12. **Publishing order is fixed: GitHub → CurseForge → Modrinth → mcmod.**
> GitHub is the source of truth; platform uploads are idempotent and can be retried.

---

## 0. Preflight (Windows PowerShell 5.1, verified)

```powershell
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$tag = "v1.0.0+1.20.1"
$repo = "Lmst-stm/Drop-Multiplier"

gh auth status
git -C work/repo show $tag --stat --oneline
gh release view $tag -R $repo --json tagName,assets
python work\mr_upload.py --check
python work\cf_upload.py
```

Checks:

- `gh auth status` is logged in; `gh release view` returns data.
- `mr_upload.py --check` must show `user -> 200`; on 401, replace the PAT before continuing.
- `cf_upload.py` dry run ends with the pending/total count; compare it with your expectation.
- If `rel-*.md` has a BOM, run the “strip BOM” step in §2.1 first.

---

## 0.1 State machine

```text
[verified jar]
   │
   ├─ P8 GitHub: branch push → tag push → release create ──→ release_url
   ├─ P9 CurseForge: upload-file → fileId → state/report
   ├─ P10 Modrinth: POST /version → version_id → state/report
   └─ P11 mcmod: edit page → version table
        │
        ▼
   [RELEASE-MANIFEST.json: status=published]
        │
   problem found
        ▼
   [P12 rollback: hide → replace → delete → code revert]
```

Before publishing, have:

- [ ] a verified jar (P6/P7 gate passed)
- [ ] `sha256`
- [ ] the commit SHA the tag points to
- [ ] release notes (`work/rel-<mc>.md`)
- [ ] platform credentials (never committed)
- [ ] the previous good tag/jar (rollback target)

---

## 1. Snapshot and manifest

Run this once per release and write the result to `RELEASE-MANIFEST.json` (template in `SKILL.md` §7.4).

```powershell
# 1) Record the commit (repository lives in work/repo)
git -C work/repo rev-parse HEAD

# 2) Record the tag
git -C work/repo rev-parse "v1.0.0+1.20.1"

# 3) Hash the jar ($jar = the freshly built jar; the case-study archive is in Libs)
$jar = "D:\mod-archive\dropmultiplier-1.20.1-1.0.0.jar"
Get-FileHash $jar -Algorithm SHA256

# 4) If the jar is still in build/libs, copy it to the archive first
$built = "work\v1_20_1\build\libs\dropmultiplier-1.20.1-1.0.0.jar"
if (Test-Path -LiteralPath $built) {
    Copy-Item $built "D:\mod-archive\" -Force
} else {
    Write-Output "No jar in build/libs; using the existing archive."
}
```

**Why it matters:** rollback needs to answer “which commit, which fileId and which version id belongs to the bad release”. Without a manifest you are guessing from logs.

---

## 2. GitHub publish and rollback

### 2.1 Publish

```powershell
$jar = "D:\mod-archive\dropmultiplier-1.20.1-1.0.0.jar"

# Branch (one per MC, orphan; force-pushed on release)
git -C work/repo push -f origin refs/heads/1.20.1:refs/heads/1.20.1

# Tag (+ is encoded as %2B in URLs; that is normal)
git -C work/repo tag -f "v1.0.0+1.20.1"
git -C work/repo push -f origin "refs/tags/v1.0.0+1.20.1"

# Strip the BOM from the notes file
$p = (Resolve-Path "work\rel-1.20.1.md").Path
$t = [IO.File]::ReadAllText($p, [Text.Encoding]::UTF8)
[IO.File]::WriteAllText($p, $t, (New-Object Text.UTF8Encoding($false)))

# Read and trim the token
$env:GH_TOKEN = (Get-Content "work\.gh_token" -Raw -Encoding UTF8).Trim()

# Create the Release
gh release create "v1.0.0+1.20.1" $jar `
  -R Lmst-stm/Drop-Multiplier `
  --title "Drop Multiplier 1.0.0 (Minecraft 1.20.1)" `
  --notes-file "work\rel-1.20.1.md"
```

> The tag above is an example. A real release uses a new tag; `gh release create` fails with “already exists” if the tag/release is present.

Verify:

```powershell
New-Item -ItemType Directory -Force -Path .\tmp-verify | Out-Null
gh release view "v1.0.0+1.20.1" -R Lmst-stm/Drop-Multiplier --json tagName,name,assets
gh release download "v1.0.0+1.20.1" -R Lmst-stm/Drop-Multiplier -D .\tmp-verify
Get-FileHash .\tmp-verify\*.jar -Algorithm SHA256   # compare with local
```

Gate:

- [ ] Release page reachable; asset downloadable
- [ ] Asset size/hash matches local
- [ ] Tag points to the right commit; branch HEAD matches the tag
- [ ] Notes contain MC/loader/version/install steps

### 2.2 Rollback (preferred order)

**Level 1: hide, do not delete (fastest, keeps evidence)**

```powershell
# Draft: invisible to the public, asset preserved
gh release edit "v1.0.0+1.20.1" -R Lmst-stm/Drop-Multiplier --draft

# Or mark as pre-release
gh release edit "v1.0.0+1.20.1" -R Lmst-stm/Drop-Multiplier --prerelease
```

**Level 2: delete the Release, keep the tag**

```powershell
gh release delete "v1.0.0+1.20.1" -R Lmst-stm/Drop-Multiplier --yes
# Add --cleanup-tag to delete the tag as well
```

**Level 3: delete the tag (after the Release is gone or confirmed unnecessary)**

```powershell
git -C work/repo tag -d "v1.0.0+1.20.1"
git -C work/repo push origin ":refs/tags/v1.0.0+1.20.1"
```

> This is a rollback example. Confirm the tag/branch before running; tag deletion is irreversible.

**Level 4: revert the code (choose one)**

| Method | Command | Use when | Risk |
| --- | --- | --- | --- |
| Safe revert (recommended) | `git -C work/repo revert <bad_commit>` → commit → push | Public branch, multiple collaborators | History preserved, extra revert commit |
| Hard reset | `git -C work/repo reset --hard <last_good>` → `git -C work/repo push -f origin <branch>` | Only you use the branch and history must match | Rewrites history; others must reset/re-clone |

Before a hard reset:

```powershell
$bad = git -C work/repo rev-parse HEAD
$good = git -C work/repo rev-parse v1.0.0+1.20.1   # example: replace with the previous good tag
git -C work/repo log --oneline -5
```

**Level 5: publish a fix.** Bump the patch version (`1.0.0 → 1.0.1`) and run P6→P8 again. **Never reuse `1.0.0`.**

### 2.3 GitHub rollback checklist

- [ ] Bad Release is draft/deleted
- [ ] Bad tag deleted (only if reusing the version number; otherwise keep it as evidence)
- [ ] Branch HEAD points to the fix commit
- [ ] Old tag still downloadable
- [ ] Manifest has `rolled_back: true` and `rollback_to: <ver>`
- [ ] Announcement published (`SKILL.md` §7.5)

---

## 3. CurseForge publish and rollback

### 3.1 Key facts

- Upload endpoint (legacy): `POST https://minecraft.curseforge.com/api/projects/{projectId}/upload-file`
- Auth: `X-Api-Token: <token>` (matches `work/cf-token.txt` in this case study)
- **Not** the v1 API `X-Api-Key`; do not mix the two credentials.
- CurseForge sits behind Cloudflare. **Node/undici TLS fingerprints get a 403 challenge; Python urllib works** (verified). Use `work/cf_upload.py`, not `work/cf-upload.mjs`.
- Use the proxy: `http://127.0.0.1:7993`.
- Use `gameVersionNames` (names), not IDs: the same MC version can appear under multiple version types in CurseForge, and IDs are easy to pick from the wrong group.
- `releaseType`: `release` / `beta` / `alpha`; this case study uses `release`.

### 3.2 Publish

```powershell
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

# 1) Dry run: list the plan, upload nothing
python work\cf_upload.py

# 2) Check: filename parses, MC exists on CurseForge, not in SKIP_ON_CF, not in state
#    Only rows marked UPLOAD will be uploaded

# 3) Upload
python work\cf_upload.py --apply

# 4) On Cloudflare 403: back off and retry (10 rounds, 90 s apart)
python work\retry_upload.py 10 90
```

Upload metadata (generated by the script):

```json
{
  "changelog": "<contents of work/rel-<mc>.md, or generated>",
  "changelogType": "markdown",
  "displayName": "dropmultiplier-1.20.1-1.0.0",
  "releaseType": "release",
  "gameVersionNames": ["Client", "Server", "Forge", "1.20.1"]
}
```

State file `work/cf-upload-state.json`:

```json
{
  "version": 1,
  "uploads": {
    "dropmultiplier-1.20.1-1.0.0.jar": {
      "fileId": 9573669,
      "uploadedAt": "2026-11-12T12:53:01.000Z",
      "mc": "1.20.1"
    }
  }
}
```

Verify:

- [ ] Non-empty `fileId` returned
- [ ] State file has the jar entry
- [ ] `work/cf-upload-report.md` has the row
- [ ] Project Files page shows the right MC/loader/version/size
- [ ] Download once and compare the hash with local

### 3.3 Rollback

**Preferred order: hide/unlist first, replace second, delete last.**

| Level | Action | How | Reversible |
| --- | --- | --- | --- |
| 1 | Unlist/hide the file | Author dashboard → project → Files → target file → hide/disable | Yes |
| 2 | Delete the file | Author dashboard → Files → Delete; or the v1 API below | No |
| 3 | Upload a fix | Bump the patch version and run `cf_upload.py --apply` | Adds a new file |
| 4 | Unlist the whole project | Author dashboard / CurseForge support; the API has no project delete | No; use with care |

v1 API delete (requires `X-Api-Key`, which is different from the upload token; use the web UI if you do not have it):

```http
DELETE https://api.curseforge.com/v1/mods/{projectId}/files/{fileId}
X-Api-Key: <api-key>
```

After deleting:

1. Remove the jar from `work/cf-upload-state.json` (`uploads`), or the script will think it was uploaded.
2. Mark the row in `work/cf-upload-report.md` as `rolled_back`.
3. If only the file was wrong (same version number): delete the wrong file → re-upload the correct jar with the same `displayName` → store the new fileId in state.
4. If the version itself is bad: hide/delete it → publish a patch version → announce.

### 3.4 CF errors

| Error | Cause | Action |
| --- | --- | --- |
| 403 `Just a moment...` | Cloudflare challenge (Node TLS fingerprint) | Use Python `cf_upload.py`; back off; confirm the proxy |
| 401 Unauthorized | Invalid/expired token | Regenerate the token and update `work/cf-token.txt` |
| 400 `game version` | `gameVersionNames` includes an unknown MC | Query `/game/versions` and use an existing name |
| 409/duplicate | Same version already uploaded | Check state and the CF page; do not upload again |
| Upload timeout | Large file / slow network | Retry; `open_retry` already has ten backoff attempts |
| File uploaded but wrong | displayName/version parsed incorrectly | Delete and re-upload with a corrected name |

---

## 4. Modrinth publish and rollback

### 4.1 Key facts

- API: `https://api.modrinth.com/v2`
- Auth: `Authorization: Bearer <PAT>`; **the account email must be verified**, otherwise `/project` and `/version` return 401 (`Please verify your email before publishing!`).
- Version number format: `<semver>-<mc>-<loader>` (e.g. `1.0.0-1.20.1-forge`). Note that the jar name uses the reverse order: `<modid>-<mc>-<semver>`.
- Fabric versions require the Fabric API dependency `P7dR8mSH` with `dependency_type: required`.
- Create the project as a draft first, then upload versions.

### 4.2 Publish

```powershell
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

# 1) Check account/project
python work\mr_upload.py --check

# 2) Create a draft project (first time only; icon optional)
python work\mr_upload.py --create-draft

# 3) Upload every jar not yet uploaded
python work\mr_upload.py --apply

# 4) Remote upload (when the local network cannot reach Modrinth)
$token = (Get-Content "work\modrinth-token.txt" -Raw -Encoding UTF8).Trim()
$projectId = "UM4RSf5D"
$jarDir = "D:\mod-archive"
python work\mr_remote.py $token $projectId $jarDir
```

Version payload (generated by the script):

```json
{
  "project_id": "UM4RSf5D",
  "name": "dropmultiplier-1.20.1-1.0.0",
  "version_number": "1.0.0-1.20.1-forge",
  "changelog": "...",
  "game_versions": ["1.20.1"],
  "loaders": ["forge"],
  "version_type": "release",
  "featured": false,
  "status": "listed",
  "dependencies": [],
  "file_parts": ["file"],
  "primary_file": "file"
}
```

State file `work/mr-upload-state.json`:

```json
{
  "project": { "id": "UM4RSf5D", "slug": "drop-multiplier", "status": "draft" },
  "versions": {
    "dropmultiplier-1.20.1-1.0.0.jar": {
      "version_id": "ryJA0CQm",
      "version_number": "1.0.0-1.20.1-forge",
      "mc": "1.20.1",
      "loader": "forge"
    }
  }
}
```

Verify:

- [ ] `version_id` returned
- [ ] `GET /v2/version/{id}` has the correct `game_versions`/`loaders`
- [ ] Project page lists the version
- [ ] Fabric version has the Fabric API dependency
- [ ] Download hash matches local

### 4.3 Rollback

| Level | Action | API/operation | Notes |
| --- | --- | --- | --- |
| 1 | Archive/hide the version | `PATCH /v2/version/{id}` body `{"status":"archived"}`, `"unlisted"` or `"draft"` | Keeps the record, hides it |
| 2 | Delete the version | `DELETE /v2/version/{id}` | Irreversible; PAT needs write permission |
| 3 | Unlist the project | `PATCH /v2/project/{id}` body `{"status":"unlisted"}` (or the author dashboard) | Affects the whole project |
| 4 | Upload a fix | Bump the patch and run `mr_upload.py --apply` | Recommended |

```powershell
$pat = (Get-Content "work\modrinth-token.txt" -Raw -Encoding UTF8).Trim()
$versionId = "ryJA0CQm"   # example: use the value from the manifest/state

# Archive (stop the bleeding)
curl.exe --proxy "http://127.0.0.1:7993" -X PATCH `
  -H "Authorization: Bearer $pat" `
  -H "Content-Type: application/json" `
  -d '{"status":"archived"}' `
  "https://api.modrinth.com/v2/version/$versionId"

# Delete (after confirmation)
curl.exe --proxy "http://127.0.0.1:7993" -X DELETE `
  -H "Authorization: Bearer $pat" `
  "https://api.modrinth.com/v2/version/$versionId"
```

> If you prefer not to use `curl.exe`, use `Invoke-RestMethod -Method Patch ... -Proxy "http://127.0.0.1:7993"`. The .NET stack returned 403 against the GitHub API through this proxy, so `curl.exe` is preferred.

After deleting, remove the entry from `work/mr-upload-state.json` and mark the row in `work/mr-upload-report.md` as `rolled_back`.

### 4.4 MR errors

| Error | Cause | Action |
| --- | --- | --- |
| 401 `verify your email` | Account email not verified | Verify it in Modrinth settings |
| 401 Unauthorized | Invalid PAT / missing scope | Regenerate the PAT (scopes include `PROJECT_WRITE`/`VERSION_WRITE`) |
| 400 `loader`/`game_versions` | Loader or MC not in the allowed list | Check `/v2/tag/game_version` and `/v2/tag/loader` |
| 422 duplicate | `version_number` already exists | Skip or bump the version |
| SSL EOF/timeout | Network | The script retries; use the remote `mr_remote.py` |
| Draft project not visible | The project is still a draft | Submit/publish it in the web UI |

---

## 5. mcmod publish and rollback

- Input: `work/mcmod-intro.md` (short intro + body + version table + FAQ + links).
- Publish: sign in to the mcmod author dashboard → edit the mod page → paste the intro/body → bind the GitHub/CF links → submit.
- Rollback: use the page edit history; **do not delete and recreate a page** (it loses comments, links and bookmarks).
- The version table must match `manifest.json`; update the status after every release.

---

## 6. Rollback decision tree

```text
problem found
  │
  ├─ Copy/metadata only (P2)
  │    └─ Edit the platform description/changelog; do not release a new version
  │
  ├─ Wrong file/version number (P1)
  │    ├─ CF/MR: delete the file/version → re-upload the correct one (same or bumped version)
  │    └─ GitHub: delete the Release → upload the asset again; leave the tag if it is correct
  │
  ├─ Functional bug/crash (P1)
  │    ├─ Hide first: CF unlist, MR archived/unlisted, GitHub draft
  │    ├─ Reproduce → fix → bump patch → release again
  │    └─ Keep the old version downloadable (unless it is also affected)
  │
  └─ Corruption/data loss/security (P0)
       ├─ Hide the bad version on every platform immediately
       ├─ Assess the impact (config/NBT/saves)
       ├─ Publish a fix + data-repair instructions
       └─ Announce + retrospective + update the pitfall library
```

### 6.1 Pre-rollback checklist (irreversible operations)

- [ ] `RELEASE-MANIFEST.json` exported
- [ ] Bad jar backed up (`dist/` or the archive directory)
- [ ] Previous good tag/jar confirmed downloadable
- [ ] Platform IDs (fileId/version id/release tag) recorded
- [ ] Download/dependency situation known (prefer hide over delete if users depend on it)
- [ ] Announcement draft written
- [ ] Fix branch created from the good version

### 6.2 Rollback record template

```markdown
# Rollback record · <mod> <badver> → <goodver>

- Time: <YYYY-MM-DD HH:mm>
- Severity: P0 / P1 / P2
- Platforms: GitHub / CF / MR / mcmod
- Cause: <one sentence>
- Trigger: <crash log / user report / automated check>
- Mitigation: <what was hidden/deleted, with IDs>
- Fix: <commit/PR/version>
- Republish: <GitHub tag / CF fileId / MR version id>
- Data impact: <none / config deletion / save rollback>
- Retrospective: <root cause / prevention / new check>
```

---

## 7. Idempotency and reruns

| Platform | State file | Dedupe key | Rerun behaviour |
| --- | --- | --- | --- |
| GitHub | git tag / Release | tag name | `gh release create` fails if it exists; view first, then upload/edit |
| CurseForge | `work/cf-upload-state.json` | jar filename | Skip uploaded files; `SKIP_ON_CF` skips historical versions |
| Modrinth | `work/mr-upload-state.json` | jar filename + `version_number` | Skip existing; `mr_remote.py` dedupes by `version_number` |

Rules:

1. Dry-run first and review the plan.
2. Write state immediately after each file; do not batch at the end.
3. Generate reports from state; do not hand-write them.
4. A failed rerun only fills gaps; never clear the state file.

---

## 8. Post-publish checklist (all platforms)

- [ ] GitHub Release downloadable; asset hash matches
- [ ] CF file visible; MC/loader correct; download works
- [ ] MR version visible; loaders/game_versions correct; Fabric has the API dependency
- [ ] mcmod version table updated
- [ ] README version table/links updated
- [ ] `RELEASE-MANIFEST.json` contains all platform IDs
- [ ] Announcement/post (optional)
