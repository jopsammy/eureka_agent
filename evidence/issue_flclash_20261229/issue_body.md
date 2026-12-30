:::zh
## 现象
Windows 打包版 1.0.0-o，Eureka 模式。让 agent「从 github 下载 flclash」，运行中途界面报错并结束回合：

```
错误名称: TurnConvergenceError
错误信息: 回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。
堆栈:
    at buildTurnConvergedError (…/out/renderer/assets/useAgentClient-CjG2AWwl.js:159127:18)
    at fallback$1 (…/out/renderer/assets/useAgentClient-CjG2AWwl.js:161899:26)
    at …/out/renderer/assets/useAgentClient-CjG2AWwl.js:161908:6
```

同一回合内另有多次 bash 工具失败（19.9s / 23.8s），与「连不上 GitHub」吻合——那是工具层失败，和本条报错是两回事。

:::en
## Symptom
Packaged Windows build 1.0.0-o, Eureka mode. Asking the agent to "download flclash from github" aborts the turn with a visible error:

```
错误名称: TurnConvergenceError
错误信息: 回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。
堆栈:
    at buildTurnConvergedError (…/out/renderer/assets/useAgentClient-CjG2AWwl.js:159127:18)
    at fallback$1 (…/out/renderer/assets/useAgentClient-CjG2AWwl.js:161899:26)
    at …/out/renderer/assets/useAgentClient-CjG2AWwl.js:161908:6
```

Several bash tool calls in the same turn also failed (19.9s / 23.8s), consistent with GitHub being unreachable; those are tool-level failures, separate from this error.

:::zh
## 环境与现场数据
- 构建：1.0.0-o，`isPackaged=true`，win32/x64，`instanceTag=dev-default`，`mode=dev`，`offset=0`。
- 端口（`target-diagnostics.json`）：api 23333、kernel 23336、bridge 8770、HSG 8779，均 listening。
- 现场包：`blackbox_20261229_163446.zip`（导出时刻 2026-12-29T08:34:46.258Z，即北京时间 16:34:46.258）。
- 出错回合：内核会话 `ses_tf76dnpmbycnq2fexz65zlf4`（cherry 会话 `session_1798533213667_j37cw3aon`，名称「未命名」）的 `#5` 回合（`turnTrace.turns[4]`）。
- 时间线（北京时间，来自 `timeline.jsonl` / `state-timeline.json`）：

| 时刻 | 事件 |
|---|---|
| 16:33:46.144 | `message.user` / `session.status busy`（#5 开始） |
| 16:33:50.367 | 首个工具（bash / websearch） |
| 16:34:12.451 | `tool ✗ bash · 19.9s` 与 `tool ✓ webfetch · 19.8s` |
| 16:34:14.636 | 最后一个事件：`stream 生成 ×4` / `step.ended finish=tool-calls` / `status busy` |
| **16:34:14.636 → 16:34:38.395** | **静默 23.759s（> D_div 的 15s 阈值）** |
| 16:34:38.395 | `tool ✗ bash · 23.8s`（×2）与 `status busy ×3` |
| 16:34:46.258 | 导出；期间无更多事件 |

:::en
## Environment and field data
- Build: 1.0.0-o, `isPackaged=true`, win32/x64, `instanceTag=dev-default`, `mode=dev`, `offset=0`.
- Ports (`target-diagnostics.json`): api 23333, kernel 23336, bridge 8770, HSG 8779, all listening.
- Field bundle: `blackbox_20261229_163446.zip` (exported 2026-12-29T08:34:46.258Z, i.e. 16:34:46.258 CST).
- Failing turn: kernel session `ses_tf76dnpmbycnq2fexz65zlf4` (cherry session `session_1798533213667_j37cw3aon`) turn `#5` (`turnTrace.turns[4]`).
- Timeline (CST, from `timeline.jsonl` / `state-timeline.json`):

