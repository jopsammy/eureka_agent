# L-DLR · LOCALIZE — 逐层取证与 lag/丢失判定

> 结论先行：D-LR-1 = **投递顺序反转 + 渲染侧过早 settle 导致的静默丢帧（内容“丢失”，非 lag）**；B7 `lagMs` 为误读，已排除。修复点在桥 SSE 投递顺序（`u0_http_bridge._stream_events`）。

## 一、逐层事实（file:line + 实证）

### L0 内核（Prokaryon）— 事件产生顺序反转

- `part.text` / `message.assistant` 由 `session/execution.py` 落账；短回复走「单条 `part.text`」形（`_delta_end`），长回复走 `part.text.started → delta* → ended` 生命周期（`_delta_start/_delta_flush/_delta_end`，execution.py:2768/2793/2825）。
- 实测内核原生 `/api/event`（`run_smoke1/captures/kernel_native_event.jsonl`，首回合）：
  ```
  0.688 message.assistant  dlen=28   <-- 承载全文，先到
  0.689 part.text          dlen=28   <-- 同一全文，后到
  0.689 session.terminal
  ```
  compat `/event` 同序：`message.assistant`(1.416) → `part.text`(1.416) → `session.idle`。

### L1 适配层（模块0 `u0_kernel_adapter`）— 把 message.assistant 映射成回合终态

- `_map_v1_event` → `_map_assistant_message`（u0_kernel_adapter.py:3622-3626, 2983-3026）：
  `message.assistant` → `session.next.step.ended`，`finish="stop"`（无 tool_calls）。
- 该终态帧对应「回合结束」，但它在**上游顺序上先于**同一消息的 `part.text`。

### L2 桥（模块0 `u0_http_bridge._stream_events`）— 透传顺序即终态先、文本后

- `_DurableTextMapper`（u0_http_bridge.py:3063+）把 durable `part.text` → `session.next.text.started/delta/ended`（`_DurableTextMapper.map` 在 `_stream_events` 每事件调用，原 9837-9847 区）。
- 修复前，桥按上游到达顺序入队 → SSE 输出（`run_RED_20/captures/bridge_api_event.jsonl`）：
  ```
  session.next.step.ended      (先)
  session.next.text.started    (后)
  session.next.text.delta
  session.next.text.ended
  ```
  → **first_step_before_text = true**。桥**没有丢帧**（RED 20 回合共 23 个 text.delta，全部发出）。

### L3 渲染主进程（cherry `EurekaAgentService.subscribeTurn`）— 终态触发 settle，随后内容被 DROPPED

- `isTurnComplete`（EurekaAgentService.ts:2803-2831）见到 `session.next.step.ended(finish≠tool-calls)` → `settleResolve()`（:2244-2261）。
- 同批后续到达的 `session.next.text.*` 命中 listener 的 `if (settled) { …return }` 分支（:2210-2227）→ `probeEvent('turn-listener','DROPPED(settled)')`，**静默丢弃**；同 dispatch 内常驻 relay 仍 `activeTurns`（markTurnInactive 尚未执行）→ 亦跳过。
- 主进程日志实证（RED 窗口）：listener 记录 `session.next.step.ended` 后立即 `Eureka stream finished`，**从未记录任一 `session.next.text.*`**；`has_text=false`。
- reload/历史回填走 `fetchKernelSessionMessages`（GetHistory，读 DB）绕过该顺序 ⇒ 正常显示。

### L4 下游 DOM — 测量口径说明

- 渲染层消息列表会**虚拟化/滚动卸载**旧消息（samples 中 nodes 1012↔762 抖动，acks 平台化）；侧栏会话预览也会把旧 assistant 文本带入 `body.innerText`。
- 因此 `SOAK-ACK` 计数法在长会话会饱和/被污染 → 本叶改用**run-unique token + 主进程日志**双口径（见 RESULT §键数字）。

## 二、lag vs 丢失判定

| 维度 | 判定 | 证据 |
|---|---|---|
| B7 `lagMs` | **非 lag、非本缺陷** | = 距上次消费 tick 的空闲时长（b7_worker.py:577-581）；`b7-dev-340 status lagMs=81104 state=idle` |
| 桥 relay | **不是延迟，是顺序** | RED 中文本帧在终态后 **同一毫秒内**到达桥；桥按序发出（text.delta=23） |
| 渲染侧 | **真实丢失（不自动到达）** | settle 后 listener 主动 `DROPPED(settled)`，同批 relay 跳过；日志 `has_text=false` |
| 最终回填 | **仅经 DB 历史**（reload）到达 | reload/GetHistory 绕过 live 顺序 |

⇒ lag 通道（若内容只是晚到）本应由 watchdog「busy→rearm」等待；但本缺陷中内容**并非晚到**——它与终态同批、甚至早于终态在桥就绪，**却被渲染侧的 premature settle 主动丢弃**。故属“丢失”，而非“lag”。

## 三、修复定位

- 唯一改动：`modules/模块0_核适配层/u0_http_bridge.py::_stream_events`
  - 对 `session.next.step.ended`（finish≠tool-calls，即回合终态）**暂存**于 per-stream `held_terminal[sid]`；
  - 同会话下一事件若为内容帧（`text/reasoning/tool` 映射产出或 `_CONTENT_EVENT_TYPES`）→ **先入队内容帧，再冲刷终态**；
  - 若为非内容帧（如 `session.idle`）→ 先冲刷终态再入队该帧；
  - **有界兜底**：暂存期间把等待轮询缩短到 ≤0.4s，到期仍无内容 / 流结束 / 重连 → 冲刷终态（终态必发、不丢帧）。
- 语义不变：不改事件名/字段/terminal 语义/exactly-once；仅调整**同回合内容与终态的入队相对顺序**，并使 late content 不再被渲染侧过早 settle 丢弃。

## 四、代码锚点

- 桥：`modules/模块0_核适配层/u0_http_bridge.py`（`_CONTENT_EVENT_TYPES`、`_stream_events` 的 `held_terminal` 段、`except asyncio.TimeoutError` 冲刷、`finally` 冲刷）
- 适配：`modules/模块0_核适配层/u0_kernel_adapter.py:2983-3026, 3622-3626`
- 渲染：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:2103-2285`（watchdog/settle/DROP 分支）、`:2803-2831`（isTurnComplete）
- B7（排除）：`modules/模块0_核适配层/b7_worker.py:577-581`（lagMs 定义）
