# R2-1「原子终止帧」叶报告（W1-β / G2 / wp-1）

> 组级契约：`test_reports/f27/r2r3/g2/GROUP_CONTRACT.md`（逐字遵守）。
> 任务书：G2 lead 派发的 R2-1（§0~§6）。本叶**不宣称 W1-β/G2 闭合**；仅 R2-1 代码+单测交付，待组 lead 裁决与 GN-004。

## 0. 三段交接

### (1) 工程过程（已完成顺序）

1. 读取 GROUP_CONTRACT、M13 契约 §2.2/§2.3/§3.2/§5/§6、R2R3 批文档 §2.1、R0_RED；读生产现状（hook / EurekaAgentService 终止段 / sessionStreamIpc / preload / f34 两文件）与既有测试。
2. **改前 RED 取证**（生产代码未动）：
   - `R0M13TerminateRecord.r0m13` → exit 1（M13 红基线）。
   - `R0RedH2Terminate.r0red`（旧 C2/C3 口径）→ exit 1（7 failed）。
   - `useClusterTreeActions.test`（旧二步口径）→ exit 0（旧期望，改后须重写）。
3. **新建 `R2TerminateAction.r2.test.tsx` 并先跑 RED**（当前 hook 必红）→ exit 1，**7 failed / 4 passed (11)**；日志 `logs/red_pre_R2TerminateAction.browser.log`。
4. 实现生产改动：
   - hook：M13 类型（15 字段）+ 单步 `terminateNode(id, scope, options?)`；删除 `sendParentMessage` 动作面与实现；`ClusterStreamApi` 只强制 `clusterTerminateNode`；record 驱动 registry 纠偏；绝不写 `human_aborted`。
   - 主进程：`TerminalRecord` 构造 + `ClusterTerminateResult.record`；幂等 Map（256 FIFO）；`stopGovernanceChild` / `stopSessionCascade` 可选 `terminalContext`；`emitChildTerminalFrame` 可选 `terminalProjection`（M9 7 字段）；`SUBAGENT_TERMINAL_REASONS` 未改。
   - IPC/preload：可选键透传；3 实参旧载荷保持不变。
   - f34：`CANCEL_SOURCES` 加 `human`；`f34_eureka_guard` 主进程 record add-only 透传（无 record 不伪造）；parent fallback 保留（R2-4 才退役）。
5. 重基/重写旧测试并补 main/f34 断言；跑 GREEN 与回归锁。

### (2) 交接状态

| 项 | 状态 |
|---|---|
| R2-1 代码 + 通道 A 单测（本叶写面） | **已闭合（本叶范围）** |
| R0M13 红基线转绿 | **已闭合**（4 文件 47 passed） |
| 旧测试反向锁留痕 | **已闭合**（§4 引文） |
| `typecheck:node`（main/preload） | **已闭合**（exit 0） |
| `typecheck:web` | **未闭合（已知中间态）**：仅 3 处组件/组件测试错误，归 R2-3 接线（§6） |
| f34 fallback 退役 / 内核 M2/M3 / 真机 MDLT | **未闭合**（R2-4 / infra train / R5，非本叶） |
| 新证据域 REPORT + logs | **已交付** |

三值口径：R2-1 单测面 = `已闭合`；W1-β/G2 整体 = `未闭合`；真机/内核行为 = `当前不可判定`。

### (3) 最终结果（产出物清单）

- 生产改动：`useClusterTreeActions.ts`、`EurekaAgentService.ts`（终止段）、`sessionStreamIpc.ts`、`preload/index.ts`、`f34_eureka_guard.py`、`f34_hang_guard.py`。
- 测试改动/新增：`R2TerminateAction.r2.test.tsx`（新）、`R0M13TerminateRecord.r0m13.test.tsx`、`R0RedH2Terminate.r0red.test.tsx`、`useClusterTreeActions.test.tsx`、`EurekaAgentService.f27ClusterActions.test.ts`、`test_f34_eureka_guard.py`、`test_f34_hang_guard_logic.py`。
- 证据：本 REPORT + `logs/*.log` + `logs/*.meta.json`。
- 回退：`test_reports/f27/r2r3/snapshots/pre/g2/` + `MANIFEST.json`（改前快照，组 lead 已建）。

---

## 1. 改动 file:line 清单

