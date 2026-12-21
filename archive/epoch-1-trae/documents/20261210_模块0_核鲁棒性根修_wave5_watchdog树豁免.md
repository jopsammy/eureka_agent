---
timestamp: "2026-12-10 23:30:00"
issue_id: "模块0-20261210-W5"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.w5WatchdogTreeExempt.test.ts"
affected_modules: ["模块0"]
---

# 核鲁棒性根修 wave-5：turn watchdog 树级活动豁免 + 失败关闭 abort 核

## 第一章：问题分析

### 问题现象（现场证据）

会话 `ses_4wyifk2gyfk76chwm2nbdflc`（cherry `session_1796911464504_i8zyi9t1p`）真值库事件流：

- 22:06:55 父回合 `tool.call name=task`×3 建 3 个委派子代理（`ses_6tkt…` `ses_wfny…` `ses_32ax…`）；
- 父回合 22:06:55→22:49:05 **零事件等 task 返回 = 42min**（seq 382→383 gap 2,529,465ms）；
- 3 子代理均在跑并各自 terminal（42/34/8 min，内部有 ~9min 空档）——是「慢」不是「死」；
- 客户端 turn watchdog 每 90s 一窗（`TURN_WATCHDOG_IDLE_MS=90000`）、
  `TURN_WATCHDOG_MAX_BUSY_WINDOWS=20` ⇒ 第 20 窗（≈1800s/30min）在
  `EurekaAgentService.ts:2429-2438` `state==='busy'` 分支 `settleReject` 判死；
- **未 abort 核**，核 22:49 仍在跑/又 spawn task ⇒ 客户端判死与核继续运行形成**脑裂**。

### 影响范围

模块0 核适配层：Eureka 父回合等待 task/子代理期间的回合终态看门狗；以及看门狗失败关闭后与核的状态一致性。

### 根因

1. busy 分支把「核侧 busy 且零事件」一律等同「通路死亡」，**未区分「父回合正当等待活跃子代理」**。
   F34 既定语义（`.trae/documents/archive/anchors/branches/f34-subagent-hang-guard/spec.md`
   §九 L106）明确：**父等待 = 树级活动豁免，不算无活动**；判据是对「无活动」而非「总时长」。
2. 所有 `settleReject` 失败关闭路径只结算客户端 turn，**不通知核中断**，导致客户端判死后核仍继续跑/再 spawn（脑裂）。

## 第二章：修复方案

### 方案描述

1. **busy 分支加树级活动豁免**：判定 `treeActive` = 该父会话存在活跃（busy/running）后代子会话。
   - 复用既有只读能力，不新增重网络：
     - 优先 `sessionRelay.listDescendantKernelSessionIds()`（本进程森林已知后代，**零网络**）；
     - 本进程未登记后代时回退 `kernelTreeDescendants()`（既有 `/session/:id/children` BFS，有界，含全表回退）；
     - 活跃判定 = 后代 id ∩ `getKernelBusySessionIdsCoalesced()`（既有 busy 权威集）。
   - `treeActive === true` ⇒ 父等待：**不递增** `busyWindows`，`armWatchdog()` 续等，info 日志；
     同时以独立 `treeWaitStartedAt` 计外层硬上限 `TURN_WATCHDOG_TREE_MAX_WAIT_MS`（默认 60min，env 可覆盖），
     达上限才失败关闭（防真永久悬挂，不得无界）。
   - `treeActive === false`（无活跃后代，或后代全终态）⇒ 按现逻辑计入 `busyWindows`，达 MAX 失败关闭。
2. **失败关闭即 abort 核（防脑裂）**：新增 `failCloseWithAbort(reason, error)`，在所有 watchdog
   失败关闭路径（failed / stalled / busy-max / tree-wait-max / unreachable-exhausted）先 best-effort
   调 `this.interruptKernelSession()`（**只 abort 不 delete**，幂等，吞错记日志），再 `settleReject`；
   日志带 `abortedKernel=true/false`。
3. unreachable 分支 `knownBusy` 口径补 `treeWaitStartedAt !== null`——曾在父等待中则沿用更长有界退避，
   避免桥接短暂不可达把长等待回合一刀切。

### 替代方案与否决理由

- 仅加大 `TURN_WATCHDOG_MAX_BUSY_WINDOWS`：治标不治本，仍会把合法的长父等待与通路死亡混同，且对更长等待再次误杀。
- 用总时长判据：违背 F34「判据是对无活动而非总时长」。
- 新增长轮询器监测子代理：违反「非新增重网络」，且与既有 busy/children 能力重复。

### 风险评估

- 树探测网络失败 ⇒ `treeActive=false`（不误放行），仍走原失败关闭；只可能维持原误杀，不引入假绿。
- 外层硬上限 60min：低于此的真实超长等待仍可能被关闭，但已是生产证据（42min）的安全余量，且防止永久悬挂。
- abort 为 best-effort 且幂等，核已完成时 accepted=false 只记日志，不改终态语义。

## 第三章：实现步骤

