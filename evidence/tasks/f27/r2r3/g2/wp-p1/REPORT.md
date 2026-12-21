# P1 回修叶 REPORT（G2 · W1-β / R2 · GN-004 R2R3 警示放行 P1-1/P1-2/P1-4）

> 叶：G2 组 lead 派发的 **P1 回修叶**（`general`）。
> 日期：2026-10-24。
> 性质：**本文件不宣称 W1-β / G2 闭合**，也不宣称 R2 闭合；只交付三项 P1 的回修 + 证据。
> 输入判据：`GN004_R2R3_REVIEW.md` §3.2/§3.4/§4（P1-1/P1-2/P1-4）/§6；`g2/GROUP_CONTRACT.md`；`f27/v10_3_contract/m13/contract.md` §2.2.1/§2.2.2/§2.3.1/§2.3.2/A6/K1/K6。
> 改前快照：`test_reports/f27/r2r3/snapshots/pre/g2-p1/`（13 文件 + `MANIFEST.json`，组 lead 建）。

---

## 0. 三段交接

### (1) 工程过程（按序）
1. 读 GN-004 审查（P1-1/P1-2/P1-4）、GROUP_CONTRACT、M13 契约、改前快照 MANIFEST。
2. 读现状生产段：`ChildSessionCoordinator`（type/isTerminal/transition/stop/settle）、主进程 `subagentState`、`EurekaAgentService`（isGovernanceStopConfirmedState / stopGovernanceChild / registeredDescendantsOf / buildHumanTerminalRecord / terminateClusterNode / stopSessionCascade）、`sessionStreamIpc`、`preload`、`delegationAbort`。
3. **先写 RED**：新增 P1 判据（5 main + 1 browser 失败，全部 `AssertionError`，无 `TypeError/SyntaxError` 冒充红）→ 日志 `logs/red_main.log` / `logs/red_browser.log`。
4. 实现 P1-1（协调器终态 cancelled + cause；主进程 stop 上下文 + 兜底 + 帧条件 + IPCC 确认态；preload 类型；delegationAbort cancelled 分支）。
5. 实现 P1-2 覆盖（M9 投影生产路径断言；**无生产改动**——投影已在 R2-1 落地，本项为覆盖缺口 + frameId 语义裁决）。
6. 实现 P1-4（`affected` = 实际受影响后代：停止前解析 pairs、停止后按 outcomes 过滤、kernel-only 排除、node=[]）。
7. GREEN 两轮（含反事实红先证补齐）+ 回归（actorGate/timing/preloadActorForward/sessionStreamIpc）+ `typecheck:node` / `typecheck:web` 0 error。

### (2) 交接状态（三值）
| 项 | 状态 |
|---|---|
| P1-1 H1=A 落到主进程协调器终态（M10） | **本叶范围已闭合**（代码 + 单测 + 类型；真机未跑） |
| P1-2 M9 投影生产路径覆盖 + frameId 语义 | **本叶范围已闭合**（测试覆盖；语义建议见 §4） |
| P1-4 `affected` 语义收口 | **本叶范围已闭合**（代码 + 单测；契约正本措辞建议见 §5） |
| 旧 `failed(human_aborted)` 路径（global stop / legacy / guard/system） | **保留**（未统一，显式残余） |
| `MessageBlockStatus` 枚举 | **未扩**（受控 cast；显式残余） |
| kernel-only 后代进 `affected` | **不伪造**（排除 + 日志；显式残余） |
| 真机 / MDLT / CDP / 共享核桥 | **当前不可判定**（本批禁跑） |
| W1-β / G2 整体 | **未闭合**（本叶不宣称） |

### (3) 最终结果（产出物）
- 生产：`ChildSessionCoordinator.ts`、`channels/subagentState.ts`、`EurekaAgentService.ts`（终止/停止/级联段）、`preload/index.ts`（仅类型）、`renderer/src/services/delegationAbort.ts`；**另含一处边界类型适配** `main/services/blackbox/index.ts`（见 §6-1，仅类型窄化、运行时值保留）。
- 测试：4 个测试文件（新增 11 案 + 保留旧案）。
- 证据：本文件 + `logs/`（red_main / red_browser / green_main / green_browser / green2_* / green3_* / regression_main / typecheck_{node,web} 及 `.meta.json`）。

---

## 1. 改动清单（file:line）

### 1.1 P1-1 · H1=A 落到主进程协调器终态

`cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts`
- `:14-21` `ChildLifecycle` 增 `'cancelled'`。
- `:28` 新增 `ChildLifecycleCause = 'human_terminated'`；`:31-37` `ChildLifecycleStatus` 增 `cause?`（add-only；`reason` 仍只用于 failed）。
- `:79` `StopOptions` 增 `terminal?: { state: 'cancelled'; cause: ChildLifecycleCause }`。
- `:83` `isTerminal` 增 `cancelled`。
- `:124-146` `transition(childId, state, reason?, cause?)`：`cancelled` ⇒ `reason=undefined` + 写 `cause`；`failed` 老路径不变；同态比较含 cause。
- `:234-236` `stop()` 确认 idle 分支：有 `options.terminal` ⇒ `transition('cancelled', undefined, cause)`；无 ⇒ 旧 `transition('failed','human_aborted')`。
- `:263-284` `settleFromEvidence` 支持 `'cancelled'` + 可选 `cause`（第 4 参为状态机证据位，保留未用；终态不覆写）。

`.../channels/subagentState.ts`
- `:116` `stateFromChildLifecycle('cancelled') → 'cancelled'`。
- `:140` `childLifecycleOfState('cancelled') → 'cancelled'`（原映射到 `'failed'`）。

`.../services/EurekaAgentService.ts`
- `:4428-4431` `isGovernanceStopConfirmedState` 增 `'cancelled'`。
- `:4940-4942` `terminalStopOptions`（有 `terminalContext` ⇒ `terminal:{state:'cancelled',cause:'human_terminated'}`）。
- `:4951` / `:4965` / `:4984` 三处 `coordinator.stop(...)` 展开该选项（短路 / 首停 / unknown 回收腿）。
- `:4995-5005` **边界兜底**：`terminalContext && final.state==='failed'` ⇒ `settleFromEvidence(kernelSessionId,'cancelled',undefined,undefined,'human_terminated')`（真实协调器已 cancelled 时幂等 no-op；替身/旧实现返回 failed 时保证 M10=cancelled）。
- `:5010` 帧发射条件改为 `(final.state==='failed' || final.state==='cancelled') && terminalContext`（仍发 `cancelled + human_terminated` 投影，不带 `reason='human_aborted'`）。
- `:5379` `terminateClusterNode`：`unknown/idle/stopping` 才返回无 record；`cancelled` 与 `failed` 同等进入 record 构造（`succeeded` 仍无 record）。

`.../src/preload/index.ts`
- `:767` `getGovernanceChildLifecycle` 返回类型加 `cause?: 'human_terminated'`（仅类型）。

`.../src/renderer/src/services/delegationAbort.ts`
- `:25` `ChildLifecycleSnapshot` 增 `cause?: string`。
- `:95-109` **cancelled 分支置于旧 `isHumanAborted` 之前**：registry `settleFromEvidence(...,'cancelled',...,{allowTerminalNoop:true})`；`writeAbortTerminal` 写 `status:'cancelled'`（受控 cast）+ `decision='人类终止（已取消）'`，**不写 failureReason**；清 intent；return。
- `:138-143` `AbortTerminalPayload.status` 扩 `| 'cancelled'`；`:221` `changes.status` 受控 cast。
- 旧 `failed(human_aborted)` 分支原样保留（global stop / legacy）；`isHumanAborted` 未改。

### 1.2 P1-2 · M9 投影（测试覆盖，无生产改动）

`.../__tests__/EurekaAgentService.f27ClusterActions.test.ts:448-516` — 生产路径 `terminateClusterNode → stopGovernanceChild/stopSessionCascade → emitChildTerminalFrame`；`vi.spyOn(sessionStreamBus,'publish')` 捕获。断言：
- 3 帧（d1/d2/d3）；每帧 `terminalProjection` **恰 7 键**（`frameId/targetSessionId/parentSessionId/actor/state/cause/confirmedAt`，无 note/tags/evidence）；
- 三帧 `frameId` 均 === `record.frameId`；`targetSessionId` 各自；`parentSessionId` 分别 main/d1/d1；
- `state='cancelled'`、`actor='human'`、`cause='human_terminated'`；`rawValue.terminal==='cancelled'` 且无 `reason==='human_aborted'`。
- 反事实红先证：故意断言「三 target 相同」「投影含 note」「帧带 human_aborted」均必抛。

### 1.3 P1-4 · `affected` 语义收口

`.../services/EurekaAgentService.ts`
- `:5122-5158` 新 `resolveRegisteredDescendantPairs`（`layeredDelegation.byDepth.slice(1)` → 去重 → 并行映射 `getKernelSessionMapping`，保序、失败/无映射跳过并留痕）——替换原 `registeredDescendantsOf`。
- `:5163` `AFFECTED_OUTCOME_STATES = {cancelled, failed, succeeded}`。
- `:5171-5200` 新 `affectedFromOutcomes`：按 `report.outcomes` 过滤（只保留已确证终态）；`report.tree` 中无 cherry 映射者（kernel-only）排除并 `logger.info('affected excludes kernel-only descendants', …)`；未确证（absent/unknown/refused/error）排除并 `logger.info('affected excludes unconfirmed descendant', …)`；去重、保序。
- `:5345` 停止前快照 pairs；`:5359` 停止后过滤；`scope=node` 恒 `[]`、subtree 无后代 `[]`。

