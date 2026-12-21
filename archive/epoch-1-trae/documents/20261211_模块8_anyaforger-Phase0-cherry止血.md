---
timestamp: "2026-12-11 00:00:00"
issue_id: "模块8-20261211-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.phase0WatchdogReclaim.test.ts"
affected_modules: ["模块8"]
---

# anyaforger Phase0 cherry 止血（watchdog stalled 探树 / 文案区分 / reconcile 消费回收原因）

## 第一章：问题分析

### 问题现象

渲染层回合看门狗（`EurekaAgentService.ts` `runWatchdog`）在 `reconcileTurnState` 返回
`'stalled'` 时**直接 fail-close、不探树**（原 L2457-2465）。树级活动豁免只在 `'busy'` 分支
（原 L2466-2514）。本次根会话被 lease 回收成 `idle`（`last_status_reason=lease_expired`）时，
reconcile 报「回合终态丢失」（原 L2461）——与实际「被租约回收/中断」不符，且 `stalled`
不探树会在父等待活跃子代理时误判死。

### 影响范围

- 主进程 `EurekaAgentService.subscribeTurn` 回合看门狗失败关闭路径。
- `reconcileTurnState` 的 `idle` / `stalled` 判定与语义化文案。
- 渲染层以错误文案向用户呈现回合失败原因；父等待子代理的回合被过早 fail-close。

### 根因分析

1. `runWatchdog` 的 `'stalled'` 分支缺少 `probeKernelTreeActivity` 探树：与 `'busy'` 分支
   的「父等待 = 树级活动豁免」不对称。
2. `'stalled'` 的失败文案固定为「终态丢失」，不区分 `idle`（可能只是没看见）与
   `lease_expired`（确定被租约回收）。违反三轴纪律 `unknown ≠ dead`。
3. `reconcileTurnState` 看到 `state==='idle'` 一律返回 `'stalled'`，未消费 K3 暴露的
   `last_status_reason`（可选字段；旧 view 无此字段回退现有行为）。

## 第二章：修复方案

- **C1**：把 busy 分支的探树 + 有界父等待逻辑提炼为共享 helper（`probeTreeAndDecideWait`），
  `'stalled'` 分支复用：有活跃后代 → 按父等待续等（受 `TURN_WATCHDOG_TREE_MAX_WAIT_MS`
  硬顶、不递增 `busyWindows`）；无活跃后代 → 维持 fail-close。
- **C2**：`'stalled'` / `'reclaimed'` 的 fail-close 文案按证据区分：`lease_expired` → 「被租约
  回收/中断」；否则保留「无活动证据 / 会话不存在」文案。不把「看不见」渲染成「已失败/已结束」。
- **C3**：`reconcileTurnState` 解析 `/api/session/:id/state` 时，`state==='idle'` 且视图暴露
  `last_status_reason==='lease_expired'`（或等价 `status_reason` / `last_status.reason`）→ 返回
  `'reclaimed'`（新增返回值）并带明确文案，不再落 `'stalled'` 的「终态丢失」。字段为可选，
  旧 view 无此字段时回退现状（保持兼容）。

### 替代方案

- 退役本地判死（Phase2）：需等 U2 canonical，超出 Phase0 止血范围，否决。
- 仅改文案不探树：无法修复父等待子代理时被误杀，否决。

### 风险评估

- 新增 `'reclaimed'` 返回值：仅 `runWatchdog` 内部消费（私有方法）；新增分支不改既有
  `'completed'/'failed'/'busy'/'stalled'/'unreachable'` 语义。
- 探树为既有 `probeKernelTreeActivity` 只读、有界，失败返回 `active:false`（不误放行）。

## 第三章：实现步骤

- [x] C1：提炼 `probeTreeAndDecideWait` 共享 helper，`busy`/`stalled`/`reclaimed` 复用。
- [x] C2：失败关闭文案按 `lease_expired` 证据区分。
- [x] C3：`reconcileTurnState` 新增 `'reclaimed'` 判定 + `ReconcileTurnDetail` 携带回收信息。
- [x] 红先证 vitest（`EurekaAgentService.phase0WatchdogReclaim.test.ts`）：RED→GREEN。
- [x] 回归 watchdog/reconcile 相关套件，记录数字。

## 第四章：预期效果

### 验证方式

- `stalled` + tree.active=true → 改前 fail-close（红）/ 改后继续等（绿）。
- `stalled` + 树空 → 仍 fail-close。
- `idle` + `lease_expired` → 改前「终态丢失」文案（红）/ 改后「被租约回收」（绿）。
- 回归既有 watchdog/reconcile 套件全绿。

### 回滚方案

还原 `EurekaAgentService.ts` 单文件改动 + 删除新增测试与本文档即可；不改 kernel/public。

## 最终结果

### 改动落点（file:line）

