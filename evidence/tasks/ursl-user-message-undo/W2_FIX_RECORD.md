# W2 桥叶修复记录（D1 / D2 / D5）

> 角色：**W2 桥叶（续接）**；依 `test_reports/ursl-user-message-undo/VERIFICATION.md` 的三个桥侧缺陷修复并复跑。
> 写边界：`modules/模块0_核适配层/**`（桥 + 测试）与本 `test_reports/ursl-user-message-undo/`；未改内核/cherry/public/.eureka/四锚/current-note/根 AGENTS；未重启共享核/桥、未起 dev、未 git。
> 纪律召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）已召回；本叶未向下委派，无需传递召回块。
> 时间：2026-12-10（会话）。

---

## 一、修改落点（file:line）

`modules/模块0_核适配层/u0_http_bridge.py`

| 缺陷 | 落点 | 修改 |
|---|---|---|
| **D1** | `_handle_session_rewind` 收据构造 `:8419-8430`, `:8448` | `target.root` / `new_ref.root` 由空串改为非空稳定串 `str(sid)`（`target_root`）；保持 `target.seq=before_seq`、`target.coverage="complete"`。 |
| **D2** | `:8399-8435` | 新增顶层 `"coverage":"complete"`；artifact 腿 `skipped`/`blocked` 时顶层 `skipped` 追加 `{"path":"artifact","reason":<reason>,"leg":"artifact"}`，`residuals` 追加 `{"kind":"OBS","disposition":"IN_SCOPE_UNRESOLVED","ref":"artifact","description":"CUI artifact leg <status>:<reason>","compensable":false,"proposed_compensation":null}`。`conflict/out_of_scope/undecidable` 维持数组；`verdict` 仍 `partial`（不假 complete）。 |
| **D2 helper** | `:6923-6934` | 新增 `_rewind_artifact_reason`（从 `legs.artifact.skipped[].reason` 取可读原因，退回 status）。 |
| **D5** | `_handle_rewind_kernel_error` `:8494`, `:8547-8553` | 新增 `kernel_status == 400` 分支 → 桥 400 `{"error":{"code":"EUREKA_BAD_REQUEST","message":<内核 message>}}`，不产 receipt。 |
| **D5 helper** | `:6936-6953` | 新增 `_rewind_error_message`（从异常文本提取内核 `error.message`，失败退回文本截断）。 |

**行为不变（D4 要求）**：409 BUSY → 200 `eureka.undo.blocked/1`(reason `write_locked`)；409 FORBIDDEN → `no_action_target`；404（含 `EUREKA_*` 码）→ `no_previous_turn`；404 无内核码/网络/旧端点 → 503 `rewind_executor_unavailable`；其余 → 500。

`modules/模块0_核适配层/test_u0_bridge_rewind.py`：新增/调整断言（见 §三）。

---

## 二、判定与残余

| 项 | 状态 | 说明 |
|---|---|---|
| **D1 target.root 空串** | **已修复** | `target.root == str(sid)`（如 `ses_rw`），非空；`new_ref.root` 同步非空。渲染层 `asString` 不再判 null。 |
| **D2 收据可见性/覆盖** | **已修复** | 顶层 `coverage` 存在；artifact skipped/blocked 时顶层 `skipped` + `residuals` 可见；`verdict` 仍 `partial`。 |
| **D5 内核 400 落 500** | **已修复** | 内核 400 → 桥 400 `EUREKA_BAD_REQUEST`（取内核 message），不产 receipt。 |
| **D3 aep_lease 不清理** | **残余（不在本修复面）** | 归 W1/人类裁决；本叶未改内核。 |
| **D4 DOM e2e（刷新后消失）** | **残余（不在本修复面）** | 归 W3/W4 UI 形态验证。 |

> 本记录**不宣称整体闭合**；U5 是否转 PASS 由 W4/主线程按更宽证据裁定（本叶仅闭合三个桥侧缺陷）。

---

## 三、复跑（命令 / 结果）

| # | 命令 | 结果 |
|---|---|---|
| F1 | `python -m pytest modules\模块0_核适配层\test_u0_bridge_rewind.py -q` | **12 passed** |
| F2 | `python -m pytest modules\模块0_核适配层\test_u0_blackbox.py modules\模块0_核适配层\test_u0_gb2_endpoints.py -q` | **45 passed**（17 + 28） |

新增/调整断言：
- complete 收据：`target.root` 非空（== `ses_rw`）、顶层 `coverage=="complete"`、`new_ref.root` 非空、artifact=ok 时顶层 `skipped/residuals` 为空。
- blocked/skipped 收据：`verdict=="partial"`、顶层 `skipped[0].path=="artifact"`、`residuals[0].kind=="OBS"/ref=="artifact"`、reason 正确（`no_safe_checkpoint` / `ursl_executor_unavailable` / `artifact_leg_unresolved`）。
- D5：内核 400 → 桥 400、`error.code=="EUREKA_BAD_REQUEST"`、message 携带内核文案、无 `v`（不产 receipt）。
- 反事实保留：`_rewind_verdict(True,"skipped"/"blocked") != "complete"`。

---

## 四、未闭合 / 风险

- 收据 `target.coverage` 仍固定 `"complete"`（描述会话截断目标），artifact 诚实性由 `verdict`/`legs`/`residuals` 表达；若后续要求 `target.coverage` 随 verdict 降级，需另议（属消费/契约口径）。
- D5 采「400 直回」而非「200 blocked no_action_target」（二者择一，测试与实现一致）。
- D3/D4 如实保留为残余。
- 通道 B（MDLT）仍未执行（无 recipe），非本修复面。
