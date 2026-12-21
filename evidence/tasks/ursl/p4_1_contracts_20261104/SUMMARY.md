# URSL P4.1 契约模板 · 证据摘要（2026-11-05）

> 叶：P4.1「契约模板」（URSL W1-P4a）。写边界：`.trae/specs/ursl-undo-semantics/contract/**` + 本证据目录 + URSL 锚点 + rules-6 变更档。**未写 `public/`、未改产品码、未起 dev、未碰共享核/桥、未 git。**
> **计数口径（2026-11-05 回修）**：本文件中的 11/11、20/20、22/22、44/44 等均为**历史快照**；**当前基线 = `test_reports/ursl/p2b_20261105/validate_result.json` 的 positive 25 / negative 45**，跨文档统一引用该基线。

## 一、产物

| # | 产物 | 路径 |
|---|---|---|
| 1 | UndoIntent schema | `.trae/specs/ursl-undo-semantics/contract/undo_intent.schema.json` |
| 2 | UndoPlan schema | `.trae/specs/ursl-undo-semantics/contract/undo_plan.schema.json` |
| 3 | UndoReceipt schema | `.trae/specs/ursl-undo-semantics/contract/undo_receipt.schema.json` |
| 4 | RestoreIntent schema | `.trae/specs/ursl-undo-semantics/contract/restore_intent.schema.json` |
| 5 | RestoreReceipt schema | `.trae/specs/ursl-undo-semantics/contract/restore_receipt.schema.json` |
| 6 | Residual schema | `.trae/specs/ursl-undo-semantics/contract/residual.schema.json` |
| 7 | 校验工具 | `.trae/specs/ursl-undo-semantics/contract/validate_contracts.py` |
| 8 | 正/反样例 | `.trae/specs/ursl-undo-semantics/contract/fixtures/**`（36 个） |
| 9 | public 落位计划（未执行） | `.trae/specs/ursl-undo-semantics/contract/PUBLIC_LANDING_PLAN.md` |

## 二、校验命令

```powershell
python "D:\eureka_agent\.trae\specs\ursl-undo-semantics\contract\validate_contracts.py" `
  --json-out "D:\eureka_agent\test_reports\ursl\p4_1_contracts_20261104\validate_result.json"
