# R9 T0 · P0 治理终止崩溃修复（通道 A）报告

- 日期：2026-10-27（本地 UTC+8）
- 执行叶：R9 T0 P0（general）
- 范围：仅 cherry 渲染层 6 文件 + 对应测试
- 纪律：未写 `modules/`、`public/`、`.trae/**`、`AGENTS.md`；**未启停 dev/核/桥**；未 build；未直接调 npm/pnpm（均经 `run_pnpm.py`）；单次测试 ≤5min。
- **结论：通道 A 绿；P0 未做 live 闭合，不宣称已闭合。** live G1–G8 留给 T2 V1。

---

## 一、六触点逐条状态

| # | 文件:行（修后） | 修改 | 状态 |
|---|---|---|---|
| 1 | `types/newMessage.ts:53` | `MessageBlockStatus` 增 `CANCELLED = 'cancelled'`（注释标 R9 P0；旧枚举未删） | 完成 |
| 2a | `services/subagent/subagentState.ts:215` | `stateFromBlockStatus` 增 `case 'cancelled': return 'cancelled'`（failed 分支旁） | 完成 |
| 2b | `services/subagent/subagentState.ts:365` | `blockStatusOfState`：`cancelled → 'cancelled'`；`failed → 'failed'` | 完成 |
| 3a | `services/subagent/subagentTerminal.ts:115` | `terminalBlockStatus`：`succeeded→DONE` / `cancelled→CANCELLED` / `failed→FAILED` | 完成 |
| 3b | `services/subagent/subagentTerminal.ts:73-78` | `SUBAGENT_TERMINAL_PROTECTED_STATUSES` 增 `CANCELLED` | 完成 |
| 3c | `services/subagent/subagentTerminal.ts:119-129` | `failureReason` 仍仅 `terminal==='failed'` | 完成（未改） |
| 4a | `services/messageStreaming/callbacks/subagentCallbacks.ts:439-459` | `eventCancelled` 从 `eventFailed` 拆出；`nextStatus` 优先级：prior 终态（含 CANCELLED）→ CANCELLED → FAILED → DONE → UNKNOWN | 完成 |
| 4b | `subagentCallbacks.ts:485-495` | `settleFinishOnBlock` 的 `ingestBlockStatus` 包 try/catch（`R9 P0 safe ingest (subagent-finish)`，不抛） | 完成 |
| 4c | `subagentCallbacks.ts:1131-1141` | restored 建块 `ingestBlockStatus` 同样 try/catch（`R9 P0 safe ingest (restored start)`） | 完成 |
| 4d | `subagentCallbacks.ts:38-46` | `DELEGATION_ROW_SETTLED_STATUSES` 补 `CANCELLED`（同文件终态集，防整块 put 降级） | 完成（顺带） |
| 5 | `pages/agents/hooks/useClusterTreeActions.ts:202` | `status: state === 'failed' ? FAILED : CANCELLED`（去裸串 cast）；`:301` 为 registry 状态路径，非块写面，无需改 | 完成 |
| 6a | `pages/agents/AgentChat.tsx:643-650` | 卫生 effect `ingestBlockStatus` try/catch + `logger.warn`，继续下一块，不抛出 | 完成 |
| 6b | `AgentChat.tsx:322-324` | `mainMessagesElement` 外层包 `ErrorBoundary`（key 随会话重置） | 完成 |
| 6c | `AgentChat.tsx:960-967` | 子会话视图 `AgentSessionMessages` 同样包一层 `ErrorBoundary`（key 随子会话重置） | 完成 |
| 6d | 全局 `components/ErrorBoundary.tsx` | **未改**（按要求） | 完成 |

> `AgentChat.tsx` 注释中的“修前 :634”在修后位于 `:644`（行号随后续注释变化）。

---

## 二、根因闭合说明（通道 A 层面）

**修前因果链**（`survey_governance_crash.md` §三）：

1. 主进程终止 → `terminal=cancelled` 帧；
2. `subagentTerminal` 把 `cancelled` 投影为 block `FAILED`；
3. 集群动作先写 registry `cancelled` + block `'cancelled'`（裸串）；
4. `AgentChat` 卫生 effect 无保护 `ingestBlockStatus('failed')`；
5. 状态机 `cancelled → failed` 无证据 ⇒ `SubagentStateError`；
6. 异常逃逸 → 全局 `ErrorBoundary` 接管主聊天 → 人类看到整页错误。

**修后**：

