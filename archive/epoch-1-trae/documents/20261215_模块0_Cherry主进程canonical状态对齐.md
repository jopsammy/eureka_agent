---
timestamp: "2026-12-15 21:10:00"
issue_id: "模块0-20261215-07"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts"
affected_modules: ["模块0", "cherry-main"]
---

# Cherry 主进程 canonical 四轴 / terminal_resumable 三态状态对齐（C1）

> 任务：`anyaforger-full-wiring` · Cherry 分支执行叶 C1（主进程状态机/channels/BridgeProcessManager）。
> 授权写面：`.trae/specs/s5-finalization/cherry-write-surface.md` BG-1 / BG-3 / BG-4（逐文件，见下）。
> 冻结锚点：`.eureka/.anchors/specs/anyaforger-full-wiring/{spec,topology,tasks,checklist,note}.md`。

## 第一章：问题分析

### 问题现象

1. `EurekaAgentService.ts` watchdog/reconcile（`reconcileTurnState` / `runWatchdog`）只读旧 `state`/`terminal_reason`/`last_status_reason`：
   - `terminal_reason==='interrupted'` 一律返回 `'failed'` 并 `failCloseWithAbort`（`EurekaAgentService.ts:3070-3075,2722-2735`），与核 v2「可续中断 `interrupted(resumable=true)` + 自动续跑」直接冲突；
   - 不读 canonical 四轴（`lifecycle/liveness/suspend_kind/transport`）与 `terminal_resumable` 三态（`true/false/null`），legacy 未回填与显式 stop 不可区分；
   - `idle + last_status_reason=lease_expired`（`reclaimed` 旧路径）被当作三重独立死亡证据之一触发 `failCloseWithAbort`（`:2741-2762,3088-3105`），违反 anyaforger「`lease_expired` 仅 fencing、不是死亡证据 / unknown≠dead」（M1 policy `fence`）。
2. `childSessionCoordinator`（子会话完成判定）对 terminal-bearing `session.idle` / `session.terminal` 的 `interrupted` 一律按失败终态结算（`isSubagentTurnFailed`），不读 `terminal_resumable`，可续中断会被当最终完成/永久失败。
3. `parseKernelSessionStateData` 仅原样 spread `/state` 载荷，不归一 canonical `axes`/顶层 6 轴键；`settleTaskChildFromKernelState` 只读 `lifecycle`/`reason`，不读 `terminal_resumable`（可续中断被当永久 interrupted/cancelled）。
4. `channels/subagentState.ts::mapMadokaStatus` 把 `interrupted` 一律映射为 `cancelled`（永久取消语义），不区分 `resumable=true/false/null`。
5. `BridgeProcessManager` 需核对 packaged 形态判死语义：当前仅子进程 `exit`/`error` 驱动有界重启，无 health-miss 杀；需显式对齐登记。

### 影响范围

Cherry 主进程回合看门狗/对账、子会话协调器终态判定、task truth 对账、主进程子会话词表、packaged 桥看护处置登记。

### 根因分析

状态判定仍以旧二值/旧字段为 oracle，未消费 12-13 四轴 canonical 与 12-15 `terminal_resumable` 三态；`lease_expired` 被误当死亡证据；`reclaimed` 旧路径未对齐核 v2 回收语义（`interrupted(resumable=true)` + 自动续跑）。

## 第二章：修复方案

- **A. watchdog/reconcile 读 canonical 四轴 + `terminal_resumable` 三态**
  - `parseKernelSessionStateData` 归一 `canonical_axes`（`axes` 优先于顶层 6 键；legacy 缺失保持 `null`/缺省不伪造；`resumable` 旧别名不用于伪造 `terminal_resumable=false`）。
  - `reconcileTurnState` 新增结果 `interrupted-resumable` / `interrupted-permanent` / `interrupted-unknown`：
    - `interrupted(resumable=true)` → `interrupted-resumable`（不判 failed、不调 `failCloseWithAbort`；watchdog 升级 + 等待自动续跑）；
    - `interrupted(resumable=false)` → `interrupted-permanent`（永久不可续；`settleReject`，不 abort）；
    - `interrupted(resumable=null)` → `interrupted-unknown`（不可判定；升级/等待，不猜 true/false）；
    - `failed` → 保留 `failCloseWithAbort`；
    - `stalled`/`busy`/`unreachable`/awaiting-human → 只升级/等待，不 abort（既有 P3 语义保持）；
    - awaiting-human 双证据保留：canonical `suspend_kind=question`（来自 `axes`/顶层）+ `kernelQuestionRelay`。
  - pre-1.3 legacy 帧（既无 canonical 四轴字段也无 `terminal_resumable`）保留旧 `failed` 兜底（兼容既有 wp4 测试；不进入 canonical tri-state 路径）。
