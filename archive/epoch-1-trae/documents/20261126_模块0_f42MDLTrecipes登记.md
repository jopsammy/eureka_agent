---
timestamp: "2026-11-26 00:00:00"
issue_id: "模块0-20261126-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/recipes.yaml"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p11.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p12.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p13_input.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p14_decision.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p15_surface.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p16_retarget.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p17.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p18.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p19_multi.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p21.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p22.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p23.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p24.md"
  - "d:/eureka_agent/.opencode/skills/mdlt-machinery/references/manifests/f42_p25.md"
  - "d:/eureka_agent/test_reports/f42/phase1/_GROUP/recipe_registration.md"
affected_modules: ["模块0"]
---

# f42-tui-surface MDLT recipe 登记（14 条）

## 第一章：问题分析

- **问题现象**：f42-tui-surface 的 FC1–FC9e 在 spec §十八 / checklist §六 规划了 14 条 MDLT recipe，但 `mdlt-machinery` 资产面**尚无任何 `f42.*` manifest 与 recipes.yaml 条目**；各 Phase1 VERDICT 的通道 B 均记「manifest 未登记 → 当前不可判定」。
- **影响范围**：模块16（TUI）全部 14 个点的通道 B（MDLT）无法执行；Phase2（P2.1–P2.5）同理。属于验证装置缺口，不是产品缺陷。
- **根因**：规划已列出 recipe_id，但登记未落到 `references/manifests/` + `references/recipes.yaml`。登记前按 rules-MDLT 该 FC 只能判「当前不可判定」。

## 第二章：修复方案

- **方案**：按 spec §十八 表逐条登记 14 条 recipe（FC1 占 `p11`/`p12` 两条；FC2–FC8、FC9a–FC9e 各一），每条例写 P0–P3 三件套（通过条件 / 失败分类 / 产物路径）与 run-scoped 证据约定；在 `recipes.yaml` **append-only** 追加 14 条注册。
- **命名归一（关键）**：冻结结构闸门 `MDLT_RECIPE_ID_RE=^[a-z][a-z0-9_]{2,63}$`（禁点号）与 `MDLT_SEMVER_RE=^[0-9]+\.[0-9]+\.[0-9]+$`（禁 `-practice`）使 spec literal `f42.pXX` 与 `0.1.0-practice` 均无法通过 `--mdlt-gate hard`。按 f38b / f702 先例归一：`recipe_id`/文件名用下划线（如 `f42_p13_input`），`version` 用合法 `0.1.0` 承载「草案待活测后升 1.0.0」。spec literal ↔ 注册 id 逐条对账见 `test_reports/f42/phase1/_GROUP/recipe_registration.md §一`。
- **替代方案与被否理由**：
  - 直接用 literal dot id / `-practice` → 闸门 `manifest_invalid`，无法满足「id 可解析」，否。
  - 改冻结 schema 允许点号/预发布 → 属 mdlt 资产面契约变更，超出本批单批授权（只登记 recipe 数据），否；保留为人类可裁决的后续项。
- **风险评估**：只追加数据、不改 runbook/SKILL/方法论，对其他 recipe 零影响（append-only，不重排既有条目）。主要风险是「登记 ≠ 验证」被误读为绿；已在每个 manifest 头部与 recipes.yaml `notes` 显式写「未验证 / 待真实活测」。

## 第三章：实现步骤

- [x] 读四锚 + runbook/recipes.yaml/既有 manifest 形态 + 7 份 Phase1 VERDICT + cherry 写面提案。
- [x] 记录改前 `recipes.yaml` sha256。
- [x] 写 14 个 manifest（`references/manifests/f42_*.md`，P0/P2/P3 无占位，仅 P1 允许 `<TBD: 见 live-methods>`）。
- [x] `recipes.yaml` append-only 追加 14 条（933 行起）。
- [x] 真实结构闸门自检：`python test_reports/f42/phase1/_GROUP/_gate_check.py` → 14/14 `ok`。
- [x] 产出登记证据 `test_reports/f42/phase1/_GROUP/recipe_registration.md` 与机读结果 `recipe_gate_check.json`。

## 第四章：预期效果

- **验证方式**：重跑 `python test_reports/f42/phase1/_GROUP/_gate_check.py`，退出码 0 且 `all_ok==true`；或对任一 manifest 用适配器 `--mdlt-gate hard --recipe f42_p11` 验结构放行。
- **回滚方案**：① 删除 `references/manifests/f42_*.md`（14 个）；② 删除 `recipes.yaml` 中从 f42 区块注释标记（`# f42-tui-surface 点级 recipe 登记 ...`）到文件末尾的追加块，恢复 sha256 = `269A3059D8FC4F38571790CBFA7F75D560F871CF4EF4131B18C885551185F5D9`（61195 bytes）；③ 删除 `_GROUP/recipe_registration.md`、`_GROUP/_gate_check.py`、`_GROUP/recipe_gate_check.json` 与本变更档。既有条目不受影响（未重排 / 未改写）。

## 结果