```

## 三、校验结果

| 层 | 结果 |
|---|---|
| schema meta（draft-07 / `$id` / title / `additionalProperties:false` / `@version 1.0.0` / `v` 常量 / 枚举分列 / verdict 三值 / complete 条件） | **PASS（0 errors）** |
| 正样例（`*.valid*.json`） | **11/11 passed** |
| 反样例（`*.invalid*.json`） | **25/25 rejected** |
| 红先证（反事实拒绝 + 器械自检） | **PASS**：counterfactual=25，harness_can_red=True |
| **总体** | **PASS** |

证据文件：

- `validate_result.json`：完整报告（含每个 fixture 的错误路径/消息）。
- `red_first.json`：红先证明细（25 个反事实拒绝 + 1 个 harness self-check）。
- `commands.txt`：复算命令。

## 四、红先证要点

反事实拒绝覆盖的关键不变量（每条均期望被拒绝）：

1. `policy.mode=restore` / `kind=disaster`（DR 与 undo 混同）。
2. `scope.kind=selection` 但 `paths=[]`。
3. `scope.kind=checkpoint` 但 `ref` 为字符串。
4. `actor=agent` + `allow_partial=true`（agent 代人类接受 partial）。
5. `out_of_scope` 元素 `disposition=IN_SCOPE_UNRESOLVED`（两字段混列）。
6. `residuals` 元素 `disposition=OUT_OF_SCOPE`（两字段混列）。
7. `verdict=complete` 但 `skipped` 非空 / 某腿 `status=partial` / `confirmation=pending`（假 complete）。
8. `verdict=undecidable` 但 `target.coverage=complete` 且 `undecidable=[]`（无证据的 undecidable）。
9. `status=noop` 但 `original_receipt_id=null`。
10. `AUDIT` 进入 `IN_SCOPE_UNRESOLVED`；`compensable=false` 携带对象；`compensable=true` 携带 null。
11. `RestoreIntent` 带 `mode`；`RestoreReceipt` 带 `verdict`/`out_of_scope`；`status` 越界。
12. 未知字段（`additionalProperties:false`）。

器械自检：把已知合法 payload 对「故意破坏的 schema」求值，期望 `ValidationError`；实际得到拒绝，证明校验器不是恒真。

## 五、三值状态

| 项 | 三值 | 说明 |
|---|---|---|
| P4.1 模板 + 校验 | **已完成（执行态）** | 6 模板 + 工具 + 36 fixtures + 证据在盘；本文件不自报 task_id |
| U2 语义契约冻结 | **未闭合** | P4.1 只完成结构模板；U2 还依赖 P1b-1（control 契约）与 P4.3（传输） |
| public 暴露 | **未触发** | V-URSL-2 未批准；`public/` 逐字节未变 |
| U1–U12 | **未闭合** | 本叶不改变 P0 三值口径 |

## 六、未含 / 后续

1. **`BlockedOutcome` schema 未在本批 6 模板内**（`eureka.undo.blocked/1` 仍只有 spec §4.7 定义）；若 V-URSL-2 前需 public 落位，应追加批补齐，或人类明确本批不落。
2. **V-URSL-2** public 暴露：见 `PUBLIC_LANDING_PLAN.md`；本叶未执行。
3. **V-URSL-3** 跨模块传输：未裁；与本批结构模板无冲突。
4. 消费者投影（TS 类型/编译器 DTO）由 P2a-1/P2b/P2c 接线，本叶不做。

## 七、边界合规

- 只写：`contract/**`、`test_reports/ursl/p4_1_contracts_20261104/**`、URSL 锚点（checklist/note/tasks）、`.trae/documents/20261105_模块0_URSL契约模板P4.1.md`。
- 未写：`public/**`、模块3/模块14/cherry、F28/F38 既有锚点、`current-note.md`、S5 四锚。
- 未做：起 dev、碰共享核 4096 / 桥 8770、git。

---

## 八、P4.1 契约扩展（append-only，2026-11-05）

> 叶：P4.1 契约扩展。本节追加于首版之上；首版 6 模板记录保留。**本批仍不写 `public/`、不改产品代码。** 本叶不自报 `task_id`。

### 8.1 新增 / 修改

| # | 产物 | 路径 |
|---|---|---|
| 1 | BlockedOutcome schema（新增） | `.trae/specs/ursl-undo-semantics/contract/blocked_outcome.schema.json` |
| 2 | RecoveryIntent schema（新增） | `.../recovery_intent.schema.json` |
| 3 | RecoveryReceipt schema（新增） | `.../recovery_receipt.schema.json` |
| 4 | retention tier schema（新增） | `.../retention.schema.json` |
| 5 | UndoIntent 增 `policy.priority` | `.../undo_intent.schema.json` |
| 6 | validator 扩展（10 schema） | `.../validate_contracts.py` |
| 7 | 新 fixtures（29：9 正 / 20 反） | `.../fixtures/**` |
| 8 | DTO↔schema 对齐证明 | `alignment_check.py` / `alignment_check.json` / `alignment_table.md` |
| 9 | public 落位计划（10 模板；条件） | `.../PUBLIC_LANDING_PLAN.md` |

### 8.2 校验结果

| 层 | 结果 |
|---|---|
| schema meta（10 schema；draft-07 / `$id` / title / `additionalProperties:false` / `@version 1.0.0` / `v` 常量 / 枚举分列） | **PASS（0 errors）** |
| 正样例 | **22/22 passed**（T2 回修补入 2 个 cancelled 收据样例） |
| 反样例 | **44/44 rejected**（`write_locked` 转为合法；非法 reason 改用真实不存在的值） |
| 红先证 | **PASS（counterfactual=44，harness_can_red=True）** |
| DTO 对齐（`alignment_check.py`） | **PASS**（4 DTO + 3 retention tier + 顶层 priority 被拒） |
| P2a 6-schema 投影回归 | **2 passed / 2 skipped** |
| **总体** | **PASS** |

### 8.3 关键反事实（新增）

1. `BlockedOutcome.reason=write_locked` → **接受**（T2 回修：DTO `BlockedReason` 已含该值）；真正非法的 `not_a_real_blocked_reason` → 拒绝。
2. `BlockedOutcome` 携带 `verdict` → 拒绝（不得混入 receipt）。
3. `RecoveryReceipt` 携带 `out_of_scope` / `legs` → 拒绝（类型分离）。
4. `RecoveryReceipt.verdict=blocked` → 拒绝（只允许三值）。
5. `RecoveryReceipt.verdict=complete` 且 `skipped` 非空 → 拒绝（假 complete）。
6. `RecoveryIntent.mode=restore` → 拒绝（无 mode）。
7. `RecoveryIntent.target=latest` / `authority=system` / `reason=manual` → 拒绝。
8. `retention.keep_class=frozen` / `tier=fork_tiny` / tombstone 缺 `receipt_id` → 拒绝。
9. `undo_intent.policy.priority=urgent` → 拒绝。
10. `undo_receipt` 携带 `superseded_by_recovery` / `reason` → 拒绝（DTO 无这些字段）；`cancelled` / `preempted` / `coverage` 为 T2 回修补入的合法取消字段。

### 8.4 三值

| 项 | 三值 | 说明 |
|---|---|---|
| P4.1 扩展模板 + 校验 | **已完成（执行态）** | 10 模板 + 工具 + 66 fixtures + 证据在盘；待上级验收 |
| U2 语义契约冻结 | **未闭合** | 仍依赖 P1b-1 / P4.3 |
| public 暴露 | **未触发** | V-URSL-2 未批准；`public/` 逐字节未变 |
| U1–U12 | **未闭合** | 本叶不改变 P0 口径 |

### 8.5 缺口 / 后续

A-GAP-1..6 见 `alignment_table.md §三`；public 落位条件见 `alignment_table.md §四` 与 `PUBLIC_LANDING_PLAN.md`。**本批待上级/GN-004 复核；不得宣称 P4.1 整体闭合。**

### 8.6 T2 阻断回修（append-only，2026-11-05）

- `write_locked` 入 validator（DTO 已含），invalid reason fixture 改为真实非法值；schema meta 0 errors、正 22/22、反 44/44。
- `undo_receipt` / `recovery_receipt` 增合法取消字段 `cancelled` / `preempted`（undo 另含执行层 `coverage`）；complete 条件要求 `cancelled=false`。
- `restore_receipt` 增生产输出实际存在的 `skipped`。
- `undo_intent.policy.priority` 已由编译器写入 execution envelope（A-GAP-1 关闭）。
- 证据：`test_reports/ursl/t2_repair_20261104/**`。