- **B. `reclaimed` 旧路径对齐核 v2**
  - `idle + lease_expired` 仍可返回 `reclaimed` 作为 fencing 信号（`detail.fencingOnly=true`），但 watchdog 不再 abort：按「租约回收/围栏（非死亡证据）→ 可续中断等待自动续跑」升级 + 续等；文案不再 failed/终态丢失。
- **C. task truth / parse axes / channels / ChildSessionCoordinator**
  - `settleTaskChildFromKernelState` 读 `canonical_axes.terminal_resumable`：`true` → `running`（可续等待自动续跑，非终态）；`false` → `interrupted`（永久不可续）；`null` → `unknown`（不可判定）；legacy pre-1.3 保留旧 `interrupted` 映射。
  - `mapMadokaStatus(status, options?)` 增可选 `{ terminalResumable }`：`true/null` → `blocked`（非终态等待，不压成永久 cancelled）；`false` → `cancelled`；单参旧调用保持双镜像（renderer 侧由 U1a 同步，当前单参字面表逐字不变）；`failed` 仅来自 failed/execution_failed（failureKind=error），`cancelled` 仅来自 rejected/cancelled/interrupted(resumable=false)。
  - `ChildSessionCoordinator` 增可选 `classifyTerminal`：terminal-bearing 事件 `interrupted` 在显式 `resumable=true/null` 时返回 wait（不结算、不 cleanup）；`resumable=false` → `cancelled`；legacy 无 canonical 字段保留旧 `failed(error)`。
  - 事件路径 `subscribeTurn` 中 terminal `interrupted` 在显式 canonical 三态在场时：`true/null` → 等待（armWatchdog）；`false` → settleReject 不可续文案；legacy 无 canonical 字段保留旧 reject。
- **D. BridgeProcessManager**：生产代码不改（现状已为 exit/error-only，无 health-miss 杀；进程退出属独立死亡证据可重启；`waitReady` 超时不杀；`stop()` 仅清理自有托管）；新增对齐测试与残余登记。
- **替代方案（否决）**：把 `interrupted(resumable=true)` 继续走 `failed`——直接违背人类 2026-12-15 裁决与核自动续跑；把 `lease_expired` 改判为 failed——违背 `unknown≠dead` 与 M1 policy `fence`。
- **风险评估**：改动面集中在看门狗/对账/子会话终态判定；可能影响既有依赖旧文案/旧期望的测试（已按 BG-3 更新，其余相邻测试需复核）。不触碰活栈/共享核桥。

## 第三章：实现步骤

- [x] 1. 记录 4 生产文件 + 6 测试改动前 sha256 与快照（`test_reports/anyaforger_full_wiring/cherry/C1/hashes_before.json`、`snapshots_before/`）。
- [x] 2. 先写/改测试断言（BG-3 + BG-4 新增）→ 对旧实现跑 RED 取证（`red_before_green/RED_new_and_updated.log`：21 failed / 19 passed，语义断言对旧实现全红）。
- [x] 3. 改 `EurekaAgentService.ts`：canonical axes 归一/parse、reconcile tri-state、watchdog 分支、事件路径 tri-state、task truth、coordinator classify wiring、`probeRestoredChildRunningResumed` axes 读取。
- [x] 4. 改 `channels/ChildSessionCoordinator.ts`（`classifyTerminal` + wait 语义）。
- [x] 5. 改 `channels/subagentState.ts`（`mapMadokaStatus` 可选 `terminalResumable`；单参字面表不变）。
- [x] 6. 新增 `EurekaAgentService.canonicalAxes.test.ts`、`BridgeProcessManager.alignment.test.ts`；更新 `phase0WatchdogReclaim.test.ts` / `m17StalledNoDeath.test.ts` 到 fencing/可续中断新语义；其余 BG-3 测试保持通过（未改）。
- [x] 7. 跑目标 vitest 套件 GREEN；跑 `tsgo --noEmit -p tsconfig.node.json --composite false` 并记录既有错误基线。
- [x] 8. 记录改动后 sha256/处置表/证据并回填本档最终结果。

## 第四章：预期效果

- **验证方式**：红先证 RED/GREEN 日志；`vitest run` 目标套件全绿；`tsgo` 不新增错误；逐文件 diff/hash。
- **回滚方案**：按 `snapshots_before/` 恢复 2 个被改生产文件（`EurekaAgentService.ts` / `ChildSessionCoordinator.ts` / `subagentState.ts` 共 3 个；`BridgeProcessManager.ts` 未改）与 2 个被改测试文件；本次新增 2 个测试文件可直接移除/回滚。

