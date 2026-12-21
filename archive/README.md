# Eureka Agent 过程档案（archive）

本目录是 Eureka Agent 的**三时代过程档案**：**Trae / AC v6 时代 → OpenCode 迁移时代 → Eureka v7 时代**。它只读承载历史脚手架、历史 spec / 变更档 / 锚点与工艺资产，**不是运行时活性面**。当前活性面见下文「活性面 vs 历史档案」。

> 生成 / 迁移：2026-12-22（W4 开仓卫生）。入口文件：[TIMELINE.md](TIMELINE.md)（时间线）· [INDEX.md](INDEX.md)（可读索引）· [INDEX_FILES.txt](INDEX_FILES.txt)（全量文件清单，一行一路径）· [DECISIONS.md](DECISIONS.md)（决策 / 事故摘要卡）· [craft/README.md](craft/README.md)（第四类锚点核心资产指针）。

---

## 一、阅读路径（5 条）

1. **架构纲领**：`工程预思考/（第二轮）预思考文档/最小可行形态计划（六稿）.md`（仓库根，未进 archive）→ 配套 `理论基础/` 三篇论文（已外置，见 §七）。
2. **AC 核文件 / 规则与协作约定**：`epoch-1-trae/documents/AC核文件/`（words.md 等）→ 现行规则 `.opencode/rules/` 与 `.eureka/rules/`；历史架构 pipeline 在 `epoch-1-trae/AC范式架构pipeline/`。
3. **OpenCode 迁移**：`epoch-2-opencode-transition/OPENCODE_MIGRATION.md`（Trae→opencode 映射与边界）。
4. **Eureka v7 方向修正与迁移台账**：`epoch-1-trae/specs/f23-ac-paradigm-migration/`（ledger：`human_review_20261016.md` / `closure_20261017.md` / `anchor_landing_map.md` / `renumber_map.md` 等）→ `epoch-3-eureka/HISTORY.md`、`epoch-3-eureka/documents/`、`epoch-3-eureka/specs/`。
5. **现行治理状态**（不在 archive 内）：`.eureka/.anchors/specs/` 固定四锚、`.eureka/.anchors/state/`、`.eureka/README.md`、根 `current-note.md` 与 `ANCHORSHISTORY.md`。

## 二、目录地图

| 目录 | 内容 | 规模（迁移后实测） |
|---|---|---|
| `epoch-1-trae/` | Trae / AC v6 时代完整开发侧脚手架：`specs/`、`documents/`、`rules/`、`skills/`、`AC范式架构pipeline/` | 4,625 files / 80.07 MB（大 raw 证据已外置） |
| `epoch-2-opencode-transition/` | OpenCode 迁移时代：`OPENCODE_MIGRATION.md` | 1 file / 0.01 MB |
| `epoch-3-eureka/` | Eureka v7 产品侧历史文档：`specs/`、`documents/`、`archive/`、`HISTORY.md` | 167 files / 3.48 MB |
| `craft/` | 第四类锚点（实现工艺锚点）核心资产指针 | 1 file |
| `notes/` | 根级研究 / 过程笔记（W5 收拢，2026-12-22；个人 / 敏感件已移至外部 private） | 10 文件 / 1 目录 |