- 三面（terminal frame / cluster action / finish）对同一次取消统一产出 `CANCELLED`；
- `stateFromBlockStatus('cancelled') = 'cancelled'`，registry 不再把取消读成 `unknown`；
- `CANCELLED` 进入终态保护集，晚到 failed 帧不降级；
- `AgentChat` 卫生 ingest 失败只 warn，不再把投影异常升级为页面崩溃；
- 即使仍有未预见的单块异常，消息区局部 `ErrorBoundary` 也只替换消息区，不再整页兜底。

**未证明**：真实治理子代理终止时「无 alert / 无 SubagentStateError / 主聊天存活 / 无 reload / 三面状态一致 / fact 落盘」——这些是 live G1–G8，本轮**未跑**。

---

## 三、代码 diff（逻辑摘要）

```diff
# types/newMessage.ts
   DONE = 'done',
   FAILED = 'failed',
+  // R9 P0（2026-10-27）：统一取消词汇表——取消是独立终态，不得再借用 FAILED 载体。
+  CANCELLED = 'cancelled',

# services/subagent/subagentState.ts
   case 'error':
   case 'failed':
     return 'failed'
+  case 'cancelled':
+    return 'cancelled'
...
-  if (state === 'failed' || state === 'cancelled') return 'failed'
+  if (state === 'cancelled') return 'cancelled'
+  if (state === 'failed') return 'failed'

# services/subagent/subagentTerminal.ts
-  terminal === 'succeeded' ? MessageBlockStatus.DONE : MessageBlockStatus.FAILED
+  succeeded ⇒ DONE; cancelled ⇒ CANCELLED; failed ⇒ FAILED
   SUBAGENT_TERMINAL_PROTECTED_STATUSES += MessageBlockStatus.CANCELLED

# services/messageStreaming/callbacks/subagentCallbacks.ts
-  priorTerminal = DONE || FAILED
+  priorTerminal = DONE || FAILED || CANCELLED
-  eventFailed = failed || cancelled || error
+  eventCancelled = cancelled
+  eventFailed = failed || error
   nextStatus: priorTerminal&&!correction → prior; eventCancelled → CANCELLED; eventFailed → FAILED; ...
+  try { ingestBlockStatus(...) } catch { logger.warn('R9 P0 safe ingest ...') }   # 两处
+  DELEGATION_ROW_SETTLED_STATUSES += CANCELLED

# pages/agents/hooks/useClusterTreeActions.ts
-  status: (state === 'failed' ? FAILED : 'cancelled') as MessageBlockStatus
+  status: state === 'failed' ? FAILED : MessageBlockStatus.CANCELLED

# pages/agents/AgentChat.tsx
+  import { ErrorBoundary } from '@renderer/components/ErrorBoundary'
+  mainMessagesElement 外层 <ErrorBoundary key={messagesSessionId}>…</ErrorBoundary>
+  子会话 <AgentSessionMessages> 外层同样包裹
+  卫生 effect ingest 包 try/catch + logger.warn，继续下一块
```

---

## 四、测试清单与结果（通道 A）

| 批次 | 文件 | 命令（`--project`） | rc | 结果 | 墙钟 |
|---|---|---|---|---|---|
| RED（修前） | state / terminal / serialization / p0cancelled | `renderer` | 1 | 3 failed / 1 passed；**9 failed / 62 passed** | 5.6s（vitest 3.19s） |
| GREEN（主判据） | 同上 4 文件 | `renderer` | 0 | **4 passed / 71 passed** | 5.7s（vitest 3.10s） |
| 回归（callbacks） | R1FinishEvidence / framestamp / R18J2 / R0RedF1 / OwnershipKeys / PersistIdempotency / p0cancelled | `renderer` | 0 | **7 passed / 51 passed** | 5.9s |
| 回归（cluster actions） | useClusterTreeActions / R2TerminateAction / R7TerminalBlockSync | `renderer-browser` | 0 | **3 passed / 27 passed** | 5.4s |
| 回归（AgentChat） | AgentChat.f20b3authority / DelegationDrilldownE2E | `renderer-browser` | 0 | **2 passed / 8 passed** | 10.1s |

完整命令（主判据）：

```powershell
python D:\eureka_agent\run_pnpm.py vitest run --project renderer `
  src/renderer/src/services/subagent/__tests__/subagentState.test.ts `
  src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts `
  src/renderer/src/services/subagent/__tests__/subagentTerminal.serialization.test.ts `
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentCallbacks.p0cancelled.r9.test.ts
```

日志：`red_run.txt`（修前）/ `green_run.txt`（修后）。

### 新增/修改测试

- `subagentState.test.ts`
  - `stateFromBlockStatus('cancelled') === 'cancelled'`；
  - `blockStatusOfState('cancelled') === 'cancelled'` + 可表示态互逆；
  - `ingestBlockStatus('cancelled')` 驱动 registry `cancelled`。
