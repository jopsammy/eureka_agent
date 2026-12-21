# FINAL_ANALYSIS · reload 假 working 根因定位（只读取证）

> 证据源：`test_reports/f27/w1/live_r8_20261103/`（r8 修前 live）+
> `dev25_launcher_stdout.log`（dev-25 主进程日志，`11:26:15`–`11:26:22` 断面）+
> 本次 `reload_{a,b}.json`（修后逐帧 store 采样）。
> 口径：只读定位，不改产品；文件行号以本断面源码为准。

## 1. 结论

**0.9s 假 working 的根因不是 busy-replay，而是「历史快照拉取点亮了回合级 loading」。**

1. `cherry-studio-v1.9/src/renderer/src/store/thunk/messageThunk.ts:1979`
   ```ts
   dispatch(newMessagesActions.setTopicLoading({ topicId, loading: true }))
   ```
   —— `loadAgentSessionMessagesThunk`（reload 后的首次核快照对账）**无条件**置
   `messages.loadingByTopic[topicId]=true`。该标志原本表达「消息加载中」，却被相位层
   当作「回合在飞」消费。
2. `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterRootTurnActive.ts:37-38`
   ```ts
   const loadingByTopic = useSyncExternalStore(...)
   return useMemo(() => isTopicRunning(topicLoadingOf(loadingByTopic, topicId)), ...)
   ```
3. `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:822`
   （`rootTurnActive = useClusterRootTurnActive(rootSessionId)`）与 `:907-912`
   （`deriveGeneratingForPhase({ turnStartAtMs, rootTurnActive, ... })`）。
4. `modules/模块12_集群树可视化/src/view/rootPhase.ts:93-96`（r8 分支）：
   ```ts
   if (running > 0 || pending > 0) return true
   return input.rootTurnActive === true   // ← reload: turnStartAtMs=null 也判生成
   ```
   → `deriveRootPhase`（`:68-72`）`turnStartAtMs===null` ⇒ 回退 `working`。

reload 后 Redux `messages` 为空（`store/index.ts` persist blacklist 含 `messages`）⇒
`turnStartAtMs=null` ⇒ 历史拉取的 loading 被翻译成 `working`；拉取 `finally`
（`messageThunk.ts:2049-2057` → `guardedClearTopicLoading`）清回 ⇒ **0.9–1.0s 假 working**。

## 2. 逐时刻对齐（r8 dev-25 日志 + 帧采样）

| 时刻（epoch ms） | 来源 | 事实 |
|---|---|---|
| `1793676375544.3` | `reload_case.json` / `after_meta` | reload 后新 `timeOrigin`，`navType=reload` |
| `1793676375576` | `reload_trials_summary.json` trial4 | 核 assistant `completed`（回合在 reload 边界结束） |
| `1793676380191` | 日志 `F20-MIRROR-DIAG` | mount `getSessionRunningState` → **result:false**（核 idle） |
| `1793676380977.4` | `reload_kernel_alignment.json` | **working 窗口起点**（≈ 历史 thunk 起始 `setTopicLoading(true)`） |
| `1793676381074` | 日志 `F20-MIRROR-DIAG` | GetHistory 内 busy 探针 → **result:false** ⇒ envelope `running=false` |
| `1793676381075` | 日志 `GetHistory: envelope built` | 快照返回（persistedCount=2） |
| `1793676381961.0` | `reload_kernel_alignment.json` | working 窗口终点（≈ 历史 thunk `finally` 清 loading） |
| `+5401.4ms` | `reload_kernel_alignment.json` | working 起点晚于核回合结束 —— r8 判定 stale 的依据 |

**推论**：`busyReplayArmed=false`（信封 `running=false`，`messageThunk.ts:1992-1999` 未进入），
`guardedClearTopicLoading` 走无 `busyEvidence` 分支（`:2052-2056`）⇒ 假 working **完全由
`:1979` 的历史拉取置位产生**。

## 3. 修后验证（本次 live）

修后逐帧 store 采样（`reload_{a,b}_frames_raw.json`）直接给出机制对照：

| 跑 | 12s 窗帧数 | `phase=idle` | `loading=true` 帧 | loading 帧的相位 | working / fake |
|---|---|---|---|---|---|
| a | 557 | 557 | **14** | **全部 idle** | **0 / 0** |
| b | 494 | 494 | **13** | **全部 idle** | **0 / 0** |

⇒ 历史拉取**照旧发生**（loading 帧在），但相位不再把它翻成 `working`；核侧
`/session/status={}`、`sid_busy=false`、尾 assistant `completed + MessageAbortedError`
（reload 中断在飞回合 = 预期）。

## 4. 写面判定

| 位置 | 是否 f27 授权面 | 处置 |
|---|---|---|
| `modules/模块12_集群树可视化/src/view/rootPhase.ts` | 是（f27 自有模块，r8 先例） | **已修** |
| `modules/模块12_集群树可视化/src/__tests__/cpvPhaseSource.r7.test.ts` | 是 | 期望同步（红先证保留） |
| `cherry.../__tests__/ClusterTreeTrigger.r9phase.test.tsx` | **列名外**（B 组列名不含 `__tests__`） | 同步旧断言，**已在 README §6.1 显式登记** |
| `messageThunk.ts:1979`（根因层） | **否**（renderer store，非 §4.2.1 列名） | **未改**，闸门包 G1 |
| `useClusterRootTurnActive.ts:37-38` | **否** | **未改**，闸门包 G2 |
