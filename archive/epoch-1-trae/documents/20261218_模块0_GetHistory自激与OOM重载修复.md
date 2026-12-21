---
timestamp: "2026-12-18 01:00:00"
issue_id: "模块0-20261218-01"
status: "已完成"
related_files:
  - "D:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTurnToolCount.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterChildDetail.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/db/AgentMessageDataSource.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/finalReplyReconcile.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/sessionFlowIdempotency.ts"
  - "D:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx"
  - "D:/eureka_agent/cherry-studio-v1.9/src/main/services/WindowService.ts"
affected_modules: ["模块0", "模块8"]
---

# GetHistory 2s 级自激与 OOM 后自动 reload 二次崩溃面修复（2026-12-18，OOM 事故后续）

## 第一章：问题分析

### 1.1 GetHistory 2 秒级自激循环
- **现象**（`test_reports/incident_20261217_oom/raw/app_log_key_excerpts.txt`）：23:39:25–23:46:31，G-B4 `session_1797521757376_6i9btz7a7` 200 次、N14 `session_1797521914518_l6ldngjhd` 51 次、N15 `session_1797522294110_hrzsp0vhd` 46 次 `GetHistory called`；23:44 G-B4 达 55 次/分；dev-100 基线仅 4 次。源码注释不变量 `≤2 次/topic/分钟`（`AgentSessionMessages.tsx:343-355`）被违反。
- **根因（已证实现场 + 代码阅读）**：
  1. **主触发环 = Cluster Tree 面板的两个 2s 轮询 hook 直接拉全量历史**：
     - `ClusterTreeTrigger.tsx:1460` 在面板打开时挂 `useClusterTurnToolCount`，对每个 `running` 子会话每 2s `setVersion`（`useClusterTurnToolCount.ts:122-126`）→ effect 对每个 running child 调 `loader`（`defaultLoad = dbService.fetchMessages(topicId, true)`，`:63-67,129-175`）→ `DbService.fetchMessages` → `AgentMessageDataSource.fetchMessages` → IPC `AgentMessage_GetHistory`（`AgentMessageDataSource.ts:282-306`；主进程 `ipc.ts:349-359` 打 `GetHistory called`）。
     - `ClusterTreeTrigger.tsx:1742` 对选中的 running 节点挂 `useClusterChildDetail`，`running && status==='ready'` 时每 2s `setRefreshTick`（`useClusterChildDetail.ts:294-298`）→ 同 `dbService.fetchMessages`。
     - 现场吻合：ring `treeOpen=True`（23:40:04–23:46:04，节点 136→138）区间与 G-B4/N14 高频 `GetHistory` 窗口一致；23:46:34 面板关闭后停止；G-B4 55/min ≈ 选中详情 30/min + 工具数 30/min，N14 ≈ 工具数 30/min；G-B4/N14 当时为 running。
  2. **放大/次级环（同样需防）**：
     - `FinalReplyReconciler` 默认 2s poll（`finalReplyReconcile.ts:97,197-204`），dirty 持续（主进程无订阅者丢帧/终态帧置脏 `EurekaAgentService.ts:590?/meta` 等）时每拍 `reconcile → runInitialSnapshotSyncOnce(clearDirty + loadAgentSessionMessagesThunk)`；`runInitialSnapshotSyncOnce` 仅 in-flight 期间单飞，完成后无最小间隔/退避（`sessionFlowIdempotency.ts:171-184`），dirty 被新帧重新置位即再次拉全量。
     - `AgentMessageDataSource.fetchMessages` 无单飞/最小间隔/无变化退避；所有调用方（含 2s 轮询）都会打穿到 IPC。
  3. **不变量违背**：全量 GetHistory 无会话级限频，轮询与快照对账叠加可无限放大。
- **影响**：renderer 反复整表 GetHistory，内存/事件放大（与 23:52 OOM 前内存峰值窗口相关但非 OOM 主因）；日志洪泛。

### 1.2 OOM 后自动 reload 二次崩溃面
- **现象**：23:52:39 renderer OOM（`reason:"oom"`, exitCode `-536870904` = `0xe0000008`）；1 秒后 main 进程以 `0x80000003` @ `electron.exe+0x2221a12` 二次崩溃退出（`test_reports/incident_20261217_oom/verify_report.md` §3.2.4/§6.3）。历史 3 个 main dump 同偏移且与 renderer crash 日志成对。
- **根因**：`WindowService.ts:164-177` `render-process-gone` handler 对任意 reason 只要距上次 >60s 就 `mainWindow.webContents.reload()`（`lastRendererProcessCrashTime` 初值 0，`:55`）；OOM 发生在系统 commit 贴顶（可用提交仅 4.15 MiB）时立即 reload 触发主进程低内存断言二次崩溃（高置信；缺 PDB 精确断言不可判定）。
- **批准行为**：`reason==='oom'` 不得立即 reload；记录 crash reason/退出码/时间证据，向用户显式提示（不自动 reload、保留失败窗），可后续由用户手动在内存恢复后重启；非 OOM 崩溃保持既有 >60s reload / <60s exit 行为；限制自动 reload 频率。

