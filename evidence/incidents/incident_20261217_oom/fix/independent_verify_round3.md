# 第三轮修复独立复核报告（GetHistory 自激 + OOM reload 二次崩溃面）

- 复核角色：独立复核叶（不同主体；只读复核，未修改任何生产源码/测试，未重启/终止任何进程，未写 current-note，未调 Homura，未碰实验仓/用户 DB）
- 复核时间：2026-12-18（本机；初版 round3 → 同日「回修复核」更新，见 §十）
- 显式召回：`G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch），按 leaf 纪律执行；未向下委派
- 复核对象：
  - 变更档 `.trae/documents/20261218_模块0_GetHistory自激与OOM重载修复.md`
  - 写面登记 `.trae/specs/s5-finalization/cherry-write-surface.md` BD 行（L211-217）
  - 背景 `test_reports/incident_20261217_oom/{verify_report.md,workload_report.md,raw/}`
  - 实现报告 `fix/get_history_impl_report.md`、`fix/oom_reload_impl_report.md`、`fix/build_out.log`
- 方法：直接读源码/测试 + 证据对照 + 独立重跑指定测试 + out 产物字节级标记/mtime 核对 + 写面 mtime 扫描 + 进程创建时间核对

---

## 〇、结论

**判定：PASS**（可进入下一阶段/人类活测；有非阻断发现与残余风险，见 §四/§五）。**回修复核（§十）：维持 PASS；初版中等问题「`FinalReplyReconciler.notifyTurnSettled()` 被冷却/退避门拦截」已收口（`bypassCooldownOnce` 一次性旁路，测试 25/25，out 标记已重建命中）；其余非阻断项保留。**

- GetHistory 根因结论成立：主触发环 = Cluster Tree 的两个 2s 轮询 hook 直接打全量 GetHistory；实测证据（G-B4 200 次 / N14 51 次 / N15 46 次、23:44 G-B4 55/min、ring treeOpen 窗口、关面板即停）与源码调用链吻合。
- 修复真正封住自激环：hook 自适应退避 + 统一经会话级 gate（单飞 + 最小间隔 5s + 无变化指数退避 5→10→20→30s + 签名变化重置 + 失败不缓存可重试）；权威快照语义（forceReload 缺省/true）保持新鲜；AgentSessionMessages snapshot 路径（`runInitialSnapshotSyncOnce`）未改且 `snapshotLoop` 回归通过。
- OOM 决策与 WindowService 接入满足人类批准：reason=oom → 不 reload/不 loadURL/不 exit，记录证据（日志含 details/reason/exitCode/ISO 时间）+ `dialog.showErrorBox` 显式提示，保留失败窗；非 OOM 的 >60s reload / ≤60s exit 语义保持（边界一致）+ 自动 reload 频率上限（3 次 / 10 分钟滚动窗口，超限 exit）；无渲染层重建。
- 指定测试独立重跑全绿：main 3 文件 26 tests passed；renderer 7 文件 59 tests passed（exit 0）。
- out 产物已重建且标记/mtime 命中；写面限定在 BD 行授权文件（src 近改 10 文件精确匹配），未发现修复叶触碰禁止面；运行中进程未重启（dev-100 等创建时间早于修复文件修改）。

---

## 一、GetHistory 根因结论复核

### 1.1 调用链 file:line 核对（自行读源码，非只信报告）

| 环节 | 证据 | 复核结果 |
|---|---|---|
| `ClusterTreeTrigger.tsx:1460` 挂 `useClusterTurnToolCount`（面板打开 enabled=true） | 现源码 L1460-1465 已核对 | 吻合 |
| `ClusterTreeTrigger.tsx:1742` 挂 `useClusterChildDetail`（选中节点；`running: selectedNode?.state === 'running'`） | 现源码 L1742-1746 已核对 | 吻合 |
| `useClusterTurnToolCount.ts` 旧实现 2s `setInterval(... setVersion)` → 每 running child `defaultLoad` → `dbService.fetchMessages(topicId, true)` | 改后头注/报告 + 现源码 L129-133/L136-199 对照；改后为自适应退避并改 `false`（轮询语义） | 与改前行为描述一致（旧 2s 定时器仍保留为 tick，仅 due 才真正 load） |
| `useClusterChildDetail.ts` 旧实现 running && ready 时每 2s `setRefreshTick` → effect 重跑 → loader | 改后现源码 L333-343 每 2s tick、L338 仅在 `now-last >= refreshIntervalRef` 时递增 | 与改前行为描述一致 |
| `DbService.fetchMessages(topicId, forceReload?)` → `AgentMessageDataSource.fetchMessages` → `ipcRenderer.invoke(IpcChannel.AgentMessage_GetHistory)` | `DbService.ts:89-98`；`AgentMessageDataSource.ts:329-349`（现）→ `fetchMessagesFresh` → invoke（`:349`） | 吻合 |
| 主进程 `ipc.ts` 打 `GetHistory called`（报告引用 :349-359） | 未改主进程此路径；日志证据由 `raw/app_log_key_excerpts.txt` 直接给出 | 证据链成立 |
| 放大环 `FinalReplyReconciler` 默认 2s poll + dirty 持续时每拍 `reconcile → runInitialSnapshotSyncOnce`（仅 in-flight 单飞、无最小间隔） | `finalReplyReconcile.ts` 默认 `DEFAULT_FINAL_REPLY_RECONCILE_POLL_MS=2000`（改后 L106）；`sessionFlowIdempotency.ts:171-184` 现源码确为「仅 in-flight 单飞 + mark-after-pull」，未改 | 机制存在；见 §1.3 证据口径修正 |

### 1.2 现场证据对照（`raw/app_log_key_excerpts.txt` / `verify_report.md`）

- `GetHistory called summary`：total=1200；G-B4 `session_1797521757376_6i9btz7a7`=200、N14 `session_1797521914518_l6ldngjhd`=51、N15 `session_1797522294110_hrzsp0vhd`=46。✔ 与报告一致。
- per-minute：23:39 G-B4/N14 各 12；23:40 各 25；23:44 G-B4 55；23:45 N15 30；23:46 收敛。✔
- 23:39:25/27/29 G-B4 与 N14 成对每 2s `GetHistory called`（每次 `messageCount=2`），23:39:31 切回主会话后 G-B4/N14 仍持续被拉 → 与「面板打开期间对 running 子会话轮询」一致。✔
- `verify_report.md §3.1/§3.3`：23:40:04 ring `treeOpen=true`、treeNodesLoaded 136→138，23:46:34 关面板后停止；G-B4 55/min ≈ 选中详情 ~30 + 工具数 ~30；N14/N15 未选中 ≈ 工具数 ~30。✔ 归因成立。

### 1.3 证据口径修正（非阻断）

- 报告把 `FinalReplyReconciler` 列为「放大/次级环」。机制上确实是潜在放大面（dirty 持续时每 2s 全量），但**本次事故窗口的 per-minute 证据显示主会话 `session_1797491930006_22ecwt7mt` 全程仅 2/min**（未出现 30/min 级），因此本次事故的 2s 自激主因是 Cluster Tree 两 hook，`FinalReplyReconciler` 在本次窗口**未被证据证实实际放大**。修复它对它是合理的防御性收口，但叙述上不要把它写成已证实的事故放大源。
- 错误来源行号中 `EurekaAgentService.ts:590?/meta`（变更档 L28）带问号，属未定位精确行，非关键结论，不阻断。

---

## 二、修复正确性复核（是否封住自激环 / 是否引入回归）

### 2.1 `sessionHistoryFetchGate.ts`（新，191 行）

- 单飞：`entry.inflight` 复用同一 Promise（`fetch` L110-113）；微任务启动 fetcher 防同步抛错卡死（L121-158）。
- 最小间隔冷却：非 force 且 `now < nextAllowedAt` 返回上次成功快照（L114-118）。
- 无变化指数退避：signature 相同翻倍至 max，变化/首次重置 base（L128-142；base=5000 / max=30000）。
- 失败不缓存不破坏状态：无 catch，finally 只清 inflight（L153-156）；可立即重试。
- force 绕过冷却仍共享单飞；`cacheable=false` 不缓存。
- 结论：单飞/冷却/退避/重置/失败语义均按报告实现，单测 6/6 通过。

### 2.2 `AgentMessageDataSource.ts`

- `historyFetchGate` 实例（L319）；`fetchMessages`（L329-336）`force = forceReload !== false`：
  - `forceReload === false`（仅两个集群树 hook 轮询传 false）→ 经 gate 冷却/退避；
  - `forceReload === true | undefined`（`loadAgentSessionMessagesThunk`、`loadTopicMessagesThunk`、`liveTurnStallMerge`、`getRawTopic` 及全部既有测试调用）→ 绕过冷却保持「每次新鲜」语义；
  - 返回类型扩为 `AgentSessionHistorySnapshot`（additive，原调用方兼容）；`fetchMessagesFresh` 原三值/错误/返回形状保留（L338-753）。
- 已 grep 全部 `fetchMessages(` 调用点核对：权威路径均未传 false，语义未回归。✔
- 残余：force 与轮询 in-flight 合并（L110-112）是设计选择；见 §四-2。

### 2.3 `useClusterTurnToolCount.ts`

- 每 child 自适应间隔：结果变化重置 `throttleMs(2s)`，无变化/失败翻倍至 `maxBackoffMs(30s)`（L166-191）；timer 仅作 tick，due 才 load（L150-154）；`defaultLoad` 改 `fetchMessages(topicId, false)`（L70）。
- 保留：终态只读一次缓存、失败不伪造 0 / 保留旧值、`complete=false` 语义、无 running 不挂 timer、卸载清理（L129-133）、`fromKey`/child 集合变化淘汰缓存（L110-119）。
- 60s 窗口实测（新测试）：load ≤10 次（约 6 次），变化时能同步（8/8 通过）。

### 2.4 `useClusterChildDetail.ts`

- 退避：`refreshThrottleMs(2s)`/`maxRefreshBackoffMs(30s)`；快照签名不变翻倍、变化/首次重置、失败刷新也退避；timer 仅在 due 时 `setRefreshTick`（L333-343, L388-422）；默认 loader 改 `fetchMessages(topicId, false)`（L379）。
- 切会话/disabled/卸载：重置 `loadedKeyRef` / `lastSnapshotSigRef` / `lastLoadAtRef` / `refreshIntervalRef`，并 `cancelled` 丢弃旧结果（L345-370, L424-427）。
- 保留：同节点刷新不闪 loading、失败保留旧数据 + 显式 error、`f02MarkLatest` 取证语义。
- 非阻断观察：初始加载失败（`refreshing=false` → `status='error'`）后 timer 条件 `running && status==='ready'` 不成立，无自动重试，需切换/重挂载（既有安全网语义，本轮未改；刷新期失败可下次 due 重试）。若要求「初始失败自动重试」需另开需求。

### 2.5 `finalReplyReconcile.ts`

- 新增最小间隔（默认 5s）+ 无变化退避（默认上限 30s）+ 失败退避 + `deferredWhileCooldown` 计数（L184-193, L278-283, L311-333）。dirty 多拍合并有界（新测试 31 拍 → ≤6 次 reconcile）。
- 既有流式/回合进行中延迟、停滞合并、终态探针路径未变。
- **非阻断发现（终态边沿时延，§四-1）**：`notifyTurnSettled()`（loading true→false）调用 `attempt()` 仍经过 L280 冷却门；若此前对账已把 interval 退到 30s，终态边沿（尾段丢帧 + 完成帧也丢形态）最多可被推迟到 `maxReconcileBackoffMs`（30s）才补对账。生产上 reconciler 已 `start()`（`AgentSessionMessages.tsx:1295-1326`），会产生后续 tick 重试，故为有界延迟而非永久漏同步；但「终态边沿立即补一次」语义被软化。建议：`notifyTurnSettled` 走冷却旁路，或冷却门前先比较 `visibleSignature` 是否已变化。
- **非阻断发现（变化不加速）**：签名变化只在 `recordReconcileOutcome`（对账完成后）重置 interval；变化发生后仍要等旧 interval 到期才能触发下一次对账（最坏 30s）。

### 2.6 `sessionFlowIdempotency.ts` / `AgentSessionMessages.tsx`

- 两者 mtime 未变（未修改）。`runInitialSnapshotSyncOnce` 单飞 + mark-after-pull 语义保持（L171-184）。
- `snapshotLoop.test.tsx` 6/6 通过（GetHistory ≤2/topic 分钟窗口、补偿收敛等）。✔ 权威快照路径未回归。

---

## 三、OOM 决策与 WindowService 接入复核

### 3.1 `rendererCrashRecovery.ts`（新，144 行）

- OOM 判定：`reason.trim().toLowerCase() === 'oom'` → `notify_oom` / `oom-auto-reload-suppressed` / `shouldReload=false, shouldExit=false, shouldNotify=true`；`nextLastCrashMs=nowMs`；reload 时间戳仅窗口裁剪不新增（L95-106）。
- 非 OOM：`<=60000ms` → exit / `rapid-crash-exit`；否则滚动窗口内 reload 次数 `>= max`（默认 3）→ exit / `reload-rate-limit`；否则 reload / `auto-reload` 并追加时间戳（L108-143）。
- 缺省/未知 reason 按非 OOM 兼容（与旧行为一致）；非法 max/window 回落默认；不修改输入数组、确定性纯函数。
- 边界核对：旧 `WindowService.ts:170` 为 `currentTime - lastCrashTime > 60*1000 ? reload : exit(1)`；新为 `now - last <= 60000 ? exit : reload` → 60s 边界一致，无回归。✔

### 3.2 `WindowService.ts` 接入

- `render-process-gone` handler（L166-208）：调用 `decideRendererCrashRecovery`，写回 `lastRendererProcessCrashTime` / `recentRendererReloadTimes`。
- OOM 分支（L179-194）：`logger.error` 记录 `JSON.stringify(details)` + ISO 时间 + reason/exitCode；`dialog.showErrorBox` 显式提示（try/catch）；随后 `return` —— **无 `reload()` / `loadURL()` / `app.exit()`**，窗口保留失败态。✔ 满足批准行为。
- 非 OOM reload（L196-200）与 exit（L201-206）保持旧行为 + 频控。✔
- 自动 reload 频率上限：默认 3 次 / 10 分钟滚动窗口，超限退出。✔
- 残余：仅主窗口接入（miniWindow 无 handler，既有）；重复 OOM 每次弹框无节流；`showErrorBox` 同步阻塞；频率上限/提示文案未配置化/i18n。均属非阻断残余（实现报告已登记）。

---

## 四、非阻断问题清单（按严重度）

| 级别 | 问题 | 证据/位置 | 建议 |
|---|---|---|---|
| ~~中（非阻断）~~ **已收口（2026-12-18 回修，§十）** | ~~`FinalReplyReconciler.notifyTurnSettled()` 的「终态边沿立即补对账」被冷却/退避门软化：若此前 interval 已升至 30s，尾段丢帧+完成帧丢场景最多延迟 ~30s（生产有 timer 重试，不永久漏）~~ → 回修后：`bypassCooldownOnce` 仅对下一次 attempt 一次性跳过冷却门，流式/回合进行中/inFlight/dirty/错误守卫保留 | 回修后 `finalReplyReconcile.ts:166-167,216-225,245-249,288-298`；测试新增 3 例；§十 | 已收口；残余窄竞态见 §五-7 |
| **中（非阻断）** | 权威快照 force 请求与轮询 in-flight 共享单飞：若 `clearSessionDirty` 前发起的轮询请求仍在途，权威快照可能拿到该在途响应（窄竞态；若该响应不含刚写入事件，dirty 已被清，仅靠计数/下次事件补偿） | `sessionHistoryFetchGate.ts:110-112`；`AgentMessageDataSource.ts:329-336` | force 请求不与轮询在途合并，或在 force 合并路径对 dirty 复核 |
| **低（非阻断）** | hook 退避（30s）与 gate 退避（30s）叠加，最坏相位错位时 running 子会话轮询可见变化延迟可接近 ~60s（仍远低于事故频率；非永久漏） | `useClusterTurnToolCount.ts:152-179` + gate `:115-142` | 如需更快首见新工具，调小 `maxBackoffMs` / gate `maxIntervalMs`（单点常量） |
| **低（非阻断）** | gate 签名未覆盖 `lastCompactedAt` 及「末条消息内部文本原位变化但 count/updatedAt/status 不变」等形态；只会延迟退避重置（结果仍会在下次 fetch 更新，有界） | `AgentMessageDataSource.ts:130-148` | 可后续扩展签名字段 |
| **低（非阻断）** | `SessionHistoryFetchGate` entries Map 无 LRU/TTL，随 sessionId 单调累积（单条小） | `sessionHistoryFetchGate.ts:72,95-102` | 后续可加 TTL/LRU（实现报告已登记） |
| **低（非阻断）** | `useClusterChildDetail` 初始加载失败（status=error）不自动重试（既有语义）；hook 终态切换沿用「只读一次缓存」既有语义 | `useClusterChildDetail.ts:333-343,408-422`；`useClusterTurnToolCount.ts:145-155` | 既有语义，未在本轮引入；如产品要求自动重试另开项 |
| **低（非阻断）** | 证据口径：`FinalReplyReconciler` 在本次事故窗口未由 per-minute 证据证实实际放大（主会话 2/min 稳态）；修复属潜在放大面防御 | `raw/app_log_key_excerpts.txt` per-minute 表 | 报告/结论措辞降级为「潜在放大面 / 已防御」 |

无阻断级问题。

---

## 五、残余风险（含未闭合项）

1. **真实现场需重启 Cherry 后验证**：初版复核时未重启 dev-100 / 内核 / 桥（当时进程创建时间 23:47:47–23:47:50）；**第二次（回修）复核期间观察到外部角色（非本复核叶，本叶全程只读未重启）于 ~00:40 执行 stop/重建/启动**：`start_dev.py --stop --json`（00:40:14）、`out/` 二次重建（00:40:06-07）、node/electron 进程创建（00:40:30-35）。重启后实际加载与线上 GetHistory 频次/内存曲线由主线程确认。
2. **无真实 Electron OOM 注入活测**：仅通道 A（纯函数单测 + WindowService 静态接缝文本测试）；未在真实 Electron 触发 `render-process-gone reason=oom`，`dialog.showErrorBox` 在低内存环境行为、main 不再二次崩溃的实机表现未验证（通道 B 缺口）。
3. **main `0x80000003 @ electron.exe+0x2221a12` 精确 CHECK**：缺 PDB，仍当前不可判定（沿用 verify_report 口径）。
4. **gate Map 无 LRU**、**OOM 提示无节流/仅主窗口**、**频率上限未配置化**、**文案未 i18n**。
5. **`runInitialSnapshotSyncOnce` 未加时间冷却**（有意，保持既有 D5/S-F 语义）；限频由 reconciler + datasource gate 承担。
6. **独立复核未重跑 RED**：为遵守「不改源码」约束，仅核验新增测试内含反事实断言（`expect(() => expect(...).toThrow())` 等），未回退源码重跑 RED；RED 原始数字为实现叶自报。
7. **回修后的窄竞态（非阻断）**：`notifyTurnSettled()` 在已有 reconcile 在飞时置位的一次性旁路会被 `inFlight` 守卫消费而不排队（设计如此，测试 2 明确断言「不并发二次拉取、不排队补跑」）；若终态边沿恰落在在飞对账期间，后续补偿仍受既有冷却/退避约束（最坏 30s，有界）。
8. **out 并发重建观察（非阻断）**：本复核期间（~00:40:06-07）外部再次重建 `out/`，用户所述 `useAgentClient-DhsS9w6h.js`（本叶初查时确实存在，mtime 00:39:52）已被 `useAgentClient-CLRT3d0T.js`（00:40:07）替换；两者均携带回修标记（`bypassCooldownOnce`=4），当前 `out/renderer/index.html` 引用新资产。`out/main/index.js` 本叶实测 mtime 00:39:59（与用户所述 00:39:44 不一致，疑受并发构建影响），标记完整。

---

## 六、独立重跑测试原始数字

统一入口：`D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest ...`，cwd `D:\eureka_agent\cherry-studio-v1.9`（未改写源码）。

### 6.1 main（指定 3 文件）

```
Test Files  3 passed (3)
Tests       26 passed (26)
  2026-12-18 00:35:40 起；Duration 2.32s
  rendererCrashRecovery.test.ts 17 passed
  EurekaExitConfirmService.test.ts 7 passed
  transitiveElectronMockGuard.test.ts 2 passed
EXIT_CODE = 0
```

### 6.2 renderer（指定 7 文件；`--reporter=json` 独立核对）

```
success=true  numTotalTestSuites=24  numPassedTests=59  numFailedTests=0  numPendingTests=0  numTotalTests=59
EXIT_CODE = 0
  src/renderer/src/services/db/__tests__/sessionHistoryFetchGate.test.ts                 6/6  passed
  src/renderer/src/pages/agents/hooks/__tests__/getHistoryPollingRateLimit.test.ts      8/8  passed
  src/renderer/src/pages/agents/hooks/__tests__/useClusterTurnToolCount.logic.test.ts   5/5  passed
  src/renderer/src/pages/agents/components/__tests__/ClusterTreeDetail.r5b.test.tsx     13/13 passed
  src/renderer/src/services/subagent/__tests__/finalReplyReconcile.test.ts              14/14 passed
  src/renderer/src/pages/agents/components/__tests__/AgentSessionMessages.snapshotLoop.test.tsx 6/6 passed
  src/renderer/src/services/db/__tests__/AgentMessageDataSource.threeValue.test.ts      7/7  passed
```

（stderr 中的 `HistoryUnavailableError` 日志为 threeValue 用例的预期错误路径打印，非失败。）

---

## 七、out 产物核对

| 产物 | 实测 | 核对 |
|---|---|---|
| `cherry-studio-v1.9/out/main/index.js` | mtime `2026-12-18 00:34:36`，size `27,249,842` bytes | 与 `build_out.log` `out/main/index.js 27,249.84 kB` 及 mtime 吻合 |
| main 标记（字节计数） | `oom-auto-reload-suppressed`=1、`reload-rate-limit`=1、`decideRendererCrashRecovery`=2、`Auto-reload was skipped`=1 | 命中 OOM 抑制/频控/新决策模块；✓ |
| `cherry-studio-v1.9/out/renderer/assets/useAgentClient-C_OLRwNO.js` | mtime `2026-12-18 00:34:45`，size `12,511,715` bytes | 与报告 mtime 00:34 吻合（秒级差异） |
| renderer 标记（字节计数） | `nextAllowedAt`=6、`deferredWhileCooldown`=2、`forceReload`=6、`SessionHistoryFetchGate`=2 | 命中 gate/冷却/force 语义；✓ |
| `fix/build_out.log` | `built in 5.08s`（main）/`213ms`（proxy）/`28ms`（preload）/`9.61s`（renderer）；`EXIT_CODE = 0 elapsed=17.17s` | 与报告一致；✓ |

（另见 `out/renderer/assets/AgentMessageDataSource-CQPcYqtf.js`、`ClusterTreeTrigger-B52n_o8r.js` 同一构建时间 00:34:44。）

---

## 八、越界检查与进程状态

### 8.1 写面核对（mtime 扫描，阈值 2026-12-18 00:00）

`cherry-studio-v1.9/src` 下近改文件**精确 10 个**（与 BD 行授权逐文件匹配，无他改）：

1. `src/main/services/__tests__/rendererCrashRecovery.test.ts`（00:27:08）
2. `src/main/services/rendererCrashRecovery.ts`（00:27:12）
3. `src/main/services/WindowService.ts`（00:27:14）
4. `src/renderer/src/pages/agents/hooks/__tests__/getHistoryPollingRateLimit.test.ts`（00:29:47）
5. `src/renderer/src/services/db/AgentMessageDataSource.ts`（00:30:17）
6. `src/renderer/src/services/subagent/finalReplyReconcile.ts`（00:30:38）
7. `src/renderer/src/services/db/__tests__/sessionHistoryFetchGate.test.ts`（00:30:59）
8. `src/renderer/src/services/db/sessionHistoryFetchGate.ts`（00:33:15）
9. `src/renderer/src/pages/agents/hooks/useClusterChildDetail.ts`（00:33:44）
10. `src/renderer/src/pages/agents/hooks/useClusterTurnToolCount.ts`（00:33:44）

- `sessionFlowIdempotency.ts` / `AgentSessionMessages.tsx` / `ClusterTreeTrigger.tsx` 未改（mtime 不在近改列表；与报告一致）。
- 既有测试文件未改（新测试文件之外无近改测试）。
- 禁止面 mtime 核对：
  - `public/**`：无近改；`D:\eureka_agent\.trae\rules\**`：无近改。
  - `cherry-studio-v1.9/packages/shared/**`：无近改；`packages/shared/IpcChannel.ts` mtime `2026-12-12 02:54:11`；`src/preload/index.ts` mtime `2026-12-17 01:57:06`；`vitest.config.ts` mtime `2026-12-14 20:48:22`；`package.json` `2026-12-15 16:34:51`；根 `AGENTS.md` `2026-12-10 12:15:33`。
  - 根 `current-note.md` mtime `2026-12-18 00:17:44` —— **早于首个修复文件 00:27:08**，非修复叶写面（疑为主线程/前置阶段更新，需主线程确认）。
  - `.eureka/**`：检测到 `.eureka/.anchors/state/2026-12-18_23时52冲突事故OOM现场复位.json`（00:19:13，早于修复叶 00:27:08）及运行期会话索引 DB 文件（`dev-100/sessions.index.db-wal` 00:28:59、`sessions.index.db-shm` 00:35:59，与运行中会话/复核会话活动重合）；**未见修复文件写面**，严格归因需会话审计，暂记观察项。
  - 实验仓 `D:\视频与音乐产出模块\**`：近改仅 `out\evidence\G_B4_notes.md`（00:00:19）、`诊断_20261218_闪退OOM_给实验舱主线程.md`（00:25:37，早于修复叶 00:27:08，文件名指向另一角色）及运行期 `.eureka` 会话索引 DB（00:28:13/00:34:57）。**未见本轮修复文件写入**；诊断 md 的归属建议主线程确认（时间线先于修复叶）。

### 8.2 进程未重启核对（Win32_Process 创建时间）

- 共享核/桥/守护：`u0_bridge_standalone`（23:33:45）、`u0_http_bridge`/`b7_worker`（23:33:56）、`kernel_guardian`（23:34:04）、`server.py`（23:34:05）、`f34_eureka_guard_standalone`（23:34:10）等 —— 均早于修复，未重启。
- dev-100：`start_dev.py --no-kill --foreground`（23:46:40）、`electron-vite preview`（23:47:47）、`electron.exe` 主进程（23:47:47）与 renderer（23:47:50）—— 创建时间均在修复前，**未重启**；当前仍加载旧 out。
- 未见修复窗口（00:27–00:35）新增/重启的 Electron/node 常驻进程（复核测试的 vitest 为瞬态且已退出）。

---

## 九、复核结论

- **PASS**。根因结论成立、修复封住 GetHistory 2s 自激环并保持权威快照/snapshot 路径语义；OOM 分支满足人类批准（不 reload/不 loadURL/不 exit + 证据日志 + 显式提示），非 OOM 既有语义与频控正确；指定测试独立重跑全绿（main 26 / renderer 59）；out 产物标记与构建日志一致；写面限定于 BD 授权文件，未重启进程。
- 非阻断发现集中在 force/轮询单飞合并窄竞态、退避叠加延迟与 gate Map 无 LRU；`FinalReplyReconciler` 终态边沿冷却软化已在回修中收口（§十）。
- 残余风险见 §五（重启 Cherry 后真实复测、真实 Electron OOM 注入通道 B 缺位、回修窄竞态、out 并发重建观察等）。

---

## 十、回修复核（2026-12-18：`notifyTurnSettled` 冷却绕过）

> 触发：初版复核 §四-1（中/非阻断）。回修范围 = `finalReplyReconcile.ts` + `finalReplyReconcile.test.ts`（均在 BD 授权写面）；`get_history_impl_report.md` 追加 §回修。本叶只读复核，未改源码、未重启。

### 10.1 代码复核（自行读源码）

- `finalReplyReconcile.ts:166-167`：新增字段 `private bypassCooldownOnce = false`。
- `finalReplyReconcile.ts:216-225`：`notifyTurnSettled()`：`if (this.stopped) return` → `this.bypassCooldownOnce = true` → `void this.attempt()`；仍是一次性标志。
- `finalReplyReconcile.ts:245-249`：`runAttempt()` 顶部同步捕获 `const bypassCooldown = this.bypassCooldownOnce` 并立刻清零（一次性消费；即使本次被 `stopped`/`inFlight` 吞掉或走了流式/回合进行中/dirty=false 早退，也不留到后续 tick；不会双花）。
- `finalReplyReconcile.ts:288-298`：冷却门条件加 `!bypassCooldown` —— 仅跳过 `minReconcileIntervalMs`/退避门一次；其前的 `maybeStallMerge` / dirty 判定 / 流式/回合进行中守卫与 `inFlight` 单飞、错误 fail-soft 全部保留；`recordReconcileOutcome` 仍按成功/签名更新区间（旁路不改退避状态机）。定时 tick 路径（`scheduleNext → runAttempt`，无 notify 置位）行为不变。
- 结论：**中等问题已收口**，且未永久打开冷却门、未破坏守卫与单飞。

### 10.2 测试复核（独立重跑，cwd `cherry-studio-v1.9`，经 `run_pnpm.py`）

新增 3 用例已读：① 冷却窗内 notify 立即对账 + 普通 attempt 仍被拦（deferredWhileCooldown=1→2）+ notify 后冷却恢复 + 再次 notify 仍可绕过；② notify 在 inFlight 期间不并发、不排队补跑（maxConcurrent=1，reconciles 保持 1）；③ 流式态核 running=true 时 notify 仍延迟（deferredWhileStreaming≥1，deferredWhileCooldown=0）。

```
命令：D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project renderer
      src/renderer/src/services/subagent/__tests__/finalReplyReconcile.test.ts
      src/renderer/src/pages/agents/hooks/__tests__/getHistoryPollingRateLimit.test.ts
结果：success=true  Test Files 2 passed (2)  Tests 25 passed (25)  numFailedTests=0  EXIT_CODE=0
  finalReplyReconcile.test.ts            17/17 passed（原 14 + 新增 3）
  getHistoryPollingRateLimit.test.ts      8/8  passed
```

（与实现报告自报 25/25 一致；未重跑 RED——改前红跑为报告自报，新增测试内含红先证注释与冷却窗断言。）

### 10.3 out 核对（回修后）

- `fix/build_out.log`：`built in 4.12s`（main）/`204ms`（proxy）/`24ms`（preload）/`8.99s`（renderer）；`EXIT_CODE = 0 elapsed=15.43s`；日志列 `out/main/index.js 27,250.86 kB`、`out/renderer/assets/useAgentClient-DhsS9w6h.js 12,511.88 kB`。✔
- 复核开始时实测：`out/renderer/assets/useAgentClient-DhsS9w6h.js` 存在，mtime `2026-12-18 00:39:52`，size `12,511,882`；`out/main/index.js` mtime `00:39:59`（与用户所述 00:39:44 不一致，疑并发构建触碰），size `27,250,842`。
- 复核期间外部重建（~00:40:06-07）：`DhsS9w6h.js` 被 `useAgentClient-CLRT3d0T.js` 替换（00:40:07，size 12,511,874），`out/renderer/index.html` 现引用 `CLRT3d0T.js`；**新资产仍命中回修标记**：`bypassCooldownOnce`=4、`nextAllowedAt`=6、`deferredWhileCooldown`=2、`forceReload`=6。
- 当前 `out/main/index.js` 标记：`oom-auto-reload-suppressed`=1、`reload-rate-limit`=1、`decideRendererCrashRecovery`=2、`Auto-reload was skipped`=1（`bypassCooldownOnce` 属 renderer 模块，main 为 0 正常）。
- 结论：回修进入 out 产物；产物名/mtime 受并发重建影响，但语义标记完整命中。

### 10.4 写面/进程核对（回修窗口 ≥00:35:00）

- `cherry-studio-v1.9/src` 近改：`finalReplyReconcile.test.ts`（00:39:04）、`finalReplyReconcile.ts`（00:39:16）—— 均在 BD 授权写面；另检测到**非本回修面**并发改动 `SessionService.sessionDirectory.test.ts`（00:38:53）、`SessionService.ts`（00:39:08），不属本回修范围，留主线程归因（已进入 00:40 重建产物）。
- 禁止面仍无近改：`public/**`、`.trae/rules/**`、`packages/shared/**`、`src/preload/**`；`AGENTS.md` 12-10、`current-note.md` 00:17:44、`vitest.config.ts` 12-14 未变。
- 进程：本复核叶未重启/终止任何进程；00:40:14 观察到外部 `start_dev.py --stop --json`，00:40:30-35 新建 node/electron 进程（外部角色行为）。初版「dev-100 未重启」表述已被外部重启动作更新（见 §五-1）。

### 10.5 回修复核判定

- **维持 PASS；中等问题收口**；未发现回修引入的新阻断问题。
- 其余非阻断保留：force/轮询单飞合并窄竞态、hook+gate 退避叠加延迟、gate 签名覆盖、gate Map 无 LRU、child 初始失败不自动重试（既有）、OOM 提示无节流/仅主窗口/未配置化/i18n、证据口径修正（`FinalReplyReconciler` 在事故窗口未被证实实际放大）。
- 新增非阻断残余：notify 在 inFlight 期间被吞不排队（最坏 30s 有界，§五-7）；out 并发重建导致产物名/mtime 变动观察（§五-8）。