---

## 2. RED → GREEN（两跑制）

### 2.1 RED（实现前）
| 日志 | 结果 |
|---|---|
| `logs/red_main.log` | **rc=1 / 3 files failed / 5 failed · 50 passed（55）**；失败全为 `AssertionError`，`TypeError` 计数 0 |
| `logs/red_browser.log` | **rc=1 / 1 file failed / 1 failed · 16 passed（17）**；`AssertionError` |

RED 明细（`logs/red_main.log`）：
1. `ChildSessionCoordinator` 新案：`expected 'failed' to be 'cancelled'`。
2. `subagentState.main` 新案：`expected 'unknown' to be 'cancelled'`。
3. `P1-1 H1=A`：`expected { childSessionId: 'kern_p1h1_a' } to match object { state: 'cancelled' }`。
4. `P1-4 busy 过滤`：`expected ['p1ord_b','p1ord_c'] to deeply equal ['p1ord_b']`。
5. `P1-4 kernel-only 排除`：`expected ['p1ko_b','p1ko_c','p1ko_ghost'] to deeply equal ['p1ko_b','p1ko_c']`。

RED 明细（`logs/red_browser.log`）：`D. H1=A cancelled`：`自检：终态写入发生: expected "spy" to be called 1 times, but got 0 times`（cancelled 态未进任何分支）。

> **P1-2 的 RED 说明（诚实）**：M9 `terminalProjection` 的**发射**在 R2-1 已落地（既有帧已带投影且 `terminal=terminalContext.state`），故「新增覆盖用例」在实现前即可通过——它不是行为缺口，而是**覆盖缺口 + 语义裁决**（GN-004 §3.1 原话）。为满足「新增判据先红后绿」，该案内置 3 条**反事实红先证**（判据能红）：三 target 相同 / 投影 8 键 / 帧带 human_aborted，均 `expect(...).toThrow()` 通过。

### 2.2 GREEN（实现后）
| 日志 | 结果 |
|---|---|
| `logs/green_main.log` | rc=0 / 5 files / **74 passed**（含 terminalFrame / e1e2 回归锁） |
| `logs/green_browser.log` | rc=0 / 1 file / **17 passed** |
| `logs/green2_main.log` / `green2_browser.log`（补反事实后） | rc=0 / **74** / **17** |
| `logs/green3_main.log` / `green3_browser.log`（最终） | rc=0 / **74** / **17** |
| `logs/regression_main.log` | rc=0 / 4 files / **67 passed**（actorGate / timing / preloadActorForward / sessionStreamIpc.f27ClusterActions） |

### 2.3 typecheck（L0）
- `logs/typecheck_node.log`：rc=0，**0 error**。
- `logs/typecheck_web.log`：rc=0，**0 error**。

---

## 3. 反向锁：旧期望逐字引文（未静默削弱）

1. `channels/__tests__/ChildSessionCoordinator.test.ts`（旧案 `settles failed(human_aborted) only after kernel confirms idle`，本叶**原样保留**，未改）：
```ts
const final = await stopPromise
expect(final.state).toBe('failed')
expect(final.reason).toBe('human_aborted')
```
2. `renderer/.../DelegationAbortBadge.test.tsx`（旧 failed 分支，**原样保留**；本叶另加一条同形回归案 `旧分支保留`）：
```ts
setLifecycle(async () => ({ childSessionId: 'child-1', state: 'failed', reason: 'human_aborted' }))
...
expect(dispatch.mock.calls[0][0]).toMatchObject({
  payload: { id: 'blk-1', changes: { failureReason: 'human_aborted' } }
})
```
本叶新增的 `旧分支保留` 案再次断言 `status: FAILED + failureReason: 'human_aborted'`（global stop / legacy 不被 cancelled 分支吞掉）。
3. `ChildSessionCoordinator` 新案内逐字保留旧期望作为反事实：
```ts
// 旧期望（逐字引文见 wp-p1/REPORT.md）：{ state: 'failed', reason: 'human_aborted' }
expect(() => expect(final.state).toBe('failed')).toThrow()
```

---

## 4. M9 投影语义（裁决建议，正本未改）