- **改动面**：新增 14 manifest + `recipes.yaml` 追加 14 条（append-only）+ 变更档 + 登记证据/复算脚本。
- **改前 sha256**：`269A3059D8FC4F38571790CBFA7F75D560F871CF4EF4131B18C885551185F5D9`（61195 bytes）
- **改后 sha256**：`2F27D5E8636E0A1E654CE459501FD7F9AF751AC28A8BC5C91480353674C62199`（79485 bytes）
- **结构闸门**：14/14 `ok==true`，`all_ok==true`，逐条 `problems==[]`。
- **验证状态**：**未验证（待真实活测）**；`version=0.1.0`、`last_verified=not_yet_executed`。登记不等于正式证据成立。
- **未改**：runbook / SKILL / 其他 recipe / 其他 skill / `public/**` / `.eureka/**` / `modules/**` / `cherry-studio-v1.9/**` / `current-note.md`；未 git。
- **口径更正（待人类知悉）**：spec literal `f42.pXX` + `0.1.0-practice` 不可解析，已归一为 `f42_pXX` + `0.1.0`；manifest 文件名 = `<recipe_id>.md`。如需 literal 口径须另批改冻结 schema。
- **经验教训**：MDLT 结构闸门对 recipe_id/semver 的字面约束较窄；登记前应先跑真实闸门而非只看 spec 文案，否则会产出「看似齐备、实际不可解析」的登记。

---

## 回填与手法增强（2026-11-26 第二断面）

> 触发：人类授权「直接授权。tui 的 MDLT 是一个关键的登记，必须充分考虑手法，**实践过后没问题后再对 MDLT 关于 tui 部分手法进行增强**。」上一断面只登记未验证；本断面把 `_LIVE` 已实跑通过的 TUI 手法回填 manifest 并增强 runbook 的 TUI 段。

### 一、改了什么

- **manifest 回填 `<TBD>` + 升版**：`f42_p11`/`p12`/`p13_input`/`p14_decision`/`p15_surface`/`p16_retarget`/`p17`/`p18`/`p19_multi` 共 9 个，P1 驱动步骤改为实跑方法，头部验证状态改为「已实践验证（核心路径）+ 未验证子项」，`version 0.1.0→1.0.0`。`p21–p25` **不动**（Phase 2 gated，保持 `0.1.0` / `BLOCKED`）。
- **recipes.yaml 同步**：9 条 f42 条目 `version`→`1.0.0`、`last_verified`→`2026-11-26`、`status`→`practiced`、`notes` 写清「已实践验证核心路径 / 未验证子项」，区块注释同步。`p21–p25` 保持 `0.1.0`/`registered`。
- **runbook 追加（仅追加）**：文末新增 `## TUI / 终端面活测手法（f42，2026-11-26 实践验证）`（第 287 行起，15 行，10 条手法/陷阱）。**未改** SKILL 骨架 / `rules-MDLT` / 既有章节。
- **未改**：`public/**`、`.eureka/**`、`modules/**`、cherry、`current-note.md`、`f42_p21.md`–`f42_p25.md`；未 git。

### 二、改前 / 改后 sha256

| 文件 | 改前 | 改后 |
|---|---|---|
| `references/recipes.yaml` | `2F27D5E8636E0A1E654CE459501FD7F9AF751AC28A8BC5C91480353674C62199`（79485B） | `7DBB625D6819F96DE271E97CBC54A5C6D66D9F9C22F636F66EDAB3A95EEF1B60`（81324B） |
| `references/runbook.md` | `8D1A025E5DB8425CD5454E563FD85E38B7E015BBF41FA7385A94F242EC27B438`（22890B） | `F0A046CDE33DE4F7D08116C8BE92964467EC69D87C6F90906DFA12A9685F8D19`（26107B） |

> 9 个 manifest 的改后 sha256 与逐 recipe 回填依据见 `test_reports/f42/phase1/_GROUP/recipe_fill.md §四`（改前未逐文件记录）。

### 三、原因

- 上一断面 `version=0.1.0 / last_verified=not_yet_executed`，recipe 的 P1 为 `<TBD: 见 live-methods>`；`_LIVE` 已完成 S4 起源矩阵、S5 拉起、S6 树、R3 OS 深链、L1 后端口、d2fix/d6 修复等真实活测。按人类授权把**已跑通**手法回填，使 recipe 可复算。
- TUI 驱动与常规 CDP 注入差异大（ConPTY、管道挂起、后端口文件、ShellExecute 等），属可跨任务复用的实现工艺；按人类授权只增强 runbook 的 TUI 段。

### 四、回滚

1. `recipes.yaml`：将 9 条 f42 条目的 `version` 改回 `0.1.0`、`last_verified` 改回 `not_yet_executed`、`status` 改回 `registered`、`notes` 恢复为登记草案原文，区块注释恢复；或整文件恢复为改前 sha256 `2F27D5E8…C62199`（79485B）快照。
2. `runbook.md`：删除文末 `## TUI / 终端面活测手法（f42，2026-11-26 实践验证）` 整节至 EOF；或恢复为改前 sha256 `8D1A025E…27B438`（22890B）快照。
3. `f42_p11.md`–`f42_p19_multi.md`：按 `recipe_fill.md §一` 把 P1 步骤恢复为 `<TBD: 见 live-methods>`、`version` 回 `0.1.0`、头部改回「未验证」。
4. 删除本断面追加的 `test_reports/f42/phase1/_GROUP/recipe_fill.md`（闸门 json 会由复跑生成，可保留）。

### 五、验证

- 结构闸门复跑：`python test_reports/f42/phase1/_GROUP/_gate_check.py` → **14/14 `ok==true`、`all_ok==true`、退出码 0**；版本一致性 p11–p19=`1.0.0`、p21–p25=`0.1.0`，无 mismatch。
- 仍为**未正式 MDLT 证据链**：本轮实践 = `_LIVE` 通道 B 手工探针，未经 `test_entry_adapter.py` 产出 run-scoped `preflight/result/red_first/time_wall` 全套；recipe 升版仅表示核心路径可复算，不宣称正式 PASS。未验证子项见 `recipe_fill.md §六`。
