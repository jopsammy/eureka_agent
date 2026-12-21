# F701-a G1=A 消费者链审计（桥侧 + 渲染侧只读）

- 时间：2026-11-27 14:16–14:20（本地）/ 06:16–06:20Z
- 人类裁决：**G1=A** —— 接受 `idle + reason=lease_expired` 作为租约过期的收口语义；
  **不改** `TERMINAL_REASONS` 冻结契约；要求消费者把该形态当终态等价处理，并能区分「正常 idle」。
- 本次写面：`modules/模块0_核适配层/**`（仅适配层映射 + 新增测试）、本证据目录、变更档。
  cherry 侧**只读审计**，未改一行。

## 一、durable 事实（上游，只读引用）

| 项 | 位置 | 内容 |
|---|---|---|
| 回收 reason 常量 | `modules/模块i_EurekaProkaryon/session/execution.py:38` | `LEASE_RECLAIM_REASON = "lease_expired"` |
| 回收写 idle | `modules/模块i_EurekaProkaryon/session/execution.py:2295-2304` | 经 `_append_status_locked`（:1132-1143）落 `session.status{status:idle, reason:lease_expired}`，**不带 canonical、无 session.terminal** |
| E12 测试锚 | `modules/模块i_EurekaProkaryon/session/test_r15_e12_lease_reclaim.py:104,338` | 断言 `data.reason == "lease_expired"` |

## 二、桥侧链路（模块0，本次实际改动面）

1. **核 SSE → 适配归一**
   `u0_kernel_adapter._iter_sse`(`:2668-2672`) → `_normalize_event`(`:2675-2693`，`properties`→`data`) → `_map_v1_event`(`:3326`)。
2. **`session.status` 映射（本次缺口点）**
   修复前 `u0_kernel_adapter.py:3389-3398` 仅输出 `{sessionID, status}`，**丢弃 `data.reason`**。
   ⇒ 下游只能看到与普通 idle 完全同形的帧，无法区分租约过期收口。
   修复后：`session.status` 分支 add-only 透传非空字符串 `reason`（`payload["reason"]`），
   不改 `status` 语义、不新增终态枚举、不触碰 prokaryon 契约。
3. **桥投影闸门（未改，只读核实）**
   `u0_http_bridge._bp3_is_terminal_bearing`(`:4883-4902`) 只认 `session.terminal` /
   带 `terminal` 载荷的 `session.idle`；普通 `session.status` 返回 `False`
   ⇒ lease_expired 帧**原样转发**，不会被 canonical 投影或 fail-closed 替代。
4. **桥 D1 回合终态跟踪（未改）**
   `u0_http_bridge._sse_track_turn`(`:1560-1605`)：`session.status == idle` ⇒ 返回终态 sessionID
   （`:1591-1600`）⇒ D2 `terminal_seen` 置位（`:8802-8813`）。
5. **桥 → 客户端写出（未改）**
   `u0_http_bridge` `_enqueue`(`:8718-8726`)：`json.dumps(event)` 整体序列化
   ⇒ 新增的 `data.reason` 原样到达 cherry（无字段白名单）。
6. **治理消费者（未改，只读核实）**
   `u0_governance_consumer.feed_kernel_event`(`:3031`) → `:3170-3173`：
   `session.status.status == "idle"` ⇒ `_b7_turn_boundary("session.idle", settle_anchors=False)`；
   只读 `status`，不读 `reason` ⇒ 新字段不改既有行为（纯增益）。

## 三、渲染侧链路（cherry，只读）

1. `EurekaAgentService.subscribeTurn`(`:1664`) 回调经 `processKernelEvent` →
   `if (this.isTurnComplete(event, kernelSessionId)) settleResolve()`（`:1820-1830`）。
2. `isTurnComplete`(`:2372-2401`) 是唯一 settle 判据：
   `session.status` 且 `canonical !== true` 且 `status ∈ {idle, terminal}` ⇒ `true`（`:2393-2398`）。
3. `mirrorTerminalEventOf`(`:4362-4393`) 只匹配 `session.terminal` / 带 terminal 的 `session.idle`，
   **不匹配** `session.status` ⇒ 给 `session.status` 加 `reason` 不会触发该路径。
4. `SessionMessageService` case `'complete'`(`:284-311`)：本流未发过终态 chunk 时合成
   `finish{finishReason:'stop'}` 再 close ⇒ lease_expired 收口会正常停 loading（无「永久转圈」）。
5. `KernelEvent` 为宽类型 `{id?, type?, data?, sessionID?, [key:string]: unknown}`(`:262-268`)，
   无 strict schema ⇒ add-only 字段不会解析失败。

## 四、结论

- **修复前**：lease_expired 帧确实被当终态处理（桥 + 渲染层），但 **reason 在适配层被丢弃**，
  消费者无法区分「正常 idle」与「租约过期收口」——不满足 G1=A 的「可区分」要求。
- **修复后**：`data.reason="lease_expired"` 随帧透传到 cherry；`status=idle`、无 `canonical`
  ⇒ 既有终态判据不变（仍当终态），并新增可判读信号。契约零变更。
