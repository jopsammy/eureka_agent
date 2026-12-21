# R9 T0 · P-3 执行报告：`subagent-intent` 帧（主进程）

**日期**：2026-10-27　**执行叶**：P-3（general）　**任务**：T2 birth intent ghost 的数据源
**状态**：已闭合（本叶范围）——帧真实发出、可去重、失败可撤消；**不宣称 ghost 已可见**（消费侧归 P-1）

---

## 1. 产出物清单

| 产出 | 路径 |
|---|---|
| 单一类型源（接口 + fail-closed guard） | `cherry-studio-v1.9/src/renderer/src/types/subagentIntent.ts`（新建，86 行） |
| 主进程生产者 + 两路径接线 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（+4 组改动） |
| 通道 A 测试 | `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.R9Intent.test.ts`（新建，318 行 / 11 例） |
| 代码 diff | `test_reports/f27/r9/p3/diff.patch`（618 行；含 3 个文件，`/dev/null` 为新建） |
| 红先证证据 | `test_reports/f27/r9/p3/red_evidence.md` |

未触碰 `modules/`、`public/`、`.trae/**`、`AGENTS.md`；未启停 dev/核/桥；未 build；npm/pnpm 均经
`python run_pnpm.py`。

---

## 2. 插入点（file:line，改后行号）

| 位置 | 内容 |
|---|---|
| `EurekaAgentService.ts:54-56` | `import type { SubagentIntentCancelledRawValue, SubagentIntentRawValue } from '../../../../renderer/src/types/subagentIntent'`（**type-only**，零运行时耦合；不在 `packages/shared` 建副本） |
| `EurekaAgentService.ts:360-383` | `buildSubagentIntentRawValue(args)`——两路径共用纯 builder（`intentKey = ${parentKernelSessionId}:${childKernelSessionId}`、`source='main-subagent-start'`、`restored='unknown'`、`atMs=Date.now()`） |
| `EurekaAgentService.ts:385-399` | `buildSubagentIntentCancelled(intent, reason, nowMs)`——复用同一 `intentKey`，防撤消帧与 intent 键漂移 |
| `EurekaAgentService.ts:1856-1871` | **turn 路径**（`EurekaAgentService.handleSubagentStart`）：`isTaskKind && childKernelSessionId` ⇒ `emitChunk({type:'raw', rawValue: intent})`，位于 `registerChildSession` **之前**、`subagent-start` 之前 |
| `EurekaAgentService.ts:1873-1891` | turn 路径 register 包 try/catch：抛错 ⇒ emit `register-failed` 后**原错误 `throw`** |
| `EurekaAgentService.ts:1892-1901` | turn 路径 `registered === null` ⇒ emit `register-null` 后**仍抛原 P0-4 错误** |
| `EurekaAgentService.ts:3387-3408` | **relay 路径**（`SessionRelay.handleSubagentStart`）：同位置同条件，`sessionStreamBus.publish(relay.cherryId, {sessionId, agentId, type:'chunk', chunk:{type:'raw', rawValue:intent}})` + 无人订阅置 `dirty`（与既有 P3-3 同构） |
| `EurekaAgentService.ts:3412-3451` | relay 路径 register 失败 ⇒ publish `register-failed` / `register-null` 后原错误上抛 |

**未改**：`subagent-start` 既有字段、时序（start 仍在 intent 之后按原样投递）、`restored` 打标、
backfill 路径、既有 P0-4 语义。

---

## 3. 载荷（与任务书逐字段一致）

```jsonc
{
  "type": "subagent-intent",
  "childKernelSessionId": "ses_child…",   // 核侧 child id（桥 spawn 句柄）
  "parentKernelSessionId": "ses_parent…", // 核侧父 id（事件 owner）
  "parentSessionId": "cherry_parent…",    // cherry 寻址空间
  "ref": "S2:步1",                        // 审计字段，允许空串
  "intentKey": "ses_parent…:ses_child…",  // 去重键
  "task": "统计 .py 文件数 (@eureka subagent)",
  "subagent": { "name": "eureka", "kind": "task" },
  "atMs": 1793…,
  "source": "main-subagent-start",
  "restored": "unknown"
}
```

