---
name: minecraft-mod-ship
description: >-
  面向 Minecraft Java 模组的完整交付与发布技能：从选题、施工单、Forge/NeoForge/Fabric
  多版本矩阵，到构建验收、GitHub Release、CurseForge/Modrinth/mcmod 上架、教程视频与
  PDF 产出，以及每个平台的回滚方案。每一步给出输入、输出、关键决策点、验收门禁和可直接
  复制的命令。当用户要做模组、发版、移植多版本、上传 CurseForge/Modrinth、回滚版本或
  出教程时使用。
---

# Minecraft 模组交付与发布（minecraft-mod-ship）

> 这个技能不是"怎么玩 Forge API"的教程，而是一条**可重复执行、每一步有输入输出和门禁、
> 出问题能回滚**的交付流水线。
>
> 基准项目：`AlloyForge`（1.20.1 Forge，v0.0.1→v0.7.0）与 `Drop Multiplier`
> （Forge 1.12.2–1.21.3、NeoForge 1.21.4–26.3、Fabric 1.14–1.21.11，GitHub + CurseForge
> + Modrinth 全量发布）。所有"实测值"都来自本工作区，证据路径写在每节末尾。

---

## 0. 怎么用这个技能

1. **先定位阶段**：读 §2 总流程，找到你当前在 P0–P13 的哪一段。
2. **只做当前阶段的执行卡**：§4 每张卡都有"触发 / 输入 / 步骤 / 输出 / 门禁 / 失败与回滚"。
3. **门禁不过不进入下一阶段**。发布阶段（P8–P10）没有"先传了再说"。
4. **换项目只改 §1 参数表**：modid、仓库、平台 ID、JDK 路径、凭据路径。
5. **发布/回滚直接跳** [references/02-发布与回滚.md](references/02-发布与回滚.md)。
6. **看不懂某个脚本时**查 [references/05-脚本与模板索引.md](references/05-脚本与模板索引.md)。

三条硬规则，任何阶段都适用：

- **先构建和测试，再发布**；测试没过就不发（流水线返回码 2 表示"构建成功但测试失败，禁止发布"）。
- **每个版本三件套**：git tag + 发布产物 jar + CHANGELOG/Release Notes，缺一不可。
- **所有发布动作必须幂等**：用状态文件记录已上传对象，重跑只补漏，不重复上传。

### 0.1 PowerShell 5.1 执行约定（本机实测）

本机默认是 Windows PowerShell 5.1（Desktop），下面几条会直接决定命令能不能跑通：

| 坑 | 现象 | 正确写法 |
| --- | --- | --- |
| `curl` 是别名 | `curl -X PATCH ...` 被当成 `Invoke-WebRequest`，`-X/-H/-d` 不识别 | 用 `curl.exe`（本机 8.22.0）或 `Invoke-RestMethod` |
| `Get-Content` 默认 ANSI | 读无 BOM 的 UTF-8 中文文件乱码 | `Get-Content ... -Encoding UTF8` |
| `<...>` 是保留符号 | `git rev-parse <tag>` 直接 ParserError | 先赋值 `$tag = "v5.2.2+1.20.1"`，命令里用 `$tag` |
| Python stdout 默认 GBK | 脚本中文日志在控制台是乱码 | `$env:PYTHONIOENCODING = "utf-8"` + `[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)` |

其他注意：

- 原生命令写 stderr 时 PowerShell 会显示红字，但 `$LASTEXITCODE` 可能是 0；判定成功要看退出码和实际输出，不要只看红字。
- `ffmpeg -i` 不带输出文件时退出码是 1，这是正常的探测行为。
- `2>&1 | Select-Object -First N` 可能让 `$LASTEXITCODE` 变成 -1（管道提前关闭），不要用它判定脚本失败。

**每个新 PowerShell 会话先跑一次**：

```powershell
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
python -m pip install --user pygments imageio-ffmpeg   # PDF/视频流水线需要
```

---

## 1. 项目参数表（复制新项目时先填）

| 参数 | 本项目实测值 | 换项目时 |
| --- | --- | --- |
| 工作区 | `D:\DeepSeek\MC模组开发调试` | 改成新根目录 |
| 单版本工程 | `alloyforge/` | 新模组工程目录 |
| 多版本源工程 | `D:\dropmultiplier（All Version）\dropmultiplier（Forge）\<mc>\dropmultiplier` | 改成你的源工程 |
| 多版本工作区 | `work/`（`repo/`、`v<mc>/`、`tools/`） | 可复用同一结构 |
| modid / 包名 | `alloyforge` / `io.github.lmststm.alloyforge`；`dropmultiplier` / `lmstmyh.dropmultiplier` | 新 modid 必须匹配 `[a-z][a-z0-9_]{1,63}` |
| 首发版本 | MC 1.20.1 / Forge 47.4.29 / Java 17 | 见 ref01 矩阵 |
| 版本号规则 | 单版本 `0.<里程碑>.<迭代>`；多版本 `<mc>-<semver>` | 全项目统一，不要混用 |
| Git 仓库 | `Lmst-stm/Drop-Multiplier`（GitHub） | 改成你的 `owner/repo` |
| 发布产物目录 | `dist/alloyforge-<ver>.jar`；`...\dropmultiplier（Libs）\` | 固定目录，逐版留存 |
| CurseForge | project id `1524177`（Drop Multiplier） | 新项目先建 project，再拿 id |
| Modrinth | slug `drop-multiplier`，project id `UM4RSf5D` | 新项目先 `--create-draft` |
| 凭据（不入库） | `work/cf-token.txt`、`work/modrinth-token.txt`、`work/.gh_token` | 见 §8 |
| 网络代理 | `http://127.0.0.1:7993`（CF/GitHub/Modrinth 都需要） | 确认本机代理端口 |
| JDK | 8：`C:\Program Files\Java\jdk1.8.0_361`；17：`C:\Program Files\Java\jdk-17`；21：`D:\Java\jdk-21.0.13+9`；25：`D:\Java\jdk-25.0.5+8` | 按 MC 版本选，见 ref01 |
| Gradle 缓存 | 单版本 `.gradle-home/`；多版本 `D:\dma-gradle-home` | 沙箱内必须外置到可写目录 |

---

## 1.5 基准项目时间线（用于校准节奏）