| 文件 | 位置 | 改动 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts` | 44-77 | 导出 `TerminalRecord`（15 字段）+ 5 个 M13 字面量类型 |
| 同上 | 78-88 | `ClusterTerminateOptions {note?,tags?,reasonCode?,idempotencyKey?}` |
| 同上 | 99-112 | `ClusterTerminateResult.record?: TerminalRecord | null` |
| 同上 | 114-122 | `ClusterTreeActions` 仅 `terminateNode(id, scope, options?)`（删 `sendParentMessage`） |
| 同上 | 128-134 | `ClusterStreamApi` 只强制 `clusterTerminateNode(sessionId, scope, actorSessionId?, options?)` |
| 同上 | 137-145 | `resolveStreamApi` 不再要求 legacy `clusterSendParentMessage` |
| 同上 | 158-192 | 固定 4 实参调用；`record` 驱动 `driveTo`；record 缺失 + ok/cancelled 仅收据纠偏 cancelled |
| 同上 | 194 | 返回面 `{ terminateNode }` |
| `.../main/services/agents/services/EurekaAgentService.ts` | 38 | `import { randomUUID } from 'node:crypto'`（终止段生成 frameId/idempotencyKey） |
| 同上 | 4709-4765 | `TerminalActor/State/Cause/ReasonCode/Evidence*`、`TerminalRecord`（15 字段）、`TerminalFrameProjection`（M9 7 字段）、`TerminalStopContext` |
| 同上 | 4787 / 4810 | `terminalProjection?`（rawValue / EmitChildTerminalFrameInput） |
| 同上 | ~4855 | emit 时携带 `terminalProjection`（add-only） |
| 同上 | 4898-4902 | `stopGovernanceChild(childId, actorId?, terminalContext?)` |
| 同上 | 4985-5028 | 有上下文且 `final=failed` ⇒ 发 `cancelled` + 7 字段投影（无 reason=human_aborted）；无上下文分支逐字保留 |
| 同上 | 5059-5072 | `ClusterTerminateResult.record?` + `ClusterTerminateOptions` |
| 同上 | 5092-5173 | 幂等表（256 FIFO）、`registeredDescendantsOf`（停止前取 affected、去重、不含 target）、`buildHumanTerminalRecord`（evidence 双源） |
| 同上 | 5175-5320 | `terminateClusterNode(sessionId, scope, actorSessionId?, options?)`：幂等、context、结果映射（succeeded/unknown 无 record；failed→cancelled+record；无 parent 无 record） |
| 同上 | 5422-5426 | `stopSessionCascade(cherryId, terminalContext?)` |
| 同上 | ~5495-5510 | registry 腿：上下文下 `failed→cancelled`（同事务 frameId） |
| 同上 | ~5533-5556 | kernel-only 腿：有上下文发 `cancelled`（不写 human_aborted）；无上下文逐字保留 |
| `.../main/services/agents/services/channels/sessionStreamIpc.ts` | 11-27 / 275-309 | handler 透传 `idempotencyKey/note/tags/reasonCode`；无可选键仍 3 实参委托（旧锁兼容） |
| `cherry-studio-v1.9/src/preload/index.ts` | 794-817 | `clusterTerminateNode(sessionId, scope, actorSessionId?, options?)`；3 实参载荷恰 3 键；返回含 `record?` |
| `modules/模块0_核适配层/f34_hang_guard.py` | 94 | `CANCEL_SOURCES` 加 `"human"` |
| `modules/模块0_核适配层/f34_eureka_guard.py` | 1040-1055 | 主进程 `/terminate` 返回含 `record` ⇒ `main_action_ok` 事件与 result add-only 透传；无 record 不写该键 |

测试文件改动（全部在任务书写面内）：

| 文件 | 改动 |
|---|---|
| `hooks/__tests__/R2TerminateAction.r2.test.tsx` | **新建** 11 案：单步面/4 实参/record 驱动/缺 record unknown/幂等键透传/零父投递/fail-loud |
| `hooks/__tests__/R0M13TerminateRecord.r0m13.test.tsx` | 默认 IPC mock 改为 `COMPLIANT_RESULT`（模拟 R2-1 后主进程）；断言函数未削弱 |
| `hooks/__tests__/R0RedH2Terminate.r0red.test.tsx` | 重基到 M13：camelCase 同帧、15 字段 record、投影常量负例、cancelled/human_terminated |
| `hooks/__tests__/useClusterTreeActions.test.tsx` | 重写为单步：删除二步 sendParentMessage 用例；保留越权/缺 actor/preload 缺失；A+C 改 cancelled |
| `main/.../__tests__/EurekaAgentService.f27ClusterActions.test.ts` | F3-α/β 改 cancelled+record+affected；新增幂等重放、无 parent 无 record；legacy 留言用例保留 |
| `modules/模块0_核适配层/test_f34_hang_guard_logic.py` | 新增 `test_r21_cancel_sources_include_human`（红先证两跑） |
| `modules/模块0_核适配层/test_f34_eureka_guard.py` | 新增 record 透传正例 + 无 record 负例（各含 red_green 红先证 + selfcheck） |

---

## 2. RED 两跑证据（改前红 → 实现后绿）

| 跑次 | 文件 | exit | 结果 | 日志 |
|---|---|---|---|---|
| RED（改前，基线） | `R0M13TerminateRecord.r0m13.test.tsx` | 1 | M13 红基线（含 `expected 'failed' to be 'cancelled'`） | `logs/red_pre_R0M13.browser.log` |
| RED（改前，基线） | `R0RedH2Terminate.r0red.test.tsx` | 1 | 7 failed（旧 C2/C3 口径） | `logs/red_pre_R0RedH2.browser.log` |
| RED（改前，旧口径绿） | `useClusterTreeActions.test.tsx` | 0 | 旧二步实现全绿（改后按 M13 重写） | `logs/red_pre_useClusterTreeActions.browser.log` |
| **RED（新判据，改前）** | `R2TerminateAction.r2.test.tsx` | 1 | **7 failed / 4 passed (11)**；失败均 `AssertionError` | `logs/red_pre_R2TerminateAction.browser.log` |
| GREEN（实现后） | 上述 4 个 hook 测试合并 | 0 | **4 files / 47 passed** | `logs/green_hooks.browser.log` |
| GREEN（实现后） | `EurekaAgentService.f27ClusterActions` | 0 | **19 passed** | `logs/green_f27ClusterActions.main.log` |
| 回归锁 | `EurekaAgentService.terminalFrame` + `.e1e2` | 0 | **2 files / 19 passed**（无期望改动） | `logs/green_stop_chain.main.log` |
| 回归锁（追加） | `b6_6StopRetry` + `c13ShortCircuit` + `f19e2` | 0 | **3 files / 30 passed**（无上下文路径逐字不变） | `logs/regression_stop_extra.main.log` |
| 通道兼容 | `sessionStreamIpc.f27ClusterActions` + `preloadActorForward` + `F34EMainActionServer` | 0 | **3 files / 24 passed** | `logs/green_ipc_preload.main.log` |
| Python | `test_f34_hang_guard_logic.py` | 0 | **29 passed** | `logs/green_f34_hang_guard_logic.py.log` |
| Python | `test_f34_eureka_guard.py` | 0 | **19 passed** | `logs/green_f34_eureka_guard.py.log` |
| 静态 | `tsgo -p tsconfig.node.json` | 0 | 0 error（main/preload/主进程测试） | `logs/typecheck_node.log` |
| 静态 | `tsgo -p tsconfig.web.json` | 2 | **已知中间态**：3 error（§6） | `logs/typecheck_web.log` |

RED 关键输出（`red_pre_R2TerminateAction`）：

```
Test Files  1 failed (1)
     Tests  7 failed | 4 passed (11)
