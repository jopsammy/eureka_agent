# R13.5a task ledger

> 角色：R13.5a **group lead（新中层，不复用 R13.5 旧中层）**。
> 实际执行：**中层 → 叶收缩**（理由见 `contract.md §9`：单一守只读归因闭包、无共享叶产物/装置窗口；再拆净收益为负）。
> 向下委派：**无**（因此无子 task_id 链）。结论独立性由 **GN-004 独立复核**保证（不靠自审）。

## 1. 调度台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| R13.5a-group-lead | — | 主线程/中层（非 subagent） | 组级契约 + 四类证据 + 报告 | **主线程（非 subagent）** | `test_reports/f34/r13_5a/{contract.md, decision.md, summary/summary.json}` | 组级契约 = 本卡 §2 度量定义；owner = R13.5a lead | 回到 `contract.md` 重定判据 | 已完成 |
| R13.5a-analysis | — | 主线程内联（叶，收缩） | `raw/p13_reanalysis/**` + `redfirst/redfirst.json` | **主线程（非 subagent）** | `test_reports/f34/r13_5a/raw/p13_reanalysis/*` | 无（叶） | 回到 P13 raw 只读重算 | 已完成 |
| R13.5a-gn004 | — | `GN-004`（channel = task 工具 `subagent_type=GN-004`；当次 `governance_submit` 不可达） | 独立复核结论 | `ses_e2aeb4cb2ffeIRqsVDcofUAYn4` | `test_reports/f34/r13_5a/summary/gn004.json` | 无 | 按 GN-004 结论修正后复审 | 已完成（CAUTION-PASS） |
| R13.5a-finalize-independent | — | `general`（独立复核叶，只读重算） | `finalization/independent_check.md` | `ses_e2acd344effefjVdQpNo6G7Fpi` | `test_reports/f34/r13_5a/finalization/independent_check.md` | 组级契约 = finalize 核验项 1–8 | 回到 raw 逐样本重算 | 已完成（PASS，含 1 项漏检已由中层直读纠正） |

## 2. task_id 链

- **R13.5a 未拉起任何 general/GN-004 子会话作为执行节点**；执行由主线程内联完成（中层→叶收缩，留痕见上）。
- 因此 R13.5a 的 task_id 链 = **空（无子节点）**；不存在 `previous_task_id`/`retry`。
- 唯一的外部独立主体 = **GN-004 独立复核**（channel = task 工具 `subagent_type=GN-004`；当次 `governance_submit` 不可达 = 无本地治理服务监听；task_id `ses_e2aeb4cb2ffeIRqsVDcofUAYn4` 已回填 `summary/gn004.json`）。
- R13.5a-finalize（2026-11-13，全新独立中层）向下拉起 **1 个独立复核叶**：task_id `ses_e2acd344effefjVdQpNo6G7Fpi`（只读重算；结论 `INDEPENDENT_CHECK=PASS`）。

## 3. 引用

- 度量定义 / 阈值 / 停手条件：`contract.md`
- 插桩与观测面：`instrumentation.md`
- 假设判定：`hypotheses.json`
- 臂与偏差：`arms.json`
- 因果账本 / R14：`decision.md`
- F40 唯一入口：`f40/r13_5a_entry/summary.json`（PASS 1/1）

## 4. R13.5a-finalize（2026-11-13，全新独立中层；append-only）

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| R13.5a-finalize-lead | — | 主线程/中层（非 subagent） | 核验记录 + 最终汇报包 + F34 锚点 append | 主线程（非 subagent） | `test_reports/f34/r13_5a/finalization/**` | 组级契约 = 5 类核验项（结论一致性 / 旧口径 / 三处数值 / 证据链 / key） | 回到 raw 逐样本重算 | 已完成 |
| R13.5a-finalize-independent | — | `general`（独立复核叶） | `finalization/independent_check.md` | `ses_e2acd344effefjVdQpNo6G7Fpi` | `test_reports/f34/r13_5a/finalization/independent_check.md` | 同上 | 回到 raw 逐样本重算 | 已完成（PASS） |

- 边界：只读/文档核验；未起栈、未新 live、未碰共享 4096/8770/23333、未改 raw、未改 R13.5 原报告、未写 public。
- 判定：**不宣称闭合**；R13.5a 仍为 `CAUTION-PASS` 级，机制残差（preflight 子腿 / post_idle_confirm）= `UNDECIDABLE`。

## 5. R-1 收口轮（2026-11-13；F40 唯一入口复跑）

| 项 | 值 |
|---|---|
| 触发 | finalize 残余 R-1（F40 PASS 证据早于 MF9 脚本改动；产物在 F40 目录外） |
| 入口 | `test_reports/_harness/test_entry_adapter.py`（唯一入口） |
| run_id | `20261113T141311Z_26524` |
| 证据 | `test_reports/f34/r13_5a/f40/r13_5a_entry_rerun_r1/` |
| 状态 / 墙 | **PASS 1/1**；case 120 / whole 120 / step 30 / stall 30；wall 0.532s |
| 单案步骤 | 7/7（含 build_summary / key_scan） |
| 产物 | `summary.json` / `key_scan.txt` / `entry_result.json` 均在 case 证据目录 |
| key | 82 文件 / 0 命中 |
| 旧证据 | `f40/r13_5a_entry/**` 保留；另保留 `_preflight_blocked` 与 `_draft_resbug` 两次尝试 |
| 结论 | **R-1 闭合**；不改 R13.5a 判定（仍 CAUTION-PASS，机制 UNDECIDABLE） |