- `subagentTerminal.test.ts`
  - cancelled 帧 ⇒ block `CANCELLED`、无 `failureReason`、registry `cancelled`；
  - 已 `CANCELLED` 块收 failed 帧 ⇒ `skipped=1 / written=0`、零 dispatch/零落库；
  - `KA-4a` 枚举期望改为 `succeeded→DONE / cancelled→CANCELLED / failed→FAILED`（failed 用例未放宽）。
- 新增 `SubagentCallbacks.p0cancelled.r9.test.ts`
  - finish `cancelled` ⇒ `CANCELLED`；`failed` ⇒ `FAILED`（对照）；
  - prior `CANCELLED` 收 failed ⇒ 保持 `CANCELLED`；
  - registry `cancelled` × 块 `WRITING` × finish failed ⇒ 不抛 + `R9 P0 safe ingest` warn。

---

## 五、红先证

- 真实 RED：修源码前跑新增判据，9 条失败，证据见 `red_evidence.md` 与 `red_run.txt`（含完整堆栈；第 9 条即真机同款 `SubagentStateError: 终态重置缺少证据：cancelled → failed（须 action_receipt / cancel_reason）` 文本）。
- 测试内联反事实锚：每个新增/改判据都执行「故意断言错的期望 ⇒ 期望 `AssertionError`」，绿侧持续证明判据非恒真。
- 修改的旧断言范围：仅将“cancelled 期望 FAILED”的取消语义改为 `CANCELLED`；**failed 用例一条未改**。

---

## 六、残余风险（不冒充闭合）

1. **live 未跑**：G1–G8（无 alert / 无 `SubagentStateError` / 主聊天存活 / 面板与 dock 存活 / `timeOrigin` 不变 / 三面状态一致 / terminal fact 落盘 / finish 不抛）全部未验证；本轮不宣称 P0 live 闭合。
2. **主进程镜像仍无 cancelled**：`channels/subagentState.ts` 的 `mapMadokaStatus` 未改（fail-closed 边界），治理族主进程侧若把取消以 Madoka 状态下发，仍会落 null；不在本叶写面。
3. **legacy 视图仍把 cancelled 映射为 failed**：`childLifecycleOfState('cancelled') === 'failed'`（IPC legacy 契约保持）；若下游以 legacy 视图展示，仍可能显示“失败”。本叶按要求只改映射、未改九态/转移表。
4. **`AgentChat` 权威收口分支**：`:587` 仍是 `settle.to === 'failed' ? FAILED : DONE`；当前 `mapMadokaStatus` 不产 `cancelled` 故不触发，但未来若引入 cancelled 权威结算会误写 DONE。
5. **`settleFinishOnBlock` 的 correction 分支**（`reconcileTerminalFromEvidence`）未包 try/catch；该路径携带证据、理论上合法，但若证据门求值异常仍可能抛出。
6. **UI 汇总语义**：`DelegationGroup.tsx` 注释仍按「FAILED / 状态机 failed|cancelled 合并计入 failed」聚合；本次未改显示层聚合口径（属于展示策略，不是本次崩溃根因）。
7. **未跑全量/typecheck**：按 HD10 基线 typecheck 已红（RC2/23），本叶未跑全量 vitest、未跑 typecheck；因此不能以“全仓绿”表述。
8. **局部 ErrorBoundary 的 fallback**：复用全局 `ErrorBoundary` 的默认 fallback（内联 alert，含人工“重新加载”按钮）；它不是整页自动 reload，但按钮仍会 reload——若要求“绝不出现 reload 入口”，需后续自定义 fallback（本轮按要求用默认）。
9. **旧 Dexie 数据**：历史取消块仍可能是 `'failed'`，未迁移；`coerceLegacyState` 会把 `'cancelled'` 正确识别为终态，但历史 `'failed'` 无法与真失败区分（设计内不迁移）。

---

## 七、未做项

- live G1–G8（T2 V1，offset 14）——未启实例、未注入提示词。
- 主进程 `channels/subagentState.ts` 取消词表补齐/边界测试——超出本叶写面。
- 全 `MessageBlockStatus` 消费点逐点 grep 审计（仅按 P0 六触点 + 同文件终态集检查）。
- 全量 vitest / typecheck / build。
- module12 任何写操作（未触碰，遵守 REC 独占与 RECOVERY_LOCK）。
- 未改全局 `ErrorBoundary`。

---

## 八、通道 A 判定

**通道 A：绿**（主判据 71 passed；相关回归 51 + 27 + 8 passed，rc 全 0）。
**通道 B / live：未执行**。
**P0 状态：代码修复完成 + 通道 A 绿；live 未证；不宣称闭合。**