失败用例：R2-01 / R2-02 / R2-03 / R2-04 / R2-05 / R2-07 / R2-08
```

失败形态示例（改前）：`expected [ 'terminateNode', 'sendParentMessage' ] to deeply equal [ 'terminateNode' ]`、`expected [ 'child-a', 'subtree', 'root-a' ] to deeply equal [... , {}]`、registry `expected 'failed' to be 'cancelled'`。

> 说明：`R0RedH2` 重基后的新断言以**内联反事实负例**承担「红先证」（见各用例 `expect(() => expect(...错期望...)).toThrow()`）；改前基线红见上表。

---

## 3. 新判据红先证（反事实断言）

| 判据 | 反事实断言（实现后仍必抛） | 文件:行 |
|---|---|---|
| 动作面仅 `terminateNode` | `expect(keys).toContain('sendParentMessage')` | `R2TerminateAction.r2.test.tsx` R2-01 |
| 固定 4 实参 | `expect(calls[0][3]).toBeUndefined()` | 同上 R2-02/R2-03 |
| record→registry cancelled | `expect(projected.state).toBe('failed')` | 同上 R2-04 |
| 缺 record 不伪造 | `expect(terminated.record).toBeDefined()` | 同上 R2-05 |
| unknown 不纠偏 | `expect(state).toBe('cancelled')` | 同上 R2-06 |
| failed record→error | `expect(projected.state).toBe('cancelled')` | 同上 R2-07 |
| 零父投递 | `expect(clusterSendParentMessage).toHaveBeenCalled()` | 同上 R2-08 |
| 旧 snake 字段退役 | `expect(payload).toHaveProperty('reason_code')` | `R0RedH2Terminate.r0red.test.tsx` C2-02 |
| registry=cancelled | `expect(record.state).toBe('failed')` | 同上 C2-03 |
| M10 不承载 cause | `expect(projected.cause).toBe('human_terminated')` | 同上 C2-04 |
| `CANCEL_SOURCES` 含 human | `red_green(..., True, False)` | `test_f34_hang_guard_logic.py` |
| f34 record 透传 | `red_green(..., 'trm_f34_0001', None)` | `test_f34_eureka_guard.py` E-m1r |
| f34 无 record 不伪造 | `red_green(..., False, True)` | 同上 E-m1n |

---

## 4. 反向锁：旧期望逐字引文（保留，不静默删除）

### 4.1 `R0M13TerminateRecord.r0m13.test.tsx`（改前默认 IPC mock）

```ts
ipc.clusterTerminateNode.mockReset().mockResolvedValue({ ok: true, state: 'cancelled', scope: 'subtree' })
```

（无 record；C3-03 依赖 `resolveStreamApi` 强制 legacy —— 改前红。）

### 4.2 `R0RedH2Terminate.r0red.test.tsx`（旧 C2/C3 口径）

```ts
const TERMINATION = {
  note: '方向不对了',
  tags: ['direction_drift', 'human_stop'],
  reason_code: 'direction_drift',
  reason_text: '方向不对了'
}