| 日期（2026） | 阶段 | 发生了什么 | 证据 |
| --- | --- | --- | --- |
| 11-10 23:38–00:00 | P0 | Modrinth 分类/关键词抓取，筛选题 | `data/summary.txt`、`data/curated.json` |
| 11-11 00:53 | P1 | 仓库初始化 + 施工单 v1 | `施工单-拼铸AlloyForge.md` |
| 11-11 01:00–02:37 | P2 | Forge MDK、BOM 修复、M0 空工程进主菜单 | `docs/M0-环境备忘.md` |
| 11-11 02:49–02:55 | P3 | M1/M2：材料/工具/方块/界面 | `docs/M1-M2-进度与验收.md` |
| 11-11 22:41–23:44 | P4–P5 | M3 配比 UI、画风、M4 特性、M5 匠魂、M6 部件、M7 材料 | `docs/M3-配比UI与贴图.md`、`CHANGELOG.md` |
| 11-12 02:40 | P6 | v0.7.0 发版（tag + dist + CHANGELOG） | `dist/alloyforge-0.7.0.jar` |
| 11-12 02:41–07:30 | P7–P8 | Forge 多版本矩阵 + GitHub 分支/tag/Release | `work/results.json`、`work/push.log` |
| 11-12 19:49–23:37 | P7–P8 | 1.21.3–1.21.11 / 1.19.x / 1.18.x / 1.17.1 / 26.1 | `work/rel-*.md` |
| 11-13 00:20–03:30 | P7 | NeoForge 1.21.4–26.3 | `work/neo_results.json` |
| 11-13 21:58–11-14 03:15 | P7 | Fabric 1.14–1.21.11 矩阵 | `work/fabric_results.json` |
| 11-14 08:42–09:53 | P7 | Fabric yarn/mixin 修复与验证 | `work/yarnfix`、`work/verify*` |
| 11-14 09:26–15:38 | P9–P10 | CurseForge 87 个文件、Modrinth 93 个版本 | `work/cf-upload-report.md`、`work/mr-upload-report.md` |
| 11-14 16:17–22:55 | P5/P6 | Drop Multiplier Addons v1.6.0（JEI/装备/单测/CI） | `dropmultiplieraddons-v1.6.0-完成汇总.md` |
| 11-16 | P11 | logo 套图 | `logos/` |
| 12-06 03:25–04:08 | P12 | 教程 md、竖屏视频、PDF | `dropmultiplier-教程/`、`video/`、`_pdf_build/` |

节奏结论（估算，不是承诺）：

- 单版本 MVP（M0–M4 + 基础美术）：日历 1–2 天可出可玩版本；首次依赖下载可能占一半时间。
- 多版本矩阵：单版本构建+测试 3–8 分钟；30+ 版本要分批跑，失败重试占大头。
- 发布：CF/MR 批量上传是 I/O 密集，建议挂后台；单平台失败不影响其他平台。
- 教程：视频合成是 CPU 密集，渲染/合成可并行等待。

---

## 2. 总流程（P0–P13）

| 阶段 | 目标 | 输入 | 输出 | 门禁（不过不进下一阶段） | 详细 |
| --- | --- | --- | --- | --- | --- |
| **P0 选题与范围** | 选一个能一句话说清、有差异化的机制 | 市场数据、竞品、目标玩家 | 选题一页纸（卖点/差异化/首发版本/许可） | 一句话卖点成立；≥2 个可覆盖版本；无素材/版权风险 | §4 P0 |
| **P1 规范与施工单** | 把"想做什么"变成可验收的规格 | 选题、参考技能、模板 | 施工单 v1（注册清单/数据模型/算法/验收/风险/工期） | 注册项可数；验收用例可执行；风险有应对 | §4 P1 |
| **P2 环境与空工程（M0）** | 空工程能编译、能进主菜单 | MDK、JDK、代理 | 可构建工程 + 环境备忘 | `build` 成功；`runClient` 到主菜单；日志 0 ERROR | §4 P2 |
| **P3 骨架与核心玩法（M1–M2）** | 注册、数据模型、方块/界面跑通 | 施工单 §3–§7 | 可放置方块、可打开界面、可生成工具 | 单测过；服务端无 loot 报错；客户端无 missing model | §4 P3 |
| **P4 UI/同步/美术（M3）** | 核心交互手感 + 能看的贴图 | 配比模型、UI 设计、调色板 | 5% 滑条、实时预览、贴图/模型 | 合计恒 100；预览实时；无 missing texture；人工点检 | §4 P4 |
| **P5 特性/兼容/平衡（M4–M6）** | 玩法深度、软依赖、生存可获取 | 特性表、兼容 mod、配方 | 特性系统、JEI、配方、材料扩展 | 单测全过；不装依赖不崩；装依赖走兼容分支 | §4 P5 |
| **P6 单版本发版仪式** | 把一次完成变成可追溯版本 | 完成的功能、CHANGELOG 草稿 | tag + dist jar + CHANGELOG + manifest | 三件套版本号一致；jar 内元数据版本一致 | §4 P6 |
| **P7 多版本矩阵移植** | 同一玩法覆盖多个 MC/加载器 | 源工程、矩阵表、JDK | 每版本分支 + jar + 测试结果 | build PASS；server PASS；client PASS（或显式记录 build-only） | §4 P7 |
| **P8 GitHub 发布** | 源码、分支、tag、Release 可追溯 | 已验证 jar、tag、release notes、token | GitHub Release + 资产 | Release 可下载；asset 与本地一致；tag 指向正确 commit | §4 P8 |
| **P9 CurseForge 发布** | 主分发渠道上架 | CF token、project id、jar、代理 | fileId + 状态文件 + 上传报告 | HTTP 200 + fileId；MC/loader 正确；网页可见 | §4 P9 |
| **P10 Modrinth 发布** | 第二分发渠道上架 | MR token（邮箱已验证）、project、jar | version id + 状态文件 + 报告 | 200；game_versions/loaders 正确；Fabric 带 API 依赖 | §4 P10 |
| **P11 中文社区与文档** | mcmod 等中文页面可读、链接正确 | 中文介绍、截图、logo、许可 | mcmod 介绍页/README | 短简介 ≤200 字；版本表与 manifest 一致；链接可达 | §4 P11 |
| **P12 教程/视频/PDF（可选）** | 把过程变成可复用教学内容 | 源码、分镜、tapnow、ffmpeg、Edge | 竖屏 MP4 + PDF + 教程 md | 分辨率/时长/音轨/页数/字体/抽帧全部过 | §4 P12 |
| **P13 回滚与事故响应** | 出问题时 10 分钟内止血 | manifest、tag、平台状态文件 | 回滚记录 + 修复版 | 旧版可下载；问题版本不可见；公告已发 | §4 P13 |

