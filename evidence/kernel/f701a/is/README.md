# F701-a-IS · IS-P0 产出索引（P0；2026-11-15）

> **一句话**：IS-P0（对象模型 + 增量判据 + 测试桩 + 旧 facts 基线）**已落盘并跑通桩级两跑制**；**IS 未闭合**，IS-P1 未启动，`R14` 未跑。
> **边界**：本目录全部为 **P0 设计/测试桩/只读基线**。**无产品码**；不主张"增量已证明"。

## 1. 产出清单

| 落点 | 内容 | 状态 |
|---|---|---|
| `model/object_model.md` | IS-1 对象模型（8 类对象 / 版本 / 生命周期 / 传播表 / 提交矩阵 / 写主 / 差异 D-IS-1..6） | 草案 v0 |
| `model/keys_spec.md` | 12 键 + 13 条键不变式 + 7 条反例 | 草案 v0 |
| `model/criteria.md` | M-1..M-13 判据 + 红先证实测 + F40 证据 | 桩级 PASS |
| `model/run_is_stub_tests.py` | 两跑制执行器（代码级墙 + heartbeat + summary） | 可用 |
| `diff/delta_design.md` | IS-2 归一/分类/脏集合/批处理/预算/最小终态 + R1–R10 + 反例 | 草案 v0 |
| `node_edge/design.md` | IS-3 节点/边增量（N-1..N-6） | 草案 v0 |
| `label_camera/design.md` | IS-4 标签/相机（L-1..L-6） | 草案 v0 |
| `terminal_ui/design.md` | IS-5 最小终态（T-1..T-6；native 未接） | 草案 v0 |
| `baseline/terminal_facts_baseline.md` | 旧 terminal facts / 渲染基线（只读引用） | 只读登记 |
| `v4/v4_decision_materials.md` | IS-CP1b/V4 材料（5 个编号选择题 + 冻结候选 + N 表 + SLO `pending`） | 待裁决 |
| `model/independent_audit_V1.md` | 独立审阅（IS-1）；`task_id=ses_e21daa43dffeWN0ZPVy5P30qrh`；结论 `有阻断`，H 已修 | 审阅记录 |
| `diff/independent_audit_V2.md` | 独立审阅（IS-2）；`task_id=ses_e21da8998ffe7A4SohYaFnIxmY`；结论 `有阻断`，H 已修 | 审阅记录 |

## 2. 测试桩（测试文件，不进生产 import）

| 文件 | 覆盖 | 用例数（GREEN） |
|---|---|---|
| `src/__tests__/isObjectModel.test.ts` | K-1..K-13 / M-1..M-14 | 14 |
| `src/__tests__/isDelta.test.ts` | 分类/脏集合/批处理/R1–R10/RF-R2..R8 | 13 |
| `src/__tests__/isNodeEdge.test.ts` | N-1..N-6 / RF-N1..N2 | 6 |
| `src/__tests__/isLabelCamera.test.ts` | L-1..L-6 / RF-L1..L2 | 6 |
| `src/__tests__/isTerminalFirst.test.ts` | T-1..T-6 / RF-T1..T2 | 6 |

## 3. 执行证据（F40 唯一入口）

- `runs/20261115_is_p0_stub_r3/f40/is_p0_stub/` — 九件套齐（最终代码对应的权威证据）；
- `runs/20261115_is_p0_stub_r3/summary_is_p0.json` — 逐文件 green PASS / red 命中；
- `run_id=20261115T075127Z_12452`，`PASS`，`17.502s`，峰值 RSS ≤ 223.2MB，无 orphan；
- `runs/20261115_is_p0_stub/` 保留为**改前**证据（仅类型标注差异），不作最终证据；
- `tsc --noEmit`（module12）经 Python→node 运行 `rc=0`。

## 4. 三值总表

| 项 | 三值 | 说明 |
|---|---|---|
| IS-1 对象模型 | `未闭合` | 表/键齐、桩绿；**未冻结**（V4） |
| IS-2 增量 VM | `未闭合` | 设计 + 判据 + 桩绿；产品 `未证明` |
| IS-3 节点/边 | `未闭合` | 设计 + 桩；全路径复用 `未证明` |
| IS-4 标签/相机 | `未闭合` | 设计 + 桩；真实重解数 `当前不可判定` |
| IS-5 最小终态 | `未闭合` | 设计 + 桩；native `当前不可判定` |
| IS-6 N SLO | `当前不可判定` | 未启动；V4 阈值未冻结 |
| IS-7 回归 | `未闭合` | 未启动 |
| IS-P0 | `PASS`（交付物齐全 + 桩级两跑制通过） | **不等于**增量已证明 |
| IS 子支线 | `未闭合` | — |

## 5. 未证明 / 当前不可判定（必须随报告携带）

- 产品态对象级增量、状态-only 不重建全 VM：`未证明`。
- 终止最小终态先于重树（真实链路）：`当前不可判定`（BP `TerminalView` 未到）。
- N 档位 SLO：`当前不可判定`（V4 未冻结）。
- 全链分段收益（render/commit/paint/terminal）：`未证明`（无测量）。
- 结构分片（S2/S3）、WebGL：`未启动` / 不在 IS-P1 闭合范围。
- R14：`未跑`（F34 归属）。

## 6. 下一步（不越权）

1. GN-004 独立审查本目录 P0 材料（对象模型冻结前硬触发）。
2. 人类 V4 逐项裁决（`v4_decision_materials.md §0`）。
3. V4 通过 → CP1 写面登记 → IS-P1 产品码（另批）。
