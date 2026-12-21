# W4 开仓卫生迁移报告（2026-12-22）

> 范围：把仓库内过程档案物理迁移到归档块 `archive/` 与外部归档根 `D:\eureka_agent_archive_20261222`，保留活性运行时面；不 commit / push。

## 一、结果总览（实测）

| 项 | 结果 |
|---|---|
| `archive/` 顶层 | `epoch-1-trae/`（4,625 files / 80.07 MB）、`epoch-2-opencode-transition/`（1 file / 0.01 MB）、`epoch-3-eureka/`（167 files / 3.48 MB）、`craft/`、`README.md` / `TIMELINE.md` / `INDEX.md` / `INDEX_FILES.txt` / `DECISIONS.md` / `W4_MIGRATION_REPORT.md` |
| `archive/epoch-1-trae` | 存在；含 `specs/`（75 任务目录 + 3 顶层文件）、`documents/`、`rules/`、`skills/`、`AC范式架构pipeline/` |
| `archive/epoch-3-eureka` | 存在；含 `specs/`（13 任务目录 + `_draft-archive/anyaforger-full-wiring`）、`documents/`（37 md）、`archive/`、`HISTORY.md` |
| 根 `.trae` | **已不存在**（所有子项迁移成功，空目录已删除） |
| `.eureka` 活性面 | 全在：`rules/` `skills/` `agents/` `config/` `config_template/` `schema/` `interface_stub/` `pre_generated_mock/` `global_mock/` `dependencies/` `test_cases/` `.anchors/` `specs/_template/` `specs/_draft-archive/` `documents/` `README.md` |
| `.eureka/specs` | 仅剩 `_template/`、`_draft-archive/`（`.gitkeep`）；任务目录已移入 epoch-3 |
| `.eureka/documents` | 仅剩 `.gitkeep`（空目录保留符合工具默认路径） |
| `.eureka/HISTORY.md` | 已移至 `archive/epoch-3-eureka/HISTORY.md`；`.eureka/README.md` 已追加迁移说明并更新引用 |
| `.eureka/.anchors` | **未动**（`.anchor-drafts/` 54 files / 1.72 MB 原样保留；`specs/` 119 files / 2.97 MB、`state/` 40 files / 1.42 MB、`craft/` `.gitkeep`、`documents/` `.gitkeep`、`README.md`、`scopes.yaml`） |
| 根 `OPENCODE_MIGRATION.md` | 已移至 `archive/epoch-2-opencode-transition/OPENCODE_MIGRATION.md`（根不存在） |
| 根 `.anchors/` | **保留原位**（代码活跃读取；见下） |
| 外部 `archive-raw/trae-documents/` | 198.33 MB / 3,458 files（原 f13 / f14 / test_reports / archive/assets） |
| 外部 `trae-tmp-leveldb/` | 6.72 MB / 364 files |
| 外部 `eureka-state/` | 138.03 MB / 249 files（原 `.eureka/sessions.index*` + `.eureka/instances/`） |
| 根 `test_reports/` | 仅 `.gitkeep`（raw 已在更早波次外置到 `external/test_reports-raw/`，本次未动） |
| 移动失败项 | **0**（文件移动全部成功） |
| 未完成项 | **1**：`.eureka/.anchors/craft/README.md` 写入被工具层拒绝且治理通道不可达（见 §五） |

## 二、迁移明细

### 1. `.trae/` → `archive/epoch-1-trae/`
- 瘦身外置（不进入仓库，未读取内容）：`.trae/documents/f13-infra-sweep` → `external/archive-raw/trae-documents/f13-infra-sweep`；`f14-session-abstraction`、`test_reports` 同理；`.trae/documents/archive/assets` → `external/archive-raw/trae-documents/archive/assets`。
- 原位置说明：`archive/epoch-1-trae/documents/README_moved_raw.md`（列出原路径与外部位置）。
- 保留：`.trae/documents/archive/anchors`（含 `branches/` 998 files、`note/` 35、`purification_*` 各批等）随其余文档进入 `archive/epoch-1-trae/documents/archive/anchors`。
- `.trae/tmp_leveldb` → `external/trae-tmp-leveldb`。
- 其余 `AC范式架构pipeline/`、`documents/`、`rules/`、`skills/`、`specs/` 全部进入 `archive/epoch-1-trae/`；空 `.trae` 删除。