---

## 3. 关键决策点（D1–D15）

> 每一条都记录"当时为什么这么选、什么情况下可以推翻"。复用时先对照，不要重新拍脑袋。

| # | 决策 | 选项 | 本项目选择 | 依据（证据） | 何时推翻 |
| --- | --- | --- | --- | --- | --- |
| D1 | 选题品类 | 大而全 / 单点机制 | **单点机制 + 一个核心命令/方块** | Drop Multiplier 只做"掉落倍率"，一个命令即可玩；AlloyForge 只做"配比工具" | 有明确整合包需求时再加内容 |
| D2 | 首发版本/加载器 | 最新版 / 最热整合包版本 | **1.20.1 Forge 首发**，再向两端扩 | 1.20.1 是整合包存量最大的版本；Forge 生态最稳 | 目标玩家明确在 1.21.x/NeoForge 时改 |
| D3 | 数据模型 | 每种材料一个物品 / 一个物品 + NBT | **一个物品 + NBT 配比** | 工具注册量恒定；加材料只加 JSON；避免创造栏爆炸 | 需要独立图标/独立配方时可拆 |
| D4 | 材料数据 | 硬编码 / datapack JSON | **`data/<ns>/materials/*.json` 数据驱动** | 缺字段跳过不崩；整合包可改数值 | 材料极少且不变时可硬编码 |
| D5 | 预览计算 | 每次拖条走网络 / 客户端本地算 | **客户端用同一份纯逻辑本地算** | 拖动零延迟；服务端只校验 + 落库 | 出现客户端/服务端逻辑分叉时改为服务端权威 |
| D6 | 兼容方式 | 硬依赖 / 反射或 `compileOnly` 软依赖 | **软依赖 + 安全降级** | 不装匠魂/ JEI 也能玩；API 变动只影响兼容分支 | 上游 API 稳定且必须强依赖时 |
| D7 | 多版本策略 | 单分支多套源码 / 每 MC 一个分支 | **每个 MC 一条 orphan 分支** | 每分支只放该版本工程，README/版本表自动生成；发布互不污染 | 版本数很少时可单分支 |
| D8 | 加载器分界 | 全用 Forge / 全用 NeoForge | **Forge ≤1.20.6；NeoForge ≥1.21.4；Fabric 独立线** | 1.20.6 后 Forge 停止；1.21.4 起 NeoForge 成主流；Fabric 玩家单独覆盖 | 上游加载器生态变化时重估 |
| D9 | Java 版本 | 全用最新 JDK / 按 MC 选 | **1.12.2–1.16.5 → 8；1.17–1.20.4 → 17；1.20.6–1.21.x → 21；26.x → 25** | 与各版本 Forge/NeoForge 要求一致；低版本用高 JDK 会 class 版本不兼容 | 上游要求变化时 |
| D10 | 映射/reobf | official / MCP snapshot / Yarn | **FG7 用 official；老版本用 MCP snapshot；1.20.5+ 去掉 reobfJar** | 老版本 snapshot 版本可能不存在，需按 MC 修正；1.20.5+ 不再需要 reobf | 编译报映射错时按 ref01 修 |
| D11 | 发布顺序 | 先 CF 后 GitHub / 先 GitHub 后 CF | **GitHub → CurseForge → Modrinth → mcmod** | GitHub 是源码与 Release 的权威源；CF/MR 可幂等重试；出问题先有源码兜底 | 平台审核慢时可并行，但 GitHub 必须最先 |
| D12 | CF 上传实现 | Node undici / Python urllib | **Python urllib + 本地代理** | CF 在 Cloudflare 后，Node TLS 指纹会被 403；Python 握手可通过 | Node 侧指纹修复后可换回 |
| D13 | MR 版本号/依赖 | 任意字符串 / 固定格式 | **`<semver>-<mc>-<loader>`；Fabric 必带 Fabric API 依赖** | 便于按版本检索；Fabric 无 API 会缺依赖 | — |
| D14 | 回滚策略 | 直接删除 / 先隐藏再替换 | **先 draft/archived/unlisted 止血，再替换，最后才删除** | 删除不可逆且用户已下载；隐藏可保留证据 | 确认无下载且必须清理时再删 |
| D15 | 教程画面 | AI 生成代码画面 / 自己渲染 | **代码/IDE 画面自己渲染；AI 只做 B-roll 与配音** | AI 画不出可读 Java 代码；自渲染 0 成本且可控 | 只做纯氛围片时可全 AI |

---

## 4. 分阶段执行卡

### P0 选题与范围

- **触发**：要开新模组，或给现有模组加一个大方向。
- **输入**：`data/` 下的市场数据（Modrinth 分类、关键词探测、curated 列表）；目标玩家画像；竞品清单。
- **步骤**：
  1. 用 `data/fetch_top.py`、`data/stats.py`、`data/analyze.py` 产出"哪些品类有量、哪些被头部占满"。
  2. 只选 **一个** 能一句话说清的机制（例：把掉落乘一个系数；把材料按比例混成工具）。
  3. 写 3 条差异化（更轻、更可配置、更兼容、中文文档、多版本同时发）。
  4. 定首发 MC/加载器（默认 1.20.1 Forge），并列出计划覆盖的版本区间。
  5. 输出选题一页纸：卖点 / 差异化 / 首发版本 / 许可 / 不做什么。
- **输出**：`docs/选题.md`（新项目）；本项目对应 `data/summary.txt`、`data/curated.json`、`dropmultiplieraddons-改进方案.md`。
- **门禁**：能用一句话说清"玩家为什么装它"；至少 2 个 MC 版本可覆盖；无素材/版权风险。
- **失败/回滚**：选题被证伪就停在这一步，不要先写代码；已投入的调研数据保留，换方向不删。