| Time | Event |
|---|---|
| 16:33:46.144 | `message.user` / `session.status busy` (turn #5 starts) |
| 16:33:50.367 | first tool (bash / websearch) |
| 16:34:12.451 | `tool ✗ bash · 19.9s` and `tool ✓ webfetch · 19.8s` |
| 16:34:14.636 | last event: `stream` / `step.ended finish=tool-calls` / `status busy` |
| **16:34:14.636 → 16:34:38.395** | **23.759s of silence (> the 15s D_div threshold)** |
| 16:34:38.395 | `tool ✗ bash · 23.8s` (x2) and `status busy ×3` |
| 16:34:46.258 | export; no further events |

:::zh
## 已证实的报错路径（逐帧对应源码）
栈上三帧与源码逐条对齐（打包产物 `useAgentClient-CjG2AWwl.js` 与本仓 `cherry-studio-v1.9/src/**` 同文）：

1. **文案 → `D_div`**：错误文本与 `TURN_CONVERGED_TEXT.D_div` 逐字一致（`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts:236`），不是 `D_ack` / `D_self` / `D_end`。
2. **`buildTurnConvergedError`**（产物 159127）：`turnConvergenceSentinel.ts:241-244`。
3. **`fallback$1`**（产物 161899）：SSE 路径 `onConverge` 里的 `fallback` 闭包，`cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1519-1524`。
4. **第三帧**（产物 161908）：`connectionRecoveryCoordinator.tryResumeOnSentinel(...).then(outcome => …)` 里头，**`outcome` 不在 `{resumed, settled, busy}` 且消息仍活跃**时调 `fallback()`（`messageThunk.ts:1532-1538`）。即：不是开关关闭/无绑定的直落分支，也不是 `.catch` 分支，也不是 channel 路径。

`D_div` 的触发是五个条件的合取（`turnConvergenceSentinel.ts:424-434`）：

- `hadExecutionEvidence`（收到过非 `raw init` 的 chunk）；
- 定向探针 `GET {bridge}/api/session/{sid}/state` **可达**；
- `kernelSessionId` 非空；
- 探针判**非 busy**（`state ∈ {idle, terminal}` 或 **HTTP 404**；`running/stopping` 或 `active=true` 判 busy；其他情况/形状漂移按 `reachable=false` 失败关闭）；
- `now - lastEventAt >= 15_000ms`（`T_DIV_MS`，`:96`；轮询 5s 一拍）。

:::en
## Confirmed error path (frame-by-frame against source)
All three stack frames map to source (bundled `useAgentClient-CjG2AWwl.js` matches `cherry-studio-v1.9/src/**` in this repo):

1. **Text → `D_div`**: the message matches `TURN_CONVERGED_TEXT.D_div` verbatim (`cherry-studio-v1.9/src/renderer/src/services/messageStreaming/turnConvergenceSentinel.ts:236`), not `D_ack` / `D_self` / `D_end`.
2. **`buildTurnConvergedError`** (bundle line 159127): `turnConvergenceSentinel.ts:241-244`.
3. **`fallback$1`** (bundle line 161899): the `fallback` closure inside the SSE-path `onConverge`, `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1519-1524`.
4. **Third frame** (bundle line 161908): inside `connectionRecoveryCoordinator.tryResumeOnSentinel(...).then(outcome => …)`, the branch where **`outcome` is not in `{resumed, settled, busy}` and the message is still active** calls `fallback()` (`messageThunk.ts:1532-1538`). So it is neither the flag-off/no-binding direct branch, nor the `.catch` branch, nor the channel path.

`D_div` fires on a conjunction of five conditions (`turnConvergenceSentinel.ts:424-434`):

- `hadExecutionEvidence` (some non-`raw init` chunk was received);
- the directed probe `GET {bridge}/api/session/{sid}/state` is **reachable**;
- `kernelSessionId` is non-empty;
- the probe says **not busy** (`state ∈ {idle, terminal}` or **HTTP 404**; `running/stopping` or `active=true` is busy; anything else / shape drift is fail-closed `reachable=false`);
- `now - lastEventAt >= 15_000ms` (`T_DIV_MS`, `:96`; 5s poll cadence).

:::zh
## 为什么误报：两类结构性缺口（代码级）
### 1) 导出里核在静默窗内一直是 busy，与 D_div 的前置矛盾
`state-timeline.json` 显示 `ses_tf76…` 自 16:33:46.144 起 `null→busy`，到导出时仍 busy；`timeline.jsonl` 末尾 `status busy ×3` 也在 16:34:38.395。也就是说，那 23.759s 静默窗内「核已收口」并不成立（那一刻 `bash · 23.8s` 正在跑）。而 D_div 要求探针判「非 busy」——**目标机到底是哪一条路径给了这个「非 busy」答案，导出包没有渲染侧探针历史，无法钉死**（见「待补证据」）。

正常情况下核/桥的 busy 真值链路是自洽的（代码已核）：
`execution.py:3902-3915`（受理即 `sess.state=busy`）→ `execution.py:1407`（`frame()` 原样输出 state）→ `router.py:2575-2590`（`state()` 同步 shard 后返 `meta.frame()`）→ `u0_kernel_adapter.py:5710-5711`（compat 映射 `busy→running, active=true`）→ 渲染层 `busy=true`。

能给出「非 busy」的代码级条件路径（均带行号，逐条见附表）：
- **404 被渲染层当作「核已收口」**：`router.state()` 在 `meta` 丢失且存在性探针为假时抛 404（`router.py:2551-2555`）→ `u0_kernel_adapter.py:6021-6022`（`TX_NOT_FOUND`）→ 桥 404（`u0_http_bridge.py:5830-5831`）→ 渲染层 `turnConvergenceSentinel.ts:186-190` 对 404 直接 `{reachable:true, busy:false}`。**404 是唯一被当成「已知非 busy」的错误码**，其余 5xx 都是 `reachable=false`（不会触发 D_div）。
- **router 走 durable/readmodel 只读帧**：`router.py:2551-2558`、`3115-3276`、`3289-3393`，其 `state` 取派生面 `rm_session.state`（非权威）；若 readmodel 投影抛 `ProjectionError` 导致 `catch_up` 反复失败，`rm_session.state` 会固化为陈旧值（`readmodel/projector.py:1387-1500`、`router.py:2838-2879`）。
- **shard 内存丢失后 `_rebuild_readonly` 一律回 `idle`**（`execution.py:2469`；`active_session_ids` 只扫内存 `_sessions`，`execution.py:8447-8457`）——本现场不吻合（23.8s 后仍有 bash 结果回来，worker 存活）。
- **stale-busy 自愈按 lease 到期时间（非进度时间）判定**并在失活时把回合写成 `interrupted`（`router.py:1160-1324`，默认启用，10s 一拍；判定看 `lease.state∈{active,draining} ∧ expires_at_ms>now_ms`）。正常续租 2.5s/次 + `live_busy`/meta-busy 双闸 + 扫描不完整整轮跳过，本现场不符。
- **`_sync` 无锁写共享 `SessionMeta`，`state()` 尾读 `meta.frame()` 存在并发乱序面**（`router.py:1405-1473`、`2588-2590`）——只在 idle↔busy 跃迁瞬间可能。
- **两条探针不同源**：D_div 用定向 `/api/session/{sid}/state`（无缓存），`tryResumeOnSentinel` 的 `reconcileKernelTruth` 走全表 `/api/session/status`（桥侧有 500ms 读合并缓存，`u0_http_bridge.py:9501-9507`）+ `/message` 投影（`kernelTruth.ts`）。两者在边界瞬间可能给出相反结论。

### 2) 即使是「真·核空闲」，`tryResumeOnSentinel` 也几乎不可能恢复成功，必然落成这条报错
`tryResumeOnSentinel` 只有拿到 `attribution === 'done'` 才可能返回 `resumed`（`connectionRecoveryCoordinator.ts:510-518`）；`done` 需要 `classifyKernelTraces` 看到「已完成」证据：消息 `time.completed !== null` 或 content 里有 `step-finish` part（`kernelTruth.ts`）。

但默认 Prokaryon 核下这两个证据都不存在：
- `/api/session/{sid}/message` 投影只写 `info.time = {created}`，**不写 `completed`**（`modules/模块0_核适配层/u0_kernel_adapter.py:2465-2467`）；
- 核执行面不产 `step-finish` / `step-start` part（`modules/模块i_EurekaProkaryon` 全仓 grep 零命中；适配器里虽有该分支 `u0_kernel_adapter.py:2602`，但输入里没有）。

于是 `attribution` 只能落到 `truncated` / `absent` / `unreachable` → `tryResumeOnSentinel` 返回 `fallback` → 栈上 161908 那一帧落 `fallback$1()` → 用户看到「回合中断…可重试」。也就是说：**在当前默认核下，只要 D_div 被触发一次，就必然变成一条可见报错，而不存在「静默恢复」的路径**。

:::en
## Why it misfires: two structural gaps at code level
### 1) In the export the kernel stays busy through the silent window, contradicting D_div's precondition
`state-timeline.json` shows `ses_tf76…` going `null→busy` at 16:33:46.144 and still busy at export time; the tail of `timeline.jsonl` also has `status busy ×3` at 16:34:38.395. So during that 23.759s silence "the kernel has closed the turn" is false (a `bash · 23.8s` call was running). D_div requires the probe to report "not busy" — **which path returned that "not busy" answer cannot be pinned from the bundle because renderer-side probe history is not exported** (see "Evidence still missing").

On the normal path the kernel/bridge busy truth is consistent (verified in code):
`execution.py:3902-3915` (`sess.state=busy` set at admit) → `execution.py:1407` (`frame()` returns state as-is) → `router.py:2575-2590` (`state()` syncs from shard then returns `meta.frame()`) → `u0_kernel_adapter.py:5710-5711` (compat maps `busy→running, active=true`) → renderer gets `busy=true`.

Code-level conditional paths that can yield "not busy" (with line refs):
- **HTTP 404 is treated as "kernel finished"** by the renderer: `router.state()` raises 404 when `meta` is missing and the existence probe is false (`router.py:2551-2555`) → `u0_kernel_adapter.py:6021-6022` (`TX_NOT_FOUND`) → bridge 404 (`u0_http_bridge.py:5830-5831`) → renderer `turnConvergenceSentinel.ts:186-190` maps 404 to `{reachable:true, busy:false}`. **404 is the only error status treated as "known not busy"**; any other 5xx gives `reachable=false` and does not fire D_div.
- **router falls back to durable/readmodel read-only frames**: `router.py:2551-2558`, `3115-3276`, `3289-3393`; `state` comes from the derived `rm_session.state` (non-authoritative). If readmodel projection throws `ProjectionError` and `catch_up` keeps failing, `rm_session.state` stays stale (`readmodel/projector.py:1387-1500`, `router.py:2838-2879`).
- **shard memory loss → `_rebuild_readonly` always reports `idle`** (`execution.py:2469`; `active_session_ids` scans memory only, `execution.py:8447-8457`) — not matched here (a bash result came back at 16:34:38, so the worker was alive).
- **stale-busy heal is keyed on lease expiry (not progress time)** and writes `interrupted` when it deems the turn dead (`router.py:1160-1324`, enabled by default, 10s cadence; predicate is `lease.state∈{active,draining} ∧ expires_at_ms>now_ms`). With 2.5s lease renewals, the `live_busy`/meta-busy double gate and whole-round skip when the busy scan is incomplete, this does not match the field case.
- **`_sync` writes shared `SessionMeta` without a lock and `state()` reads `meta.frame()` at the tail — a concurrency reorder window** (`router.py:1405-1473`, `2588-2590`); only plausible right at an idle↔busy transition.
- **The two probes use different sources**: D_div uses the directed `/api/session/{sid}/state` (uncached), whereas `reconcileKernelTruth` inside `tryResumeOnSentinel` uses the full-table `/api/session/status` (500ms read-coalesce cache on the bridge, `u0_http_bridge.py:9501-9507`) plus the `/message` projection (`kernelTruth.ts`). At boundary moments they can disagree.

### 2) Even when the kernel really is idle, `tryResumeOnSentinel` can hardly succeed, so the outcome is always the visible error
`tryResumeOnSentinel` can only return `resumed` when `attribution === 'done'` (`connectionRecoveryCoordinator.ts:510-518`); `done` requires completion evidence in `classifyKernelTraces`: message `time.completed !== null` or a `step-finish` part in content (`kernelTruth.ts`).

Under the default Prokaryon kernel neither exists:
- the `/api/session/{sid}/message` projection only writes `info.time = {created}` and never `completed` (`modules/模块0_核适配层/u0_kernel_adapter.py:2465-2467`);
- the kernel execution side emits no `step-finish` / `step-start` parts (repo-wide grep in `modules/模块i_EurekaProkaryon` is empty; the adapter has a branch at `u0_kernel_adapter.py:2602` but no input matches it).

So `attribution` always lands on `truncated` / `absent` / `unreachable` → `tryResumeOnSentinel` returns `fallback` → frame 161908 calls `fallback$1()` → the visible "turn interrupted, retryable" error. In other words: **with the current default kernel, once D_div fires even once it necessarily surfaces as an error; there is no silent-recovery path**.

:::zh
## 附带发现（独立缺陷，建议单独跟踪）：e35 探针风暴
`app_log_tail.txt` 里 `e35-errsem-invalid` 每约 0.51s 一轮：`POST interrupt → HTTP 400 EUREKA_BAD_REQUEST（session_id 格式非法）`、`GET message → HTTP 404 EUREKA_SESSION_NOT_FOUND`、`[F701a-adopt] … TX_INVALID_SCOPE`。16:34:15.128→16:34:46.217（31.1s）共 62 轮 ≈ 119.7 轮/分；`app-error-digest.json` 里 `桥 stderr` 指纹 175 次（15:34:43→16:34:46）。

来源已定位：`public/schema/blackbox/probes.registry.json` 的 `BRG-HIST-ERRSEM` / `BRG-ABORT-ERRSEM`（`cadenceTier: 3`，`expectStatus: [502, 504]`），它们只在黑盒面板展开（或 bringup 演出）期间由 `orchestrator.runPanelTier`（`if (!this.panelOpen) return null`）以 500ms 节拍执行（`cherry-studio-v1.9/src/main/services/blackbox/runtime.ts`）。问题在于核可达时这两个端点返回的是 400/404，不在 `expectStatus` 内，于是探针永远 UNKNOWN、永不告警，却持续给桥和 app 日志送请求与噪声。历史证据（`wave_live_report.md`，2026-09-30）记过同一现象 ~118 次/分、桥日志 100,395 条，至今未修。它与本次 `TurnConvergenceError` 无源码级耦合（端点不同，且探针若拖慢 `/state` 只会让它 `reachable=false`，反而抑制 D_div），但属于产品级噪声/压力缺陷。

:::en
## Additional finding (independent defect, worth its own issue): e35 probe storm
`app_log_tail.txt` shows `e35-errsem-invalid` firing about every 0.51s: `POST interrupt → HTTP 400 EUREKA_BAD_REQUEST (invalid session_id format)`, `GET message → HTTP 404 EUREKA_SESSION_NOT_FOUND`, `[F701a-adopt] … TX_INVALID_SCOPE`. 62 rounds in 16:34:15.128→16:34:46.217 (31.1s) ≈ 119.7 rounds/min; `app-error-digest.json` counts 175 `桥 stderr` entries (15:34:43→16:34:46).

Origin located: `BRG-HIST-ERRSEM` / `BRG-ABORT-ERRSEM` in `public/schema/blackbox/probes.registry.json` (`cadenceTier: 3`, `expectStatus: [502, 504]`). They run only while the blackbox panel is open (or during bringup), at a 500ms cadence via `orchestrator.runPanelTier` (`if (!this.panelOpen) return null`) driven by `cherry-studio-v1.9/src/main/services/blackbox/runtime.ts`. When the kernel is reachable those endpoints answer 400/404, which is not in `expectStatus`, so the probes are permanently UNKNOWN and never alert, yet keep sending requests and log noise to the bridge and app log. Earlier evidence (`wave_live_report.md`, 2026-09-30) recorded the same ~118/min storm with 100,395 bridge log lines, still unfixed. It is not coupled to this `TurnConvergenceError` at source level (different endpoints; if the storm slowed `/state` it would only make the probe `reachable=false`, suppressing D_div), but it is a product-level noise/load defect.

:::zh
## 其它现场异常（与本次报错无直接因果）
- `target-diagnostics.json` overall=degraded（缺 `模块5p_Subagent治理域`（按配置 S5 才启用）、7 个模块文件数漂移合计 -11）——静态清单比对，不参与运行时判定。
- i18n 缺 key：`eureka.contextUsage.attributedModel` 1183 次（有 defaultValue 兜底）、`eureka.model.missing/Hint` 各 14 次（仅启动后 51s 内）。
- `Failed to update memory config …` 6 次（warn，启动期）；`本地模型 IPC 失败` 3 次（15:26:58，启动期本地后端不可用）；`Agent session history unavailable`（旧会话 `session_1798529735900_rpnm87970`，16:13:59→16:20:11，不在出错回合窗口）。
- 导出时点渲染/桥/核健康：`chainLine=continuous`、`blankSuspected=false`、longTaskMax 129ms、BRG accepted 217 / rejected 0 / queueDepth 0、KRL healthy。导出前最后 31s 的 `e35` 风暴没有压垮桥。
- `app_log_tail.txt` 的中文日志在导出里是乱码（U+FFFD）：应是导出时编码转换问题，影响可读性但不影响判定。

:::en
## Other field anomalies (no direct causal link to this error)
- `target-diagnostics.json` overall=degraded (missing `模块5p_Subagent治理域` — enabled only from S5 per config; 7 modules with file-count drift, total -11) — static manifest comparison, not used at runtime.
- Missing i18n keys: `eureka.contextUsage.attributedModel` x1183 (has defaultValue fallback), `eureka.model.missing/Hint` x14 each (only in the first 51s after start).
- `Failed to update memory config …` x6 (warn, startup); `本地模型 IPC 失败` x3 (15:26:58, local backend unavailable at startup); `Agent session history unavailable` (old session `session_1798529735900_rpnm87970`, 16:13:59→16:20:11, not in the failing turn's window).
- Renderer/bridge/kernel healthy at export time: `chainLine=continuous`, `blankSuspected=false`, longTaskMax 129ms, BRG accepted 217 / rejected 0 / queueDepth 0, KRL healthy. The last 31s of `e35` storm did not overwhelm the bridge.
- Chinese text in `app_log_tail.txt` shows as garbled (U+FFFD) in the export — looks like an export-time encoding conversion issue; hurts readability but not the verdict.

:::zh
## 修复建议
1. **先补可观测性（最小改动、最关键）**：把回合哨兵的最近 N 拍诊断进 blackbox 快照（每次 tick 的 `reason`、`reachable`、`busy`、HTTP 状态码、`lastEventAt`、`kernelSessionId`、`hadExecutionEvidence`），现在导出里完全没有这些，导致「哪一拍、探针答了什么」无法回放。
2. **404 不应被当作「核已收口」的证据**：`turnConvergenceSentinel.ts` 把 `/state` 的 404 直接判为 `busy:false`；建议按 `reachable=false`（无判据）处理，或至少要求 `/api/session/status` 也未列出该会话才允许 D_div。
3. **补齐完成证据**：让 `/api/session/{sid}/message` 投影带上完成态（`time.completed` 或 `step-finish` part），否则 `classifyKernelTraces` 的 `assistant-completed` 在默认核下永不可达，`tryResumeOnSentinel` 永远只能 `fallback`。
4. **文案与实际分支对齐**：D_div 在「未确认核 idle」时也输出「内核已收口」是不准确的。
5. **收窄 stale-busy / durable 回退的可达面**（期中项）：确认 `router.state()` 在 live meta 存在时不会落到 readmodel 派生面；给 `_sync` 加锁或让 `state()` 在锁内取 frame。
6. **e35 探针**：把 `expectStatus` 与实际 400/404 对齐（或把哨兵 id 换到核合法格式），并让 tier3 探针在连续 UNKNOWN 时退避/降噪。

:::en
## Suggested fixes
1. **Observability first (smallest, most important)**: include the last N turn-sentinel ticks in the blackbox snapshot (`reason`, `reachable`, `busy`, HTTP status, `lastEventAt`, `kernelSessionId`, `hadExecutionEvidence`). None of this exists in the export today, so "which tick, what did the probe answer" cannot be replayed.
2. **Stop treating 404 as evidence that the kernel finished**: `turnConvergenceSentinel.ts` maps `/state` 404 straight to `busy:false`; better treat it as `reachable=false` (no evidence), or at least require that `/api/session/status` also excludes the session before D_div may fire.
3. **Provide completion evidence**: add completion state (`time.completed` or a `step-finish` part) to the `/api/session/{sid}/message` projection; otherwise `assistant-completed` in `classifyKernelTraces` is unreachable under the default kernel and `tryResumeOnSentinel` can only `fallback`.
4. **Align the message with the actual branch**: D_div says "kernel has closed the turn" even when kernel idle was never confirmed — misleading.
5. **Narrow the stale-busy / durable fallback surface**: confirm `router.state()` never lands on the readmodel-derived frame while a live meta exists; lock `_sync` or read `frame()` under the lock.
6. **e35 probes**: align `expectStatus` with the real 400/404 (or move the sentinel id into a kernel-legal format), and back off / de-noise tier3 probes on repeated UNKNOWN.

:::zh
## 待补证据 / 未证实项
- 渲染侧回合哨兵在 16:34:14–16:34:38 的每次探针结果（HTTP 状态码、`busy` 判定、`lastEventAt`）——导出包未覆盖，无法判定命中的是 404、readmodel 陈旧帧、并发乱序还是查错 sid。
- 目标机 router 是否在 #5 回合前重启过 / `_meta` 是否丢失、readmodel 是否有投影失败、lease 是否过期——需核进程日志与 `healthz` 计数（当前导出不含）。
- 该回合在渲染层的 `message.agentSessionId` 回填时序（决定 `resolveTurnKernelSessionId` 拿到的是不是当前 `ses_…`）。
- 打包版与仓库源码是否逐字节一致（栈里的 `app.asar` 路径只核对了同名 bundle 行号语义，未解包比对）。
- 是否可能报错对应的是更早的回合/窗口（导出不含报错发生时刻的界面时间戳）。

:::en
## Evidence still missing / not yet determined
- Per-tick renderer sentinel probe results during 16:34:14–16:34:38 (HTTP status, `busy` verdict, `lastEventAt`) — not in the export; cannot tell whether the trigger was a 404, a stale readmodel frame, a concurrency reorder, or a wrong session id.
- Whether router restarted before turn #5 / lost `_meta`, whether readmodel projection failed, whether the lease expired — needs kernel logs and `healthz` counters (absent from this bundle).
- Renderer-side `message.agentSessionId` write-back timing for this turn (decides whether `resolveTurnKernelSessionId` resolved the current `ses_…`).
- Byte-identical check of the packaged bundle versus repo source (only the same-named bundle line numbers and semantics were matched; `app.asar` was not unpacked).
- Whether the error could belong to an earlier turn/window (the export has no wall-clock timestamp of when the UI error appeared).
