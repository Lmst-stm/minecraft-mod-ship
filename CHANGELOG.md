# Changelog

## [1.0.0] — 2026-12-07

首个公开版本。

### 包含

- `SKILL.md`：P0–P13 十四个阶段、D1–D15 十五个关键决策点；每阶段含 触发/输入/步骤/输出/门禁/失败与回滚。
- `references/01-版本矩阵与移植.md`：Forge 1.12.2–1.21.3、NeoForge 1.21.4–26.3、Fabric 1.14–1.21.11 的版本/Java/映射矩阵，以及三条移植流水线。
- `references/02-发布与回滚.md`：GitHub / CurseForge / Modrinth / mcmod 的发布命令、状态文件、校验和回滚 runbook。
- `references/03-环境与踩坑.md`：PowerShell 5.1、UTF-8/BOM、沙箱、代理、构建/运行时/平台/网络坑。
- `references/04-验收与文档产出.md`：构建/单测/服务端/客户端验收，CHANGELOG/mcmod 模板，视频与 PDF 流水线。
- `references/05-脚本与模板索引.md`：可复用脚本的用途/输入/输出/调用方式。
- `scripts/validate_skill.py` + `.github/workflows/validate.yml`：仓库自检与 CI。

### 验证

- `python scripts/validate_skill.py` 通过：frontmatter、链接、代码围栏、密钥模式、参考文件索引。
- Windows PowerShell 5.1 实测：`tools\dev-gradle.cmd`、`gh release download`、`cf_upload.py` 干跑、`_pdf_build\build_code_pdf.py`、`video\build_frames.py`、`imageio_ffmpeg` 视频元数据。
- GitHub Release 资产哈希与本地 jar 一致。

### 修正

- `curl` 在 PowerShell 是 `Invoke-WebRequest` 别名 → 改用 `curl.exe`。
- `Get-Content` 默认 ANSI → 显式 `-Encoding UTF8`；release notes 去 BOM。
- Python stdout 默认 GBK → `PYTHONIOENCODING=utf-8`。
- `<...>` 在 PowerShell 是保留符号 → 命令改为 `$tag` / `$jar` / `$proj` 变量。
- `ffprobe` 不在 PATH → 用 `imageio_ffmpeg` 的 ffmpeg。
- PDF 实际输出在源工程 `docs/`，不是 `_pdf_build/out.pdf`。
- 回滚 git 命令补 `-C work/repo`。

### 已知限制

- 以 Windows PowerShell 5.1 为基准；Linux/macOS 需替换路径与部分命令。
- 平台凭据需自备；仓库不含任何 token。