### P1 规范与施工单

- **触发**：选题确定，准备写第一行代码。
- **输入**：选题一页纸；参考技能（`minecraft-modding`、`minecraft-modder-neoforge`、`minecraft-modding-workbench`、`minecraft-item-art`）；同类模组源码/文档。
- **步骤**：
  1. （可选）按 `skills-安装清单.md` 安装/启用参考技能；只装与当前任务相关的。
  2. 填施工单：已定规格、硬约束、目录结构、注册清单、数据模型、核心算法、UI、验收用例、风险、工期。
  3. 定 modid / 包名 / 许可；modid 必须匹配 `[a-z][a-z0-9_]{1,63}`，且与 `@Mod` 常量一致。
  4. 定版本号规则与产物命名（见 §6 模板）。
  5. 建 git 仓库 + `.gitignore`（构建产物、缓存、日志、凭据、第三方大文件）。
- **输出**：`施工单-<模组>.md`、`.gitignore`、`README.md` 骨架。
- **门禁**：注册项能数清；每条验收用例都能在游戏里执行；每个风险都有应对方案。
- **失败/回滚**：施工单被推翻时保留旧版并写"作废原因"，不要口头改规格。
- **证据**：`施工单-拼铸AlloyForge.md`、`CHANGELOG.md` 顶部发版流程、`skills-安装清单.md`。

### P2 环境与空工程（M0）

- **触发**：新机器 / 新工程。
- **输入**：对应版本 MDK；JDK；可写目录；代理。
- **步骤**：
  1. 下载 MDK（Forge 1.20.1 用 `forge-1.20.1-47.x-mdk`），解压到工程目录。
  2. 配 `tools\dev-gradle.cmd`：固定 `JAVA_HOME`、`GRADLE_USER_HOME`、`APPDATA`、UTF-8 选项。
  3. 去掉构建脚本/源码的 UTF-8 BOM（Groovy 会解析失败）。
  4. `tools\dev-gradle.cmd build`，直到 `BUILD SUCCESSFUL`。
  5. `tools\dev-gradle.cmd runClient`，确认到主菜单。
  6. 检查 `alloyforge/run/logs/latest.log`：0 条 `ERROR`，资源 reload 完成。
  7. 把机器相关配置写进 `.gradle-home/gradle.properties`（用户级、不入库），仓库内 `gradle.properties` 保持干净。
- **输出**：可构建工程；`docs/M0-环境备忘.md`。
- **门禁**：build 成功 + 主菜单 + 日志 0 ERROR。
- **失败分支**：
  - `zip END header not found` → 删掉缓存里截断的 sources jar，重下。
  - 首次资源下载 `GOAWAY`/超时 → 重跑，断点续传。
  - `MalformedInputException` → 加 `JAVA_TOOL_OPTIONS=-Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8`。
  - `:renameJar` 需要 JDK 8 → 注册 `org.gradle.java.installations.paths` 并关闭自动下载。
- **回滚**：只动缓存和本机配置，不动仓库；删 `.gradle-home/` 缓存即可回到干净状态。
- **证据**：`docs/M0-环境备忘.md`、`tools/dev-gradle.cmd`。

### P3 骨架与核心玩法（M1–M2）

- **触发**：M0 通过。
- **输入**：施工单 §3–§7；材料数值表；注册清单。
- **步骤**：
  1. 建包结构：`registry/`、`material/`、`ratio/`、`item/`、`block/`、`menu/`、`event/`、`compat/`。
  2. 注册方块/物品/方块实体/菜单/创造页签（MVP 7 项）。
  3. 写材料 JSON（`data/<ns>/materials/*.json`），缺字段跳过不崩。
  4. 写纯逻辑 `RatioMath`/`RatioProfile`（无 MC 依赖），先写单测。
  5. 写 NBT 读写、tooltip、耐久条。
  6. 方块实体 + 菜单 + 基础界面；创造页签能拿到物品。
  7. `build`、`test`、`runServer`、`runClient` 四连。
- **输出**：v0.1.0（单材料工具）+ v0.2.0（方块/界面）；单测；服务端自检日志。
- **门禁**：单测通过；服务端启动无 loot/注册报错；客户端无 missing model；创造页签可见。
- **失败分支**：
  - `openMenu` 打开界面崩溃 → 用 `NetworkHooks.openScreen(serverPlayer, provider, pos)` 带位置，别用裸 `player.openMenu`。
  - 缺 loot table → 补 `data/<ns>/loot_tables/blocks/<block>.json`。
  - 缺 model/texture → 补 blockstate/model/item model，再跑客户端看日志。
- **回滚**：注册项出问题先回退到上一个 commit；数据包 JSON 可单独回退，不影响代码。
- **证据**：`docs/M1-M2-进度与验收.md`、CHANGELOG v0.1.0/v0.2.0。

### P4 UI/同步/美术（M3）

- **触发**：M2 可用，开始做核心交互。
- **输入**：配比模型；UI 草图；调色板（可从匠魂风格参考，但不要拷贝素材）。
- **步骤**：
  1. `RatioProfile`：5% 步进，三部件 × 最多 4 材料，拖动差额自动分摊，合计恒 100。
  2. `ContainerData` 下发（本项目 14 个 int）；`clickMenuButton` 回传「部件/材料/百分比」。
  3. 客户端用同一份 `RatioMath` 本地实时预览，拖动不走网络。
  4. 贴图：先程序生成 16×16 占位（`tools/gen-textures.ps1`），再按风格重绘；方块模型改 top/side/bottom 三面。
  5. 部件化图标：灰度部件 + 运行时按材料 tint（`AlloyItemColors`）。
  6. `build`、`test`、`runClient`；补人工点检清单。
- **输出**：v0.3.0（滑条 + 预览）+ v0.3.1（画风对齐）；7 个单测；预览 PNG。
- **门禁**：合计恒 100；预览实时；无 missing texture/model；人工拖动/锻造通过。
- **失败分支**：
  - 客户端读到空 buffer → 检查 `openScreen` 是否带 pos。
  - 贴图透明/发黑 → 检查 PNG 是否为 RGBA、模型 layer 是否正确。
  - UI 元素被裁 → 面板尺寸和贴图尺寸对齐（如 320×220）。
