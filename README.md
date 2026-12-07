# minecraft-mod-ship

> 一个面向 AI Agent 的 **Minecraft Java 模组交付与发布技能**：从选题、施工单、Forge/NeoForge/Fabric 多版本矩阵，到构建验收、GitHub Release、CurseForge/Modrinth/mcmod 上架，以及每个平台的回滚方案。

[![Validate](https://github.com/Lmst-stm/minecraft-mod-ship/actions/workflows/validate.yml/badge.svg)](https://github.com/Lmst-stm/minecraft-mod-ship/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](CHANGELOG.md)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-8A2BE2)](SKILL.md)

---

## 这是什么

`minecraft-mod-ship` 是一个 **Agent Skill**：一个 `SKILL.md` 加 5 个参考文件的目录。Agent 在需要“做模组、发版、移植多版本、上传 CurseForge/Modrinth、回滚版本、出教程”时加载它，按里面的阶段、输入输出和门禁执行。

它不是 Forge/Fabric API 教程，而是一条可重复的交付流水线：

- **P0–P13**：选题 → 施工单 → M0 环境 → 骨架 → UI/美术 → 特性/兼容 → 单版本发版 → 多版本矩阵 → GitHub → CurseForge → Modrinth → mcmod → 教程/视频/PDF → 回滚。
- **15 个关键决策点**（D1–D15）：每个都记录了当时的选择、依据和推翻条件。
- **每阶段执行卡**：触发 / 输入 / 步骤（含可复制命令）/ 输出 / 门禁 / 失败与回滚。
- **发布与回滚成对**：GitHub、CurseForge、Modrinth、mcmod 都有发布命令、校验方法和回滚 runbook。

## 为什么值得用

- **每一步可对照执行**：不是“建议”，而是带门禁的 checklist；测试不过不允许发布。
- **实测过**：基于 AlloyForge（1.20.1 Forge）与 Drop Multiplier（Forge/NeoForge/Fabric 多版本）的真实发版过程。
- **PowerShell 5.1 已适配**：`curl` 别名、`Get-Content` 编码、`<...>` 保留符号、Python GBK 输出、`ffprobe` 缺失等坑都已修正。
- **可移植**：换项目只改参数表（modid、仓库、平台 ID、JDK 路径）。

## 内容

| 文件 | 内容 |
| --- | --- |
| [SKILL.md](SKILL.md) | 主流程：P0–P13、D1–D15、执行卡、发布黄金规则、快速路径、模板 |
| [references/01-版本矩阵与移植.md](references/01-版本矩阵与移植.md) | MC→Forge/NeoForge/Fabric→Java→映射 全矩阵；三条移植流水线；分支/tag/产物命名 |
| [references/02-发布与回滚.md](references/02-发布与回滚.md) | GitHub / CurseForge / Modrinth / mcmod 的发布、校验、状态文件、回滚决策树 |
| [references/03-环境与踩坑.md](references/03-环境与踩坑.md) | PowerShell 5.1、UTF-8/BOM、沙箱、代理、构建/运行时/平台/网络坑 |
| [references/04-验收与文档产出.md](references/04-验收与文档产出.md) | 构建/单测/服务端/客户端验收；CHANGELOG/mcmod 模板；视频/PDF 流水线 |
| [references/05-脚本与模板索引.md](references/05-脚本与模板索引.md) | 本工作区可复用脚本的用途/输入/输出/调用方式 |
| [scripts/validate_skill.py](scripts/validate_skill.py) | 仓库自检：frontmatter、链接、代码围栏、密钥模式、参考文件索引 |
| [.github/workflows/validate.yml](.github/workflows/validate.yml) | 每次 push/PR 自动跑上述校验 |

## 安装

### DeepSeek Harness（DSH）

```powershell
New-Item -ItemType Directory -Force -Path "$HOME\.dsh\skills" | Out-Null
git clone https://github.com/Lmst-stm/minecraft-mod-ship.git "$HOME\.dsh\skills\minecraft-mod-ship"
```

DSH 会在下一轮/新会话加载 `~/.dsh/skills/<name>/SKILL.md`。仓库根目录就是技能目录，`SKILL.md` 与 `references/` 在顶层。

### Claude Code / 其他 Agent Skills

```bash
git clone https://github.com/Lmst-stm/minecraft-mod-ship.git ~/.claude/skills/minecraft-mod-ship
```

也可以直接把仓库 checkout 符号链接到目标技能目录。技能使用通用的 `name` / `description` + `SKILL.md` 格式；**命令以 Windows PowerShell 5.1 为基准**，其他平台需替换路径与部分命令。

## 使用

### 触发方式

在对话里直接提到这些意图即可：

- “做/发/回滚一个 Minecraft 模组”
- “给 1.20.1 的模组发一个补丁版”
- “把这个模组移植到 1.21.4 / NeoForge / Fabric”
- “上传 CurseForge / Modrinth”
- “出模组开发教程/视频/PDF”

### 快速路径

| 目标 | 走法 |
| --- | --- |
| 新模组从 0 到首个 Release | `P0 → P1 → P2 → P3（MVP）→ P6 → P8` |
| 已有模组发补丁（约 30 分钟） | `P6（bump + changelog + build + dist + tag）→ P8 → P9 → P10` |
| 新增一个 MC 版本（约 2 小时） | `P7（process_version.py）→ results.json → P8 → P9 → P10` |
| 紧急回滚（约 10 分钟） | `P13：定级 → 平台隐藏 → 记录 → 修复 → patch 重发` |

### 一个例子

> “按 minecraft-mod-ship 的 P6/P8，给 Drop Multiplier 1.20.1 发一个 5.2.3 补丁版：先 build + server/client 测试，再打 tag、发 GitHub Release，最后 CF/MR 上传；测试不过就停。”

Agent 会按 `SKILL.md` 的四道门禁执行，并在发布后写 `RELEASE-MANIFEST.json`（commit、sha256、tag、fileId、version id），供回滚使用。

## 目录结构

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
    ├── 01-版本矩阵与移植.md
    ├── 02-发布与回滚.md
    ├── 03-环境与踩坑.md
    ├── 04-验收与文档产出.md
    └── 05-脚本与模板索引.md
```

## 前置条件

- **Windows + PowerShell 5.1**（实测环境）；Git、GitHub CLI（`gh`）。
- **Python 3.11+**；可选安装：`pygments`（PDF）、`imageio-ffmpeg`（视频）、`pymupdf`（PDF 校验）。
- **JDK**：按目标 MC 版本准备 8 / 17 / 21 / 25。
- **平台凭据**：GitHub token、CurseForge API token、Modrinth PAT 自备，放在本地、不要入库。

## 验证

```powershell
python scripts/validate_skill.py
```

CI 在每次 push/PR 跑同一个脚本。当前版本通过的检查：

- `SKILL.md` frontmatter（`name` / `description`）
- 所有 Markdown 相对链接可解析
- 代码围栏成对
- 未出现 `ghp_*` / `github_pat_*` / AWS / Slack / 私钥等密钥模式
- `references/` 下每个文件都被 `SKILL.md` 引用

## 已知限制

- 以 Windows + PowerShell 5.1 为基准；Linux/macOS 需替换路径、`curl.exe`、部分环境变量。
- 平台凭据需自备；仓库不含任何 token。
- CurseForge 在 Cloudflare 后，脚本固定走本机代理 `127.0.0.1:7993`；换环境需改 `work/cf_upload.py` 的 `PROXY`。
- Modrinth 上传要求账号邮箱已验证。
- 本技能是流程/发布技能，不替代具体 API 技能；可配合 `minecraft-modding`、`minecraft-modder-neoforge`、`minecraft-modding-workbench` 使用。

## 版本

见 [CHANGELOG.md](CHANGELOG.md)。当前 **1.0.0**。

## 许可

[MIT](LICENSE) © 2026 Lmst-stm

## 参考

- [Agent Skills 标准](https://agentskills.io)
- [anthropics/skills](https://github.com/anthropics/skills)（单技能目录、README、LICENSE、`SKILL.md` 的组织方式）
- 本工作区的实际项目：`AlloyForge`（1.20.1 Forge）与 `Drop Multiplier`（Forge/NeoForge/Fabric 多版本）
