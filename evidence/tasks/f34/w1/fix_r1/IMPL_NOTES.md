# f34 守卫三项修复 · 实现说明（IMPL_NOTES）

- 变更档：`.trae/documents/20261103_模块0_f34_守卫三项修复.md`
- 代码面：`modules/模块0_核适配层/f34_eureka_guard.py`（f34-D `f34_hang_guard.py` 无对应注入路径，未改）
- 测试面：`modules/模块0_核适配层/test_f34_eureka_guard.py`
- 证据面：本目录

## ① 禁止 fallback 注入父/根裸 user message —— 已修

**改动**：

| 位置 | 机制 |
|---|---|
| `f34_eureka_guard.py:1093` `_post_terminate` | 子会话未确认父 task part 时，只调用 `_emit_parent_projection_event(...)`；不再有任何 prompt 调用 |
| `f34_eureka_guard.py:876` `_emit_parent_projection_event` | 落 `parent_notification_skipped`：`via=structured_terminal_projection`、`attempted=false`、`delivered=false`、`userMessagesAdded=0`、`parentInterrupted=false`、`parentProjection.mode=structured_terminal_projection` |
| `f34_eureka_guard.py:483` `MainActionClient.terminate` | 仅保留 terminate；`send_parent_message` 方法已删除 |
| 已删除 | `_notify_parent_fallback`、`_parent_fallback_text`、`PARENT_FALLBACK_TAIL`、`_fallback_done` |
| `f34_eureka_guard.py:96-99` | `FALLBACK_RETIRED_CONDITION = "M2/M3_landed_and_parent_prompt_fallback_removed"`（供判据/证据引用） |

**结果**：父/根 user message 增量 = 0（含 synthetic）；`bridge.send_prompt` 仅剩 root
repacing（H4=A 允许的 root 自身 continuation），无 child→parent 调用点。

## ② 守卫终止归因改 `guard / failed / arbitrated` —— 守卫投影已修；真实核 record 需闸门

**已在 `modules/模块0` 内实现**：

| 位置 | 机制 |
|---|---|
| `f34_eureka_guard.py:102` | 冻结常量 `GUARD_TERMINAL_ACTOR="guard"` / `GUARD_TERMINAL_STATE="failed"` / `GUARD_TERMINAL_CAUSES=("timeout","arbitrated")` |
| `f34_eureka_guard.py:782` `_guard_terminal_projection` | 以核 record（或 7 字段投影）的 `frameId/targetSessionId/parentSessionId/confirmedAt` 为锚，输出 `actor=guard / state=failed / cause=arbitrated`；无 `frameId` 锚点返回 `None`（不伪造） |
| `f34_eureka_guard.py:831` `_construct_cancel_reason` | `cancelReason.terminal` = 守卫投影；并列 `terminalAttribution={guard, record, mismatch}`，核归因原样保留 |
| `f34_eureka_guard.py:603` `emit` | 终止事件若携带 human 归因 terminal，事件面改投守卫投影（核 record 本体不动）；`arbitration.result.terminal` 可求值（T2-4） |
| `f34_eureka_guard.py:1199` 附近 | `terminate_session` 成功路径把守卫投影写入 `result.terminal`；`result.record` 保持核 record 原样 |

**与核 record 的关系（不伪造）**：

- 守卫**不生成、不改写** `TerminalRecord`；`result.record` / 事件 `record` 始终是主进程原样返回的 15 字段 record。
- `terminal` 是守卫**投影**（7 字段，从 record 锚点派生）；`terminalAttribution.record` 保留核真实归因，`mismatch=true` 显式暴露差异。
- 实机核 record 仍会是 `human/cancelled/human_terminated`（Cherry 既有终止链的产物）。

**闸门（需人类授权；本轮未改）**：

- 精确路径：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
  - `buildHumanTerminalRecord` L5501-5544（硬编码 `actor:'human'/state:'cancelled'/cause:'human_terminated'`）
  - `terminateClusterNode` L5618-5751；`terminalContext` L5675-5684（硬编码 human）