- **回滚**：UI 大改前打 tag；交互回退只回退 `menu/`、`client/`、`assets/`，不动数据模型。
- **证据**：`docs/M3-配比UI与贴图.md`、`docs/画风对齐-匠魂风格.md`、`tools/gen-textures.ps1`、`tools/gen-parts.ps1`。

### P5 特性/兼容/平衡（M4–M6）

- **触发**：核心交互手感稳定。
- **输入**：特性规则表；要兼容的 mod（匠魂/JEI 等）；配方表；生存获取路径。
- **步骤**：
  1. `TraitRegistry`：阈值特性（材料合计 ≥25%）+ 合金特性（两种材料同时达最低占比）。
  2. 修正聚合权重：按部件权重加权，不要按槽位百分比直接累加。
  3. 软依赖：反射检测 + 安全降级；能 `compileOnly` 就 `compileOnly`，jar 放 `libs/` 不入库。
  4. 材料扩展到完整进度链（木/石/铁/金/钻石/黑曜石/下界合金），补配方让生存可获取。
  5. 平衡：单测覆盖边界；服务端自检日志；不装依赖跑一遍，装依赖跑一遍。
  6. 记录已知限制（例如发布版匠魂是 SRG 映射，dev 端不能直接跑）。
- **输出**：v0.4.0–v0.7.0；特性/兼容/配方。
- **门禁**：单测全过；不装依赖不崩；装依赖走兼容分支；生存能拿到核心方块。
- **失败分支**：
  - `NoSuchMethodError`（匠魂/Mantle）→ 发布版 jar 是 SRG 映射，dev 端是 official；不要在 dev 端硬跑，改正式客户端验证，或先做重映射。
  - 兼容 API 变动 → 整条兼容路径 try/catch + 降级，不能影响主流程。
- **回滚**：兼容层单独 commit，出问题整体回退该 commit；主流程不受影响。
- **证据**：`docs/匠魂桥接-现状与卡点.md`、CHANGELOG v0.4.0–v0.7.0。

### P6 单版本发版仪式

- **触发**：功能完成，P3–P5 门禁全过。
- **输入**：`gradle.properties`、`CHANGELOG.md`、`README.md`、`dist/`。
- **步骤**（严格按顺序）：
  1. 改 `gradle.properties` 的 `mod_version`（单版本）或 `<mc>-<semver>`（多版本）。
  2. 在 `CHANGELOG.md` 顶部新增条目（版本、日期、内容、已知限制）。
  3. 更新 `README.md` 版本表/当前状态。
  4. `tools\dev-gradle.cmd build`。
  5. 把 `build/libs/<modid>-<ver>.jar` 复制到 `dist/`（逐版留存，不要覆盖）。
  6. 计算 `sha256` 并记录（见 §7.4 manifest）。
  7. `git add` + `git commit`（用 `feat(mX): ...` / `fix: ...` / `chore(release): ...`）。
  8. `git tag v<ver>`（单版本）或 `v<semver>+<mc>`（多版本）。
  9. `git push` + `git push --tags`。
  10. 写 `RELEASE-MANIFEST.json`（模板见 §7.4）。
- **输出**：tag + `dist/` jar + CHANGELOG 条目 + manifest。
- **门禁**：三件套版本号一致；jar 内 `META-INF/mods.toml` 版本 = `gradle.properties`；游戏内 Mod 列表版本一致。
- **失败分支**：版本号不一致 → 不要发，改回重构建；jar 里版本不对 → 检查 `processResources` 的 expand 配置。
- **回滚**：删本地/远端 tag，回退 commit，`dist/` 保留问题 jar 作为证据；修复后发 patch 版本，不重用旧版本号。
- **证据**：`CHANGELOG.md` 顶部流程、`alloyforge/gradle.properties`、`dist/` 六个 jar。

### P7 多版本矩阵移植

- **触发**：单版本稳定，要覆盖更多 MC/加载器。
- **输入**：源工程（donor）、`work/matrix.json`、`work/manifest.json`、各 JDK 路径。
- **步骤**：
  1. 选"源"：老版本 Forge 用 1.12.2 主线；现代版本用对应 donor（如 `work/donors/modern53`）；Fabric 用已验证的 `work/fabric_1_21_1` 模板。
  2. 单版本跑（以 1.20.1 为例）：
     ```powershell
     $mc = "1.20.1"
     $src = "D:\dropmultiplier（All Version）\dropmultiplier（Forge）\$mc\dropmultiplier"
     $java = "C:\Program Files\Java\jdk-17"
     python work\tools\process_version.py --mc $mc --src $src --java $java --forge 47.4.29
     ```
  3. 批量跑：`python work\tools\queue.py work\jobs-fabric-23.json`（把文件名换成你的批次；按 `results.json` 断点续跑）。
  4. 看 `results.json`：`rc=0` 才算过；`rc=1` 构建失败；`rc=2` 测试失败（不发布）。
  5. NeoForge：`neo_pipeline.py` / `neo26_batch.py`；Fabric：`fabric_build.py`（模板复制 + Loom/API/Java 替换）。
  6. 每版本产出：分支 + tag + Release（P8）；`manifest.json` 记录 MC/loader/modver/status/java。
- **输出**：每 MC 一条分支 + jar + 测试结果；`manifest.json`。
- **门禁**：build PASS；server PASS；client PASS（或显式 `build-only` 并写原因）。
- **失败分支**：
  - 老版本 MCP snapshot 不存在 → `fix_mappings()` 自动找同 MC 最新 snapshot。
  - 1.20.5+ `reobfJar` 报错 → 删除 `finalizedBy reobfJar`。
  - GLM 资源残留 → 没有 `DropMultiplierLootModifier.java` 时删 `*loot_modifiers*` 资源。
  - 测试超时 → 服务端/客户端测试脚本按日志判定，不要只看进程退出码。
- **回滚**：某版本失败就不发布；分支可保留（记录 status），`manifest.json` 标记 `failed`；不要删源工程。
- **详细**：[references/01-版本矩阵与移植.md](references/01-版本矩阵与移植.md)。

### P8 GitHub 发布

