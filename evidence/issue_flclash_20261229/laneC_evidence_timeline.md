# Lane C · 内测目标机 blackbox 导出包只读取证（`issue_flclash_20261229`）

> **性质**：只读分析（未改任何被测文件）。脚本：`evidence/issue_flclash_20261229/laneC_stats.py`（主表）/ `laneC_stats2.py`（日志消息计数）/ `laneC_stats3.py`（窗口与频率核算）。
> **数据源**：`field_archive/field_20261229_github_500/blackbox_20261229_163446/`（12 个文件，导出时刻 `2026-12-29T08:34:46.258Z` = **北京时间 16:34:46.258**）。
> **公开仓路径口径**：`field_archive/field_20261229_github_500/` 为现场原包目录的脱敏占位路径（原包含用户路径/个人标识，不入公开仓；本地留档由 `.gitignore` 排除）。
> **时区口径**：本文一律标 **UTC+8（北京时间）** 与 **UTC**；括号内 `[ms]` 为原始 epoch 毫秒。
> **事实/推断标记**：`【事实】` = 直接来自导出文件字段/行；`【推算】` = 由字段做算术/交叉对齐得出（附算式）；`【推断】` = 对未直接观测动机/因果的解释，非事实。

---

## 〇、结论先行（6 条）

1. **报错回合 = `ses_tf76dnpmbycnq2fexz65zlf4#5`**（cherry 会话 `session_1798533213667_j37cw3aon`，`agentName="未命名"`）。该回合最后一个事件是 **16:34:14.636**（UTC 08:34:14.636，seq 218/221/223 同毫秒的 `stream`/`step.ended`/`session.status busy`），之后到 **16:34:38.395** 才出现下一事件（seq 220 `tool ✗ bash · 23.8s`）。**这段静默 = 23.759s > 15s**（`TURN_SENTINEL_CONSTANTS.T_DIV_MS = 15_000`，`turnConvergenceSentinel.ts:96`）。
2. **但这段静默里核一直 busy**（`ses_tf76...` 的 kernel busy 区间 = 16:33:46.144 → 至导出时刻，`state-timeline.json`）。D_div 的代码前条件是 `!busy`（`turnConvergenceSentinel.ts:425-431`），**故仅凭这 23.759s 窗口在 export 时点「理论上不满足 D_div」**。→ 报错 `TurnConvergenceError D_div` **不可能由 16:34:14.636→16:34:38.395 这个窗口直接触发**；需要另一条渲染侧事实解释（见 §1.4 三种可能，均不能从本导出包定论——导出未覆盖）。
3. **所有 >15s 静默窗口共 12 个**（§2 表）；其中**整窗无 kernel busy（= D_div 的 `!busy` 前置可能成立）的有 6 个**：`16:12:06.113→16:12:25.134`(#1)、`16:16:57.979→16:18:00.628`(#4)、`16:18:04.370→16:18:24.779`(#5)、`16:18:24.779→16:20:54.824`(#6)、`16:20:54.824→16:22:07.797`(#7)、`16:32:04.618→16:33:08.918`(#11)；另 6 个（#2/#3/#8/#9/#10/#12）被 kernel busy 覆盖 → D_div 被抑制（§2.1 交叉表）。这 6 个非 busy 窗**都落在「会话间 idle 空窗」**（无 message.user / 无执行证据被导出记录），而 D_div 还需「`hadExecutionEvidence` ∧ `kernelSessionId` 可解析 ∧ `isMessageActive`」——本导出未覆盖渲染侧 `isMessageActive` / `lastEventAt`，**不能断言它们真的触发了 D_div**（§1.4/§七）。
4. **会话对应关系**：tree.json 5 个节点中，**没有任何一个节点名含「flclash」或「github」**。唯一在工具形态上对得上「联网下载」语境的是第 5 回合 `ses_tf76...`（`agentName="未命名"`）：16:33:50.367 首工具 `✓ bash · 1s` + `✓ websearch · 1s`；16:34:12.451 `✗ bash · 19.9s` + `✓ webfetch · 19.8s`；16:34:38.395 `✗ bash · 23.8s`（×2）——**这是推断（工具组合与「联网找/下载失败」形态一致），不是事实**；导出包不含 prompt 文本（隐私口径 #9 结构性排除，README「能力边界」节）。
5. **e35 探针风暴是产品级缺陷（确认）**：`BRG-HIST-ERRSEM` / `BRG-ABORT-ERRSEM` 两条探针**属 Tier 3（面板专属）**（`probes.registry.json` L33/L34 `cadenceTier: 3`），按设计**只在 blackbox 面板展开期**每 500ms 跑一轮（`runtime.ts:74-99`；`orchestrator.ts:1294` `if (!this.panelOpen) return null`）。但 app_log_tail 实测 **16:34:15.128→16:34:46.217（31.1s）内 62 次 POST interrupt（≈1.99 次/s、p50 间隔 0.510s）**，≈ 每 500ms 一轮。→ **面板是开着的（或 tier③ 租约一直为 true）**，而探针每次打到桥都失败（★ 两探针 `expectStatus:[502,504]`，实测返回 **400 / 404**，∉ expectStatus → UNKNOWN 而非 ACTIVE）。**风暴 + 400/404 + 日志噪声是真实产品缺陷**（详见 §4）。
6. **渲染层/桥/核在导出时点健康**（§6）：`chainLine=continuous`（pulseAge 512ms < T_path_ok 1500ms）、`rendererProbe` 无白屏（blankSuspected=false）、longTaskCount=73 / max=129ms（非死锁卡顿级）、`reportAgeMs=735` < 1Hz 节拍、BRG accepted=217 rejected=0 queueDepth=0 workerBusy=0、KRL healthy=true。**WCH=UNKNOWN = 无真相面诚实缺席**（`probes.registry.json` `WCH-HEARTBEAT.enabledWhen="watcher_host_enabled===true"`；`index.ts:197` 注：watcher_host_enabled = 宿主已构建（面板至少打开过一次）即视为启用，从未构建 → 未启用 → UNKNOWN）——**不是断链**；另有 `ide-panel listTree degraded: [watcherHostClient] child exited` @16:08:55 与 bringup 记 WCH ready 16:08:58.555 佐证「watcher 曾尝试就绪又退出」。DEV=ABSENT 见 §6.4 备注 1（instance.json mode=dev 但 DEV 链位 ABSENT，二者判据疑似不同，导出未覆盖）。

---

## 一、失败回合取证

### 1.1 出问题的会话 / 回合 / 名称 / 最后事件时刻

| 项 | 值 | 来源 |
|---|---|---|
| cherry 会话 id | `session_1798533213667_j37cw3aon` | `tree.json` nodes[4].id |
| kernel ses_ id | `ses_tf76dnpmbycnq2fexz65zlf4` | `tree.json` nodes[4].kernelSessionId；`snapshot.sessionRing.sessions[0]` |
| 会话名 (agentName) | `未命名` | `tree.json` nodes[4].agentName |
| 回合号 | `ses_tf76dnpmbycnq2fexz65zlf4#5`（turnTrace 第 5 条） | `snapshot.turnTrace.turns[4]` |
| 送模型时刻 | **16:33:46.144**（UTC 08:33:46.144）[1798533226144] | `turnTrace.turns[4].promptModelVisibleAtMs` |
| 首工具时刻 | **16:33:50.367**（UTC 08:33:50.367）[1798533230367] | `turnTrace.turns[4].firstToolAtMs` |
| 回合结束时刻 (turnTrace) | **16:34:14.636**（UTC 08:34:14.636）[1798533254636] `endReason=tool-calls` | `turnTrace.turns[4].endedAtMs` |
| **最后事件时刻（整条事件流）** | **16:34:38.395 / 16:34:38.396**（seq 220 `tool ✗ bash · 23.8s` / seq 222 同类 / seq 226 `status busy ×3`） | `timeline.jsonl` 末段 |
| 导出时刻 | **16:34:46.258**（UTC 08:34:46.258）[1798533286258] | `snapshot.meta.capturedAtMs` |
| 在飞（running）的会话数 | 2（`ses_63k` status=running、`ses_tf7` status=running；`sessionRing.activeCount=2`） | `tree.json` / `snapshot.sessionRing` |

### 1.2 23.76s 静默窗口（08:34:14.636 → 08:34:38.395 UTC）逐项

| 项 | 值 | 来源 |
|---|---|---|
| 窗口起点 | 16:34:14.636（UTC 08:34:14.636） | `timeline.jsonl` seq 218 `stream ▪ 生成 ×4 · 1s`（同刻 seq 221 step.ended、seq 223 status busy） |
| 窗口终点 | 16:34:38.395（UTC 08:34:38.395） | `timeline.jsonl` seq 220 `tool ✗ bash · 23.8s` |
| Δ | **23.759s** | 1798533278395 − 1798533254636 |
| 是否 > 15s | **是**（+8.759s） | `T_DIV_MS: 15_000`（`turnConvergenceSentinel.ts:96`） |
| 该窗口内核状态 | `ses_tf76...` busy（16:33:46.144 → 导出时刻，60.1s） | `state-timeline.json` 最后一条迁移 `ses_tf76dn... null→busy @1798533226144` |
| 窗口起点内核状态 | busy | 同上 |
| 窗口末尾内核状态 | busy | 同上（导出时点仍 busy） |

**判读（D_div 前条件）**：D_div 要求 `hadExecutionEvidence ∧ reachable ∧ kernelSessionId ∧ !busy ∧ silently≥15s`（`turnConvergenceSentinel.ts:424-431`）。
- `hadExecutionEvidence`：本回合 16:33:46.144 起就有 `message.user`/`reasoning.started`/`stream` 等 chunk → 有（若渲染侧收到）。
- `reachable`：bridge `/api/session/{sid}/state` 可达（bridge readiness.ready=true；kernel channel up）→ 假定有。
- `kernelSessionId`：`ses_tf76...` 可解析（tree/sessionRing 有值）→ 有。
- `!busy`：**否** —— 核 busy 60.1s 覆盖整个窗口。
→ **【推算】按导出事实，该窗口不满足 D_div 的 busy 前置**。

### 1.3 D_div 阈值（源码事实）

| 项 | 值 | 来源（文件:行） |
|---|---|---|
| 阈值常量 | `T_DIV_MS: 15_000` | `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts:96` |
| 判定分支 | `hadExecutionEvidence && reachable && kernelSessionId && !busy && now - lastEventAt >= divTimeoutMs` | 同文件 L424-431 |
| 文案 | `D_div: '回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。'` | 同文件 `TURN_CONVERGED_TEXT.D_div`（L238 附近） |
| 轮询 | 5s 一拍（`POLL_INTERVAL_MS: 5_000`），定向 `GET /api/session/{sid}/state` 探 busy | L98 / L179 `probeKernelSessionBusyFromBridge` |
| 别态 | D_ack 90s、D_self 15s、D_end 3s grace | L94-100 |
| 调用点 | `messageThunk.ts:1513`（路径1 SSE）与 `:3588`（路径2 频道流） | `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts` |
| 报错构造 | `buildTurnConvergedError(reason)` → `Error.name='TurnConvergenceError'` | `turnConvergenceSentinel.ts` 末段 |

**【事实】`busy` 由核 `/state` 返回的 `state` 字段判定**（`running`/`stopping`→busy；`idle`/`terminal`→非 busy；404→非 busy；其它→fail-closed reachable=false，不触 D_div）。`turnConvergenceSentinel.ts:179-230`。

### 1.4 为什么 D_div 会触发？——**导出包不能定论，列出可用事实**

**事实层**（`timeline.jsonl`，按**时间排序**）：
- 16:34:14.636 之前：16:34:12.593 `reasoning.started` → 16:34:13.954 `stream 思考` → 16:34:14.035 `text.started` → **16:34:14.636 `stream 生成 ×4`**（同刻 step.ended、`status busy`）→ 16:34:14.116 `status busy`（逆序 520ms，见 §1.5 备注）
- 直到 16:34:38.395 `tool ✗ bash · 23.8s`（同刻 seq 222 同类）→ 16:34:38.395 `status busy ×3`（seq 226）
- 16:34:38.395 之后直至导出 16:34:46.258：**无任何事件**（8.0s 空窗）

**可对齐的事实**：
- 该 `tool ✗ bash · 23.8s` 的**持续时长 23.8s**（summary 自述）≈ 与之配对的静默窗 23.759s（16:34:14.636→16:34:38.395）。→ 说明那 23.8s 是**工具执行期**（bash 在跑），不是「无事件死寂」。
- 核 `state`：`state-timeline.json` 无 `ses_tf76` 的 busy→idle 迁移 → 导出时点核「仍 busy」。
- 但 `turnTrace.turns[4].endedAtMs = 16:34:14.636, endReason=tool-calls` → 黑盒已判定 #5 回合在 16:34:14.636 落了「步完成 finish=tool-calls」（seq 221）。→ 换言之「**turnTrace 认为 #5 到此结束，但下面还有 16:34:38.395 的 tool 事件**」—— 说明 step 层与回合层不同粒度。

**可能解释（均为【推断】，互斥或并存，导出无法裁）**：

- **A. `/state` 探针在窗口期返回了非 busy（如 404 / idle）**：D_div 触发需要 `!busy`。若 16:34:14~16:34:38 某拍 5s 探针 `/api/session/ses_tf76.../state` 返回 404（核重启/会话瞬失）或 idle（state 表翻转），D_div 就会 fire。导出包**没有**渲染侧探针历史（probeStats 只在内存，不在快照），无法证实/证伪。
- **B. D_div 触发的不是 #5 回合，而是更早的窗口**：如 §2 中「核非 busy」的窗口（16:16:57→16:18:00 等）。报错堆栈是 `useAgentClient-CjG2AWwl.js:159127/161899/161908`（`feedback.txt`）——`fallback$1` 是对应的 SSE 路径收敛后回退函数（源码 `messageThunk.ts:1513` 的 `onConverge` → `fallback`）。时间上「用户给出的报错文案」发生在 08:34 附近（feedback.txt 不提时间），不能 100% 钉死是哪一个窗口/哪一轮。
- **C. `hadExecutionEvidence` 之后、lastEventAt 的语义漂移**：若渲染侧只收到 16:33:46 时的 init/首 chunk、未收到后续 chunk（如 16:33:50~16:34:14 的帧丢），那么 `lastEventAt` 会更早 → 静默窗更早就 ≥15s，**即便核 busy 也会在 busy 转 idle 时立刻 fire**。导出包只有导出时刻的一次 `state`，没有渲染侧收到 chunk 的时间序列 → 无法证实。

> **关键未决点**：**「核 busy 抑制 D_div」是代码事实，但导出包没有渲染侧探针历史与 `lastEventAt` 序列，无法从本包判定「D_div 触发时核到底是不是 busy」。** → 记为**「导出未覆盖」**（建议补：把 turnSentinel 的 `probeStats` / 最近 N 次 tick 结论入 snapshot，或把 `lastEventAt` 写进 rendererProbe）。

### 1.5 事实级备注：timeline 逆序

`timeline.jsonl` 中大量行是**同一时刻不同事件类型**（`stream`/`step.ended`/`status busy`），且部分行 **atMs 小于前一行**（如 seq 20 `16:12:31.095` 在 seq 19 `16:12:31.937` 之后；seq 72 `16:15:41.737` 在 seq 73 `16:15:41.737` 之后；seq 220 `16:34:38.395` 在 seq 221 `16:34:14.636` 之后）。【事实】这是**事件到达顺序**而非时间顺序（核事件流按 `seq` 追加，`atMs` 为事件自带时间戳，跨源并存时不同步）。**本报告所有静默窗计算均先按 `atMs` 排序**（见 `laneC_stats.py` `silence_windows()`），否则会误得出 23.76s 假窗（seq 221→220 的原始序是 23.76s，正因乱序）。

---

## 二、全部 > 15s 静默窗口（按 atMs 排序）

**来源**：`timeline.jsonl` / `snapshot.eventTail.events`（200 条，seq 10→226；`cursor.seqCursor=226`，`channelAlive=true`，`droppedCount=0`、`suppressedCount=0`、`aggregatedCount=645`）。**脚本**：`laneC_stats.py` §2。

| # | Δ (s) | 起点（UTC+8，seq） | 终点（UTC+8，seq） | 起点事件 | 终点事件 |
|---|---|---|---|---|---|
| 1 | 19.021 | 16:12:06.113 (10) | 16:12:25.134 (11) | session.idle | hsg_signal.pushed |
| 2 | 119.213 | 16:13:25.524 (61) | 16:15:24.737 (62) | status busy | 环：会话消失 ses_i6xg |
| 3 | 18.452 | 16:15:41.737 (72) | 16:16:00.189 (71) | status busy | tool ✗ bash · 18.5s |
| 4 | 62.649 | 16:16:57.979 (124) | 16:18:00.628 (125) | session.idle | hsg_signal.pushed |
| 5 | 20.409 | 16:18:04.370 (132) | 16:18:24.779 (133) | session.idle | 环：会话出现 ses_kw4d |
| 6 | 150.045 | 16:18:24.779 (133) | 16:20:54.824 (134) | 环：会话出现 ses_kw4d | 环：会话消失 ses_kw4d |
| 7 | 72.973 | 16:20:54.824 (134) | 16:22:07.797 (135) | 环：会话消失 ses_kw4d | hsg_signal.pushed |
| 8 | 16.859 | 16:22:07.987 (139) | 16:22:24.846 (140) | status busy | 环：会话出现 ses_jtqk |
| 9 | 442.427 | 16:22:24.846 (140) | 16:29:47.273 (141) | 环：会话出现 ses_jtqk | status idle |
| 10 | 132.263 | 16:29:52.355 (144) | 16:32:04.618 (145) | status busy | status idle |
| 11 | 64.300 | 16:32:04.618 (146) | 16:33:08.918 (147) | session.idle | message.user |
| 12 | **23.759** | **16:34:14.636 (223)** | **16:34:38.395 (220)** | status busy | tool ✗ bash · 23.8s |

> UTC 对应 = 上表减 8 小时（如 #12 = UTC 08:34:14.636 → 08:34:38.395）。
> 完整逐行时序（200 条含所有 <15s 间隔、逆序标注）见 `laneC_stats.py` §1 输出。

### 2.1 与 kernel busy 交叉 + D_div 前置评估（脚本 §11）

| 窗口 | kernel 状态 | 会话 | D_div 理论可能？ |
|---|---|---|---|
| #1 16:12:06→16:12:25 | 核 `ses_6zpa...` 刚 busy→idle（16:12:06.113），next 会话未起 | 无 busy | **可能但无执行证据归属**（回合 #1 `ses_6zpa` 落 idle；无活动消息证据不明；且这是 idle 空窗——D_div 需 `isMessageActive`） |
| #2 16:13:25→16:15:24 | `ses_gq6o` **busy** 全程（16:12:25→16:16:57） | busy | **否**（busy 抑制） |
| #3 16:15:41→16:16:00 | `ses_gq6o` **busy** 全程 | busy | **否** |
| #4 16:16:57→16:18:00 | 无 busy（`ses_gq6o` idle 16:16:57；下会话 `ses_fuoyj` 16:18:00 起） | 无 busy | **可能但无执行证据归属**（空窗） |
| #5 16:18:04→16:18:24 | 无 busy（`ses_fuoyj` busy 16:18:00→16:18:04，仅 3.6s，窗口起点已 idle） | 无 busy | **可能但无执行证据归属**（turnTrace#3 `ses_fuoyj` 无 endedAt/无 firstTool；空窗） |
| #6 16:18:24→16:20:54 | 无 busy | 无 busy | **可能但无执行证据归属**（空窗） |
| #7 16:20:54→16:22:07 | 无 busy | 无 busy | **可能但无执行证据归属**（空窗） |
| #8 16:22:07→16:22:24 | `ses_63k` **busy** 起点 16:22:07.987 | busy | **否** |
| #9 16:22:24→16:29:47 | `ses_63k` **busy** 全程（→16:29:47.273） | busy | **否** |
| #10 16:29:52→16:32:04 | `ses_63k` **busy** 全程 | busy | **否** |
| #11 16:32:04→16:33:08 | 无 busy（`ses_63k` 16:32:04.618 idle → 16:33:08.918 busy） | 无 busy | **可能但无执行证据归属**（空窗；#4→#5 换条 message.user 在 16:33:08.918） |
| **#12 16:34:14.636→16:34:38.395** | **`ses_tf7` busy 全程（16:33:46.144→导出）** | **busy** | **否**（busy 抑制）——**但这就是用户报错窗** |

**结论（【推算】）**：
- **12 个 >15s 窗口里，6 个被 kernel busy 覆盖**（#2/#3/#8/#9/#10/#12）；**另 6 个整窗无 kernel busy**（#1/#4/#5/#6/#7/#11）。
- **核非 busy 的窗 6 段（#1/#4/#5/#6/#7/#11）**全落在「会话闲置空窗」（会话 idle、无活动回合/无 message.user/无执行证据被导出记录）→ 按 D_div 的 `isMessageActive` 前条件（`turnConvergenceSentinel.ts` `tick()` 第 0 步 `if (!this.opts.isMessageActive()) { this.dispose(); return null }`），**这些空窗里哨兵若是存活状态也可能先被 dispose 而非 fire**。
- **用户报错的 #12 窗恰是核 busy** → **与 D_div 的 `!busy` 前置矛盾**。
- **→ 推论**：**要么某个「空窗」里哨兵误判（isMessageActive 仍 true 而核 idle），要么渲染侧探针在 #12 窗里返回了非 busy，要么 D_div 对应的是一个更早的窗而用户看到的报错是延迟展示**。三种都需渲染侧探针历史来定论 → **导出未覆盖（见 §1.4 关键未决点）**。

---

## 三、会话名 / 任务线索

### 3.1 tree.json 5 节点（`tree.json` nodes[] / `snapshot.tree.nodes[]`）

| # | cherry sessionId | kernel ses_ id | agentName | status | origin | updatedAt (UTC+8) |
|---|---|---|---|---|---|---|
| 1 | `session_1798531164410_okp2c9cbm` | （空） | 未命名 | idle | user | 15:59:24.410 |
| 2 | `session_1798531164449_i603wwjpl` | （空） | 未命名 | idle | user | 15:59:24.449 |
| 3 | `session_1798531933731_amy3wg00b` | `ses_gq6oje3vym4dunokazv5kawt` | 桌面图标任务栏消失修复 | idle | user | 16:32:22.639 |
| 4 | `session_1798532452202_sob7a90jm` | `ses_63kmkmnett7piomekn7mjtqk` | 借来电脑清理并卸载软件 | running | user | 16:33:08.723 |
| 5 | `session_1798533213667_j37cw3aon` | `ses_tf76dnpmbycnq2fexz65zlf4` | 未命名 | running | user | 16:33:45.983 |

【事实】`totalCount=5, truncatedCount=0, asOfMs=1798533286258`。**无任何节点名含「flclash」/「github」**。
【事实】节点 1/2 无 kernelSessionId（`""`），是空会话（跟导出无关，映射尚未落）。
【推算】节点 1/2 的 `updatedAtMs` = `15:59:24.410/449` = 与 `rendererProbe.hydratedAtMs=15:59:24.359` 几乎同刻 → 应为**首屏加载时建的空占位会话**。

### 3.2 turnTrace（`snapshot.turnTrace`，5 条）

| turnId | prompted (UTC+8) | firstTool (UTC+8) | endedAt (UTC+8) | endReason | Δ送模型→首工具 | Δ送模型→结束 |
|---|---|---|---|---|---|---|
| `ses_6zpaegerc7kt4hyjzsxti6xg#1` | 16:08:01.069 | null | null | null（进行中） | — | — |
| `ses_gq6oje3vym4dunokazv5kawt#2` | 16:12:25.332 | 16:12:31.938 | 16:16:57.978 | stop | 6.606s | 272.646s |
| `ses_fuoyjiyeza3wgvzna4emkw4d#3` | 16:18:00.813 | null | null | null | — | — |
| `ses_63kmkmnett7piomekn7mjtqk#4` | 16:22:07.987 | 16:33:12.808 | 16:33:19.964 | tool-calls | **664.821s** | 671.977s |
| `ses_tf76dnpmbycnq2fexz65zlf4#5` | 16:33:46.144 | 16:33:50.367 | 16:34:14.636 | tool-calls | 4.223s | 28.492s |

> **「admitted」全为 null 的事实**：`snapshot.turnTrace.turns[]` 对象**根本没有 `promptAdmittedAtMs` 键**（只含 `promptModelVisibleAtMs` / `turnId` / `sessionId`，部分含 `firstToolAtMs`/`endedAtMs`/`endReason`）。`README.txt` 里 `admitted=null` 是 `t.promptAdmittedAtMs ?? 'null'` 的渲染结果（`export.ts:939`）。
> 来源代码：`orchestrator.ts:844` `if (t === 'session.next.prompt.admitted') { openTurn({ promptAdmittedAtMs: f.atMs }); return }`——**该 event type 只在 SessionV2 路径发布**，而本管道消费 legacy V1 事件（`orchestrator.ts:859-864` 注释：`session.next.prompt.admitted` / `session.next.prompted` 只由 SessionV2 发布；桥接 send_prompt 走 legacy，**这两个 type 在本管道永不出现**）→ **admitted 结构性地恒为 null**（是已知观测面限制，不是故障）。

### 3.3 第 4 回合（`ses_63km...`「借来电脑清理并卸载软件」）的准确事实陈述

`turnTrace.turns[3]` + `timeline.jsonl` + `state-timeline.json`：

| 时刻 (UTC+8) | 事件（seq） | 事实 |
|---|---|---|
| 16:22:07.797 | hsg_signal.pushed (135) | — |
| 16:22:07.864 | session.created 新会话 ses_jtqk (136) | — |
| 16:22:07.967 | **message.user** (138) | **第 1 次 message.user** |
| 16:22:07.987 | session.status busy (139) | kernel busy 起 |
| 16:22:24.846 | 环：会话出现 ses_jtqk (140) | — |
| **16:22:07.987 → 16:29:47.273** | **442.427s 无核事件**（唯一一条 timeline 行：无） | **核 busy 期间零事件流出**（见 §1.5 说明：窗口 #9） |
| 16:29:47.273 | session.status idle (141) + session.idle (142) | **idle #1** |
| 16:29:52.355 | **message.user** (143) + session.status busy (144) | **第 2 次 message.user**（idle 后 5.08s）；kernel busy 起 |
| **16:29:52.355 → 16:32:04.618** | **132.263s 无核事件** | **核 busy 期间零事件流出**（窗口 #10） |
| 16:32:04.618 | session.status idle (145) + session.idle (146) | **idle #2** |
| 16:33:08.918 | **message.user** (147) + session.status busy (148) + session.model.selected (149) | **第 3 次 message.user**（idle 后 64.3s）；kernel busy 起；模型在此刻 select |
| 16:33:09.358 | session.next.reasoning.started (150) | 开始推理 |
| 16:33:11.869 | stream 思考 ×32 · 2.5s (151) | — |
| 16:33:12.032–12.808 | text.started (152) / stream 生成 ×15 · 1s (153) / step.ended tokens=53720/719 (156) | — |
| **16:33:12.808** | **firstToolAtMs = 1798533192808** | **第 1 个工具（对应 16:33:12.933 ✓ list · 1s seq 155）** |
| 16:33:12.933–13.954 | 工具：✓ list/glob/list (155,157,158,164,166) | — |
| 16:33:16.172 | ✓ bash · 1s (174) | — |
| 16:33:19.964 | stream 思考 ×34 · 3.3s (179) / step.ended (182) / **endedAt = 1798533199964, endReason=tool-calls** | **turnTrace 记 #4 回合到此为止** |
| 16:33:20.067 | ✓ bash · 1s (181) / status busy ×2 (184) | — |
| 16:33:31.270 | status idle (185) + session.idle (186) | kernel busy 结束（22.352s 的那个 busy 区间） |

**准确事实陈述（不推断意图）**：
1. `ses_63km...` 的**第 1 次 `message.user` 在 16:22:07.967**（与 `turnTrace#4.promptModelVisibleAtMs` 同刻 1798532527987，差 20ms）。
2. 之后 **442.427 秒内核无任何事件流出**（至 16:29:47.273 session.status idle）；期间 kernel 一直 busy。
3. **16:29:47.273 出现 idle #1**（`session.status idle` + `session.idle`）；**5.081s 后 16:29:52.355 出现第 2 次 `message.user`**（+`session.status busy`）。
4. 之后 **132.263 秒内核无任何事件流出**（至 16:32:04.618）；期间 kernel 一直 busy。
5. **16:32:04.618 出现 idle #2**（同上）；**64.300s 后 16:33:08.918 出现第 3 次 `message.user`**（+`session.status busy` + `session.model.selected`）。
6. 16:33:09.358 起模型开始真实输出（reasoning → text → tool），**首个工具在 16:33:12.808**（list/glob/list/bash 若干）→ 首个工具相对 16:22:07.987 是 **+664.821s ≈ 11 分 4.8 秒**。
7. 【事实】`timeline` 里 **16:22:07.987 至 16:33:08.918 期间没有除 `message.user` 外的任何核事件**；落在 `ses_63km...` 的 `message.user` 共 3 次（seq 138＝16:22:07.967、seq 143＝16:29:52.355、seq 147＝16:33:08.918）。**全 eventTail 的 `message.user` 共 6 次**：另有 seq 14（16:12:25.332，属 `ses_gq6o...`）、seq 128（16:18:00.813，属 `ses_fuoyj...`）、seq 190（16:33:46.144，属 `ses_tf76...`）；`envelopeMetrics.byType[message.user].count=7`（比 eventTail 多 1 条，因 eventTail 只保留 seq 10 起的最近 200 条，更早 1 条被截出窗口）。`turnTrace#4.admitted` 为 null（结构性，见 §3.2）。
8. 【事实】`snapshot.eventTail.aggregatedCount=645`：期间大量事件被聚合掉了（`aggregatedCount=645` 是「被聚合的条数」，见 `README.txt`「事件丢弃语义」），**所以「timeline 里看不见事件」≠「内核没有发事件」**——「442s 零事件」的准确表述是 **「eventTail 导出窗口内该段无留存行」**，不是「核没有输出」。这是重要限定。

> **不推断意图**：以上 1–8 只是时序与字段直述。**不**写成「用户在三次催促」「模型卡住」「deepseek 慢响应」等解释性断言。唯一可推断层：**D_div 的 busy 前置在这两段（442s/132s）全程被 busy 抑制**（§2.1 #9/#10）。

### 3.4 哪个会话对应「从 github 下载 flclash」

- **【事实】** `tree.json` 5 节点 agentName：`未命名`、`未命名`、`桌面图标任务栏消失修复`、`借来电脑清理并卸载软件`、`未命名` —— **无一含「flclash / github」**。
- **【事实】** 导出包**不覆盖 prompt 文本/消息内容**（README「能力边界」：内容层隐私口径 #9 结构性排除）；因此「从 github 下载 flclash」这段输入**不在本包**。
- **【推断（标注为推断）】** 唯一与「访问 github / 下载」形态对齐的是第 5 回合 `ses_tf76...#5`：16:33:50.367 首工具（`turnTrace.turns[4].firstToolAtMs`，对应 seq 198 `✓ bash · 1s` @16:33:51.408）+ `✓ websearch · 1s`（seq 199 @16:33:51.409）；16:34:12.451 `✗ bash · 19.9s`（seq 207）+ `✓ webfetch · 19.8s`（seq 209）；16:34:38.395 `✗ bash · 23.8s`（seq 220/222）。**websearch + webfetch + 多轮 bash 失败**这种工具组合与「联网找/下载」任务一致，**但导出包无法确认**（无 prompt）。**建议在主线程 issue 里写成「未命名会话（ses_tf76…）可能是该任务，但导出包未覆盖 prompt 文本，无法确证」。**

---

## 四、e35 探针风暴溯源

### 4.1 现象（`app_log_tail.txt`，200 行 = 197 数据行 + 3 头行）

> 日志尾部文件是**主进程 app.2026-12-29.log 尾 2400 行去噪后取尾 200 行**（`README.txt`「错误摘要」节：扫描 539454B、errorLines 1427、指纹组 24）。

**逐行统计**（`laneC_stats.py` §8）：

| 指标 | 值 |
|---|---|
| 含 `e35-errsem-invalid` 的行 | 77 |
| `POST interrupt` 行 | 62 |
| `F701a-adopt`（`session=e35-errsem-invalid`）行 | 62 |
| `GET message` 行 | 62 |
| 三段首/末时刻（UTC+8） | **16:34:15.128 → 16:34:46.217**（跨度 31.1s） |
| 相邻 POST 间隔 mean / p50 / min / max | **0.510s / 0.511s / 0.473s / 0.560s** |
| 实测频率 | **≈1.99 次/s = 119.7 次/min** |
| 每次 POST 的 HTTP 响应 | `HTTP 400 {"code":"EUREKA_BAD_REQUEST","message":"session_id 格式非法","session_id":null,"details":{"field":"session_id"}}` |
| 每次 GET message 的响应 | `HTTP 404 {"code":"EUREKA_SESSION_NOT_FOUND","message":"session 不存在","session_id":"e35-errsem-invalid"}` |
| 每次 `F701a-adopt` | `outcome=error TerminationError: TX_INVALID_SCOPE: session_id 格式非法` |
| 编码 | 62 组共 139 行含 U+FFFD（**中文乱码**，见 §5 表末行） |

**全量小时级（`app-error-digest.json`）**：
| 指纹 | count | firstSeen (UTC) | lastSeen (UTC) |
|---|---|---|---|
| `桥 stderr` | **175** | `2026-12-29T07:34:43.000Z` (=15:34:43 CST) | `2026-12-29T08:34:46.000Z` (=16:34:46 CST) |

【推算】175 / 3603s = **2.9 组/min 平均**；而 tail 末 31.1s 实测 119.7 组/min → **风暴是间歇性（不是全程匀速）**。tail 的 31.1s 恰是导出的最后 31 秒（app-error-digest 末条 08:34:46Z）。

### 4.2 探针来源（仓内定位——文件 + 行）

| 项 | 内容 | 文件:行 |
|---|---|---|
| 探针定义（哨兵 id） | `BRG-HIST-ERRSEM`: `endpointTemplate: "GET {bridgeBase}/api/session/e35-errsem-invalid/message"`, `cadenceTier: 3`, `expectStatus: [502, 504]`, `timeoutMs: 300` | `public/schema/blackbox/probes.registry.json` L33 |
| 探针定义（哨兵 id） | `BRG-ABORT-ERRSEM`: `endpointTemplate: "POST {bridgeBase}/api/session/e35-errsem-invalid/interrupt"`, `cadenceTier: 3`, `expectStatus: [502, 504]` | `public/schema/blackbox/probes.registry.json` L34 |
| 打包产物同文 | `endpointTemplate: "GET {bridgeBase}/api/session/e35-errsem-invalid/message"` / `"POST .../interrupt"` | `cherry-studio-v1.9/out/renderer/assets/AgentPage-9t9nJr_x.js` L246 / L271（target 注 L243） |
| 执行体（HTTP） | `createHttpExecutor`：GET/POST `endpoint`；**2xx → ok=true（expectStatus 探针会判 FAILED）；非 2xx 非 5xx → `field_missing`（UNKNOWN）；5xx → `http_5xx`** | `cherry-studio-v1.9/src/main/services/blackbox/executors.ts` L32-84 |
| 编排（tier3 筛选） | `probesOfTier(3)` = `PROBES.filter(p => p.cadenceTier === tier)` | `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:1197-1199` |
| 编排（tier3 执行—门） | `runPanelTier(): if (!this.panelOpen) return null; await this.runRound(this.probesOfTier(3))` | 同文件 `:1294-1295` |
| 运行时（tier3 定时器） | `handlePanelVisibility(open)`：`open=true` → `setInterval(..., PANEL_SAMPLE_INTERVAL_MS /* 500 */)` 跑 `runPanelTier()`；`open=false` → `clearInterval` | `cherry-studio-v1.9/src/main/services/blackbox/runtime.ts:74-99` |
| 常量 | `PANEL_SAMPLE_INTERVAL_MS = 500`，`PULSE_INTERVAL_MS`/`CHAIN_SAMPLE_INTERVAL_MS` 亦 500 | `modules/模块10_黑盒真相感知/src/shared/cadence.ts:21` |
| **谁把 panelVisibility 置 true** | 渲染层 `gate = createVisibilityGate(...)`：`acquire('bringup')`（BlackboxCorner 演出期）与 `acquire('panel')`（面板展开期）；**OR 收敛**，`false→true` 时发一次 IPC `blackbox:panelVisibility` | `cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts:110-118, 146, 160`；`modules/模块10_黑盒真相感知/src/ui/visibilityGate.ts` |
| **演出期 = 一定会 acquire('bringup')** | `BlackboxCorner.tsx:163-169`：`report(bringupActive)` —— **每次挂载演出开始（bringupActive=true）就上报 panelVisibility(true)**，收束后 cleanup 报告 false | `modules/模块10_黑盒真相感知/src/ui/BlackboxCorner.tsx:160-170` |
| 演出时长（何时变 false） | `BRINGUP_TOTAL_SEC`（`BlackboxBringup.tsx:120`；test 断言 2.5~3.5s，`bringupModel.test.ts:387-388`）；收束定在 `max(T_MIN_MS=1200, BRINGUP_TOTAL_SEC*1000 - elapsed)` | `BlackboxCorner.tsx:141` |
| IPC 入口（主进程） | `ipcMain.handle(Blackbox_PanelVisibility)` → `rt.handlePanelVisibility(open)` → `orchestrator.setPanelOpen(open)` | `cherry-studio-v1.9/src/main/services/blackbox/index.ts:405-413` |

### 4.3 (a) 精确频率与起止（已在上表）——**再算一个关键推论**

**推论 1：风暴只在「tier③ 开（panelOpen=true）」的窗口里持续。** 已知 `runPanelTier` 有 `if (!this.panelOpen) return null`（orchestrator.ts:1294）——**面板不开 = 不跑 tier3 = 不发这两条探针**。
**推论 2：每轮（500ms）tier3 的 HTTP 探针并发上限 = 3 串行分片（orchestrator.ts:1236-1245 HTTP_PROBE_CONCURRENCY_MAX）**，两条探针（HIST + ABORT）都在同批；**每条 300ms 超时**；→ 一轮耗时 2×300ms 上界 + seri = 到不了 500ms → 500ms 节拍可稳定复现。tail 实测 0.510s 间隔与 `PANEL_SAMPLE_INTERVAL_MS=500` **精确吻合**。
**推论 3：轮数 / 行数核算（tail 精确）**。tail 里 **POST interrupt 行 = 62、F701a-adopt 行 = 62、GET message 行 = 62**（各 62；其中 47 行的 GET 与 F701a-adopt 同行，15 行 GET 单独成行）。**62 个 POST 时间戳 = 62 轮**（16:34:15.128 → 16:34:46.217，每轮 1 次 POST + 1 次 GET）。tail 里 app 层 `message:"桥 stderr"` 行 = **139** 行（= 每轮约 2.24 行：1 行 POST+桥接异常 + 1 行 F701a-adopt(+内嵌GET) + 部分轮次再有 1 行独立 GET）。
- `app-error-digest` 的 `桥 stderr` 指纹计数 = **175**（截到秒；跨 07:34:43Z→08:34:46Z 的整小时）。**【推算】175 行 ÷ 2.24 行/轮 ≈ 78 轮 → 78 × 0.5s ≈ 39s 的 tier③ 开启总时长（跨 1 小时）**。tail 的 62 轮≈31.1s 占其约 80% → **风暴集中在导出的最后 ~31s（面板/演出开着的短窗），其余约 1 小时基本没有**。
- **对照时间线**（§1 表格）：16:34:14.636（#5 回合最后事件）→ 16:34:38.395（tool 事件）→ 导出 16:34:46.258。tail 风暴 16:34:15.128→16:34:46.217 **正好覆盖「16:34:14.636 之后的整个静默窗与之后 8s」**。→ **【推算】风暴窗与 D_div 报错窗在时间上重合**（但两者**无源码级耦合**：探针是 HTTP 打桥，D_div 是渲染侧哨兵看 `/state`；见 §4.5「是否因果」）。
- 对照：`bringup.log` 的 WCH 行 `readyAtMs=1798531738555` = **16:08:58.555 CST**，`sinceStartMs=574058`（从 startedAtMs=15:59:24.497 起算 = 9 分 34 秒）——**WCH 在 16:08:58 才首次就绪**（这一栏是「watcher 就绪耗时 574s」，不是链线断链）。而 `rendererProbe.hydratedAtMs=15:59:24.359` ≈ `bringup.log startedAtMs=15:59:24.497`（同刻，差 138ms）→ **演出在 15:59:24 开始（不是 16:34）**，且演出按 `BRINGUP_TOTAL_SEC`（~2.5-3.5s）应在 15:59:27 左右收束（`bringup.log BRG=IDLE readyAt=15:59:27.017` 与此相符）。**所以 tail 的 31.1s 风暴不是(仅)演出触发，而是 Blackbox 面板处于展开态（用户/测试打开了面板）**——这是**推断**（导出未直接报 panelVisibility，见 §七.3）。

### 4.4 (b) 来源定论 + 是否「打包版正常运行时会被周期性触发」

**结论**：
1. **e35 哨兵 id 来源 = `public/schema/blackbox/probes.registry.json` L33/L34 的 `BRG-HIST-ERRSEM` / `BRG-ABORT-ERRSEM` 两条探针的 `endpointTemplate` 硬编码**（`{bridgeBase}/api/session/e35-errsem-invalid/message` 与 `.../interrupt`）。**它是为「桥历史/中断端点错误语义分支」而设的静态哨兵探针**（哨兵 id 结构性在核 `ses_*` 命名空间之外，永不撞真实会话；`probes.registry.json` L33/L34 target 文；继承自 `archive/epoch-1-trae/documents/20260930_模块10_E35端点探活扩面.md` L54/59）。
2. **正常打包运行时不会被周期性触发**——**按设计它们只在 tier3（面板展开期）每 500ms 跑**（`probes.registry.json` `cadenceTier:3` → `orchestrator.ts:1294` `if (!this.panelOpen) return null` → `runtime.ts:74` 面板开才起 500ms 定时器）；**面板关闭 = 定时器 clearInterval → 0 调用**。**没有其他周期性调度**（主进程只有 3 个定时器：pulse 500ms→`orchestrator.pulseFrame()` 只发 `{kind:'pulse'}` 不动探针；chain 500ms→`runChainTier()` 只跑 tier **2**；panel 500ms→`runPanelTier()` 跑 tier 3。`runtime.ts:47-99`；`orchestrator.ts:1255-1258` `runChainTier` 只 `probesOfTier(2)`）。→ **面板不打开则这两条探针永不出手**。
3. **为什么在 dev/打包版会持续重试？**
   - **事实**：`BlackboxCorner.tsx:160-169` `report(bringupActive)` ——**每次 BlackboxCorner（挂在 AgentPage 的 `.agent-navbar` 右侧）挂载/演出未收束就 `panelVisibility(true)`**；而 `bringupActive` 未收束以前（`BRINGUP_TOTAL_SEC` ~2.5-3.5s）**tier3 开着**。→ 如果页面**反复重挂**（HMR/路由切换/状态刷新），每次都会重新跑 ~3s 的 tier3 风暴（~6 轮 × 2 条 = 12 组），但不会是「16:34:15→16:34:46 连续 31.1s」。
   - **事实**：panelVisibility 走 `createVisibilityGate` 的**租约 OR** ——`acquire` 只要「租约集非空」就 true。**如果 BlackboxHostRoot 内部 `open` state 因某原因卡在 true（面板开着没关）或 `panel` 租约泄漏（release 没兑现）**，tier3 就永久开着 → 500ms 无限风暴。**导出时间点（16:34:46）恰有一场 31.1s 连续风暴** → 与「面板开着」一致。**无法从本包看面板是否真打开**（rendererProbe 没报 `panelOpen`；`clusterTree.present=false` 是另一面；`u6Card.present=false`）——**导出未覆盖**（建议：blackbox snapshot 加 `panelVisibility` 当前值/租约集）。
   - **事实**：每次风暴都会在**桥 stderr** 落 2 行（`POST interrupt→HTTP 400` + `F701a-adopt WARNING` + `GET message→HTTP 404`），主进程 app 日志通过 `桥 stderr` 消息转写把它们照单全收（`app-error-digest.json` `桥 stderr` 175 组，跨 1 小时）。**日志放大**：每次 ~0.5s → 2 行 → tail 里 62 组占了 139/200 行（69.5%）。
   - **为什么 400 而不是 502**（即探针「硬编码的预期」与「实际响应」不一致）：
     - `POST /api/session/e35-errsem-invalid/interrupt` → 桥拿到 `session_id="e35-errsem-invalid"` → 调核 `POST /session/e35-errsem-invalid/abort` → 核因 `session_id 格式非法`（**非 `ses_*` 前缀**）在**入口校验层**返 `HTTP 400 EUREKA_BAD_REQUEST`（不是「会话不存在 404/核不可达 502」）。→ 探针 `expectStatus: [502,504]` **未命中** → 落 `http_4xx` 非 5xx 非 2xx → `field_missing` → verdict UNKNOWN（`executors.ts:52-56`）。
     - 对比 `archive/epoch-1-trae/documents/20260930_模块10_E35端点探活扩面.md` L130/131 的设计预期是「核不可达 → 502」（**核不可达**时是 502；**核可达但 id 非法**时核返回 400）。→ **这是「端点在核可达时的语义 = 400/404，而探针 expectStatus 只写了 502/504」的口径分叉**——探针这一侧永远 UNKNOWN，永不 ACTIVE，**也不触发 FAILED**（因为 4xx ∉ expectStatus 且非 ok）→ 没有告警、无人管，慢性刷屏。
     - **对照 `README.txt`「错误语义」**：`HTTP 400` + `session_id 格式非法` 来自核 `router.py`（合法 id 校验 `ses_` 前缀）；404 是 `EUREKA_SESSION_NOT_FOUND`（`router.py` `messages()` L3463 `raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在")`）。
4. **是不是产品级缺陷？——是（双重）**：
   - **缺陷 A（探针口径）**：两条哨兵探针 `expectStatus: [502,504]` 与「核可达但会话非法时实际返回 400/404」**不匹配** → 探针在健康核下永远 UNKNOWN（`field_missing`），**既无告警又无闭环**，**每 500ms 一轮**在日志/桥 stderr 上留下 2-3 行噪声（实测 119.7 组/min ≈ 7177 组/h 若全程开）。
   - **缺陷 B（tier③ 推断 + 日志污染）**：tier③ 的 `panelVisibility` 一旦为 true 就 500ms 无限打；`桥 stderr` 被逐条转写到 app 日志（`index.ts` 读的是 app log tail，把「桥 stderr」也算 error 指纹 → `app-error-digest` top 第 2 = 175 组）。→ **这是一条「慢性 400/404 风暴 + 日志噪声」。**
   - **对桥连接池/资源压力的证据**（`snapshot.processBus[BRG].detail.data.bridgeCounters` 导出时刻值）：`accepted=217`, `rejected=0`, `queueDepth=0`, `queueDepthMax=1`, `workerBusy=0, workerCapacity=24`, `connectionsBusy=7, connectionsCapacity=128`, `keepaliveRequests=7555`, `sseWriteFailures=0`, `sseWriteDrops=0`, `sseDeltaDrops=0`, `loopLagP50Ms=7.648, loopLagP95Ms=15.589`, `readCoalesceLeaders=1278 / readCoalesceCacheHits=181 / readCoalesceFreshBypasses=5`（coalesce 是 `/session/status` 读面计数，非 e35 探针端点）。→ **【推算】导出时刻连接池压力很轻（busy 7/128、queue 0）**；每小时 78 轮 × 2 条 ≈ 156 请求，量级不足以压垮池（`accepted=217` 为累计接入计数；`keepaliveRequests=7555` 含长连接复用的反复请求）。**但历史上有前科**：`archive/epoch-1-trae/specs/f20-abort-and-subagent-tooling/evidence/wave_live_report.md` L22/L64 记「e35-errsem-invalid 慢性重试风暴：桥日志 100,395 条 interrupt POST（2026-09-30 起 ~118/min 活跃期）」「疑为桥资源楔死诱因之一」。**当前实测 ~119.7/min 与历史 ~118/min 完全一致** → **同一慢性病至今未愈（ranked: 产品级缺陷，跨 3 个月未修）**。

### 4.5 风暴与本次 D_div 报错是否因果？

**【事实】（无源码级耦合）**：
- e35 探针走的是 **blackbox 主进程编排层**（`orchestrator.runPanelTier` → `createHttpExecutor` → `fetch` 到 `http://127.0.0.1:8770/api/session/e35-errsem-invalid/...`），**它不是渲染侧 `turnConvergenceSentinel` 的探针**（后者走 `probeKernelSessionBusyFromBridge` → `GET {bridgeBase}/api/session/{sid}/state`，`turnConvergenceSentinel.ts:179-230`），**两者端点不同**（`/interrupt`、`/message` vs `/state`）。
- 二者共用同一个桥进程（BRG）与同一个核；**桥/核若因 e35 风暴过载**，理论上可能拖慢 `/state` 探针 → 返回 error 或不可达 → `reachable=false` → **反而 suppresses D_div**（`reachable &&` 是必要条件，`turnConvergenceSentinel.ts:427`）。→ **【推算】e35 风暴与 D_div 不是「触发」关系，可能是「互相竞争」关系**。
- **【事实】导出时刻桥/核指标正常**（accepted 217 / rejected 0 / queueDepth 0 / connectionsBusy 7/128 / comm healthy rtt 3.57ms / kernel healthy=true），**未见桥资源被风暴打爆的即时迹象**。
- **【事实】时间线重合**：tail 风暴 16:34:15.128→16:34:46.217 恰覆盖 #5 回合静默窗（16:34:14.636→16:34:38.395）+ 之后 8s（至导出）。**时间重合 ≠ 因果**——两者都由「黑盒面板开着 + 该时段活跃」这一共同背景导致。

**结论**：
- **因果（对 D_div 报错）**：**不可判定**（无证据链；按源码耦合性看「不是触发者」）。需要在 issue 里写：「e35 探针风暴与本次 TurnConvergenceError 无源码级耦合；同窗出现，不能断定因果；但它是独立的**慢性产品缺陷**（噪声 + 桥请求压力 + 探针永远 UNKNOWN）应单独提 issue」。
- **是否产品级缺陷（e35 风暴本身）**：**是**——（A）探针 expectStatus 口径与真实响应（400/404）不匹配 → 探针永不 ACTIVE；（B）每次 tier③ 开窗 500ms/轮 × 2 探针 → 119.7 组/min 日志噪声；（C）历史上曾被指为桥资源楔死诱因之一（`wave_live_report.md`）。**建议 issue 立项（独立于 TurnConvergenceError）**。

---

## 五、其它现场异常（只列事实 + 判读）

| # | 异常 | 事实（来源字段/行） | 与本次报错因果？ | 理由 |
|---|---|---|---|---|
| 1 | `target-diagnostics.json overall=degraded`（warningCount=8） | `target-diagnostics.json:181-182` `overall.status="degraded"`；`warnings` 数组 8 条（L183 起） | **无** | degraded 是**文件清单静态比对**（manifest 20 模块 vs 实盘 19 目录 + 文件数差），与 runtime 回合/渲染无关；未参与任何 D_div 判定 |
| 2 | 缺 `模块5p_Subagent治理域` | `target-diagnostics.json:26` missingModules `["模块5p_Subagent治理域"]` | **无** | U5p 在 eureka 配置里为 `ABSENT（启用条件 S5 首次启用）`（`moduleMatrix.cells[U5p].enabledWhen="S5 首次启用"`）；未启用模块不参与运行时，不影响回合 |
| 3 | 7 个模块文件数漂移（合计 -11） | `target-diagnostics.json:33` `fileCountDiff=-11`；`fileCountDrift` 逐项：模块0_核适配层 79→78 (-1)、模块1 4→3 (-1)、模块2 12→10 (-2)、模块3 30→28 (-2)、模块5 4→2 (-2)、模块6 3→2 (-1)、模块7 3→2 (-1) | **无** | 同 #1，manifest（构建期目录清单）与实盘（含临时 .pyc/.bak 过滤/运行期产物）的静态差异；`target-diagnostics.test.ts` 专测此面；无运行时语义 |
| 4 | i18n `eureka.contextUsage.attributedModel` ×1183 | `app-error-digest.json:19-20`；first 2026-12-29T07:26:26Z → last 08:34:46Z（**1h8m20s**，≈0.29 次/s） | **无** | 【事实】i18n key 缺失 → `i18n/index.ts:91` `missingKeyHandler` 走 `logger.error("Missing key: ...")`；`ContextUsageCup.tsx:188` 调用 `t('eureka.contextUsage.attributedModel', {defaultValue:'归属模型'})` —— **有 defaultValue 兜底，UI 正常显示「归属模型」**，只是 `saveMissing:true` 触发错误日志。见 §5.1 |
| 5 | `Failed to update memory config: Cannot use 'in' operator ...` ×6（warn） | `app-error-digest.json:63-64`；07:26:26Z→07:59:21Z；`MemoryService.ts:230` `logger.warn('Failed to update memory config:', error)` | **无** | 启动期 memory config 更新（`useAppInit.ts:250` `memoryService.updateConfig().catch(...)`），是启动路径的配置形状问题（`provider` 在 undefined 中），与当前回合无关、且仅 6 次（启动期） |
| 6 | `本地模型 IPC 失败` ×3（error） + `本地降级模型启动失败` ×1 | `app-error-digest.json:107-108` / `239-240`；**16:26:58 全部一次性**（07:26:58Z → CST 15:26:58） | **无** | 事实：`no local model backend available: cuda/vulkan --list-devices 无输出; cpu: health check timeout on port 49517` → 本地模型后端不可用 → 降级到远端模型（后续有 session.model.selected + deepseek 正常会话）。启动时点，与本次报错无关 |
| 7 | `Agent session history unavailable`（warn×4 / error 若干） | `app-error-digest.json:74-75`、`:85-86`、`:96-97`、`:118-119`、`:129-130`；**08:13:59Z→08:20:11Z**（CST 16:13:59→16:20:11）；sessionId `session_1798529735900_rpnm87970`（**不在 tree 5 节点里**） | **无（直接）/ 不可判定（间接）** | 该 session 是**旧会话**（`1798529735900` = 15:05:35 CST 建立，早于本包窗口）；报错形式是 `fetch-error`（获取历史失败），发生在 16:13:59→16:20:11（既不在报错回 #5 的 16:33:46+ 窗口，也不在 16:34 静默窗）。**不构成** #5 回合的因果；【推断】可能与该旧会话在 16:15 左右被清理有关（见 §1.2 #2：16:15:24 环「会话消失 ses_i6xg」）—— 但**不可判定** |
| 8 | `Missing key: eureka.model.missing` / `missingHint` ×14 各 | `app-error-digest.json:41-42` / `52-53`；07:34:45Z→07:35:36Z | **无** | 同 #4 的 i18n 缺 key 类；**只出现 51 秒**（启动后一次模型选择窗），之后无 → 与 16:34 报错窗口相隔 1 小时 |
| 9 | `Missing key: agent.idePanel.treeDegraded` ×1 | `app-error-digest.json:195-196`；08:08:55Z（16:08:55） | **无** | 与 #10 同刻（watcher host unavailable 触发）；i18n 缺 key |
| 10 | `ide-panel listTree degraded: watcher host unavailable, watch skipped` ×1 | `app-error-digest.json:184-185`；08:08:55Z（16:08:55）；`error: Error: [watcherHostClient] child exited`；`root: 电脑管家` | **无（直接）** | 见 §5.4 WCH=UNKNOWN 同源；watcher 子进程 exited → ide-panel 降级；与回合/核无关。**注**：`bringup.log` 的 WCH 行 `readyAtMs=1798531738555`＝**16:08:58.555 CST**，`sinceStartMs=574058`（自 15:59:24.497 起算）—— 与 error digest 的 16:08:55（watcher host unavailable）**仅相隔约 3.5s**（先 child exited 报 16:08:55，后 bringup 记 WCH ACTIVE 16:08:58.555）→ 【事实】watcher 子进程在 16:08:55 前后 exited |
| 11 | `app_log_tail.txt` 中文乱码（U+FFFD） | 139/200 行含 U+FFFD；例：`�ŽӴ����쳣 POST interrupt` | **无（成因是日志编码，非产品逻辑）** | **事实**：原字 = UTF-8 解码失败的 GBK 字节链。**实证**：Python `'桥接处理异常'.encode('gbk')` = `b'\xc7\xc5\xbd\xd3\xb4\xa6\xc0\xed\xd2\xec\xb3\xa3'`，**逐字节与日志中的乱码片段一致**（本报告附脚本 `laneC_stats.py` 的 `garbled` 实证）。→ **【事实】桥 stderr（Python 子进程）在 Windows 上以 GBK/cp936 写 stderr → 主进程按 UTF-8 读 → 乱码**。**非业务缺陷**（只是显示层），但会污染 error digest 的可读性。 |
| 12 | `[bb-probe] t+1500ms / t+5000ms / module-eval / module-top` ×2 各 | `app-error-digest.json:140-141,151-152,162-163,217-218,261-262`；07:26:29Z→07:59:29Z | **无** | 【事实】`blackboxHost.ts:89-100` **临时诊断插桩**（文件头注：「[f9 T8 诊断插桩 · 临时 · 观测完整体移除]」），用 `logger.error` 级别绕过 dev 过滤 → 被计入 error digest。**已知临时插桩残留**。 |
| 13 | `Failed to parse existing opencode.json; starting fresh`（warn×1） + `custom-minapps.json ENOENT`（error×1） | `app-error-digest.json:206-207`（08:08:00Z）/ `272-273`（07:26:25Z） | **无** | 【事实】ENOENT 型初始化缺省文件；启动时点。`sessions.workspace_key already exists (or ALTER failed)`（`:250-251`，07:26:30Z）= SQLite ALTER 幂等失败（列已存在），warn 级 |
| 14 | `Error listing models:` ×1（08:33:48Z）+ `eureka agent 请求网络异常 fetch failed` ×1（07:59:24Z） | `app-error-digest.json:173-174` / `228-229` | **不可判定** | `Error listing models` 发生在 16:33:48 CST（比 #5 回合开始 16:33:46 晚 2s）；可能与 `deepseek-flash` 模型列表拉取失败有关；但只有 1 次且无 stack 上下文（digest 截断），**不能断定与 #5 回合的因果**。`请求网络异常 fetch failed` 在 15:59:24（会话创建时点，与 `hydratedAtMs=15:59:24.359` 同刻），启动自检 |
| 15 | `turnTrace.admitted` 全为 null | `snapshot.turnTrace.turns[*]` **无 `promptAdmittedAtMs` 键** | **无** | 结构性（见 §3.2）：legacy V1 事件流不发 `session.next.prompt.admitted`/`session.next.prompted` 这两个 event → 两个字段恒 null（`orchestrator.ts:859-864` 注释已明记）。**是已知观测面限制，不是故障** |
| 16 | `anomalies.json` items=[] | `anomalies.json` items 空；detectors 三个 evaluated（`swallowed_request` 因 `route_trace_absent` 缺席） | **无** | 【事实】「检出器都跑了但 0 条」——须与 `detectors[*].state=evaluated` + `absentReasons` 并读，**absent ≠ 无异常**（`README.txt`「异常检出」节明示）；不代表无问题 |

### 5.1 i18n 1183 次的具体成因（补充）

- **事实**：`ContextUsageCup.tsx:188` `t('eureka.contextUsage.attributedModel', {defaultValue:'归属模型'})` —— 但 `zh-cn.json` / `en-us.json` / `zh-tw.json` 的 `eureka.contextUsage` 块（`zh-cn.json:2025-2055`）**没有 `attributedModel` 键**。
- **事实**：`i18n/index.ts:89-93` `saveMissing: true` + `missingKeyHandler: (_1,_2,key) => logger.error('Missing key: '+key)`。
- **事实**：该 Popover（`ContextUsageCup` 悬浮/点击展开的详情面板）里 `attributedModel` 行每次渲染都会调一次 `t(...)` → **每次渲染就 logger.error 一次**；1183 次 ≈ 该行被渲染 1183 次（会话数 × 每消息刷新）。**无 UI 故障**（defaultValue 兜底显示「归属模型」）。
- **判读**：**【事实】是 i18n 缺 key 的日志噪声（产品级小缺陷：key 缺失 + saveMissing 把 miss 转 logger.error）；无功能影响。** 与本次报错**无因果**。

### 5.2 `target-diagnostics degraded` 的拆解

- `modules.manifestModules=20 / actualModuleDirs=19`；`fileCountDiff=-11`；`countsMatch=false`。
- 7 项漂移全在「模块 0/1/2/3/5/6/7」，且**差值都是负（实盘比 manifest 少）**（`target-diagnostics.json` fileCountDrift 数组）。`README.txt` 同文。
- **判读**：manifest（构建期冻结清单，`modules/manifest.json`）与「用户机器实际安装的 modules 目录」的比对；`missingModules=[模块5p_Subagent治理域]` 是「默认 S5 才启用」的模块（`moduleMatrix` U5p `enabledWhen="S5 首次启用"`）。**全部是静态文件清单口径，与 runtime 无因果**。
- **【推断】为什么少 11 个文件**：很可能打包时过滤/精简（sS5 才启用的模块文件未打入，或 .d.ts / 测试文件被剔）。→ **非本次故障因果**。

### 5.3 `本地模型 IPC 失败` / `Failed to update memory config`

- **事实**：`本地模型 IPC 失败` 3 次（16:26:58，即 15:26:58 CST）— 同一秒发生 3 次 `no local model backend available: cuda: llama-server --list-devices returned no output; vulkan: ... no output; cpu: health check timeout on port 49517`；`本地降级模型启动失败` 1 次（同刻）。**只在启动后 1 分钟内的同一时刻，此后 1 小时再无**。→ 本地模型后端本机缺失（依此用户机无 GPU/llama-server 未就绪）→ 随后用远端模型（`session.model.selected` seq 149 在 16:33:08.918）。→ **与 #5 回合报错无因果**。
- `Failed to update memory config: Cannot use 'in' operator to search for 'provider' in undefined` 6 次（07:26:26Z → 07:59:21Z）；来源 `MemoryService.ts:230`（catch 后 `logger.warn`）+ `useAppInit.ts:250`。→ 启动期配置，`provider` 字段为 undefined 时的类型检查 bug（`'provider' in undefined`）。**与 #5 报错无因果**。

### 5.4 `watcher UNKNOWN`（链位 5）

- **事实**：`chainLine.state="continuous"`（`snapshot.chainLine`），但 `processBus[WCH]` = `{state:"UNKNOWN", latencyMs:null, asOfMs:1798533286033}`（`snapshot.processBus[4]`）；`README` 5 链位：`WCH UNKNOWN 末次应答 —`。
- **事实**（判定来源）：`probes.registry.json` `WCH-HEARTBEAT` 的 `enabledWhen="watcher_host_enabled===true"`；`blackbox/index.ts:197` 注：`watcher_host_enabled：宿主已构建（面板至少打开过一次）即视为启用；从未构建 → 未启用 → WCH 链面 UNKNOWN（诚实：无真相面）`；`index.ts:175` `WatcherHostEnabled: idePanelService.getWatcherHealthSnapshot() !== null`。
- **事实**：`app-error-digest` 有 `ide-panel listTree degraded: watcher host unavailable, watch skipped`（16:08:55）→ 那时 watcher **曾**存在但 `child exited`。
- **判读**：**【推算】WCH=UNKNOWN 来自 `getWatcherHealthSnapshot() === null`**（即 watcher 健康快照当前未取到）——**不是「断链」而是「无真相面 / 从未构建或已退出」**。**不影响链线判定**（`chainLine.state=continuous` 是渲染层按 pulseAge 判的，与 WCH 无直接绑定；WCH 只是 5 个链位之一，其 UNKNOWN 不会把 continuous 拉成 broken——`chainLine` 的 continuous 来自 pulseAge 512ms < T_path_ok_ms 1500）。**与本次报错无因果**。

---

## 六、rendererProbe / chainLine / processBus（渲染层、桥、核健康判定）

### 6.1 数据（`snapshot.rendererProbe`，L2208 起；`snapshot.chainLine` L494；`processBus` L11 起）

| 项 | 值 | 判定 |
|---|---|---|
| asOfMs | 1798533285523 → **16:34:45.523 CST**（比导出早 735ms） | — |
| visibility | visible | 页面可见 |
| pulseAgeMs | 512 | `< T_path_ok_ms=1500` → **通路正常** |
| lineState | continuous | **链线连续** |
| longTaskCount | 73（长任务累计） | 导出时点累计 73 次（1Hz 上报周期内） |
| longTaskMaxMs | 129 | — |
| elDelayP50Ms / P99Ms | 63 / **129** | 事件循环延迟 p50=63ms、p99=129ms（**非「卡顿死锁」级**，但 63ms p50 偏高？——对比：APP 主进程 `elP99Ms=109.18`；BRG loopLagP95=15.589；这 129ms 是**渲染层** elDelay，量级与 longTaskMax 一致） |
| hydratedAtMs | 1798531164359 → **15:59:24.359** | 首屏水合时刻（与 bringup startedAt 15:59:24.497 几乎同刻） |
| blankSuspected | false | 无白屏嫌疑 |
| activeSessionId | `session_1798532452202_sob7a90jm`（= `ses_63km...` 节点4） | 当前活动会话 = 标题「借来电脑清理并卸载软件」那条（**不是 #5 的 ses_tf76**） |
| messageCount | 6 | 当前活动会话消息数 |
| historyUnavailableBannerPresent | false | 不显示「历史不可用」 |
| promptSubmit | intent=true, accepted=true, error=null, atMs=1798533225761（**16:33:45.761**）, submitCount=6, failCount=0 | 6 次 submit 全 accepted（0 fail）——**注意 16:33:45.761 是 #5 回合 prompted 16:33:46.144 的前 383ms** |
| clusterTree | present=false, nodeCount=0, … | 集群树面板关闭（未打开） |
| reportAgeMs | 735 | < 1Hz（1000ms）→ **上报节拍未断** |
| treeNodesLoaded=51 / editorOpenCount=0 / revealRequests=0 | — | — |

### 6.2 三链位 / 全链位（processBus）

| 链位 | member | state | latencyMs | 关键 detail |
|---|---|---|---|---|
| 1 | APP | ACTIVE | 0 | `elP50Ms=108.79, elP99Ms=109.18, apiListening=true, apiPort=23333, apiHost=127.0.0.1` |
| 2 | KRL | ACTIVE | 1 | `healthy=true`；`events_appended_total=839, rejected_total=3, terminal_total=4, queue_depth=0, event_append_lag_ms=7699, interrupts_total=8, lease_conflicts_total=3, stale_busy_heal_rounds_total=410` |
| 3 | BRG | ACTIVE | 9 | `kernelChannel="up"`, `readiness.ready=true`, `reasons=[]`；`bridgeCounters`: accepted=217, rejected=0, queueDepth=0, queueDepthMax=1, workerBusy=0, workerCapacity=24, sseWriteFailures=0, sseWriteDrops=0, sseDeltaDrops=0, sseClientBusy=2, sseClientCapacity=48, connectionsBusy=7, connectionsCapacity=128, keepaliveRequests=7555, keepaliveIdleClosed=6, terminalNativeFrames=12, terminalCanonicalEmitted=6, terminalLegacyEdgeEmitted=6, terminalPumpSubscribers=2；`b7.state=running, integrity=ok, lagMs=31339`；`f34_guard alive=true fresh=true heartbeatAgeMs=5084 < 15000`；`comm.bridge_to_kernel.state=healthy rtt_ms=3.57 success_rate=1` |
| 4 | RND | ACTIVE | 0 | `loading=false, rendererCount=1, memoryKB={workingSet 386404, peak 462916, private 323200}` |
| 5 | WCH | UNKNOWN | null | （见 §5.4） |
| 6 | DEV | ABSENT | null | `enabledWhen="mode==='dev'"` —— **但 instance.json mode="dev"**（§6.4 备注） |

### 6.3 判定

- **渲染层健康**：`lineState=continuous`、`pulseAgeMs=512 < 1500`、`blankSuspected=false`、`reportAgeMs=735 < 1000`（1Hz 上报未断）→ **无卡死/断链证据**。`longTaskCount=73 / max 129ms / elDelayP99=129ms` = **存在中等长任务（最大 129ms）但未持续 >1s 级卡顿**；p50=63ms 偏高但非死锁。→ **【判读】导出时点渲染层未见「卡顿/断链」**。
- **桥健康**：`BRG.state=ACTIVE latencyMs=9`、`accepted=217/rejected=0/queueDepth=0/workerBusy=0`、`sseWriteFailures=0/sseWriteDrops=0/sseDeltaDrops=0`、`b7.integrity=ok`、`comm.state=healthy rtt 3.57ms`、`f34_guard alive+fresh`。→ **【判读】桥健康**；但 `keepaliveRequests=7555` 与 `loopLagP95=15.589ms` 属正常偏中。
- **核健康**：`KRL.state=ACTIVE latencyMs=1`、`healthy=true`；`interrupts_total=8`、`lease_conflicts_total=3`、`event_append_lag_ms=7699`（**单点需注明：这个 7.7s 的 append lag 值可能是累计/滑动窗口值，字段语义导出未注**）、`stale_busy_heal_rounds_total=410`。→ **【判读】核健康**，仅有上述两个计数（interrupts=8 里含 e35 探针的 POST interrupt？——**推断**：e35 每次 POST interrupt 都会调核 abort → 可能记入 `interrupts_total`，但 `interrupts_total=8` 远小于 62 次 POST → **说明 POST interrupt 在核入口 400 时未达「执行中断」**，未污染该计数）。
- **【事实】导出时点三链（APP/KRL/BRG/RND）全 ACTIVE，无断链**。

### 6.4 备注（发现两处字段口径需向主线程提示）

1. **`instance.json mode="dev"` 但 `DEV` 链位 = ABSENT**（`enabledWhen: mode==='dev'`；`snapshot.processBus[5].state=ABSENT`）。→ 可能「mode=dev」是实例标签而非 `isDev` 运行时判定（`index.ts` 的 `enabledContext` 的 `isDev` 取自别处）；导出未覆盖二者差异 → 标注为**不可判定（导出未覆盖）**。**非本次因果**。
2. **`snapshot.meta.distMd5 = {blackbox:null, idePanel:null}`**（README「dist md5」同）→ **导出未覆盖**（无法校验打包 dist 与源的一致性）。
3. **`snapshot.turnTrace` 的 `endedAtMs` 在 `turnTrace#4`（16:33:19.964）与 timeline 后续事件（16:33:20.067 bash、16:33:31.270 idle）并存** → 「回合结束判定」与「内核事件」粒度不同（回合终态=step.ended + tool-calls），不是矛盾——仅是口径差。

---

## 七、未覆盖 / 不可判定清单（诚实缺席，供 issue 作者引用）

1. **渲染侧 D_div 探针历史（probeStats / 每次 tick 的 `/state` 结论 / 上次 fire 时刻）** —— 导出未覆盖。→ 无法从本包定案「D_div 是在哪个窗口、核 busy 还是 idle 时触发」。
2. **渲染侧 `lastEventAt` 序列（`noteChunk` 时刻）** —— 导出未覆盖。→ 无法判断 #5 回合渲染侧是否收到 16:33:46–16:34:14 的帧。
3. **面板是否确实打开（blackbox panelVisibility 当前值 / 租约集）** —— 导出未覆盖。→ e35 风暴的「tier③ 为什么开」缺直接证据（只能由 31.1s 连续 500ms 风暴反推）。
4. **prompt 文本 / 消息内容（含「从 github 下载 flclash」）** —— 隐私口径 #9 结构性排除。→ 无法确认 #5 回合 = flclash 任务。
5. **`meta.distMd5` 为 null** —— 导出未覆盖。→ 无法校验 dist/源一致性。
6. **`turnTrace.promptAdmittedAtMs` 恒 null** —— 结构性（legacy V1 不发 admitted 事件）。→「admitted 全 null」**非异常**。
7. **`bridge` 的 `b7.lagMs=31339` / `kernel event_append_lag_ms=7699`** 字段语义未注 —— 可读数值但含时窗不明，不据此判「lag 异常」。

---

## 八、脚本与复算

| 文件 | 用途 |
|---|---|
| `evidence/issue_flclash_20261229/laneC_stats.py` | 主脚本：§1 事件时序表（UTC+8 / UTC 双标）、§2 静默窗口 + >15s 标记、§3 状态迁移、§4 kernel busy 区间、§5 turnTrace、§6 tree、§7 envelope 摘要、§8 e35 风暴统计（含 0.5s 频率与 =119.7/min）、§9 app-error-digest 全 24 组、§10 rendererProbe/processBus、§11 >15s 窗口 × kernel busy 交叉 |
| `evidence/issue_flclash_20261229/laneC_stats2.py` | 辅助：`app_log_tail.txt` 消息类型计数（桥 stderr 139 / i18n 9 / 其它） |
| `evidence/issue_flclash_20261229/laneC_stats3.py` | 补充：turnTrace 逐条 + busy 区间 + 频率核算（i18n 0.29/s；桥 stderr 2.9/min 均值 vs tail 实测 119.7/min → 间歇性风暴） |

**复算**：`python evidence/issue_flclash_20261229/laneC_stats.py`（全量）；`laneC_stats3.py`（窗口与频率）。

**核验要点**：
- `timeline.jsonl` 200 事件 == `snapshot.eventTail.events` 200 事件（`laneC_stats.py` §0 自检：`equal=True`）。
- 静默窗口**先按 atMs 排序**后再算（避免 seq 乱序将 0s 误算成 23.76s/ 把 16:34:14 seq 221 与 16:34:38 seq 220 之间的原序给出「假窗」）。
- 所有时间由 `datetime.fromtimestamp(ms/1000)` + CST(+8)/UTC 双标，未手工加减。

---

**（本轮为 Lane C 只读产出，未改任何被测文件；等待主线程综合进 GitHub issue。）**
