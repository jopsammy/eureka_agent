# URSL P4.1 契约扩展 · schema ↔ P0 DTO 对齐表（2026-11-05）

> 叶：P4.1 契约扩展（不写 `public/`、不改产品代码）。结构真相源 = `modules/模块3_控制面闸门/undo_semantics/dto.py`（P0 修复后）+ `cui/api.py`（P0-4 单编译器）+ `cui/core/retention.py`。所有新 schema 均 `additionalProperties:false`。
> 证据：`validate_result.json` / `red_first.json` / `alignment_check.json` / `self_check.json`。

## 一、新增 schema

| schema | 版本常量 | DTO 来源 | 关键枚举 |
|---|---|---|---|
| `blocked_outcome.schema.json` | `eureka.undo.blocked/1` | `BlockedOutcome` + `BlockedReason` | reason = 15 项（含 `recovery_in_progress` / `write_locked` / `control_version_unsupported` / `no_safe_checkpoint` / `cross_branch_requires_branch`） |
| `recovery_intent.schema.json` | `eureka.recovery.intent/1` | `RecoveryIntent` + `RECOVERY_*` | reason = health/invariant/incident/operator；authority = guard/operator/agent/human；actor = human/agent/system；target = last_safe \| {seq,root} |
| `recovery_receipt.schema.json` | `eureka.recovery.receipt/1` | `RecoveryReceipt` + `apply_recovery_result` | coverage/verdict = complete/partial/undecidable；status = applied/noop/failed |
| `retention.schema.json` | 无 DTO `v`（机制策略投影） | `classify_git_retention` + doc §9.1 | tier = linear/fork_small/fork_medium/fork_large；keep_class = linear/cold/cold_manifest/drop |

## 二、逐字段对齐（修正项）

### 2.1 `undo_intent.schema.json`

| DTO 字段 | schema 位置 | 对齐 |
|---|---|---|
| `v/request_id/actor/session_id/kind/scope/policy` | 同名 | ✅ |
| `policy.version/mode/allow_partial/confirmation/max_latency_ms` | 同名 | ✅ |
| P0 执行层 `priority: normal\|preempt` | **`policy.priority`**（optional，default `normal`） | ✅ 已接线（T2 回修：compiler 读取并写入 execution envelope；F38 从 envelope 读取） |

**A-GAP-1（已关闭，2026-11-05 T2 回修）**：P0 DTO `UndoIntent` 顶层只有 7 个字段，`from_mapping` 对未知顶层字段抛 `ValueError`；`policy` 是开放映射。若把 `priority` 放顶层，schema 会接受 DTO 明确拒绝的载荷 → 契约漂移。放 `policy.priority` 保持逐字段对齐，并被 `alignment_check.py` 的「top-level priority rejected」反事实验证。T2 回修后 compiler 读取 `policy.priority` 并写入 `UndoPlan.to_execution_request()["priority"]`；F38 `_plan_and_meta` 读取 envelope 的 priority，CLI `--priority` 为空时使用 envelope 值。

### 2.2 `undo_receipt.schema.json`

| 任务要求 | DTO 事实 | 处置 |
|---|---|---|
| `preempted` | `UndoReceipt` **无**（T2 回修前）；仅 F38 `ExecutionResult["preempted"]` | **T2 回修已加入**（bool，默认 false）；不是 `superseded_by_recovery` 的同义字段 |
| `cancelled` / `coverage` | T2 回修前无 | **T2 回修已加入**（取消诚实度 + 执行层覆盖度；`coverage` 可 null） |
| `superseded_by_recovery` | 全仓 **不存在**（DTO/执行结果均无） | **未加**；负样例证明拒绝 |
| `verdict`/`residuals`/`out_of_scope` 三值双列不变 | DTO 已有 | ✅ 原样保留 |

### 2.3 `blocked_outcome.schema.json`

| 任务要求 reason | DTO `BlockedReason` | 处置 |
|---|---|---|
| `recovery_in_progress` | ✅ | 纳入 |
| `control_version_unsupported` | ✅ | 纳入 |
| `no_safe_checkpoint` | ✅ | 纳入 |
| `cross_branch_requires_branch` | ✅ | 纳入 |
| `write_locked` | ✅ T2 回修后已在 DTO `BlockedReason`（2026-11-05 单写锁批次） | **纳入**（`blocked_outcome.valid.*`/schema enum；invalid fixture 改用真实非法 reason） |