- **触发**：P6/P7 产出已验证 jar。
- **输入**：jar、tag、`work/rel-<mc>.md`、`work/.gh_token`。
- **步骤**：
  1. 先赋值（后面命令直接用变量，避免 PowerShell 把 `<...>` 当保留符号）：
     ```powershell
     $tag = "v5.2.2+1.20.1"   # 示例：实际发版换成新 tag
     $jar = "D:\dropmultiplier（All Version）\dropmultiplier（Libs）\dropmultiplier-1.20.1-5.2.2.jar"
     $notes = "work\rel-1.20.1.md"
     $repo = "Lmst-stm/Drop-Multiplier"
     ```
  2. 确认 tag 指向正确 commit：`git -C work/repo show $tag --stat --oneline`。
  3. notes 去 BOM（`rel-1.20.1.md` 当前带 BOM；gh 可能把它当正文首字符）：
     ```powershell
     $p = (Resolve-Path $notes).Path
     $t = [IO.File]::ReadAllText($p, [Text.Encoding]::UTF8)
     [IO.File]::WriteAllText($p, $t, (New-Object Text.UTF8Encoding($false)))
     ```
  4. 读 token 并去空白（PS 5.1 的 `Get-Content` 要显式 UTF8）：
     ```powershell
     $env:GH_TOKEN = (Get-Content "work\.gh_token" -Raw -Encoding UTF8).Trim()
     ```
  5. 创建 Release：
     ```powershell
     gh release create $tag $jar -R $repo --title "Drop Multiplier 5.2.2 (Minecraft 1.20.1)" --notes-file $notes
     ```
  6. 验证资产：`gh release view $tag -R $repo --json tagName,name,assets`；下载后比哈希（见 ref02）。
  7. 记录 release URL 到 manifest。
- **输出**：GitHub Release + jar 资产。
- **门禁**：Release 可下载；asset 大小与本地一致；tag/branch 指向正确；notes 含版本/loader/安装步骤。
- **失败分支**：tag 已存在 → 先确认是否同一 commit；资产上传失败 → `gh release upload $tag $jar --clobber`（变量在步骤 1 定义）；`+` 在 URL 里会编码成 `%2B`，属正常。
- **回滚**：见 [references/02-发布与回滚.md](references/02-发布与回滚.md) §2。

### P9 CurseForge 发布

- **触发**：GitHub Release 已完成。
- **输入**：`work/cf-token.txt`、project id、jar 目录、`work/rel-<mc>.md`、代理 `127.0.0.1:7993`。
- **步骤**：
  0. 先设 UTF-8（否则 Python 中文日志在 PS 5.1 控制台是乱码）：`$env:PYTHONIOENCODING = "utf-8"; [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)`。
  1. 干跑：`python work\cf_upload.py`（只列计划，不上传；本机实测退出码 0，计划末行是“待上传 N 个 / 共 M 个”）。
  2. 核对：文件名能解析出 MC/版本/loader；CurseForge 有该 MC 版本；不在 `SKIP_ON_CF`。
  3. 真上传：`python work\cf_upload.py --apply`。
  4. 被 Cloudflare 403 时：`python work\retry_upload.py 10 90`。
  5. 验证：返回 `fileId`，写入 `work/cf-upload-state.json`，生成/更新 `work/cf-upload-report.md`。
  6. 网页核对：版本、loader、MC、changelog、文件可下载。
- **输出**：CF fileId + 状态文件 + 报告。
- **门禁**：HTTP 200 + fileId；MC/loader 正确；网页可见且可下载。
- **失败分支**：403 → 退避重试/换 Python（不要用 Node undici）；401 → token 失效；400 → `gameVersionNames` 里填了 CF 不存在的 MC；重复 → 先查 state，不要重复上传。
- **回滚**：见 [references/02-发布与回滚.md](references/02-发布与回滚.md) §3。

### P10 Modrinth 发布

- **触发**：GitHub/CF 已完成。
- **输入**：`work/modrinth-token.txt`（邮箱已验证）、project id/slug、jar 目录。
- **步骤**：
  1. 检查：`python work\mr_upload.py --check`。期望 `user -> 200 <用户名>`、`project -> 200 ...`；若 `user -> 401 invalid_credentials`，先换 PAT（当前机器的 token 实测 401，P10 会被卡住）。
  2. 上传：`python work\mr_upload.py --apply`。
  3. 验证：返回 `version_id`，写入 `work/mr-upload-state.json`，更新 `work/mr-upload-report.md`。
  4. 网页核对：`game_versions`、`loaders`、`version_number`、Fabric 依赖。
- **输出**：MR version id + 状态文件 + 报告。
- **门禁**：200；game_versions/loaders 正确；Fabric 带 Fabric API 依赖 `P7dR8mSH`；版本号唯一。
- **失败分支**：401 `Please verify your email` → 先去 Modrinth 验证邮箱；SSL EOF → 脚本已重试；重复 version_number → 跳过或 bump 版本。
- **回滚**：见 [references/02-发布与回滚.md](references/02-发布与回滚.md) §4。

### P11 中文社区与文档

- **触发**：至少一个平台可下载。
- **输入**：`work/mcmod-intro.md`、截图、logo、许可、GitHub/CF/MR 链接。
- **步骤**：
  1. 写短简介（≤200 字，可直接填简介框）。
  2. 写正文：一句话概括、功能、使用方法、配置、算法说明、兼容性、支持版本、FAQ、链接与许可。
  3. 版本表与 `manifest.json` 对齐（不要手写过期状态）。
  4. 提交/更新 mcmod 页面；检查所有链接。
- **输出**：mcmod 介绍页 / README 中文版。
- **门禁**：短简介 ≤200 字；版本表当前；链接可达；许可写清。
- **回滚**：页面改错用编辑历史回退；不要删页重建（会丢评论/链接）。
- **证据**：`work/mcmod-intro.md`、`work/mcmod-intro.txt`。

### P12 教程/视频/PDF（可选）

