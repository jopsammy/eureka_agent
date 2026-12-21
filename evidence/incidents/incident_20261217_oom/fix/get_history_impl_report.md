# GetHistory 2s 自激循环修复叶 —— 实现报告

- 叶角色：GetHistory 2s 自激循环修复叶（已显式召回 `G0-zero-mask-meta-discipline-ritual` / Zero / lelouch，按叶纪律执行；未向下委派）
- 时间：2026-12-18
- 变更档：`.trae/documents/20261218_模块0_GetHistory自激与OOM重载修复.md`
- 现场证据：`test_reports/incident_20261217_oom/raw/app_log_key_excerpts.txt`、`raw/ring_memory_series.csv`、`verify_report.md`
- 边界遵守：未重启/终止任何进程；未写 current-note；未调 Homura；未改 public/**；未改实验仓 `D:\视频与音乐产出模块\**`；未改 `WindowService.ts`；未构建 out/；未 git commit。

---

## 一、根因结论（file:line + 证据链）

### 1.1 主触发环（已复核钉死）

1. **集群树工具数轮询直接打全量 GetHistory**
   - `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:1460`：面板打开（enabled）时挂载 `useClusterTurnToolCount`。
   - `useClusterTurnToolCount.ts`（改前）：`:122-126` 对存在 running 子会话挂 `setInterval(... setVersion)`；`:129-175` 每次 version 变化对每个 running child 调 `defaultLoad`（`:63-67` = `dbService.fetchMessages(topicId, true)`）→ `DbService.fetchMessages`（`DbService.ts:89-97`）→ `AgentMessageDataSource.fetchMessages` → IPC `AgentMessage_GetHistory`（主进程 `ipc.ts:349-359` 打 `GetHistory called`）。
   - 结果：每个 running child 每 2s 一次全量 GetHistory。
2. **选中节点详情轮询同样直接打全量 GetHistory**
   - `ClusterTreeTrigger.tsx:1742`：选中 running 节点挂 `useClusterChildDetail`。
   - `useClusterChildDetail.ts`（改前）：`:294-298` running && ready 时每 2s `setRefreshTick` → `:300-356` 重跑 effect → 默认 loader `dbService.fetchMessages(topicId, true)`（`:318-324`）→ 同一条 IPC。
3. **取数层没有会话级单飞/限频/退避**
   - `AgentMessageDataSource.ts`（改前 `:282-306`）：每次 `fetchMessages` 都直接 `ipcRenderer.invoke(AgentMessage_GetHistory)`；无 in-flight 合并、无最小间隔、无变化退避。两 hook 叠加即是 G-B4 ≈ 30/min（工具数）+ 30/min（详情）≈ 55/min，N14 ≈ 工具数 30/min。

### 1.2 次级/放大环（已复核钉死）

- `FinalReplyReconciler`（`finalReplyReconcile.ts` 改前 `:97,197-204`）默认 2s poll；dirty 持续（主进程无订阅者丢帧/终态帧置脏）时每拍走 `:206-260` → `reconcile()` → 组件侧 `runInitialSnapshotSyncOnce(clearSessionDirty + loadAgentSessionMessagesThunk)`；`runInitialSnapshotSyncOnce`（`sessionFlowIdempotency.ts:171-184`）仅 in-flight 单飞，完成后无最小间隔/退避；dirty 被新帧重新置位即每 2s 再拉全量。
- `AgentMessageDataSource.fetchMessages` 无限频（见 1.1-3），所有调用方（含 2s 轮询）打穿到 IPC；源码声明的 `AgentSessionMessages.tsx:343-355` 快照对账 `≤2 次/topic/分钟` 不变量被外部轮询破坏。

### 1.3 现场证据链

- `raw/app_log_key_excerpts.txt`：
  - `GetHistory called summary`：total=1200；G-B4 `session_1797521757376_6i9btz7a7` 200 次；N14 `session_1797521914518_l6ldngjhd` 51 次；N15 `session_1797522294110_hrzsp0vhd` 46 次。
  - 时间序列节选（原日志 `app.2026-12-17.1.log:32160-32177`）：23:39:25 / 23:39:27 / 23:39:29 … G-B4 与 N14 成对每 2s `GetHistory called` + `GetHistory: persisted converted` + `envelope built`；per-minute 表 23:39 两会话各 12 次（窗口内爬升到 23:44 G-B4 55/min）。
- `verify_report.md` §3.1 / §3.3：23:40:04–23:46:04 blackbox ring `treeOpen=true`、treeNodesLoaded 136→138 与 G-B4/N14 高频 GetHistory 窗口一致；23:46:34 关面板后停止；23:52:39 renderer OOM 属系统 commit 耗尽背景下的 PartitionAlloc OOM（自身非主因，GetHistory 自激是已确认异常流量）。
- 三值/失败语义复核：`AgentMessageDataSource.ts:296-360`（改前）对 unavailable/非法载荷抛 `HistoryUnavailableError`；gate 包装后错误路径原样透传，不缓存失败（见下节）。

---

## 二、改动清单

> 均在 cherry-write-surface BD 登记范围内；仅新增/修改以下文件。

1. **新增 `cherry-studio-v1.9/src/renderer/src/services/db/sessionHistoryFetchGate.ts`**
   - `SessionHistoryFetchGate<T>`：按 sessionId 维护 `inflight / lastResult / lastFetchAt / nextAllowedAt / intervalMs / lastSignature / stats`。
   - 单飞：在途共享同一 Promise（`fetch()` 在微任务启动 fetcher，同步抛错不会卡死在途项）。
   - 最小间隔冷却：非 force 且 `now < nextAllowedAt` 返回上次成功快照，不执行 fetcher（≈不重复 IPC）；base 5000ms。
   - 无变化指数退避：signature 与上次相同 ⇒ interval 翻倍（cap 30000ms）；signature 变化/首次 ⇒ 重置 base 并计算新冷却。
   - force=true 绕过冷却但共享单飞；失败不写缓存/不改冷却、原样抛出可重试；`cacheable=false` 不进冷却。
   - 默认常量：`DEFAULT_SESSION_HISTORY_FETCH_BASE_INTERVAL_MS=5000`、`DEFAULT_SESSION_HISTORY_FETCH_MAX_INTERVAL_MS=30000`。

2. **修改 `cherry-studio-v1.9/src/renderer/src/services/db/AgentMessageDataSource.ts`**
   - 新增 `AgentSessionHistorySnapshot` 返回类型与 `sessionHistorySnapshotSignature`（消息数/块数/末条消息关键字段/末条 blocks 数/running/projectionSeq/kernelSessionId/压缩纪元）。
   - 新增 `historyFetchGate` 实例（`:319`）；`fetchMessages(topicId, forceReload?)`（`:329`）统一经 gate：
     - `forceReload === false`（轮询语义）→ 允许冷却命中 + 退避；
     - `forceReload === true | undefined`（权威快照/显式强制，保持改前每次新鲜语义，含历史调用方式）→ 绕过冷却但仍共享在途单飞；
   - 原实现体保留为 `fetchMessagesFresh`（`:338`），三值信封/unavailable 抛错/返回形状/错误传播与可重试语义不变（失败不经 gate 缓存）。

3. **修改 `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTurnToolCount.ts`**
   - 新增 `maxBackoffMs`（默认 30000）；每 child `intervalRef` 自适应退避：结果变化（工具数/缓存）重置 `throttleMs`，无变化或失败翻倍至上限；timer tick 间隔下限放宽到 25ms（生产仍 2000ms 起）；仅到 due 才调 loader。
   - `defaultLoad` 改 `dbService.fetchMessages(topicId, false)`（轮询语义经 gate 单飞/冷却/退避）。
   - 保留终态只读一次缓存、失败不伪造 0 / 保留上次值、`complete=false` 语义。

4. **修改 `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterChildDetail.ts`**
   - 新增 `refreshThrottleMs`（默认 2000）/`maxRefreshBackoffMs`（默认 30000）；timer 只在 due 时递增 `refreshTick`；快照签名不变则退避翻倍、变化重置（含刷新失败退避）；切会话/disabled/卸载清理退避与签名状态。
   - 默认 loader 改 `dbService.fetchMessages(topicId, false)`。
   - 保留同节点刷新不闪 loading、失败保留旧数据 + 显式 error 文案、`f02MarkLatest` 取证语义。

5. **修改 `cherry-studio-v1.9/src/renderer/src/services/subagent/finalReplyReconcile.ts`**
   - 新增 deps：`minReconcileIntervalMs`（默认 5000）、`maxReconcileBackoffMs`（默认 30000）、`now`（测试注入）；导出默认常量。
   - `runAttempt` dirty 路径前加最小对账间隔门（`:281` `deferredWhileCooldown`），dirty 多拍 tick 合并为到期一次对账；`recordReconcileOutcome`（`:311`）：成功且 `visibleSignature` 未变 ⇒ 翻倍退避，变化/首次 ⇒ 重置 base；失败也退避；无 `visibleSignature` 时维持 base（≥5s）。
   - 既有流式/回合进行中延迟、即变终态边沿、停滞合并路径语义不变。

6. **`sessionFlowIdempotency.ts` 未改（有意，附理由）**：`runInitialSnapshotSyncOnce` 保留 in-flight 单飞 + mark-after-pull。它是 dirty 驱动的权威快照同步，时间冷却会丢弃 dirty（被既有 D5-1「在途共享不得重复拉取」与 S-F「dirty 重挂载必须立即重拉」锁定）；重复 2s 拉取的源头在 `FinalReplyReconciler` 轮询层，已由 #5 最小间隔/退避/多拍合并 + #2 会话级 gate 双向收口。未改动以免破坏 `AgentSessionMessages.r17d5/f19e4` 既有语义。

7. **测试新增/更新**
   - 新增 `src/renderer/src/pages/agents/hooks/__tests__/getHistoryPollingRateLimit.test.ts`（8 用例：hook 60s 窗口限频 + 变化同步、child 60s 窗口限频 + 变化同步、reconciler dirty 持续有界 + 签名变化重置、datasource 轮询 11 次→1 次 IPC + 权威语义仍刷新）。
   - 新增 `src/renderer/src/services/db/__tests__/sessionHistoryFetchGate.test.ts`（6 用例：单飞、冷却、退避阶梯 5s→10s→20s→30s 与签名重置、force、错误不缓存可重试、cacheable=false）。
   - 未改动既有测试文件（既有测试语义保持）。

---

## 三、红先证数据（改前红跑）

命令（cwd cherry-studio-v1.9，经 `run_pnpm.py`）：
`pnpm exec vitest run --project renderer src/renderer/src/pages/agents/hooks/__tests__/getHistoryPollingRateLimit.test.ts`

改前结果（4 failed / 4 passed）：
- `useClusterTurnToolCount` 60s 窗口：失败，断言 `load 次数 <= 10`（旧 2s 定时器约 31 次/分）。
- `useClusterChildDetail` 60s 窗口：失败，`60s 窗口 load 次数应受限（实际 31）: expected 31 to be less than or equal to 10`。
- `FinalReplyReconciler`：失败，`dirty 持续 60s 内 reconcile 次数应受限（实际 31/31 拍）: expected 31 to be less than or equal to 6`。
- `AgentMessageDataSource` 轮询：失败，`10+1 次轮询调用应只打 1 次 IPC（实际 11）: expected 11 to be 1`。
- 反事实断言（`expect(...).toThrow()`）在改前均不抛（即旧行为确实高频）。
- 改后（含 gate 单测补入）同命令 `8 passed`；gate 单测 1 处「微任务启动 fetcher」的同步断言修正后 `6 passed`。

---

## 四、绿测试原始数字

命令（cwd cherry-studio-v1.9）：
`D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project renderer <12 files> --reporter=json --outputFile=.../fix/get_history_green.json`

结果：**Test Files 12 passed (12)；Tests 83 passed (83)；EXIT_CODE=0**（JSON：`test_reports/incident_20261217_oom/fix/get_history_green.json`）

| 文件 | 通过/总数 |
|---|---|
| `services/db/__tests__/sessionHistoryFetchGate.test.ts`（新） | 6/6 |
| `pages/agents/hooks/__tests__/getHistoryPollingRateLimit.test.ts`（新） | 8/8 |
| `pages/agents/hooks/__tests__/useClusterTurnToolCount.logic.test.ts` | 5/5 |
| `pages/agents/components/__tests__/ClusterTreeDetail.r5b.test.tsx` | 13/13 |
| `services/subagent/__tests__/finalReplyReconcile.test.ts` | 14/14 |
| `pages/agents/components/__tests__/AgentSessionMessages.snapshotLoop.test.tsx` | 6/6 |
| `services/db/__tests__/AgentMessageDataSource.threeValue.test.ts` | 7/7 |
| `services/db/__tests__/AgentMessageDataSource.f19r1.test.ts` | 7/7 |
| `services/db/__tests__/AgentMessageDataSource.f19e4.test.ts` | 5/5 |
| `services/db/__tests__/AgentMessageDataSource.r15f.test.ts` | 5/5 |
| `pages/agents/components/__tests__/detailUpdateMarks.f02.test.ts` | 3/3 |
| `pages/agents/hooks/__tests__/R2aTurnTruth.r2a.test.ts` | 4/4 |

补充回归（非阻塞观察，均与本次改动无关的既有环境/夹具失败）：
- `services/messageStreaming/__tests__/upcLiveProjection.test.ts`：fixture baseline 的 usage/metrics 与当前生成不一致（改前既有，未触及 gate 结果；`fetchMessages` 仅单次调用）。
- `AgentSessionMessages.agentPhase/e19Banner/p5RenderNarrow`：mock 缺 `useEurekaSessionId` 导出（既有 mock 面缺口）；`historyPaging` 为 `@vitest/browser/context` 浏览器模式专用却在 jsdom 跑（既有配置面）。全量 16 个 AgentSessionMessages 文件合跑：80 tests / 66 passed / 12 failed（12 均上述既有四文件）；未含本次涉及的 snapshotLoop 失败（6/6 绿）。
- 类型检查 `tsgo --noEmit -p tsconfig.web.json`：仅既有 `stateIdempotency.redteam.test.ts` / `messageThunk.optimisticProtect.test.ts` 报错，本次改动文件无类型错误。

---

## 五、残余 / 风险

1. 生效需重建 `cherry-studio-v1.9/out/` 并重启 Cherry（本轮禁重启/禁构建，未验证线上实测频率；预期从 55/min 降至 ≤10/min 量级且随无变化退避至更远）。
2. 轮询路径（forceReload=false）在无变化时最大检测延迟受退避上限约束（hook/gate 上限 30s）；权威快照路径（forceReload 缺省/true）不受 gate 冷却影响，新消息/新回合及时同步不回归。若实盘要求 running 子会话更快看到首条新工具，可调小 hook `maxBackoffMs` 或 gate `maxIntervalMs`（单点常量）。
3. `SessionHistoryFetchGate` 条目 Map 按 sessionId 累积、无 LRU 淘汰（单条很小；长期多会话增长可忽略；如需可后续加 TTL/LRU）。
4. `runInitialSnapshotSyncOnce` 未加时间冷却（理由见 §二-6），其限频由 `FinalReplyReconciler` + datasource gate 承担；既有 D5/S-F 语义保持。
5. 未动 `WindowService.ts`（另一叶负责）；未改 `sessionFlowIdempotency.ts`；未重建 out/。

---

## §回修（2026-12-18 独立复核 round3 中等问题：notifyTurnSettled 被冷却门拦截）

- 问题：`FinalReplyReconciler.notifyTurnSettled()`（loading true→false 终态边沿即时补查）仍被 `minReconcileIntervalMs`/退避门挡住，可能把终态补偿延迟到最多 30s，偏离既有「终态边沿立即补一次」语义。
- 最小回修（仅原写面）：
  - `cherry-studio-v1.9/src/renderer/src/services/subagent/finalReplyReconcile.ts`
    - `:167` 新增 `bypassCooldownOnce`（默认 false）；
    - `:223` `notifyTurnSettled()` 置 `bypassCooldownOnce = true` 后调用 `attempt()`（仅一次性）；
    - `:247-248` `runAttempt()` 顶部捕获并清零该标记（被 `inFlight`/`stopped` 吞掉也不留到后续 tick，不排队补跑）；
    - `:292` 冷却门条件加 `!bypassCooldown`：仅跳过 minReconcileInterval/退避门一次；流式/回合进行中判定、dirty 判定、inFlight、错误 fail-soft 守卫全部保留；定时 tick 路径（attempt/scheduleNext）行为不变。
  - 测试 `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/finalReplyReconcile.test.ts` 新增 describe「2026-12-18 回修」3 用例：
    1. 冷却窗口内 `notifyTurnSettled` 立即执行一次 reconcile；定时 attempt 冷却仍拦截（deferredWhileCooldown=1→2）；notify 后冷却门恢复生效（不永久打开）；下一次 notify 仍可再绕过一次；
    2. notify 绕过冷却仍受 inFlight 守卫（不并发、不排队补跑，maxConcurrent=1）；
    3. notify 绕过冷却仍受流式守卫（核 running=true ⇒ 延迟，deferredWhileStreaming≥1，deferredWhileCooldown=0）。
- 红先证（回修前、仅跑新增 describe）：`finalReplyReconcile.test.ts -t "2026-12-18 回修"` → **1 failed | 2 passed | 14 skipped**；失败项=用例 1「终态边沿必须立即补一次对账（不得延迟到退避窗后）: expected false to be true」（inFlight/流式两条守卫用例改前也绿=守卫保持）。
- 绿测试：`run_pnpm.py exec vitest run --project renderer src/renderer/src/services/subagent/__tests__/finalReplyReconcile.test.ts src/renderer/src/pages/agents/hooks/__tests__/getHistoryPollingRateLimit.test.ts` → **Test Files 2 passed (2)；Tests 25 passed (25)**（finalReplyReconcile 17/17，含原 14 + 新增 3；getHistoryPollingRateLimit 8/8；EXIT_CODE=0）。
- 未构建 out/、未重启进程。
