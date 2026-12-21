# BP-2 · 测试计划（通道 A + 通道 B；缺 B = 计划不完整）

> **纪律**：所有正式执行经 `test_reports/_harness/test_entry_adapter.py`；`time_wall`：case 120s / 片 300s / step 30s / stall 30s / RSS ≤1024MB / avail ≥6144MB；九件套齐；红先证两跑制。
> **当前状态**：实现未开始 ⇒ 本计划**未执行**；下表判据全部 `未证明`。
> **mock 纪律**：契约测试的载荷由 **TX schema 生成**（禁手写镜像实现）；compat 期望用 `mapping/compat_expectation.schema.json`（消费者推导）。

## 一、通道 A（过饱和机械化）

| # | 用例 | 装置 / 输入 | 机判判据 | 证据 | 失败信号 |
|---|---|---|---|---|---|
| **A-01** | state 字段全 | 本地假核返回 TX `SessionStateView` 合法样例（schema 生成） | 200 且字段集 = mapping `SS-*`；`state` 五值；`terminal.status` 五态 | `bp/state/fields.json` | 缺字段/多造字段 |
| **A-02** | state 错误码 | 假核 404 / 503 / 502 / 超时 | 分别映射 `404/503/502/504`；不得 200 | `bp/state/errors.json` | 假成功/码混用 |
| **A-03** | terminal 字段不丢 | TX `TerminalEvent`（confirmed/pending/failed） | compat `terminal` 27 项映射齐（TE 行）；native = TX 顶层 27 字段 | `bp/terminal/fields.json` | 压成 idle/缺键 |
| **A-04** | 只收口一次 | 同会话先 `session.terminal` 再 `session.idle`（及反向） | 兼容面 `isTurnComplete` 只触发 1 次；不出现双 `session.status(idle)` | `bp/terminal/double_close.json` | 双收口 |
| **A-05** | accepted≠confirmed | 事件含 `accepted_at` 与 `confirmed_at`（不同值） | `/state.confirmed_at` 与 `terminal.confirmed_at` 都 = 事件 `confirmed_at`；≠ `accepted_at` | `bp/terminal/confirm_source.json` | 取 accepted |
| **A-06** | C-1 `idle_confirm` | `/state` 载荷伪造 `idle_confirm=true`（f39 收据） | `terminal_confirmed=false`、`terminal.status≠confirmed` | `bp/terminal/c1.json` | idle_confirm 抬升 |
| **A-07** | SSE 帧（native） | 本地假核 SSE 带 `id:`/`event:` | native 输出三行；`data:` 内是 TX 顶层对象（无 `{data}`） | `bp/sse/frame_native.txt` | 包裹/缺帧头 |
| **A-08** | SSE（compat） | 同上，`semantics=compat` | 只输出 `data:`；旧端可解析 | `bp/sse/frame_compat.txt` | 多发帧头致旧端异常 |
| **A-09** | 断流重连 | 单会话 SSE 在 seq N 断；`Last-Event-ID` 重连 | 无漏/无重；seq 单调；同 event_id 幂等 | `bp/sse/reconnect.json` | 漏帧/重复 |
| **A-10** | 全局流边界 | 无 session_id + `Last-Event-ID` | 显式 `replay_scope:"global_unsupported"` 或逐会话替代 | `bp/sse/global.json` | 假装等价 |
| **A-11** | after_seq 边界 | `after_seq=-1/0/N`，`limit=1/50/200` | 严格大于；无重复；空=confirmed-empty；超时≠空 | `bp/message/after_seq.json` | 重复/漏/空冒充 |
| **A-12** | active set 三态 | idle/busy/terminal 三会话 | `session_ids={busy}`；terminal 立即消失；`observed_at_ms`+`stale` | `bp/active_set/tri_state.json` | 全量 status/陈旧 |
| **A-13** | 无双真相（三方） | 核 ledger/state + 桥 `/state`+SSE + 旧消费者 | 同一 `terminal_event_id/seq/confirmed_at` 三层一致；桥无第二表 | `bp/truth_audit/three_way.json` | 分叉/第二写 |
| **A-14** | 兼容回归 | 旧事件序列/文本/tool/消息/门控 | 文本不重复；tool 帧齐；旧数组形状；旧门控不破 | `bp/compat/matrix.json` | 旧路径破 |
| **A-15** | 契约载荷 | TX schema 生成合法/非法 | 合法通过（`validate_contract`）；非法被拒 | `bp/contract/` | 放行非法/拒合法 |
| **A-16** | 静态写面扫描 | grep 桥/U0 | 无第二 sqlite/jsonl；无 children/AEP 代理；无 `_mk_mapped_event` 改动 | `bp/truth_audit/scan.json` | 越界写 |

## 二、通道 B（MDLT：提示词注入 → 端到端 → 逐环机判）

> **不在 BP 本批执行**（实现未开始）；计划保留，执行时机 = BP-3 起每叶闭合前。

| # | 场景 | 触发路径 | 逐环判据 | 证据 |
|---|---|---|---|---|
| **B-01** | 终止可见 | 注入长任务提示词 → 触发 interrupt | 事件流出现 `session.terminal` → `/state.state=terminal` → compat `session.idle` 带 terminal → 旧 UI 收口一次 | `bp/live/terminal/**` |
| **B-02** | 断流重连 | 注入长任务 → 断 SSE → 重连（Last-Event-ID） | 重连后无漏帧/无重复；UI 文本不重复 | `bp/live/replay/**` |
| **B-03** | 增量历史 | 注入多轮 → `message?after_seq` | 增量返回正确；UI 不重复渲染 | `bp/live/message/**` |
| **B-04** | active 门控 | 注入 busy → 观察 `/api/session/active` | busy 在集合；终止后立即消失 | `bp/live/active/**` |

**器械自检（每案必交）**：注入内容可在核侧检索；DOM 锚点命中 >0；PID/端口 owner 与预期一致；reload 需 `timeOrigin` 变。

## 三、判据落位（最低层钉一次）

| 契约 | 最低可机械化层 | 不在高层重复 |
|---|---|---|
| `/state` 字段/错误码 | L2 契约（假核 + schema） | 不在 UI 层重复断言字段 |
| SSE 帧/after_seq | L2 契约（假核流） | 不在 E2E 重复 |
| terminal 不丢/只收口 | L2 + 一次 live（B-01） | — |
| active set 三态 | L2 + 一次 live（B-04） | — |
| 无双真相 | 三方对账（独立脚本） | 不在单测冒充 |

## 四、当前三值

| 项 | 值 |
|---|---|
| 计划完备性 | `已证明（双通道齐）` |
| 执行 | **`未开始`**（`BLOCKED(gate)`） |
| 判据 | 全部 **`未证明`** |