- **触发**：模组稳定，要出教学内容。
- **输入**：源码、分镜、`tapnow_cli.py`、ffmpeg、Edge。
- **步骤**：
  1. 结构解剖：类/资源/数据流/设计决策（写 `01-*`）。
  2. 分镜脚本：钩子→承诺→环境→骨架→核心→验收→收尾（写 `02-*`）。
  3. 代码导读 + 踩坑表 + 验收清单（写 `03-*`）。
  4. 渲染画面：`python video\build_frames.py`（IDE 画面自己渲染）。
  5. 配音/B-roll：`python video\gen_media.py`（`media_state.json` 防重复扣费）。
  6. 合成：`python video\assemble.py`（配音驱动时长，字幕压在底部）。
  7. 验收：用 `imageio_ffmpeg` 的 ffmpeg 读元数据（本机没有 `ffprobe`）：
     ```powershell
     $ff = python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
     & $ff -hide_banner -i "dropmultiplier-教程\第一期-成片.mp4" 2>&1 | Select-String "Duration|Stream"
     ```
     `ffmpeg -i` 退出码 1 是正常探测；抽帧检查无裁切。
  8. PDF：`python _pdf_build\build_code_pdf.py`（需要 `pygments`；输出到源工程 `docs\DropMultiplier-1.20.1-源码注释阅读版.pdf`，HTML 在 `_pdf_build\book_light.html`）。
- **输出**：竖屏 MP4、PDF、教程 md。
- **门禁**：1080×1920 / 30fps / 音轨正常；PDF 页数/字体嵌入/文字可检索；抽帧无 UI 裁切。
- **失败分支**：AI 生成的代码画面不可读 → 改自渲染；UI 截图被裁 → 不做 Ken Burns/裁剪；重复扣费 → 先查 `media_state.json`。
- **回滚**：改 `scenes.py` 重渲染；付费素材有状态文件，不要删了重来。
- **证据**：`dropmultiplier-教程/README.md`、`video/assemble.py`、`_pdf_build/build_code_pdf.py`、`_pdf_build/verify.txt`。

### P13 回滚与事故响应

- **触发**：发布后发现崩溃、数据损坏、平台审核、用户投诉、版本传错。
- **输入**：`RELEASE-MANIFEST.json`、git tag、平台状态文件（`cf-upload-state.json`、`mr-upload-state.json`）。
- **步骤**：
  1. **定级**：P0 崩溃/坏档；P1 功能错误；P2 文案/元数据错误。
  2. **止血**：P0/P1 先把问题版本设为 draft/archived/unlisted 或删除文件；P2 直接编辑元数据。
  3. **定位**：用 manifest 找到对应 commit/jar/fileId/version id。
  4. **修复**：从上一个好 tag 拉分支，修完 bump patch 版本。
  5. **重发**：按 P6→P8→P9→P10 重新发布；不要重用旧版本号。
  6. **记录**：写 `rollback-<ver>.md`（时间、原因、影响范围、回滚目标、修复版本）。
  7. **复盘**：把新坑写进 [references/03-环境与踩坑.md](references/03-环境与踩坑.md)。
- **输出**：回滚记录 + 修复版。
- **门禁**：旧版可下载；问题版本不可见；公告已发；manifest 状态改为 `rolled_back`。
- **回滚**：回滚本身也可能失败，所以**所有删除动作前必须先导出 manifest + 备份 jar**。
- **详细**：[references/02-发布与回滚.md](references/02-发布与回滚.md) §6–§8。

---

## 5. 发布黄金规则（8 条）

1. **先测后发**：构建、单测、服务端、客户端四关都过才发；`server`/`client` 任一失败就不发。
2. **三件套**：tag + jar + changelog；版本号在 `gradle.properties`、`mods.toml`、CHANGELOG、README、Release 标题五处一致。
3. **幂等**：每个平台一个状态文件；重跑只补漏；不要靠"我记得传过"。
4. **快照**：发布前记录 commit、jar sha256、tag；发布后记录平台 ID。
5. **先隐藏后删除**：能用 draft/archived/unlisted 就不用 delete；删除前确认没有用户还依赖。
6. **不可逆操作前备份**：force push、删 tag、删平台文件之前，导出 manifest + 备份 jar。
7. **凭据不入库**：token 放 `work/*.txt` / 环境变量；不写进命令历史；`.gitignore` 覆盖。
8. **一版一 manifest**：没有 manifest 的发布视为未完成，回滚时无法定位。

---

## 6. 快速路径

### 6.1 新模组从 0 到首个 GitHub Release

`P0 → P1 → P2 → P3（MVP）→ P6 → P8`
最少产物：可进主菜单的工程、一个能玩的核心机制、tag + jar + Release。

### 6.2 已有模组发补丁（约 30 分钟）

`P6（bump + changelog + build + dist + tag）→ P8 → P9 → P10`
只用已验证的 jar；CF/MR 状态文件会自动跳过已传版本。

### 6.3 新增一个 MC 版本（约 2 小时，看依赖下载）

`P7（单版本 process_version.py）→ 看 results.json → P8 → P9 → P10`
先跑 `--skip-tests` 拿构建结果，再补 server/client 测试；测试不过不发。

### 6.4 紧急回滚（约 10 分钟）

`P13：定级 → 平台隐藏（draft/archived/unlisted）→ 记录 → 修复 → patch 重发`
不要先删文件再找原因；先止血，再定位。

---

## 7. 复用模板

### 7.1 施工单模板（最小可用）

```markdown
# 施工单 · <模组名>
- 文档版本 / 日期：
- 目标：<一句话>
- 状态：仅规格 / 开发中 / MVP 完成 / 已发布

## 0. 已定规格
| 项 | 值 |
| modid / 包名 | |
| 核心机器/物品 | |
| 首发 MC / loader / Java | |
| 版本号规则 | |
| 许可 | |

## 1. 硬约束
## 2. 目录结构
## 3. 注册清单（可数）
## 4. 数据模型（JSON 示例）
## 5. 核心算法（公式 + 边界）
## 6. UI/交互
## 7. 验收用例（每条可在游戏里执行）
## 8. 风险与待确认
## 9. 工期（乐观/现实/悲观）
```

### 7.2 CHANGELOG 条目模板

```markdown
## [<ver>] — <YYYY-MM-DD HH:mm>

**<一句话主题>**

- <变更 1>
- <变更 2>
- 已知限制：<...>
- 版本 <ver>，`dist/<modid>-<ver>.jar`
```

### 7.3 Release Notes 模板（GitHub / CF / MR 共用）

