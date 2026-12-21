# S-DR task_id 台账（5 叶 + 组 lead）

> **登记纪律**：`task_id` 一律由其拉起方从 `task` 工具返回结果逐字抄录；不采信子代理自述、不拿 visible_label 当 ID（rules-7-a §二/§四）。
> **写面**：仅 `.trae/specs/s5-finalization/ledger/decision_reconciliation/**`。按本任务写边界，**未写** `tasks.md` / `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md` / 其它支线文件。
> **第二落点**：本文件（`decision_reconciliation/task_id_ledger.md`）；同目录各 `volume_0X_alignment.md` 为各叶产物。

## 一、组 lead

| 项 | 内容 |
|---|---|
| 角色 | S-DR（裁决对齐组）组 lead / 中层语义层 |
| subagent_type | `general` |
| actual_agent_id（组 lead 自身） | **当前不可判定（自证无效）**：组 lead 的 `task_id` 应由其拉起方（主线程）从 `task` 工具返回结果捕获；本会话内不可自证。**若主线程未回填，按 rules-7-a 记 `unknown`，不伪造。** |
| 说明 | 本组 lead 不拉起 GN-004、不跑测试；只做静态对齐与合成。 |

## 二、5 个下级叶（逐字抄录）

| 卷 | 叶 | subagent_type | actual_agent_id（逐字） | 产物落点 | 状态 |
|---|---|---|---|---|---|
| 01 | 执行解锁对齐叶 | `general` | `ses_e48cfcb53ffeYzsAmJS0Tdtura` | `decision_reconciliation/volume_01_alignment.md` | 已完成（20/20 ID） |
| 02 | 基线残余对齐叶 | `general` | `ses_e48cfac47ffenomVntcKU0AJ7Q` | `decision_reconciliation/volume_02_alignment.md` | 已完成（20/20 ID） |
| 03 | 行为与语义对齐叶 | `general` | `ses_e48cf8d23ffev5CKa34pT0t0n1` | `decision_reconciliation/volume_03_alignment.md` | 已完成（29/29 ID） |
| 04 | 支线签收与合同对齐叶 | `general` | `ses_e48cf6686ffeuMEm3KX8se1tix` | `decision_reconciliation/volume_04_alignment.md` | 已完成（43/43 ID） |
| 05 | 总门与分发对齐叶 | `general` | `ses_e48cf528effeks7soJ3V6lf5pd` | `decision_reconciliation/volume_05_alignment.md` | 已完成（6/6 ID） |

> **链式登记**：5 叶均由组 lead 拉起，`task_id` 由组 lead 从 `task` 工具结果捕获并逐字写入本表。续接任一叶用该行 `task_id`。

## 三、覆盖核对

- 01：20 + 02：20 + 03：29 + 04：43 + 05：6 = **118**，与 `DECISION_SHEET.md` 解析行数一致（118）。
- 注：`DECISION_SHEET.md` 03 卷标题写「27 项」，实际逐行 29 个 ID（f26 Q5a/Q5b、Q7a/Q7b 拆分所致）；**以逐 ID 行数为准**。