| 项 | 位置 | 内容 |
|---|---|---|
| C1 共享探树 helper | `EurekaAgentService.ts:2435-2471` | `probeTreeAndDecideWait(stateKind)`：探树 → 活跃则父等待续等（受 `TURN_WATCHDOG_TREE_MAX_WAIT_MS` 硬顶、不递增 `busyWindows`）→ 无活跃返回 `'no-active'`；达硬顶内联 fail-close。 |
| C1 stalled/reclaimed 分支 | `EurekaAgentService.ts:2505-2528` | `'stalled' \|\| 'reclaimed'` 先探树；有活跃后代续等；无活跃才失败关闭。 |
| C1 busy 复用 | `EurekaAgentService.ts:2529-2549` | busy 分支改用同一 helper，探树逻辑单一来源（无复制漂移）。 |
| C2 文案区分 | `EurekaAgentService.ts:2512-2527` + `5751-5762` | `reclaimed`/`detail.leaseReclaimed` → `leaseReclaimMessage`（「被租约回收/中断」）；否则保留「终态丢失」。 |
| C3 reconcile 判定 | `EurekaAgentService.ts:2800-2816` | `state==='idle'` 且 `idleReclaimReasonOfState==='lease_expired'` → 返回 `'reclaimed'` + 明确文案，不落 `'stalled'`。 |
| C3 可选字段提取 | `EurekaAgentService.ts:5742-5749` | `idleReclaimReasonOfState`：`last_status_reason` 优先，兼容 `status_reason` / `last_status.reason`；缺失回退现状。 |
| C3 出参契约 | `EurekaAgentService.ts:6419-6435` | `ReconcileTurnDetail` 新增可选 `leaseReclaimed` / `reclaimReason`（add-only）。 |

### 红先证（vitest，新套件 7/7 PASS）

命令：`pnpm exec vitest run src/main/services/agents/services/__tests__/EurekaAgentService.phase0WatchdogReclaim.test.ts`
结果：`Test Files 1 passed (1) / Tests 7 passed (7)`。

- RED-A（反事实）：`legacyStalledDecision(true)==='fail-close'`（旧判据不探树，证明判据非恒真）。
- GREEN-A1：stalled + tree.active=true → `pending`（父等待续等），`childrenFetches>0`、`interruptFetches===0`。
- GREEN-A2：stalled + 树空 → `rejected` 且文案含「终态丢失」、abort 核。
- RED-B（反事实）：`legacyIdleReconcile(true)` 仍为 `stalled`+「终态丢失」（证明判据非恒真）。
- GREEN-B1：idle+`last_status_reason=lease_expired` → reconcile `'reclaimed'`，`detail.failedMessage` 含「租约回收」、不含「终态丢失」。
- GREEN-compat：idle 无 lease 字段（旧 view）→ 回退 `'stalled'`（兼容不破）。
- GREEN-B2（端到端）：idle+lease_expired + 树空 → turn `rejected`，文案含「租约回收」非「终态丢失」。

窗口标定：测试 `EUREKA_TURN_WATCHDOG_IDLE_MS=20` 仅提速（env 覆盖），产品默认 90s 标定见源文件 `TURN_WATCHDOG_IDLE_MS` 注释；`settleOutcome` 3000ms 为观测上界非产品阈值。

### 回归计数

- watchdog/reconcile 核心 6 套件（w5WatchdogTreeExempt / wp4TerminalReconcile / d3WatchdogStateSource / r15bc / staleTerminalReuse / staleTerminalCanonicalBaseline）：`Test Files 6 passed / Tests 41 passed`。
- subagentRestoredReplay / w13HostViews：随批量回归通过（2 文件）。
- `timing.test.ts`：`49 passed / 2 failed`——**既有失效断言、与本改动无关**：失败用例断言 `logger.error` 调用次数，但代码 `EurekaAgentService.ts:7054` 已由 wave-2A（2026-12-10）降级为 `logger.debug`（去噪），两用例未随该变更更新（`resolveGovernanceChildId` 灰度日志路径，非 watchdog 区域）。
- `typecheck:node`：改动文件（`EurekaAgentService.ts` + 新测试）**0 错误**；仓库另有 7 处既有错误（BridgeProcessManager 测试 / promptModelBinding / blackbox export / idePanelIpc），均非本改文件。

### pending-activation

cherry 主进程需**重建**后生效（本次未重启 / 未构建 electron，符合硬边界）。

### 三值状态

`已闭合`（代码级 + 红先证 + 回归）/ **pending-activation**（cherry 重建生效）；未改 kernel/public；不做 Phase2「退役本地判死」（待 U2 canonical）。current-note 七字段同步归主线程 G2 closeout（本叶只读）。

---

## 2026-12-15 更新指针（anyaforger-full-wiring）

- cherry 主进程/renderer 状态机已由 C1/U1a 对齐 canonical 四轴 + `terminal_resumable` 三态（`interrupted(resumable=true/null)` 等待不 abort、`lease_expired` 仅 fencing、awaiting-human 等待人类）；HARD-1 返修后 `U1A_RENDERER_REG` 245 passed、`C1_BG3_BG4` 92 passed。
- 见 `20261215_模块0_Cherry主进程canonical状态对齐.md`、`20261215_模块8_Cherry渲染canonical状态对齐.md`、`test_reports/anyaforger_full_wiring/verify.md` §7。