## 第二章：修复方案

- **GetHistory**：
  1. 在 `AgentMessageDataSource.fetchMessages` 前引入会话级 `sessionHistoryFetchGate`（单飞 + 最小间隔 + 无变化指数退避；新结果摘要变化即重置退避；命中冷却返回上次快照或共享在途，不重复 IPC）。
  2. `useClusterTurnToolCount` / `useClusterChildDetail`：running 刷新不再每 2s 打全量 GetHistory——统一经上述 gate（或改为自适应退避阈值：无变化逐步退避、有变化才回到基础周期；至少共享单飞/限频），保持工具数与详情正确性。
  3. `runInitialSnapshotSyncOnce` / `FinalReplyReconciler`：加 per-session 最小对账间隔 + dirty 合并 + 无变化退避；切会话/卸载清理；确保新消息/新回合及时同步（变化时不被限频饿死）。
  4. 红先证：`useClusterTurnToolCount.logic.test.ts`（2s poll + running 连续触发下 load 次数受限）、`ClusterTreeDetail.r5b.test.tsx`（running 刷新限频）、`finalReplyReconcile.test.ts`（dirty 连续触发+冷却）、新 gate 单测、`AgentSessionMessages.snapshotLoop.test.tsx` 回归（≤2/min 不变量、新消息仍同步）。
- **OOM reload**：
  - 抽出纯函数（如 `decideRendererCrashRecovery`/`shouldAutoReloadRenderer(reason, elapsedMs, opts)`）到独立模块（`src/main/services/rendererCrashRecovery.ts` 或 WindowService 导出纯函数）：
    - `reason==='oom'` → 不 reload；显式通知（`dialog.showErrorBox` 或最小错误提示）+ 记录日志；保留窗口不重载；不触发 `app.exit` 二次崩溃路径（或受控原地停留）。
    - 非 OOM：保持 >60s reload / ≤60s exit(1) 既有语义；新增自动 reload 频率上限（可配置，如短时间内最多 N 次，超出则 exit）。
    - 缺 `details.reason` 等未知值按既有非 OOM 处理（兼容）。
  - 红先证单测 `WindowService` 决策（新测试文件）；回归既有 WindowService 相关测试。
  - 残余：OOM 后「内存恢复后手动 reload」入口（保留窗口 + 错误提示，用户自行重启/关闭）本轮最小实现；若需内存阈值检测留后续。

## 第三章：实现步骤

- [ ] 登记 cherry-write-surface 新行 BD（逐文件）
- [ ] GetHistory 红先证测试 → 实现 gate + hooks/effect 收口 → 绿 + 回归
- [ ] OOM 决策纯函数红先证 → WindowService 接入 → 绿 + 回归
- [ ] 重建 `out/`（日志 `test_reports/incident_20261217_oom/fix/`）+ 产物 grep/ mtime
- [ ] 独立复核叶落 `test_reports/incident_20261217_oom/fix/independent_verify_round3.md`

## 第四章：预期效果

- Cluster Tree 打开 + running 子会话 2s 轮询下，单 session GetHistory 频率受限（目标显著低于事故 55/min，且共享单飞/退避；AgentSessionMessages 快照对账恢复 invariant 语义）；新消息/新回合到达时快照摘要变化可立即放行，不引入漏同步。
- OOM renderer 崩溃不再触发立即 reload；main 进程不再因低内存 reload 二次崩溃；非 OOM 恢复行为不回归。
- 生效条件：需重建 `cherry-studio-v1.9/out/` 并重启 Cherry 后生效（本轮不重启运行中 dev-100/内核/桥）。
- 回滚：按文件回退改动并重建 out。

---

## 最终结果（2026-12-18）