撤消帧：

```jsonc
{ "type": "subagent-intent-cancelled", "childKernelSessionId": "…", "intentKey": "…",
  "atMs": 1793…, "reason": "register-failed" | "register-null" }
```

**发送条件（硬）**：仅 `subagent.kind === 'task'` **且** `childKernelSessionId` 非空。治理 spawn
（kind≠task，如 `name:'geass'`）与普通文本事件不发（测试 a2/a4 钉死）。

**guard fail-closed**：`type` 精确、`childKernelSessionId`/`parentKernelSessionId`/`parentSessionId`/
`intentKey` 非空串（trim 后）、`ref` 必须为 string（可空）、`task` string、`atMs` 有限数、
`source` 精确、`restored==='unknown'`、`subagent` 为对象且 `name`/`kind` 为 string；撤消帧另钉
`reason` 冻结枚举。任一不符 ⇒ `false`。

---

## 4. 两路径覆盖

| 路径 | 触发面 | 投递面 | 测试 |
|---|---|---|---|
| turn（有活动回合） | `EurekaAgentService.handleSubagentStart`（由 `subscribeTurn` 在 `EurekaAgentService.ts:1687` 调用） | `emitChunk` ⇒ `aiStream.emit('data')` + `sessionStreamBus.publish(session.id, …)` | a1 / a2 / b / c |
| relay（turn 外 / 孙会话） | `SessionRelay.handleSubagentStart`（`sessionRelay` 常驻订阅，`EurekaAgentService.ts:3189`、`:3276` 调用） | `sessionStreamBus.publish(relay.cherryId, …)` + 无订阅置 `dirty` | a3 / a4 / b2 / c2 |

两路径共用 `buildSubagentIntentRawValue` / `buildSubagentIntentCancelled`，字段无漂移。

**明确不在本叶**：backfill 差集回填路径（`runDelegationBackfillOnce`，`EurekaAgentService.ts:6910` 起）
——该路径语义为「历史已存在委派的补呈现」（`restored=true`），不产生 intent（否则会为历史会话伪造
"预委派"）；本叶未改它，符合「无真实委派语义不得装饰」。

---

## 5. 失败消失（可撤消性）

| 失败形态 | 行为 |
|---|---|
| `registerChildSession` **抛错** | 先发 `subagent-intent-cancelled(reason='register-failed')`，再 `throw` **原错误对象**（不是包装错误、不吞） |
| `registerChildSession` **返回 null**（父会话缺失/空参） | 先发 `subagent-intent-cancelled(reason='register-null')`，再抛既有 P0-4 错误（原文不变） |
| 成功 | 不撤消；`subagent-start` 随后到达，由 P-1 按 `intentKey`/`childKernelSessionId` 原子替换 |
| 治理 / 非 task | 从未产生 intent，无需撤消 |

去重：同一 `(parentKernelSessionId, childKernelSessionId)` 恒得同一 `intentKey`；`atMs` 每次新取，
不参与去重键。

---

## 6. 测试（通道 A）清单与结果

文件：`src/main/services/agents/services/__tests__/EurekaAgentService.R9Intent.test.ts`
Harness：与 `EurekaAgentService.delegationBackfill.test.ts` / `subagentTreeRecursion.test.ts` 同款
（`vi.hoisted` mock `SessionService` + 绝对路径双保险 mock；`vi.resetModules` + `resetBeforeFirstPromptHandlers`；
`vi.spyOn(sessionRelay,'startChildStreamBridge'|'registerChildRelay')` 隔离副作用；relay 侧
`vi.spyOn(sessionStreamBus,'publish')`）。