- [ ] `EurekaAgentService.ts` 顶部常量区新增 `TURN_WATCHDOG_TREE_MAX_WAIT_MS`（默认 3_600_000，env 覆盖）。
- [ ] `SessionRelay` 新增 `listDescendantKernelSessionIds()`（森林 depth≥1 → 核 id，零网络）。
- [ ] 模块级新增 `probeKernelTreeActivity()`（registry 优先 + 核树回退 + busy 集交集 + 有界超时）。
- [ ] `subscribeTurn`：新增 `treeWaitStartedAt`、`failCloseWithAbort`；重写 busy 分支；四条失败关闭路径接入 abort；unreachable `knownBusy` 补口径。
- [ ] 新增测试 `EurekaAgentService.w5WatchdogTreeExempt.test.ts`（RED-A/B/C）。
- [ ] 运行既有 watchdog 回归。

## 第四章：预期效果

### 验证方式

- RED-A：busy 父 + 活跃子，连续 ≥25 窗不得失败关闭（修复前会 fail-close）。
- RED-B：busy 父 + 无活跃子到 MAX ⇒ 失败关闭**且** abort 被调用（修复前无 abort）。
- RED-C：tree 等待达外层硬上限 ⇒ 失败关闭 + abort。
- 既有 watchdog 回归（d3 / wp4 / staleTerminal 等）全绿。

### 回滚方案

回滚 `EurekaAgentService.ts` 本波改动与新增测试文件；不影响 `modules/**`、`public/**`。

## 第五章：最终结果（完成记录）

### 改动落点

- `EurekaAgentService.ts` 顶部常量：`TURN_WATCHDOG_TREE_MAX_WAIT_MS`（默认 3_600_000ms = 60min，env `EUREKA_TURN_WATCHDOG_TREE_MAX_WAIT_MS` 覆盖）。依据：现场父等待 42min、子代理均活着；60min 为安全余量，远大于 20 窗（30min），且外层硬上限防永久悬挂。
- `SessionRelay.listDescendantKernelSessionIds()`：本进程森林已知后代核 id（**零网络**）。
- 模块级 `probeKernelTreeActivity()`：registry 优先 → 未登记则回退既有 `kernelTreeDescendants()`（`/children` BFS，`TURN_RECONCILE_TIMEOUT_MS` 额外封顶）→ 与 `getKernelBusySessionIdsCoalesced()` 交集判定 `treeActive`；失败一律 `active:false`（不误放行）。
- `subscribeTurn()`：
  - 新增 `treeWaitStartedAt`；`busy` 分支 `treeActive===true` ⇒ 不递增 `busyWindows`、`armWatchdog()` 续等（info），达 `TURN_WATCHDOG_TREE_MAX_WAIT_MS` ⇒ `tree-wait-max` 失败关闭；
  - `treeActive===false` ⇒ 原 `busyWindows` 计数到 MAX 失败关闭；
  - 新增 `failCloseWithAbort()`：failed / stalled / busy-max / tree-wait-max / unreachable-exhausted 五条失败关闭路径先 best-effort `interruptKernelSession()`（只 abort 不 delete、幂等、吞错），日志带 `abortedKernel`/`abortFailure`；
  - `unreachable` 的 `knownBusy` 口径补 `treeWaitStartedAt !== null`（曾在父等待则沿用更长有界退避）。

### 红先证（改前 RED）

- RED-A：改前 busy 父 + 活跃子，MAX=3 时第 3 窗即 `settleReject`（未处理 rejection 打印 `Eureka 回合终态丢失：核侧持续 busy 但连续 3 个窗口…按失败关闭`，栈 `EurekaAgentService.ts:2431`）。
- RED-B：改前失败关闭但 `interruptFetches=0`（`AssertionError: expected 0 to be >= 1`）。
- RED-C：改前无 tree 外层上限，`settleOutcome='pending'`（`expected 'pending' to be 'rejected'`）。

### 转绿（改后）

`EurekaAgentService.w5WatchdogTreeExempt.test.ts`：**3 passed / 0 failed**（RED-A ≥25 窗仍 pending；RED-B rejected 且 interrupt≥1；RED-C rejected 且 interrupt≥1）。

### 回归

watchdog / reconcile 相关 10 文件：**64 passed / 1 failed / 65 total**。
唯一失败 = `EurekaAgentService.terminalFrame.test.ts` KB-2b，**与本波无关的既有回归**：
- 根因（确定性归因）：`runSessionCascade` 现以 `getKernelBusySessionIdsCoalesced({ fresh: true })` 请求
  `/api/session/status?fresh=1`（F702 C5 / 面-B W4-05），而该测试路由器 busy 匹配为
  `/\/api\/session\/status$/`（不含 query）⇒ 未命中/抛错 ⇒ `busyIds=null` ⇒ 非 subtree 的 kernel 腿跳过
  ⇒ `report.children=[]`。本波未触碰 `runSessionCascade`/该测试，属**并发支线的产品-测试漂移**，
  按硬边界不越界修复，作为残差上报。

### 类型检查

`tsgo --noEmit -p tsconfig.node.json`：输出均为无关既有文件错误（BridgeProcessManager 测试 / promptModelBinding / blackbox export / idePanelIpc）；**过滤 `EurekaAgentService.ts` 与 `w5WatchdogTreeExempt` 无任何错误**。

### pending-activation

需重建并重启 Cherry 渲染/主进程，本波修复方在生产生效（本波仅改 TS，不重启不构建 electron）。

### 三值

`已闭合`（本波范围；terminalFrame KB-2b 为范围外残差，未闭合但非本波引入）。
