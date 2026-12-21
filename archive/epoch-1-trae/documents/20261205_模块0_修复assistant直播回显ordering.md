---
timestamp: "2026-12-05 07:10:00"
issue_id: "模块0-20261205-01"
status: "修复中"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
affected_modules: ["模块0"]
---

# 模块0 修复 Eureka assistant 直播回显丢失（terminal 先于 content 的 ordering 反转）

> 支线：longrun_soak / Wave3 / L-DLR（D-LR-1）。角色：叶，不宣称全局闭合。

## 第一章：问题分析

### 问题现象

Eureka 模式（`#/agents`）下经 UI 连续发送回合，用户气泡即时出现，但 assistant 回复在多数回合**不实时渲染**（Wave2 L-R 实测 ack_live_ratio 0.077/0.174；本叶复现 3 回合 smoke 中 turn1 20s 内不回显，ack 计数延后 20s+ 才跳变）。内核 DB 已持久化完整 assistant（`GET /session/{id}/message` 含 `SOAK-ACK`），reload / 历史回填后才显示。偶发 `TurnConvergenceError`（渲染侧未在窗口内收到终态）。

### 根因（实证）

逐层取证（isolated full stack offset 341，stub provider 26992）：

1. **内核原生事件序反转**：Prokaryon `/api/event`（native durable）与 compat `/event` 上，`message.assistant`（承载全文 `text`）**先于** `part.text`（承载同一全文）发出。实测 native：`message.assistant`@0.688s dlen28 → `part.text`@0.689s dlen28 → `session.terminal`@0.689s。
2. **适配层把 `message.assistant` 映射为回合终态**：`u0_kernel_adapter._map_v1_event` → `_map_assistant_message` → `session.next.step.ended`（finish=`stop`）。
3. **桥接耐久文本映射产出 `session.next.text.*`**：`u0_http_bridge._DurableTextMapper` 把 `part.text` → `session.next.text.started/delta/ended`。因上游顺序，桥接在 SSE 上先发 `session.next.step.ended`，后发 `text.*`（bridge `/api/event` 实测输出序：step.ended → text.started/delta/ended）。
4. **渲染主进程过早 settle 并丢弃迟到内容**：`EurekaAgentService.subscribeTurn` 的 `isTurnComplete` 见到 `session.next.step.ended(finish≠tool-calls)` 即 `settleResolve()`；同一 TCP 批内随后到达的 `text.*` 在 `settled` 分支被 `DROPPED(settled)`（主进程日志实证：turn listener 收到 step.ended 后立即 "Eureka stream finished"，从未记录 text.* 事件；桥接侧确有 text.* 帧）。velvet：turn listener 与 relay 在同一 dispatch 内都跳过（relay 仍 active）⇒ 内容帧静默丢失。
5. **reload 走 DB 历史**（GetHistory），绕过该 ordering ⇒ 回填正常。

### 排除项

- **B7 `lagMs` 非根因**：`b7_worker._lag_ms` = `now - last_consumed_tick.ts`，即「距上次消费 tick 的空闲时长」，非桥→核 relay 延迟。实测 `data/b7-dev-340/status.json` lagMs=81104 且 state=idle；B7 与 assistant 文本回显无因果关系（Wave2 的 B7 lag 判读为误读）。
- 桥接映射本身正常（bridge 输出确有 `session.next.text.delta`）；内核 DB 正常。缺口在「终态先于内容」的顺序 + 渲染侧 settle 后丢帧。

### 影响范围

所有 Prokaryon 核回合的 live 文本/思考回显；多回合下表现为「只有首回合（或无工具短回合）偶尔回显、其余需重载」。

## 第二章：修复方案

### 方案描述

在桥接 SSE 投递侧修正顺序：**对「承载内容的回合终态 step.ended」做有界短延迟——暂存该终态帧，待同一会话紧随的 durable 文本/思考帧（`part.text*`/`part.reasoning*` → `session.next.text.*`/`session.next.reasoning.*`）先入队后再冲刷终态**；若终态后紧接着的是非内容事件（如 `session.idle`），则先冲刷终态再入队该事件；流结束/重连时冲刷所有暂存帧。确保下游消费者（renderer turn listener）先见内容、后见终态，不再因过早 settle 丢内容。**不丢弃任何帧**（终态必发，仅调整与同一回合内容的相对顺序）。

### 替代方案与否决

- 改渲染层 `subscribeTurn` 的 settled 分支仍发射迟到内容：需重建 Electron 主进程产物，且与 relay 双发窗口存在竞态；且仅治一处消费者。否决（但作为后续防御可评估）。
- 让 `_map_assistant_message` 自带文本并发 `session.next.text.*` 再发 step.ended：会与 `_DurableTextMapper` 对同一 `part.text` 双发文本，需跨层去重，复杂且易漂移。否决。
- 延迟 settle（定时 grace）：以超时代替正确顺序，违反「lag/丢失区分」原则。否决。

### 风险评估

- 仅调整同一会话内 step.ended 与内容的**相对入队顺序**，不新增/删除事件、不改事件语义、不改 terminal/B7/exactly-once 逻辑。
- 终态暂存为每连接有界（按 session），流 finally 强制冲刷，无无界增长、无无界等待。
- 中间工具步 step.ended（finish=`tool-calls`）不暂存，保持即时；仅终态（finish≠tool-calls）暂存。

## 第三章：实现步骤

- [ ] `u0_http_bridge.py::_stream_events`：提取单事件入队为帧列表；对终态 `session.next.step.ended` 暂存于 per-stream `_held_terminal[sid]`；
- [ ] 收到同会话内容帧（text/reasoning/tool mapper 产出或 durable text/reasoning 事件）时：先入队内容帧，再冲刷暂存终态；
- [ ] 收到非内容帧时：先冲刷暂存终态，再入队当前帧；
- [ ] 流 finally：冲刷全部暂存终态。

## 第四章：预期效果

- 验证：隔离 full stack ≥20 回合（RED 前 / GREEN 后对照）；renderer DOM 每回合 `SOAK-ACK` 直播回显 vs 内核 DB assistant 计数对齐（ack_live_ratio → ~1.0）；主进程日志 turn listener 记录 text.* 事件；无 `TurnConvergenceError`。
- 回归：桥接相关 pytest（test_u0_http_bridge / test_f37_terminal_fallback / test_b7_bridge_integration / test_r15_native_terminal）通过。
- 回滚：还原 `u0_http_bridge.py.orig`（本叶 `wave3/L-DLR/u0_http_bridge.py.orig`），或 env 开关（若实现）。
