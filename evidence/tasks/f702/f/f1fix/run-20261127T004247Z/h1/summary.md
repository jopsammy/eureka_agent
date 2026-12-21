# H1 · assistant 文本投递修复（终版 · lead 复核后）

- run: 20261127T004247Z
- 产品改动：**仅一处** —— `modules/模块0_核适配层/u0_http_bridge.py:5951` `_resolve_run_start_seq`
  取 kernel / BP-4 的 **monotonic max**（任一 None 取另一个；都 None→None）。
- 已**撤销** `_Bp3TerminalTracker.observe` 的 durable-text 早退 bypass（恢复 `gated = _post_terminal_gate(...)` 紧跟 session_id 守卫）。
- 测试：`test_u0_bridge_b5g20_text_delivery.py`（已改写为终版形状）。
- verdict: **待独立复核**

## 撤销 bypass 的理由（lead 裁定 + live 时序）
live 复盘：seq15 被吞发生在产品 `/state` 轮询把 kernel 值从陈旧 0 更新到 8 **之前**；
prompt 时 bp4 已是 8，故 max 修复即可让 seq15 落在新 run scope（rs8）通过；seq16 在
轮询更新后已是 rs8 才投影。bypass 会破坏既有 post-terminal 文本抑制契约（3 条旧回归用例
失败），违反「不得破坏 exactly-once 的 post-terminal 去重语义」，故不保留。

## RED（red.log2，两跑制消融）
`--red-before` 把 `_resolve_run_start_seq` 消融为旧「kernel 优先」：
- `red_resolve_stale_kernel_regresses`: `raised_assertion_error=true`（陈旧核值 0 把起点回退，应 8）
- `red_text_swallowed_by_old_run`: `raised_assertion_error=true`（seq15 被旧 rs0 terminal 吞）
- `red_non_tautological=true` → 判据非恒真。

## GREEN（green.log2）
`python -m pytest test_u0_bridge_b5g20_text_delivery.py -q` → **5 passed**：
- live 形状：bp4=8 + kernel=0 ⇒ resolve=8；turn1 terminal(8) ⇒ runId=None 仍投影；turn3 part.text(15) ⇒ forward=True 且 map 出 started/delta/ended（文本非空）。
- 旧语义保留：同 run（bp4=0）terminal(5) 后 part.text(6) ⇒ forward=False + 1 个 `bridge.post_terminal_event`。
- mapper exactly-once：同 part.text 二次 map → 0 帧；同 terminal_event_id 二次 → forward=False。
- 契约 D：run_start=None 时新 run 普通事件仍 forward。

## 回归（regression2.log）
- `test_r15_run_scope_terminal.py` 13 pass
- `test_u0_bridge_run_start_seq.py` 6 pass
- `test_u0_bridge_terminal_projection.py` 24 pass
- `test_u0_terminal_mapping.py` 13 pass
- `test_u0_http_bridge.py` 78 pass / 1 fail：`test_live_client_survives_many_silent_check_cycles`
  （`AttributeError: '_Handler' object has no attribute 'server'`，源自 `_stream_events`
  `getattr(self.server, "_metrics", None)`，测试桩 `_Handler` 缺 `server`）。
  **与本修无关（既有）**：baseline 复跑（`baseline_sse.log`）——把 `_resolve_run_start_seq`
  临时回退为旧 kernel 优先后，同一用例仍 RC=1、仍报同一 AttributeError；随后已 `RESTORED_OK` 复原 max 版。

## 残差 / 风险
- 若桥上游 SSE 根本没收到 `part.text`（seq15 在核侧即缺），本修不覆盖，需 live 判定（本叶不跑 live）。
- `test_u0_http_bridge.py` 的 SSE 测试桩缺口属他 owner 写面，需组内修复（加 `server` 桩）。
