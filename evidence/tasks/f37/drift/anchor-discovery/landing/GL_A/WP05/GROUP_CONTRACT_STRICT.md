# WP-05 strict hardening（人类裁决 2026-11-16）

> 性质：对 `GROUP_CONTRACT_EXT_8STATE.md` 的严格化补丁；不改变 8 态/40 合法/16 非法的表，只收紧入口证据与名称匹配。

## 1. `transition(target, evidence)`

1. **target 精确匹配**：只接受 `STATES` 原字符串（区分大小写、无空白）。`" fresh "`、`"fresh"`、`""`、`"DRAIN"`、非字符串 → `blocked_transitions`（`table_out`），状态不变。旧 `strip().upper()` 行为**作废**，保留历史说明。
2. **所有 `QUARANTINED` 出口（`REBUILDING` / `INITIALIZING` / `DRAINING`）**：必须 `evidence` 为 Mapping 且 `authorized_by` 为非空字符串（去除首尾空白后仍非空）；缺失/空/非字符串 → blocked（`authorized_by_required`），状态不变并写审计（含 evidence）。**授权成功时**清除 `_quarantine_flag` 与 `_integrity`，并按目标置 `op_in_progress`（`REBUILDING→rebaseline`、`INITIALIZING→cold_init`、`DRAINING→drain`）；未授权时不得清任何隔离标记。
   - **落态/分类一致性前提（O-1）**：`state == classify() == target` 适用于 **armed / 正常 attach** 的 tracker。未 attach（`armed=false`）时 `classify()` 按契约优先级返回 `UNKNOWN`（`closed/无源/未 armed` 早于 `cold_init`/`rebaseline`；`drain` 例外仍为 `DRAINING`）——这是分类语义，不是状态写失败；**B-1 授权出口仍必须落态且清标记**。
3. **DEGRADED → FRESH**：必须 `evidence` 为 Mapping 且五项成立：`persistent is True`、`shards_complete is True`、`reconcile_covered is True`、`lag == 0`、`source_kind` 存在且非 watcher、`read_only` 存在且为 false、`blind_spots` 存在且为空（list/str）。**无 evidence、缺任一 key 或缺一 → blocked**（`degraded_fresh_evidence_required`），状态不变。自动 `_recompute` 必须通过 `fields` 提供证据（已含全部字段）。
4. **同态**：仅 exact target == current 为 no-op；大小写/空白变体不进 no-op，按 table_out blocked。
5. 合法迁移仍写 `transitions`，含 `authorized_by`/证据；blocked 仍写 `blocked_transitions`。

## 2. `on_repair`

- 签名 `on_repair(evidence=None, *, authorized_by=None)`；从 evidence 的 `authorized_by` 或关键字取授权。
- **前置：仅 `QUARANTINED` 可修复**。非 `QUARANTINED`（FRESH / DEGRADED / …）→ `_record_blocked(current, REBUILDING, evidence, "repair_requires_quarantined")`，**不清任何标记**、状态不变。
- **授权缺失时不得清 `_quarantine_flag/_integrity`**，直接 blocked（`authorized_by_required`）并返回当前态。
- 授权有效时**先 `transition(REBUILDING, merged)` 落态**，只有 `result == REBUILDING` 才清 `_rebaseline_required/_overflow_count/_stop_missed`（隔离标记与 `op_in_progress` 由 `transition` 负责）；**不得先清标记再选候选**，transition 被 blocked 时所有标记不变。不得直接写 `_state`。
- 兼容：旧调用 `on_repair({"authorized_by": "..."})` 保留有效（仍须 QUARANTINED）；无授权旧调用按严格规则拒绝（预期行为变更）。

## 2b. `on_draining`

- 非 `QUARANTINED`：保持旧行为——置 `op_in_progress=drain` 并 `_recompute`。
- **`QUARANTINED`**：必须走 `transition(DRAINING, evidence)`（授权出口）；无 `authorized_by` → blocked（`authorized_by_required`），且**不得先改** `_op_in_progress`；有授权则清隔离标记、`op_in_progress=drain`、`state == classify() == DRAINING`。

## 3. signal 名称

- `drain` **拒绝**：`signal("drain", ...)` 抛 `CuiError("CUI-E-100", "drain is not a lifecycle target; use DRAINING")`，不改变状态。
- `draining` → `on_draining`；`close` 仍 → `on_close`（兼容）。
- `lifecycle`/`transition` 的 `target` 走精确 `transition()`；`"drain"` → table_out blocked。

## 4. 验收

- 单元测试：target exact（空白/小写/空/未知）、QUARANTINED→REBUILDING 无授权 blocked + 有授权 REBUILDING、DEGRADED→FRESH 五项缺失/完整、drain 拒绝/draining 生效、56 表 40/16（DEGRADED→FRESH 用完整证据）。
- 1e4：10000/10000，ratio 1.0。
- f38：103 passed + 37 subtests。
- 红先证：缺 `authorized_by`、缺证据、`drain`、空白 target 四类必红；器械自检。
- 不改 storage/tree/nodes/cbor/public；不跑 1e6。

## 5. 状态（2026-11-16）

- 实现：**已落**（`cui/core/freshness.py` sha256 `505a1e8a…116525`；新增 `tests/test_cui_freshness_lifecycle.py`）。
- 单测：**PASS 46 passed**；f38：**PASS 103 passed + 37 subtests**。
- 独立核验 P2 闭合：① `DEGRADED→FRESH` 的 `source_kind`/`read_only`/`blind_spots` key 存在性已强制；② `on_repair` 增加 `QUARANTINED` 前置（`repair_requires_quarantined`）。
- **B-1 修复（GN-004 R3，严格 A）**：所有 `QUARANTINED` 出口均须 `authorized_by`；授权后清隔离标记并置目标 op；`on_draining` 从隔离态改走授权出口。
- **O-1 修复（GN-004 R4）**：`on_repair` 改为**先 transition 成功再清 stale 标记**；未 attach（armed=false）时 `integrity=corrupt` → `QUARANTINED`，授权修复后落 `REBUILDING` 且标记清除，`classify()` 按契约返回 `UNKNOWN`（非写失败）。新增 `UnarmedQuarantineTest`。
- 1e4 / 探针复跑 / 独立核验：**留待 Leaf-2 + Leaf-3 / GL-A**；WP-05 整体未闭合（GN-004 + 人类）。
- 结果摘要：`STRICT_RESULTS.md`。

## 5b. P2 与独立核验（2026-11-16 追加）

- P2-1：`DEGRADED→FRESH` 的 `source_kind`/`read_only`/`blind_spots` key 必须存在；缺 key blocked。
- P2-2：`on_repair` 仅允许 `QUARANTINED`；非本态 blocked `repair_requires_quarantined`，不清标记。
- 新单测 **29 passed**；F40 `20261116T041859Z_5344`：1e4 10000/10000、f38 103/37；独立核验 **PASS 40/40**（`verify_strict/VERIFY_STRICT.md`）。
- `can_close=false`：仍待 GN-004 + 人类 `[V]`。
