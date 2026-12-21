# C3 / G12 `run_start_seq` 桥采信 — P0 forensics

> 叶：F702 面-B 事件链支线 C3（T-bridge + 契约令牌只出提案）。
> run 目录：`test_reports/f702/c/c3/run-20261125T190013Z/`

## 1. 现状取证（可复算）

| 项 | 结论 | 证据 |
|---|---|---|
| 桥 BP-4 存在 | `_bp4_run_start_seq_record/_get/_reset/_bp4_state_seq_value/_bp4_install_run_scope_provider` 均在 `u0_http_bridge.py:5802-5863` | `p1/f40_p0/p0/case_result.json`（bp4_has_* = true）|
| 终态判定读 BP-4、不预读 `/state` | `_bp3_run_scope`（`u0_http_bridge.py:4929-4949`）用 `_bp4_run_start_seq_get`；`co_names` 含该名 | `p1/f40_p0`（terminal_scope_reads_bp4=true）；green m1 `m1_state_calls_during_observe=0` |
| 终态帧 `runId` 来源 | `runId = "rs<run_start_seq>"` 由 BP-4 派生（`_bp3_canonical_status_frame` / `_bp3_native_legacy_edge_frame`）| 代码 + `test_r15_run_scope_terminal.py` 13/13 PASS |
| `/state` 出口填充 | `_handle_native_session_state`（`7120-7127`）用 BP-4 **覆盖** view.run_start_seq + terminal.run_start_seq | 代码 |
| prompt 期捕获 | `_handle_send_prompt`（`6350-6364`）在 send **前** `fetch_session_state` → `last_event_seq` 优先/`state_seq` 回退 → 记 BP-4；失败=None 不阻断 | 代码 + `test_u0_bridge_run_start_seq.py` 6/6 PASS |
| **12/12 非 null（BP-4 路径）** | 12 会话各 prompt 一次 → `/state` 顶层与 terminal 子字典 run_start_seq 全非 null（100..111）| `p1/f40_green/green/case_result.json`：`m2_non_null=12 / m2_terminal_non_null=12 / m2_all_match_expected=true` |
| `None` 不封口 | BP-4 空 + 核无值 → `/state.run_start_seq=null`（非 0）；tracker 不按 session 封口（busy 放行）| `p1/f40_green`：`m3_run_start_seq=null / m3_no_session_seal=true` |

## 2. 核侧 `run_start_seq` 生产（只读核验）

- `SessionState.run_start_seq`（`session/execution.py:237`）在 `_reopen_run_locked`（`:657`）设为 `max(0, sess.seq)`——新 prompt 开新 run 时写。
- `SessionState.frame()/creation_frame()/list_row()`（`:274/:292/:311`）additive 暴露 `run_start_seq`。
- `SessionRouter` 的 `SessionMeta.frame()`（`session/router.py:143-178`）亦暴露；`router.state()`（`:1054-1068`）返回该 frame → 核 `/state` body **含** `run_start_seq`。
- durable 终态事件 `data` **不含** `run_start_seq`（`event/store.py:704-715` 只含 session_id/reason/terminal_seq/fencing_token/…）。
- prompt 响应 `send_prompt` 返回 `{"id": session_id}`（204），**不含** `run_start_seq`。

## 3. 决定性发现：adapter 白名单拒绝 `run_start_seq`

`u0_kernel_adapter._tx_validate_state_view`（`:4230-4236`）对 view 做**严格**键核对：
`unknown = set(view) - set(_TERMINAL_STATE_VIEW_KEYS)` → 未知键即 `TX_UNAVAILABLE`。
而 `_TERMINAL_STATE_VIEW_KEYS`（`:3284-3303`）与 `_TERMINAL_VIEW_KEYS`（`:3304-3327`）**均不含 `run_start_seq`**。

实证（`p0/probe_state_runstart.py` 运行输出）：
```
has_run_start_seq_in_STATE_VIEW_KEYS = false
has_run_start_seq_in_TERMINAL_VIEW_KEYS = false
with_run_start_seq: ok=false, TerminationError: TX_UNAVAILABLE: /state 契约不变量违反: ["未知键: ['run_start_seq']"]
without_run_start_seq: ok=true, run_start_seq=null
```

⇒ **桥无法从核原生 `/state` 采信 `run_start_seq`**：`fetch_session_state` 会因未知键直接 503。
采信要成立，前提是 **T-adapter** 把 `run_start_seq` 加进 `_TERMINAL_STATE_VIEW_KEYS` + `_TERMINAL_VIEW_KEYS` 并加类型校验（int|null, ≥0）——`u0_kernel_adapter.py` 属 T-adapter（A2/C1 写面），**不在 C3 的 T-bridge 写面内**。

RED 复现（`p1/f40_red`）：kernel `/state` 带 `run_start_seq=5` → 桥 `/api/session/:id/state` 返回 **503**（`TX_UNAVAILABLE: 未知键`），断言「采信到 5」→ AssertionError（缺陷复现，`all_red` 成立）。

## 4. 结论（P0）

- 采信-等价（BP-4 派生自核 `last_event_seq`）在当前管线**已工作**：12/12 非 null、终态无 `/state` 预读、None 不封口。
- **字面「采信核返回的 `run_start_seq`」被 adapter 白名单阻断**（跨写面：T-adapter）。
