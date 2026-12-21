# C-1 锁定：`idle_confirm` 不得作 native confirmed 依据（Q3=B）

> **裁决**：Q3 = **B** —— V3 前锁定 C-1。
> **语义**：核 `session.terminal` 是唯一终止真相；**`idle` / `idle_confirm` / `busy=false` / 客户端计时永不构成 confirmed 依据**。
> **执行点**：`validate_contract.native_confirm_evidence_errors(record, source)`（规范性校验器，非测试私有）。

## 一、规则（对 BP / UI / INT 的硬约束）

| 输入 | 允许 | 结果 |
|---|---|---|
| `source="kernel"` 且 `evidence` 含 `kernel_terminal`（带 `terminal_event_id`/`terminal_id`） | ✅ | 允许 `confirmedAt` 非空 |
| `source="kernel"` 但 `evidence` 只有 `idle_confirm` / `cancel_reason` / `action_receipt`（无核 terminal 引用） | ❌ | `C1_IDLE_CONFIRM_FORBIDDEN` |
| `source="bridge_compat"` 且 `confirmedAt` 非空（或 `confirmed=true`） | ❌ | `C1_COMPAT_CONFIRMED_FORBIDDEN` |
| `source` 未知 | ❌ | `C1_UNKNOWN_SOURCE` |

## 二、为什么这是"锁"而不是"建议"

1. 代码级执行点：`validate_contract.py` 的 `native_confirm_evidence_errors`（BP/IS/INT 消费前必调，见 `consumer_matrix.md §四 纪律 0`）。
2. 回归用例：`fixtures/c1/{native_idle_confirm, native_kernel_event, compat_confirmed}.json` + 测试 `R14`（RED，期望 `AssertionError`）/ `G20`（GREEN）。
3. 证据：`test_reports/f701a/tx/contract/evidence/TX1-V2-CONFORMANCE-03/**`。

## 三、与 f39 既有记录的接口

- f39 `TerminalRecord.evidence.kind` 允许 `idle_confirm`（历史形态）；**native 路径必须停止使用它作为唯一证据**。
- 过渡期允许：compat-only 路径保留 `idle_confirm`，但必须 `source=bridge_compat`、`confirmed=false`、`confirmedAt=null`。
- 违反即 L-2 乐观终止（主 spec §15.3）→ INT 对账 FAIL。

## 四、残余

- 本锁是**契约/校验层**，不替代运行期实现：BP 若自行写一个 `source="kernel"` 且伪造 evidence，校验器无法区分"真核 terminal"与"伪造引用"——需 INT 用核侧 `terminal_event_id` 反查（第二证据源）。
- `blackbox` 的 idle 阈值（`T_idle_ms`）与 `subagent_state.nodeActivity=terminal` 亦属"可能被误读为终止"的旁路 → 已登记为 V3 待核项（见 `alignment_existing_termination_contracts.md` M2/M3）。