- **`frameId` = 终止事务 id（一次 `terminate`）**：subtree 级联的 N 个目标帧共享同一 `frameId`，符合 M13 A10「frameId 在所有投影中同值；不得出现第二个 frameId」。
- **`targetSessionId` = 实际受影响会话**：同一事务可有多目标（target + affected 后代），每帧 `targetSessionId` 指该帧所属子会话，**不是 frameId 的别名，也不是缺陷**；`parentSessionId` 按森林取该帧目标的直接父。
- **建议主线程**在 `contract.md` §2.3.1（V-M9 行）补一句：
  > 级联终止时，同一 `frameId`（同一终止事务）可对应多个 M9 帧；每帧 `targetSessionId` 为其实际受影响会话，`parentSessionId` 为该会话的登记父。
- 本叶**未改契约正本**（只改测试 + 建议）。

---

## 5. `affected` 语义收口（对齐 A6 / §2.2.1 措辞）

**口径**：`affected` = **本次事务中实际受影响的后代**——停止前已登记、且停止后 outcome ∈ `{cancelled, failed, succeeded}` 的后代（去重、保序、不含 target）。
- `scope=node` ⇒ `[]`（不解析后代）。
- `scope=subtree` 无后代 ⇒ `[]` 合法。
- kernel-only（无 cherry 映射）**不得伪造**，排除 + `logger.info`。
- 未确证（unknown / refused / error）排除 + `logger.info`。
- busy 过滤：仅实际被发起停止的后代进入 outcomes；空闲后代不计数（修正 GN-004 §3.4「多报」）。

**与 A6 对齐**：A6 原文「`scope=node` 时 `affected=[]`；`scope=subtree` 时 `affected` 为实际后代且不越界」——本实现即「有后代不得漏、非实际受影响不得多报」。
**与 §2.2.1 措辞张力**：§2.2.1 字段表写「subtree 必填非空」——按 A6 与 schema（`affected` 无 `minItems`）解释为**「有后代时不得漏（非空）；无后代时 `[]` 合法」**，不是「subtree 必须始终非空」。建议主线程走 s0601 正本修正该一处措辞（本叶不改 `public/`、不改契约正本）。

---

## 6. 残余 / 当前不可判定（显式）

1. **写面外的一处类型适配（须 lead 裁决是否接受）**：`ChildLifecycle` 扩 `'cancelled'` 后，`main/services/blackbox/index.ts:163` 的 `childStatus` 返回类型与模块10 `SessionStatus`（7 态，未含 cancelled）冲突，`typecheck:node` 失败。为保持 **L0 0 error** 且**不改模块10 / 不改 public**，在该边界做**仅类型窄化** `as SessionStatus`（运行时值保留 `'cancelled'`，不伪造 failed）。**模块10 `SessionStatus` 未扩**；若要观察面契约正式承载 cancelled，需模块10 侧 s0601。该文件不在本叶声明的写面清单内，特此显式上报。
2. **旧 `failed(human_aborted)` 保留**：global stop（`interruptGovernanceChild` → `stopGovernanceChild` 无 context）、legacy、guard/system 路径语义不变（`SUBAGENT_TERMINAL_REASONS` 未收缩）。
3. **`MessageBlockStatus` 枚举未扩**：`delegationAbort` 以受控 cast 写 `'cancelled'`；`SubagentBlock` 对 `status='cancelled'` 的专门呈现未新增（本叶未改 UI 组件，无渲染断言）。
4. **kernel-only 后代不进 `affected`**：显式排除 + 日志，不伪造 cherry id。
5. **真机 / MDLT / CDP / 共享核桥**：未跑；本叶仅通道 A（main/browser 单测 + typecheck）。**不得据此宣称端到端闭合。**
6. **幂等表进程内 256 FIFO**、**M2/M3 内核投影** 等既有残余不变，仍归后续批次。
7. P1-3（残余台账漏承接）不在本叶范围（组 lead 统一更新 `G2_REPORT` / 批档）。

---

## 7. 回退

- 改前快照：`test_reports/f27/r2r3/snapshots/pre/g2-p1/`（13 文件 + `MANIFEST.json`，含 SHA256/size/mtime）。
- 文件级回退按 MANIFEST 逐文件还原；本次**无新增生产文件**（仅改既有 + 测试），测试新增用例随文件回退。
- 证据不删除（历史留痕）。
- 回退后需重跑：本文件 §2 的 main/browser 文件 + `typecheck:{node,web}`。

---

## 8. 结论（本叶）

- P1-1 / P1-2 / P1-4 **在本组写面内完成回修**：代码 + 单测 + 两腿 typecheck 0 error；RED 真实（AssertionError）、GREEN 可复跑、旧期望逐字保留。
- **本叶不宣称 W1-β / G2 闭合**；`G2_REPORT.md` 与合并批由组 lead 统一更新。
- **需 lead 裁决**：§6-1 的 `blackbox/index.ts` 类型窄化（写面外一行）是否接受，或改由模块10 s0601 / 其他口径处置。