### 2. `.eureka/` 历史文档 / spec 迁出
- 13 个任务目录：`F701-a`、`F701_eureka-prokaryon`、`F702-kernel-potential-release`、`eureka-prokaryon`、`eureka-promo-9films`、`f42-tui-surface`、`f45-custom-agent`、`f46-system-env-hint`、`gui-tray-lifecycle`、`hsg-cui-guardian`、`mmx-media-adapters`、`tutorial-motion`、`w5p1-c4-live` → `archive/epoch-3-eureka/specs/`。
- `_draft-archive/anyaforger-full-wiring` → `archive/epoch-3-eureka/specs/_draft-archive/`；原 `_draft-archive/` 保留空目录 + `.gitkeep`。
- `.eureka/documents/` 37 个 md → `archive/epoch-3-eureka/documents/`；原目录保留 `.gitkeep`。
- `.eureka/archive/`（3 个 skills 归档项）→ `archive/epoch-3-eureka/archive/`。
- `.eureka/HISTORY.md` → `archive/epoch-3-eureka/HISTORY.md`。
- `.eureka/sessions.index*`（8 个文件）与 `.eureka/instances/`（83 个实例目录）→ `external/eureka-state/`。
- `.eureka/README.md`：更新历史留痕指针 + 追加「迁移说明（2026-12-22 · W4 开仓卫生）」段（未删除原有内容）。

### 3. 其他
- `OPENCODE_MIGRATION.md` → `archive/epoch-2-opencode-transition/OPENCODE_MIGRATION.md`。
- 根 `.anchors/`：**保留原位**。代码有活跃读取：
  - `modules/模块0_核适配层/u0_hsg_signal.py`（L848：`.eureka/.anchors` + 根 `.anchors` 的 bounded `.md` 扫描）；
  - `modules/模块13_Homura-s-gun锚点契约/ui/serve.py`（L223–232：仓库锚点面 fingerprint 同时扫 `.eureka/.anchors` 与根 `.anchors`）；
  - `modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py`（L216–220 / L1342：`REPO_CORPORA` 含根 `.anchors` 兼容扫描）；
  - `modules/模块3_控制面闸门/madoka_compiler.py`（L115：`<root>/.anchors/**` 权限规则）；
  - 相关测试 `tests/test_hsg_repo_follow.py`、`modules/模块0_核适配层/test_u0_anchor_contract_unification.py` 等。
  迁走会破坏 HSG / 核信号仓库快照兼容路径，故保留。
- `.eureka/.anchors/.anchor-drafts/`：保留原位（54 files / 1.72 MB），未移动。

## 三、引用修正（轻量）

| 文件 | 修正 |
|---|---|
| `tests/s3a_task_closure_summary.py` | `_DOCS_DIR`、`_TASKS_MD` 由 `.trae/...` 改为 `archive/epoch-1-trae/...`；错误提示/文档字符串同步 |
| `cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts` | `dirPriority` 新增 `archive/epoch-1-trae/**` 分档（`archive/epoch-1-trae/specs` 仍按 P0，其余 P2）；保留旧 `.trae/specs` 兼容判断 |
| `modules/模块i_EurekaProkaryon/session/prompt_assembly.py` | GN-004 默认回退正本由 `.trae/documents/AC核文件/words.md` 改为 `archive/epoch-1-trae/documents/AC核文件/words.md` |
| `modules/模块i_EurekaProkaryon/session/test_governance_prompt_workspace_first.py` | fixture 写入路径同步为 `archive/epoch-1-trae/documents/AC核文件/words.md` |
| `modules/模块i_EurekaProkaryon/session/test_prompt_assembly_suffix.py` | `_GOVERNANCE` 常量中 GN-004 默认路径同步 |
| `modules/模块4_契约与校验器/u4_contract_validator.py` | 文档字符串中审查记录落点说明注明 W4 归档路径（行为逻辑按 target 相对项目根解析，不变） |
| `modules/模块4_契约与校验器/test_u4.py` | B4「审查记录」判据 fixture 由 `.trae/documents/...` 改为 `archive/epoch-1-trae/documents/...`（存在性用例与缺失用例同步） |
| `cherry-studio-v1.9/src/main/services/agents/services/__tests__/fixtures/identity/derive_fixtures.mjs` | f13 raw 证据路径 → `D:/eureka_agent_archive_20261222/external/archive-raw/trae-documents/f13-infra-sweep/evidence/T9B` |
| `.../fixtures/bisimulation/derive_fixtures.mjs` | 同上 |
| `.../fixtures/getHistory/derive_fixtures.mjs` | SOURCE 同上（`forensics_frames_history.json`） |