expect(payload).toMatchObject({
  atomic: true,
  note: '方向不对了',
  tags: ['direction_drift', 'human_stop'],
  reason_code: 'direction_drift'
})
expect(typeof payload?.frameId, '同一帧 frameId 必填').toBe('string')
expect(typeof payload?.transactionId, '同一事务 transactionId 必填').toBe('string')

function assertFullReceipt(receipt) {
  expect(typeof receipt?.receiptId).toBe('string')
  expect(typeof receipt?.idempotency_key, '回执幂等键必填（CORE-C3）').toBe('string')
  expect(receipt?.delivery).toBe('tool_result')
  expect(receipt?.user_messages_added, '父会话 user message 增量必须 0（R-03）').toBe(0)
  expect(receipt?.parent_interrupted, '父回合不得被打断').toBe(false)
  expect(receipt?.promptCalls, '终止链 /prompt 调用必须 0（R-02）').toBe(0)
  expect(receipt?.parent_user_msg_diff, '父 user message id 差必须 0').toBe(0)
  expect(receipt?.parent_turn_state).toBe('continued')
  expect(receipt?.terminal_irreversible).toBe(true)
}
```

> M13 处置：`frame/receipt` 并列对象、`reason_code/reason_text`、`atomic/transactionId`、投影常量全部**退役**（改由 §2.2.3 + §2.3.3 断言常量承载，测试中作 `FORBIDDEN_RECORD_KEYS` 负例）。

### 4.3 `useClusterTreeActions.test.tsx`（旧二步口径）

```ts
it('二态①（空留言）：终止成功 + sendParentMessage 空 text ⇒ {delivered:false,reason:empty} 且零 IPC', ...)
it('二态①b（空白留言）：纯空白 text 视同空留言（trim 语义）', ...)
it('二态②（有留言）：IPC 载荷 = {parentSessionId, text, actorSessionId}（父会话收条由主进程投递承载）', ...)
it('I6：留言只投上级（parentSessionId），不投被终止节点自身——负向判据 + 红先证', ...)
it('A+C：主进程终止失败收据 → registry 纠正为 failed（非显示层覆盖）', ...)
mocks.clusterTerminateNode.mockReset().mockResolvedValue({ ok: true, state: 'failed', reason: 'human_aborted' })
```

> M13 处置：二步/父留言用例整组退役（R-M13-01/08）；A+C 由 `failed` 改 `cancelled`（record 驱动）；保留越权 fail-loud、缺 actor、接口缺失。

### 4.4 `EurekaAgentService.f27ClusterActions.test.ts`

```ts
expect(r).toMatchObject({ ok: true, state: 'failed', reason: 'human_aborted', scope: 'node' })   // F3-α
expect(r).toMatchObject({ ok: true, state: 'failed', scope: 'subtree' })                          // F3-β
```

> M13 处置：F3-α → `state: 'cancelled'` + 15 字段 record + evidence ≥2 异源 + `affected=[]`；F3-β → `affected=['d2']` + `parentSessionId='main'`；新增幂等重放 / 无 parent 无 record；legacy 留言用例（F4-α~γ、越权 δ/ε、故障注入①②③、RED-①②③）**原样保留**。

---

## 4A. 续接修复（组 lead 裁决后，2026-10-24）

> 组 lead 裁决：	ypecheck:web 3 处中间态接受（R2-3 接线中）；F34EMainActionServer options 透传归 R2-4（已完成）。本小节只记 R2-1 的单点小修，**不改变 §4 旧期望引文**。

### 4A.1 主进程 options 防守（fail-loud，入口且先于幂等查询）

- 实现：EurekaAgentService.ts:5163-5230（CLUSTER_TERMINATE_REASON_CODES / ssertClusterTerminateOptions），调用点 :5245（scope 校验之后、
equestedAt/幂等查询之前）。
- 策略：**拒绝而非规范化**（注释已写明）——非法 tags（空项/重复）一律抛错，不静默去重/裁空，避免产出不合 public schema 的 record。

| 入参 | 规则 | 失败行为 |
|---|---|---|
| 
ote | 
ull/undefined 合法；否则必须是 string 且 length <= 120 | 抛 非法 note |
| 	ags | 
ull/undefined 合法；否则必须 string[]、每项非空（trim 后）、**无重复** | 抛 非法 tags |
| 
easonCode | 
ull/undefined 合法；否则 ∈ {direction_drift, insufficient_evidence, human_withdrawal, human_note} | 抛 非法 reasonCode |
| idempotencyKey | 
ull/undefined 合法；否则非空 string（纯空白拒绝） | 抛 非法 idempotencyKey |

- 15 字段键齐备行为**未变**：
ote ?? null / 	ags ?? [] / 
easonCode ?? null。

### 4A.2 新增负例（先红后绿）

- **RED（实现前）**：logs/red_options_guard.main.log → exit 1，**5 failed / 20 passed (25)**；5 条均 AssertionError: promise resolved ... instead of rejecting（说明旧实现确实静默接受非法 options）。
- **GREEN（实现后）**：logs/green_f27ClusterActions.main.log → exit 0，**25 passed (25)**。

| 用例 | 断言 |
|---|---|
| F3-ζ 
ote 121 字 | rejects /note/ + stopSpy 零调用 |
| F3-η 非法 
easonCode='drift' | rejects /reasonCode/ + stopSpy 零调用 |
| F3-θ 	ags=['ok',''] | rejects /tags/ + stopSpy 零调用 |
| F3-ι 	ags=['a','a'] | rejects /tags/（不做静默去重） |
| F3-κ idempotencyKey='   ' | rejects /idempotencyKey/ |
| F3-λ 边界正例 
ote=120 + 唯一非空 tags + 合法 reasonCode | 接受，record 仍 15 字段、字段值原样保留 |

### 4A.3 复跑（覆盖 wp-1/logs）

| 项 | rc | 结果 | 日志 |
|---|---|---|---|
| EurekaAgentService.f27ClusterActions | 0 | **25 passed**（19 + 6 新例） | logs/green_f27ClusterActions.main.log |
| 	erminalFrame + e1e2 回归锁 | 0 | **2 files / 19 passed** | logs/green_stop_chain.main.log |
| 	ypecheck:node | 0 | 0 error | logs/typecheck_node.log |
| RED（新增负例，实现前） | 1 | 5 failed / 20 passed | logs/red_options_guard.main.log |

> 残余不变：§6 的 R2-3 组件接线 / R2-4 fallback / 内核 M2/M3 / 真机仍为显式未闭合；F34EMainActionServer options 透传已由 R2-4 完成（不在本叶写面）。

---

## 5. 关键语义实现记录

- **record 只在人类确证 `failed` 时生成**：`succeeded`（自然完成竞态）与 `unknown` 只回 result，无 record（M1/R-M13-21）。
- **无 parent**：停止链仍带 `terminalContext`（发 `cancelled`，不写 `human_aborted`），但**不生成 record**，result `state='cancelled'`、无 `record` 键。
- **evidence 双源**：`action_receipt/source=main` + `idle_confirm/source=kernel`（`idle:<kernelSessionId>:<confirmedAt>`）。
- **幂等**：`Map<key, Promise<result>>`（有界 256 FIFO）；同 key 重放返回同一 record（同 frameId），停止链只执行一次；失败时移除 key。
- **affected**：停止前 `layeredDelegation(sessionId).byDepth.slice(1)` + **排除 target**（`byDepth` 索引是绝对 depth，契约表达式需补过滤；本叶已按「不含 target」语义实现）。
- **旧无上下文路径**：`stopGovernanceChild(childId, actorId)` / `stopSessionCascade(cherryId)` 的帧字面量与 `human_aborted` 行为**逐字不变**（terminalFrame/e1e2 回归锁 19 passed 佐证）。
- **preload 旧锁**：3 实参调用载荷仍为 `{sessionId, scope, actorSessionId}` 3 键（`preloadActorForward` 绿）。

---

## 6. 残余 / 不可判定

| # | 项 | 状态 | 归属/说明 |
|---|---|---|---|
| 1 | `typecheck:web` 3 处错误：`ClusterTreeCanvas.tsx:108` / `ClusterTreeNode.tsx:139`（`actions.sendParentMessage` 已不存在）、`components/__tests__/R0RedF2ClickV103.r0red.test.tsx:60`（对象字面量含 `sendParentMessage`） | **未闭合（已知中间态）** | **R2-3 必须接线**：删除节点卡/Cavnas 的父留言调用与输入，改为单步 `terminateNode(id, scope, options)` + 回执抽屉；R2-3 前不作为产品红 |
| 2 | f34 parent fallback（M5/M6/M7）仍活跃 | **未闭合** | R2-4（M2/M3 就位后退役）；本叶按任务要求保留 |
| 3 | 内核 M2 `CancelReason.terminal/source=human`、M3 `taskResult:true+frameId` | **未落地** | infra train（本批不改 `opencode/**`）；父 LLM 侧结构化投影当前不可判定 |
| 4 | f34 主进程 action server 未传 `options`（仍 3 实参） | **已知** | `F34EMainActionServer.ts` 不在本叶写面；`terminateClusterNode` 向后兼容，record 仍按默认 idempotencyKey 生成；R2-4 可补 |
| 5 | 真机 / MDLT / CDP / 共享核桥 | **未跑** | R5 / 通道 B；本叶只做通道 A |
| 6 | 内核 / 真机行为结论 | **当前不可判定** | 不得由本报告上升为闭合 |
| 7 | `R2TerminationAtomic.r2.test.tsx`（预登记） | **不存在** | R2-3 UI 面；本叶不创建 |

---

## 7. 回退

- 快照：`test_reports/f27/r2r3/snapshots/pre/g2/`（含 `cherry-studio-v1.9` / `modules` 与 `MANIFEST.json`）。
- 回退方法：按 MANIFEST 逐文件还原本报告 §1 所列改动；测试文件同批还原（新增的 `R2TerminateAction.r2.test.tsx` 可保留或删除，已预登记）。
- 无 `public/**`、`opencode/**`、`.trae/specs/**`、`AGENTS.md`、`current-note.md`、`vitest.config.ts`、`clusterTree.ts`、`subagentState.ts` 改动。

---

## 8. 复跑命令（Python subprocess 调 node.exe，无窗，deadline 300s）

```powershell
python C:\Users\jopsa\AppData\Local\Temp\opencode\r21_runner.py browser <log> <hook tests...>
python C:\Users\jopsa\AppData\Local\Temp\opencode\r21_runner.py main   <log> src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts
python C:\Users\jopsa\AppData\Local\Temp\opencode\r21_runner.py main   <log> src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts src/main/services/agents/services/__tests__/EurekaAgentService.e1e2.test.ts
cd modules\模块0_核适配层; python -m pytest test_f34_hang_guard_logic.py test_f34_eureka_guard.py -q
python C:\Users\jopsa\AppData\Local\Temp\opencode\r21_runner.py typecheck-node <log>
```

> 本叶结论：R2-1 单测面 `已闭合`；G2/W1-β 整体 `未闭合`；组件接线（R2-3）、f34 fallback 退役（R2-4）、内核 M2/M3、真机均为**显式残余**。**需组 lead 裁决**：是否接受 `typecheck:web` 的 3 处中间态错误作为 R2-3 前置条件，以及 f34 主进程 action server 是否由 R2-4 补 `options` 透传。