- 可选配套：`cherry-studio-v1.9/src/main/services/agents/services/F34EMainActionServer.ts`
  L61-73 / L231-253 / L346-366（`/terminate` 入参未携带 guard terminal 上下文）。
- 授权需求：人类显式授权修改上述 cherry 文件（§4.2.1 未列名），或在 `terminateClusterNode`
  增加可选 `terminalContext`/`actor` 入参并由 F34-E 传入 `guard/failed/arbitrated`。
- **核侧不需要改**：`opencode/packages/schema/src/cancel-reason.ts:66-71` 已支持
  `guard → failed + (timeout|arbitrated)`；cherry 的 abort body 也已有
  `toAbortTerminal` / `tryKernelSessionInterruptOnce` 透传链（L4642-4676），只需主进程
  在守卫路径上不再硬编码 human。
- 备选（无需改码）：人类裁决「守卫复用 human 动作链」为契约例外；则保留现状，仅在
  文档/UI 标注真实 record 归因。

## ③ timeout 竞态 —— 已修

| 位置 | 机制 |
|---|---|
| `f34_eureka_guard.py:1157` | 每次 `terminate_session` 生成稳定 `idempotencyKey = f34e:<session>:<uuid>` |
| `f34_eureka_guard.py:483` | `MainActionClient.terminate` 支持 `idempotency_key`，载荷新增 `idempotencyKey`（M13 1.1.0 既有可选键，向后兼容） |
| `f34_eureka_guard.py:1139-1164` | 首次返回 `cause=timeout` 时，用**同一 key** 重取一次主进程幂等缓存；成功 ⇒ `main_action_reconciled` + 判成功，**不回落核直连、不发父消息**；仍失败 ⇒ 才回落核直连（仍不发父消息） |

**为什么可行**：`terminateClusterNode` 以 `idempotencyKey` 缓存 promise
（`EurekaAgentService.ts:5631-5760`），首次已执行后重取直接得到同一 `record`；
无需新增 cherry 端点，也无需改核。

## 测试面改动（不削弱期望）

| 旧用例 | 新用例 | 说明 |
|---|---|---|
| `test_parent_notification_failure_falls_back_to_bridge_prompt` | `test_parent_notification_failure_emits_structured_projection_only`（L1152） | 由「fallback 成功」改为「零 prompt + 结构化投影」，判据更严 |
| `test_parent_notification_fallback_failure_is_not_faked` | `test_parent_projection_never_uses_bridge_even_when_bridge_fails`（L1234） | 桥失败也不再尝试 prompt |
| `test_record_absent_fallback_marks_parent_state_unknown` | `test_record_absent_emits_projection_without_prompt`（L1933） | 无 record 仍零 prompt |
| `test_main_action_parent_message_preferred_over_bridge` / `..._failure_falls_back_to_bridge` | `test_kernel_fallback_emits_projection_not_parent_prompt`（L2361） | 核直连后也零 parent message |
| — | `test_main_action_timeout_reconciles_record_without_parent_prompt`（L2443） | ③ 新增：超时 + record ⇒ 不回落、零父消息 |
| `test_terminal_projection_retires_parent_prompt_fallback`（L1733） | 增强断言 | 守卫归因 `guard/failed/arbitrated`；核 record 归因原样；mismatch=true |
| `test_main_action_timeout_falls_back_to_kernel`（L2306） | 仅更新调用数 | 重取仍超时才回落；主行动调用 1→2（首调+同 key 重取），语义未放宽 |

## f34-D / 其他

- `f34_hang_guard.py`：grep 无 `send_prompt` / `send_parent_message` / parent prompt
  路径；其 `terminate_session` 只投 cancelReason 到事件/task part。本轮未改（SHA256 不变）。
- 未改：`opencode/**`、`public/**`、`.eureka/**`、`AGENTS.md`、f27/f36 锚点、cherry 任何文件。