## 第五章：最终结果（2026-12-15）

### 实际修改

- 生产（3 改 1 未改）：
  - `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（sha256 `626d09b…` → `62628866db00cd1585a3b55fba0f4f4dcd2b1592147ed39b239720a49db9cdfe`）
    - `KernelCanonicalAxes` 类型 + `parseKernelSessionStateData` 归一 `canonical_axes`（axes 优先/legacy null 不伪造/不变量归一/不消费 `resumable` 旧别名）；
    - `reconcileTurnState` 新增 `interrupted-resumable` / `interrupted-permanent` / `interrupted-unknown` 三态（failed 保留 fail-close；stalled/busy/unreachable/awaiting-human 只升级等待）；
    - `runWatchdog`：resumable=true → 升级+等待自动续跑（不 abort）；null → 升级+等待（不猜）；false → reject 不可续（不 abort）；reclaimed/lease_expired → fencing 仅升级等待（不再 abort）；`emitUnknownEscalation` 文案/日志分支；
    - `subscribeTurn` terminal interrupted 事件路径三态（显式 canonical 字段；legacy 保留旧 reject）；
    - `settleTaskChildFromKernelState` 读 `canonical_axes.terminal_resumable`（true→running / false→interrupted / null→unknown；legacy 保留旧 interrupted）；
    - `classifySubagentTurnTerminal` + coordinator `classifyTerminal` 接线；`probeRestoredChildRunningResumed` 改用 canonical lifecycle；
    - `awaitingHumanOfState` canonical axes 优先（保留 `suspend_kind=question` + `kernelQuestionRelay` 双证据）。
  - `cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts`（`26e4e62…` → `fc0103764efa7f34a70ea0f700a75086df766e25099d9192c6446a25b9efa10b`）：`ChildTerminalClassification` / `classifyTerminal` option；wait 不结算/不 cleanup；false→cancelled；legacy 走旧 failed。
  - `cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts`（`aaba7ca…` → 首版 `7fe6c232…` → HARD-1 修复后 `1921620d7afbd9900aee9fcae95b8bd68a5ab2f6ee3db3920982da72e1f92a42`）：`MapMadokaStatusOptions` 可选 `terminalResumable`；true/null→blocked（经 helper `interruptedResumableWaitStatus`）；false/单参→cancelled；`case 'interrupted':` 保持单行 + 首条 `return { to: 'cancelled' }` 兼容 renderer R-A12 文本解析器（HARD-1 返修，见 `cherry/C1/FIX_HARD1.md`；renderer 未改）。
  - `cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts`：**未改**（sha256 不变 `82681a85593fd17887d0f71a4abc0803574e035ecdd6ecf8b858a4549476308d`）；处置 = 保持现状（exit/error-only 有界重启，无 health-miss 杀；`waitReady` 超时不杀；`stop()` 仅自有 PID）+ 对齐测试 + 残余登记（无 health 观测/不接 comm_health；预算耗尽 fail-loud；packaged 真机活测未做属 V1/人类停点）。
- 测试：
  - 改：`EurekaAgentService.phase0WatchdogReclaim.test.ts`（GREEN-B1/B2 新语义：fencingOnly + pending/不 abort）、`EurekaAgentService.m17StalledNoDeath.test.ts`（GREEN-B 新语义：lease_expired fencing 升级等待/不 abort）。
  - 新增：`EurekaAgentService.canonicalAxes.test.ts`（parse/axes、mapMadokaStatus、coordinator、watchdog 三态端到端、lease fencing、task truth 三态、事件路径三态）、`BridgeProcessManager.alignment.test.ts`（exit-only 行为 + 静态登记）。
  - 未改但已跑绿：`watchdogAwaitingHuman` / `stateIdempotency.redteam` / `p3SlowIsUnknown` / `w5WatchdogTreeExempt` 等。
- 证据目录：`test_reports/anyaforger_full_wiring/cherry/C1/`（`hashes_before.json` / `hashes_after.json` / `snapshots_before/` / `changes.diff` / `disposition_table.md` / 各测试与 tsc 日志 / `red_before_green/RED_new_and_updated.log` / `red_before_green/GREEN_post_impl.log`）。

### 测试结果

- 红先证：`red_before_green/RED_new_and_updated.log` → 4 文件 21 failed / 19 passed（旧实现下语义断言全红）；实现后 `red_before_green/GREEN_post_impl.log` → 4 文件 40 passed。
- 目标套件（BG-3 6 文件 + BG-4 2 新文件）：`tests_BG3_BG4.log` → **8 文件 92 passed**。
- 相邻回归：`tests_adjacent_1.log` 8 文件 99 passed；`tests_adjacent_2.log` 9 文件 62 passed（含 ChildSessionCoordinator 3 文件、BridgeProcessManager 3 文件、taskTruthKernelState、delegationRunResume、wp4TerminalReconcile、staleTerminal×2、r15bc、d3WatchdogStateSource、subagentState.main、terminalFrame、w2BusyPush 等）。
- 全量 `EurekaAgentService.*`（排除 2 个无关 verify/promptModelBinding）：`tests_eureka_service_suite.log` → 88 文件 81 passed / 2 skipped / 5 failed；测试 750 passed / 9 skipped / 6 failed。6 个失败均为既有无关基线（`blockOrderChunks`/`upcProjection` committed fixture `text-end` 字段漂移；`d4runningstate`/`getHistoryEnvelope` `confirmed-empty` 多 `kernelSessionId` 字段；`timing` 停止链 logger spy 0 调用），不涉及 C1 改动文件/区段。
- `tsgo --noEmit -p tsconfig.node.json --composite false`：`tsc_node_post.log` → rc=2，18 条既有错误（`apiServer/routes/agents/handlers/sessions.ts`、既有 Bridge 测试、`promptModelBinding`、`ChildSessionCoordinator.idempotency.redteam`、`blackbox/export`、`idePanelIpc`），**C1 改动/新增文件 0 新增错误**。
- 执行纪律：全部经 Python `subprocess` 调 node.exe（无窗旗标 `0x08000000`、runner 内建 timeout / RSS 单进程 ≤1GB / avail ≥6144MB 门，实测 max single RSS ≤386MB、min avail ≥7121MB、单次 ≤121s）；不触活 Cherry/活栈/共享核桥；正式适配器复跑归 V1。

- HARD-1 返修（2026-12-15）：首版 `case 'interrupted': {` 块语法破坏 renderer 双镜像回归 `stateIdempotency.redteam.test.ts` R-A12 的文本解析器（仅识别 `^case 'x':$` + 首条 `^return {`）。已回退为单行 `case 'interrupted':`，canonical 可续/不可判定分支经模块级 helper `interruptedResumableWaitStatus()` 返回，单参首条 `return { to: 'cancelled' }` 保持不变。独立复跑：renderer 单文件 31 passed；13 文件 RENDERER 回归 **13 files / 245 passed**；C1 8 文件 92 passed；tsgo 既有 18 条错误、`subagentState` 0 命中。证据 `test_reports/anyaforger_full_wiring/cherry/C1/FIX_HARD1.md` 及 `FIX_HARD1/**`。

### 经验教训

- 「可续中断」与「失败终止」必须由 canonical 三态（`terminal_resumable`）裁决，不能由 `terminal_reason==='interrupted'` 二值映射；`lease_expired` 是 fencing 不是死亡证据。
- 不可改写的既有回归（wp4/taskTruthKernelState/delegationRunResume）依赖 pre-1.3 legacy 帧旧映射：严格三态仅对携带 canonical 字段的帧生效，legacy 帧保留旧兜底并显式登记（非静默跳过）。
- main/renderer `mapMadokaStatus` 双镜像约束：扩展必须用可选第二参，避免单参字面表分叉破坏 R-C09 双镜像守卫；renderer 镜像同步（U1a）登记为残差。
- `tests/main.setup.ts` 把 `node:fs` 置为 `vi.fn()` 替身：需要读源码的静态登记测试须 `vi.importActual('node:fs')`。

### D1 收口补充（2026-12-15）

- V1 独立核验 FC6：`C1_BG3_BG4` 8 files / 92 passed（返修复跑 `runs/adapter_evidence/fix1/20261215_225526/C1_BG3_BG4`）；HARD-1 已由 C1 恢复 `case 'interrupted':` 单行 + helper 关闭（`subagentState.ts` sha256 `1921620d…`），V1 复跑 `U1A_RENDERER_REG` 13 files / 245 passed。
- 残余：`BridgeProcessManager.ts` 保持 exit/error-only（packaged 真机活测未做）；pre-1.3 legacy 帧保留旧映射；`TSC_CHERRY_NODE` 18 条既有错误（改动/新增文件 0 条）；通道 B = BLOCKED（资源门），人类活测 V6 未发生。