### 保留未改（历史引用 / 说明，非实际读写）

- `modules/模块13_Homura-s-gun锚点契约/core/scopes.yaml`：按任务说明不处理；内含 `.trae/specs/...`、`.trae/documents/...` 前缀声明（validator 配置面）。
- `modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py` 的 `ARCHIVE_LEGACY_PATH_PREFIX = ".trae/documents/archive/anchors/legacy/"` 与 `modules/模块0_核适配层/u0_hsg_signal.py` 的 `ARCHIVE_EXEMPT_PREFIXES = (".trae/documents/archive/anchors/legacy/",)`：是**历史锚点内容引用**的豁免前缀（被归档的旧锚点文档仍引用旧 `.trae/...` 路径），不是文件读取路径，保持正确。
- `modules/模块14_崔判官系统/` 4 处 `PROTECTED_PREFIXES` 含 `.trae/rules/`（`cui_contract.py`、`cui/constants.py`、`cui/adapters/eurekaagent/host.py`、`cui/adapters/opencode/host.py`）：安全拒绝前缀（不读/写文件），迁移后旧路径失效但无害；未改。
- `modules/` / `tests/` / `cherry-studio-v1.9/src` 中大量 docstring / 注释 / 测试示例中的 `.trae/...` 文本（如 `file_display_hint.py` 示例、IDE 面板路径测试字符串）：历史说明或通用测试样例，非真实读写目标，未批量改。
- `.opencode/rules/**`、`.eureka/rules/**` 正文：按任务要求留 W6 统一处理，未改。
- `modules/模块2_状态投影引擎/u2_plan_landed.py`（监听 `.eureka/specs/<task>/`）、`modules/模块13.../tools/anchor_freeze.py`（`.eureka/specs` 草案 → `.eureka/.anchors/specs` 固定）：目标目录仍在（`.eureka/specs` 保留），不改。

## 四、归档块新增文档

- `archive/README.md`：人类入口（三时代定位、5 条阅读路径、目录地图、活性面 vs 历史档案、旧→新路径对照表、工艺锚点核心资产置顶）。
- `archive/TIMELINE.md`：2026-08 → 2026-12-22 有出处关键节点。
- `archive/INDEX.md`（301 行）+ `archive/INDEX_FILES.txt`（4,797 行，一行一个 `archive/...` 路径）：按 epoch 分组的 specs / documents 月份与主题 / anchors（含 72 个 branches 族）/ 迁移映射。
- `archive/DECISIONS.md`：46 条核心决策 / 事故 / 设计选择摘要卡（日期、标题、一句话、原文路径）。
- `archive/craft/README.md`：第四类锚点（实现工艺锚点）核心资产指针（工艺锚点族 2 文件、理论存档、methodology）。
- `archive/epoch-1-trae/documents/README_moved_raw.md`：外置 raw 目录说明。

## 五、失败项 / 未处理项

1. **`.eureka/.anchors/craft/README.md` 未创建（BLOCKED）**
   - 原因：写工具对 `**/.anchors/**` 有拒绝规则（`.eureka/.anchors/**` 被拒）；按规则不得用 bash 绕过。
   - 已尝试上交：`governance_submit`（submission_type=advisory，bind_agent=Homura，skip_human_review=true，submission_id=`w4-eureka-craft-readme-pointer-20261222`）返回 `Unable to connect. Is the computer able to access the url?`（治理通道不可达）。
   - 现状：`.eureka/.anchors/craft/` 仅原有 `.gitkeep`；`archive/craft/README.md` 已提供指针，正式收纳点指针文件待 Homura / 后续补齐。
2. **`.eureka/.anchors` 未改**：`craft/` 仅 `.gitkeep`；未触碰 `specs/` / `state/` / `scopes.yaml` / `README.md`。`archive/epoch-1-trae/documents/README_moved_raw.md` 所述 raw 外置目录可能含密钥抄本，已按要求**不读取 / 不打印正文**，仅物理移动。
3. **未 commit / push**（按指令）。
4. 根级笔记归档（`archive/notes/`）未建（按任务由 W5 处理）。