```markdown
## <mod> <modver>

- Minecraft **<mc>**, <Loader> **<loaderVer>**
- <本版变更 1>
- <本版变更 2>

### Build & test
| Check | Result |
| `gradlew build` | PASS |
| Dedicated server | PASS |
| Client | PASS |
| Release jar | `<jar>` |

### Install
1. Minecraft <mc> + <Loader> <loaderVer>
2. 把 `<jar>` 放进客户端和服务端的 `mods/`
3. 游戏内使用 `<命令>`
```

### 7.4 RELEASE-MANIFEST.json 模板（每个版本一份）

```json
{
  "mod": "dropmultiplier",
  "mc": "1.20.1",
  "loader": "forge",
  "loader_version": "47.4.29",
  "mod_version": "5.2.2",
  "jar": "dist/dropmultiplier-1.20.1-5.2.2.jar",
  "sha256": "<sha256>",
  "git": {
    "repo": "Lmst-stm/Drop-Multiplier",
    "branch": "1.20.1",
    "tag": "v5.2.2+1.20.1",
    "commit": "<sha>"
  },
  "github_release": { "tag": "v5.2.2+1.20.1", "url": "" },
  "curseforge": { "project_id": 1524177, "file_id": 0 },
  "modrinth": { "project_id": "UM4RSf5D", "version_id": "" },
  "status": "published",
  "rolled_back": false,
  "notes": "work/rel-1.20.1.md"
}
```

生成哈希（PowerShell）：

```powershell
Get-FileHash "dist\dropmultiplier-1.20.1-5.2.2.jar" -Algorithm SHA256
```

### 7.5 回滚公告模板

```markdown
## <mod> <badver> 回滚通知（<日期>）

- 受影响版本：<badver>（<mc>/<loader>）
- 原因：<崩溃/数据错误/上传错文件>
- 处理：已下架/隐藏 <badver>，请使用 <lastgoodver>
- 修复：<fixver> 已发布，更新日志：<链接>
- 数据影响：<无 / 需要备份 / 需要删配置>
```

### 7.6 Commit message 约定

| 前缀 | 用途 | 示例 |
| --- | --- | --- |
| `feat(mX):` | 新功能/里程碑 | `feat(m3): 5% 配比 UI、实时预览与自制贴图` |
| `fix:` | 修复 | `fix: 忽略规则误伤模组 datapack 资源` |
| `chore(release):` | 发版相关 | `chore(release): v0.3.1 版本号体系与逐版归档` |
| `docs:` | 文档 | `docs: M1/M2 进度、手工验收清单` |
| `art:` | 美术 | `art: 画风向匠魂对齐` |

---

## 8. 凭据与安全

| 凭据 | 本项目位置 | 用途 | 注意 |
| --- | --- | --- | --- |
| GitHub token | `work/.gh_token` | `gh release`、API | 不要出现在命令行；用 `GH_TOKEN` 环境变量 |
| CurseForge token | `work/cf-token.txt` | upload-file 的 `X-Api-Token` | 与 v1 API 的 `X-Api-Key` 不是同一个 |
| Modrinth PAT | `work/modrinth-token.txt` | `Authorization: Bearer` | 账号必须先验证邮箱 |
| tapnow OAuth | `~/.dsh/state/tapnow-oauth-token.json` | TTS/B-roll | refresh_token 一次性，换新后回写 |
| Git remote URL | `work/repo/.git/config` | push | 不要把 token 嵌进 remote URL；`git remote -v` 若出现 `https://user:token@...`，改回纯 URL 并轮换 token |

`.gitignore` 至少覆盖：`work/cf-token.txt`、`work/modrinth-token.txt`、`work/.gh_token`、`.ghcfg/`、`.gitconfig`、`dist/*`（保留 jar 规则按需）、`libs/`、`.gradle-home/`、`.devhome/`。

---

## 9. 参考文件导航

| 文件 | 内容 | 什么时候读 |
| --- | --- | --- |
| [references/01-版本矩阵与移植.md](references/01-版本矩阵与移植.md) | MC→loader→Java→映射 全矩阵；Forge/NeoForge/Fabric 三条流水线；分支/tag/产物命名 | 做 P7 或换 MC 版本 |
| [references/02-发布与回滚.md](references/02-发布与回滚.md) | GitHub/CurseForge/Modrinth/mcmod 的发布命令、校验、状态文件、回滚 runbook、回滚决策树 | 做 P8–P10、P13 |
| [references/03-环境与踩坑.md](references/03-环境与踩坑.md) | 沙箱环境、代理、UTF-8/BOM、构建/运行时/平台/网络坑与修法 | 构建失败、上传失败、崩溃 |
| [references/04-验收与文档产出.md](references/04-验收与文档产出.md) | 构建/单测/服务端/客户端验收；手工清单；CHANGELOG/mcmod 模板；视频/PDF 流水线 | 每次发版前、做教程 |
| [references/05-脚本与模板索引.md](references/05-脚本与模板索引.md) | 本工作区所有可复用脚本的用途/输入/输出/调用方式 | 想复用现成脚本 |

### 证据索引（本工作区实测）

- 单版本开发全程：`README.md`、`CHANGELOG.md`、`docs/M0-环境备忘.md`、`docs/M1-M2-进度与验收.md`、`docs/M3-配比UI与贴图.md`、`docs/匠魂桥接-现状与卡点.md`、`docs/画风对齐-匠魂风格.md`
- 规范与评估：`施工单-拼铸AlloyForge.md`、`匠魂移植-费用评估.md`、`skills-安装清单.md`
- 多版本矩阵：`work/matrix.json`、`work/manifest.json`、`work/results.json`、`work/modern_results.json`、`work/fabric_results.json`
- GitHub 发布：`work/tools/process_version.py`、`work/tools/prep_version.py`、`work/tools/sync_readmes.py`、`work/push.log`、`work/rel-*.md`
- CurseForge：`work/cf_upload.py`、`work/cf-upload.mjs`、`work/retry_upload.py`、`work/cf-upload-state.json`、`work/cf-upload-report.md`
- Modrinth：`work/mr_upload.py`、`work/mr_remote.py`、`work/mr-upload-state.json`、`work/mr-upload-report.md`
- 中文介绍：`work/mcmod-intro.md`
- 教程/视频/PDF：`dropmultiplier-教程/README.md`、`video/`、`_pdf_build/`