`archive/` 之外的**外部归档根**：`D:\eureka_agent_archive_20261222\`
- `external\archive-raw\trae-documents\`（198.33 MB / 3,458 files）：原 `.trae/documents/` 下大 raw 证据目录（`f13-infra-sweep/`、`f14-session-abstraction/`、`test_reports/`、`archive/assets/`），其中可能含密钥抄本，**不进入仓库**；说明见 `epoch-1-trae/documents/README_moved_raw.md`。
- `external\trae-tmp-leveldb\`（6.72 MB / 364 files）：原 `.trae/tmp_leveldb/` 临时缓存。
- `external\eureka-state\`（138.03 MB / 249 files）：原 `.eureka/sessions.index*` 与 `.eureka/instances/`（运行态外置）。

## 三、活性面 vs 历史档案（必读）

- **`.trae/` 已整体迁入 `archive/epoch-1-trae/`**（历史脚手架，仓库根已不存在 `.trae/`）；`tmp_leveldb` 与四个大 raw 证据目录外置至 `D:\eureka_agent_archive_20261222\external\`。
- **`.opencode/` 保留原位**，是**现行开发侧加载面**（`rules/`、`skills/`、`agents/`、`tool/`、`opencode.json`），未迁入 archive。
- **`.eureka/` 仅历史 `specs/`（任务子目录）、`documents/`、`archive/`、`HISTORY.md` 迁入 `epoch-3-eureka/`**；**活性面仍在 `.eureka/`**：`rules/`、`skills/`、`agents/`、`config/`、`config_template/`、`schema/`、`interface_stub/`、`pre_generated_mock/`、`global_mock/`、`dependencies/`、`test_cases/`、`.anchors/`（含 `specs/` 固定锚点、`state/` 现行治理状态、`scopes.yaml` 等）、`specs/_template/`、`README.md`；`.eureka/specs/`（仅剩 `_template/` 与空 `_draft-archive/`）继续作为规划草案工作区；`.eureka/documents/` 保留空目录 + `.gitkeep` 以符合工具默认路径。
- **根 `.anchors/` 保留原位**（未迁入 archive）：代码有活跃读取（`modules/模块0_核适配层/u0_hsg_signal.py`、`modules/模块13_Homura-s-gun锚点契约/ui/serve.py` / `real_snapshot.py` 的 HSG 仓库快照兼容扫描，及测试），迁移会破坏运行。
- `.eureka/.anchors/.anchor-drafts/` 保留原位（54 files / 1.72 MB，活性工具可能引用）。

## 四、旧路径 → 新路径对照表

| 迁移前（旧路径） | 迁移后（新路径） | 备注 |
|---|---|---|
| `.trae/specs/**` | `archive/epoch-1-trae/specs/**` | 开发侧历史 spec |
| `.trae/documents/**`（除下列 raw 外） | `archive/epoch-1-trae/documents/**` | 含 `archive/anchors/**`、`AC核文件/`、`工艺锚点族/` 等 |
| `.trae/documents/f13-infra-sweep/**` | `D:\eureka_agent_archive_20261222\external\archive-raw\trae-documents\f13-infra-sweep\**` | 外置，不进入仓库 |
| `.trae/documents/f14-session-abstraction/**` | `...\external\archive-raw\trae-documents\f14-session-abstraction\**` | 外置 |
| `.trae/documents/test_reports/**` | `...\external\archive-raw\trae-documents\test_reports\**` | 外置 |
| `.trae/documents/archive/assets/**` | `...\external\archive-raw\trae-documents\archive\assets\**` | 外置；`archive/anchors` 等保留在 archive |
| `.trae/tmp_leveldb/**` | `D:\eureka_agent_archive_20261222\external\trae-tmp-leveldb\**` | 临时缓存外置 |
| `.trae/rules/**`、`.trae/skills/**`、`.trae/AC范式架构pipeline/**` | `archive/epoch-1-trae/rules/**`、`.../skills/**`、`.../AC范式架构pipeline/**` | 历史脚手架 |
| `OPENCODE_MIGRATION.md`（根） | `archive/epoch-2-opencode-transition/OPENCODE_MIGRATION.md` | 迁移规范与映射表 |
| `.eureka/specs/<task>/**`（除 `_template`） | `archive/epoch-3-eureka/specs/<task>/**` | 13 个任务目录 |
| `.eureka/specs/_draft-archive/anyaforger-full-wiring/**` | `archive/epoch-3-eureka/specs/_draft-archive/anyaforger-full-wiring/**` | 原目录保留空 `.gitkeep` |
| `.eureka/documents/**` | `archive/epoch-3-eureka/documents/**` | 原目录保留 `.gitkeep` |
| `.eureka/archive/**` | `archive/epoch-3-eureka/archive/**` | 产品侧退役 / 融合归档 |
| `.eureka/HISTORY.md` | `archive/epoch-3-eureka/HISTORY.md` | 历史沿革 |
| `.eureka/sessions.index*`、`.eureka/instances/**` | `D:\eureka_agent_archive_20261222\external\eureka-state\**` | 运行态外置 |
| 根 `test_reports/` | （已腾空，仅 `.gitkeep`；raw 已在更早波次外置到 `external/test_reports-raw/`） | 不属本次物理移动 |
| 根 `.anchors/` | **保留原位**（未迁移） | 代码活跃读取 |

## 五、核心资产置顶：实现工艺锚点（第四类锚点）

规模小但重要，**总指针见 [craft/README.md](craft/README.md)**：

- `epoch-1-trae/documents/工艺锚点族/`（2 files）：`10_机器活测与对账手册.md`、`11_集群树与星座信息设计手册.md`
- `epoch-1-trae/documents/理论存档_锚点体系/`（1 file）：`00_核心理论_锚点分析与分类理论.md`
- `epoch-1-trae/documents/methodology/`（1 file）：`report_波普尔之剑_对抗性验证方法论.md`
- eureka 形态正式收纳点 `.eureka/.anchors/craft/` 目前仅 `.gitkeep`；`.eureka/.anchors/craft/README.md` 指针因 W4 写保护拒绝 + 治理通道不可达未能落盘（待 Homura / 后续补齐），实体历史档案待未来迁移 / 同步。

## 六、索引与摘要

- 2026-12-22 开仓卫生记录（W0–W6 波次 / 归档分区 / 密钥脱敏）：[HYGIENE_20261222.md](HYGIENE_20261222.md)
- 时间线：[TIMELINE.md](TIMELINE.md)
- 可读索引（epoch / specs / documents 月份 / anchors / 迁移映射）：[INDEX.md](INDEX.md)
- 全量文件清单：[INDEX_FILES.txt](INDEX_FILES.txt)
- 核心决策 / 事故 / 设计选择卡：[DECISIONS.md](DECISIONS.md)
- 本次迁移报告：[W4_MIGRATION_REPORT.md](W4_MIGRATION_REPORT.md)

## 七、未随仓的研究资产

按人类意见，以下研究资产已于 2026-12-22（W5）外置到外部归档根，**不随主仓上传**：

- `理论基础/` → `D:\eureka_agent_archive_20261222\external\research-excluded\理论基础\`
- `每周前沿临时测试框架分享-硬件/` → `D:\eureka_agent_archive_20261222\external\research-excluded\每周前沿临时测试框架分享-硬件\`

仍留在主仓的研究 / 规划资料：`工程预思考/`、`eureka规划前置思考与资料/`（其中 frameworks 已外置）。