### 1. GetHistory 2s 自激根因与修复
- 根因（已证实，file:line + 现场）：`ClusterTreeTrigger.tsx:1460` 挂载 `useClusterTurnToolCount`（对每个 running 子会话每 2s load，`useClusterTurnToolCount.ts:122-126/129-175`，默认 loader `dbService.fetchMessages(topicId,true)`）+ `ClusterTreeTrigger.tsx:1742` 挂载 `useClusterChildDetail`（选中 running 节点每 2s refresh，`useClusterChildDetail.ts:294-298/318-324`）→ `AgentMessageDataSource.fetchMessages`（无单飞/限频/退避）→ IPC `AgentMessage_GetHistory`。现场：G-B4 200 次 / N14 51 / N15 46，`treeOpen=True` 窗口 23:40:04–23:46:04 与高频窗口一致，G-B4 55/min ≈ 选中详情 30/min + 工具数 30/min；N14 ≈ 工具数 30/min；关面板后停止。次级放大：`FinalReplyReconciler` 2s dirty 循环 + `runInitialSnapshotSyncOnce` 无冷却。
- 修复：
  - 新增 `src/renderer/src/services/db/sessionHistoryFetchGate.ts`：按 sessionId 单飞 + 5s 基础冷却 + 无变化指数退避至 30s + 变化重置；`force=true` 绕冷却仍共享单飞；失败不缓存。
  - `AgentMessageDataSource.ts`：轮询语义（`forceReload===false`）走 gate；权威快照（`undefined/true`）绕冷却保新鲜；三值信封/错误语义不变。
  - `useClusterTurnToolCount.ts` / `useClusterChildDetail.ts`：轮询改 `fetchMessages(topicId,false)` + 自适应退避（无变化翻倍至 30s，变化重置），终态缓存/失败不伪造语义保持。
  - `finalReplyReconcile.ts`：最小对账间隔 5s + 无变化退避 30s + dirty 多拍合并；复核回修 `notifyTurnSettled()` 通过 `bypassCooldownOnce` 仅在终态边沿绕过一次冷却（保留 inFlight/流式/回合守卫）。
  - `sessionFlowIdempotency.ts` 未改（dirty 权威同步不得时间丢弃，D5/S-F 语义；限频由 reconciler + datasource gate 承接）。
- 测试：新增 `sessionHistoryFetchGate.test.ts`（6）、`getHistoryPollingRateLimit.test.ts`（8，红先证 4 failed / 4 passed：child 31/min、toolcount~31/min、reconciler 31/31、datasource 11 IPC → 修复后全部通过）；既有 `useClusterTurnToolCount.logic` 5、`ClusterTreeDetail.r5b` 13、`finalReplyReconcile` 17、`AgentSessionMessages.snapshotLoop` 6、`AgentMessageDataSource.*` 等回归通过；绿跑 12 files / 83 tests（后 finalReply 回修 +3 → 对应 25/25）。

### 2. OOM reload 二次崩溃面
- 根因：`WindowService.ts:164-177` 任意 reason 只要距上次 >60s 就 `reload()`；23:52:39 renderer OOM（0xe0000008）后 1 秒 main 以 0x80000003 二次崩溃（高置信低内存 reload 断言；精确 CHECK 因缺 PDB 不可判定）。
- 修复：新增 `src/main/services/rendererCrashRecovery.ts` 纯函数 `decideRendererCrashRecovery`（oom→`notify_oom` 不 reload/不 exit/提示保留失败窗；非 OOM >60s 且 10min 内 <3 次 reload；≤60s 或超频 exit）；`WindowService.ts:166-208` 接入：OOM 记录日志 + try/catch `dialog.showErrorBox` + 保留窗口不 reload/不 exit；非 OOM 保持 reload/exit + 频率上限。
- 测试：`rendererCrashRecovery.test.ts` 17 例（红 9 passed/8 failed→绿 17/17）；回归 `transitiveElectronMockGuard` + `EurekaExitConfirmService` 9/9。

### 3. 复核、构建与生效
- 独立复核：`test_reports/incident_20261217_oom/fix/independent_verify_round3.md` 最终 **PASS**（无阻断）；独立重跑 main 3 文件 26/26、renderer 7 文件 59/59（回修后 finalReplyReconcile+getHistoryPollingRateLimit 25/25）；复核后回修 `notifyTurnSettled` 冷却问题已收口。
- `out/` 重建：`fix/build_out.log` rc=0（15.43s 回修轮）；main 命中 `oom-auto-reload-suppressed`/`reload-rate-limit`/`decideRendererCrashRecovery`；renderer（当前 `useAgentClient-*.js`）命中 `nextAllowedAt`/`deferredWhileCooldown`/`bypassCooldownOnce`/`forceReload`；复核期间存在外部并发 rebuild/stop/start，最终 out 内容已由复核确认含本轮标记。
- 生效条件：需重启 Cherry 使新 out 生效；本轮未重启/终止运行中进程（内核/桥/dev-100/ComfyUI 未动）。
- 残余（非阻断）：notify 在 inFlight 期间被吞后最坏 30s 补跑；force 与轮询共享单飞的窄竞态；hook+gate 退避叠加接近 60s 相位；gate 签名未含 lastCompactedAt；gate Map 无 LRU；child 初始失败不自动重试（既有）；OOM 提示无节流/仅主窗口/频控默认未配置化；未做真实 Electron OOM 注入活测与线上实测；main 0x80000003 精确 CHECK 缺 PDB 不可判定。