| # | 用例 | 断言要点 |
|---|---|---|
| a1 | turn / task | 帧序 `['subagent-intent','subagent-start']`；guard true；child/parent/intentKey/ref/task/subagent/source/restored/atMs 全字段；start 既有字段不变 |
| a2 | turn / 治理 kind | 仅 `['subagent-start']`（无 intent） |
| b | turn / null | 帧序 `['subagent-intent','subagent-intent-cancelled']`，reason=`register-null`；`rejects /P0-4/` |
| c | turn / 抛错 | 帧序同上，reason=`register-failed`；`rejects.toBe(boom)`（原错误同一性） |
| a3 | relay / task | publish 序 `['subagent-intent','subagent-start']`；父寻址 = `relay.cherryId`；intentKey 正确 |
| a4 | relay / 治理 kind | 仅 `['subagent-start']` |
| b2 | relay / null | publish 序 intent→cancel(`register-null`)；`rejects /P0-4/` |
| c2 | relay / 抛错 | publish 序 intent→cancel(`register-failed`)；原错误同一性 |
| d1 | guard 合法 | `true`（`ref:''` 允许） |
| d2 | guard 非法 | 空 child/parent kernel/parent cherry/intentKey、`restored:true`、type 错、`atMs:NaN`、source 错、`subagent:null`、`null` ⇒ 全 false |
| d3 | cancel guard | valid true；`reason:'timeout'`、空 child/intentKey、`atMs:Infinity`、type 错 ⇒ false |

### 运行记录（单文件，≤5min）

| 轮次 | 命令 | rc | 计数 | 墙钟 |
|---|---|---|---|---|
| 红（改前实现） | `python run_pnpm.py vitest run --project main … EurekaAgentService.R9Intent.test.ts` | **1** | 11 total / 5 passed / **6 failed**（4/5 suites 失败） | **4.8s** |
| 绿（改后实现） | 同上 | **0** | 11 total / **11 passed** / 0 failed | **4.1s**（vitest 自报 1.92s / tests 671ms） |

红先证明细与失败断言原文 → `test_reports/f27/r9/p3/red_evidence.md`。
红跑通过「临时还原改前快照 + 同一测试文件」完成，改后已逐字节还原实现（MD5 核对：
改后 `EurekaAgentService.ts = C8F9A4254880AC87105D441211BE9152A7868B3B4EEB93DEDC5483C3DAFD1C4A`）。

---

## 7. 残余 / 边界（显式）

1. **renderer 消费归 P-1**：ghost 建立、`intentKey` 去重、start 到达原子替换、3s 超时删除、
   "不可点击/轮播文案"等均不在本叶；本叶只保证帧真实发出（不宣称 ghost 已可见）。
2. **未跑全量 typecheck / lint**：R9 计划将 `tsc=0` 列为**后置批**（§2.4 "后置批"），本叶按任务
   "只跑相关文件"执行；新增 import 为 type-only 且 `tsconfig.node.json` 已 include
   `src/renderer/src/types/*`，无新增编译面。
3. **post-register 授权拒绝（relay）不产生 cancel**：relay 路径在登记成功后的
   `authorizeChildAction(..., 'observe')` 拒绝时会 `return`（既有语义，不改），此时 intent 已在线上，
   需依赖 P-1 的"无 start 超时（3s）删除"兜底；`reason` 枚举无 `auth-denied`，本叶不扩契约。
   若后续要求显式撤消，需先走契约变更（加 reason 枚举），属 P-1/后续批。
4. **backfill 路径不产 intent**：见 §4，属设计边界（restored 语义），非遗漏。
5. **帧时序判据未做 live 标定**：本叶只做 L1 单测；T2→ghost 时延（p95 ≤300ms）属 P-1/V-L 通道 B。
6. **`atMs` 为本机 `Date.now()`**：与核时间戳不同源，仅用于排序/去重辅助，不得用作跨进程时间真值。

---

## 8. 结论

`subagent-intent` / `subagent-intent-cancelled` 双帧已在 **turn + relay** 两路径按
「仅 task kind、先于 start、登记前发出、失败显式撤消、原错误不吞」落地；11 例通道 A 测试先红
（6 例失败）后绿（11 例通过）。可交 P-1 消费。