`BlockedOutcome` 与 receipt 分离：schema 无 `verdict/applied/legs/residuals/out_of_scope/cognitive/...`；`blocked_outcome.invalid.receipt_fields.json` 证明混入即拒绝。

### 2.4 `recovery_intent.schema.json`

| DTO 字段 | schema | 对齐 |
|---|---|---|
| `v/request_id/actor/session_id/reason/authority/target/quarantine/policy` | 同名 | ✅ |
| `target = "last_safe" \| {seq,root}` | `oneOf[const, CheckpointRef]` | ✅ |
| `policy.version/allow_partial/rto_target_ms` | 同名（`additionalProperties:false`） | ✅（仅钉编译器实际读取键） |
| 无 `mode`/`kind` | 负样例拒绝 | ✅ |

### 2.5 `recovery_receipt.schema.json`

| DTO 字段 | schema | 对齐 |
|---|---|---|
| `v/receipt_id/request_id/request_intent_key/recovery_key/session_id` | 同名 | ✅ |
| `target{seq,root,coverage}` | 同名 | ✅（`target.reason` 属 plan，不入 receipt） |
| `applied/conflict/skipped` | 同名 | ✅ |
| `coverage/verdict/status/ts` | 同名 | ✅ |
| `quarantine{applied,branch_id,checkpoints}` | 同名（closed） | ✅ |
| `rto_ms` / `sa` | `["integer","null"]` / `["number","null"]` | ✅ |
| 任务要求「事件保真」 | DTO **无字段** | ⚠ A-GAP-2（不发明；待 P2a 追加） |
| 任务要求「affected」 | DTO 用 `applied`/`conflict`/`skipped` 承载 | ✅（不新增同义字段） |
| 不得混 verdict 语义 | 类型分离：无 `out_of_scope/residuals/legs/cognitive/redo_ref/...` | ✅ 负样例证明 |

### 2.6 `retention.schema.json`

| 任务要求 | 事实 | 处置 |
|---|---|---|
| tier = linear/fork_small/fork_medium/fork_large | doc §9.1 语义分级 | schema `tier`（optional） |
| keep_class = cold/cold_manifest/drop（+linear） | `classify_git_retention` 实际输出 | schema `keep_class`（required） |
| receipt/open branch 永不 drop | 机制规则（`_is_pinned`） | 作为 `$comment` 规则，不新增字段 |

**A-GAP-3**：`classify_git_retention` 只产 `keep_class` 与 `fork_root`，不产 `tier`；schema 将 `tier` 设为 optional，避免与现输出漂移。若要把 `tier` 作为一等字段输出，归 F38/P2a 适配层。

## 三、仍未对齐 / 需后续

| # | 项 | 性质 | 归属 |
|---|---|---|---|
| A-GAP-1 | `priority` 语义位置（policy）≠ 执行位置（CUI 参数） | **已关闭（T2 回修）** | compiler → envelope → F38 / CLI |
| A-GAP-2 | `event_fidelity` 无 DTO 字段 | 覆盖缺口 | P2a 追加 DTO 后再 MINOR |
| A-GAP-3 | `tier` 由适配层派生，非 retention 现输出字段 | 投影 | F38/P2a |
| A-GAP-4 | `write_locked` reason 不存在 | **已关闭（T2 回修：DTO 已含）** | validator/schema 同步 |
| A-GAP-5 | `preempted` 只在 ExecutionResult，不在 receipt | **已关闭（T2 回修：receipt 增 `preempted`/`cancelled`）** | 保持执行/收据同源 |
| A-GAP-6 | `superseded_by_recovery` 全仓不存在 | 未定义 | 若需，先落 spec/DTO |

## 四、V-URSL-2 仍需的项（public 落位）

1. 人类批准 V-URSL-2 + s0601 + Geass（`public/schema/undo/**` 新增，非覆盖）。
2. 落位前确认 `public/schema/undo/CHANGELOG.md` 与版本号（schema `1.0.0`；DTO `/1`）。
3. `BlockedOutcome` / `RecoveryIntent` / `RecoveryReceipt` / `Retention` 是否全部进 public，或只进 undo 核心（人类裁）。
4. `retention.schema.json` 无 DTO `v`，public 落位时须明确其「策略投影」定位（不建议作为跨进程契约首版）。
5. A-GAP-1/A-GAP-2/A-GAP-3 是否在 public 落位前由 P2a 补齐（推荐先补 DTO 再接 public）。
