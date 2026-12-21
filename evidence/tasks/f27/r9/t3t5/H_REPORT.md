---
timestamp: "2026-10-27 18:40:00"
issue_id: "模块0-20261027-R9-H"
status: "已完成（代码 + 通道 A + 红先证；live 未跑，等待 dev-14）"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterIntentBridge.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterRootTurnActive.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterUsageInstances.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterUsageInstances.r9.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
affected_modules: ["模块0", "模块12"]
---

# R9 T3 · H 执行报告：根相位真实活跃源 + 回合级进展 + usage 宿主装配

> 写面：仅 `cherry/.../ClusterTreeTrigger.tsx`、`hooks/useClusterIntentBridge.ts`、新建
> `hooks/useClusterRootTurnActive.ts` / `hooks/useClusterUsageInstances.ts`、两个新测试、`vitest.config.ts` 两行登记、
> 以及顺手修 P0 测试的一个未使用 import（L0 红）。
> 未写 `modules/**`（V 叶写面）、`public/**`、`.trae/**`、根 AGENTS.md；未 build；未启停 dev / 核 / 桥。

## 一、根相位真实活跃源（R9-1）

### 1.1 修前根因（V2a）

`ClusterTreeTrigger` 的 `rootActive` / `generatingForPhase` 用 `useRuntime().generating`；全仓检索确认
`runtime.generating` 仅在 paintings 流程置 true，agents/eureka 会话从不置 true ⇒ `deriveRootPhase` 先返回 `idle`，
`preparing` 不可能出现（V2a 的 `working` 只由 `currentTurnChildCount>0` 造成）。

### 1.2 修后口径

| 位置 | 改动 |
|---|---|
| 新建 `hooks/useClusterRootTurnActive.ts` | `topicId = buildAgentSessionTopicId(rootSessionId)`；`loading = messages.loadingByTopic[topicId]`；`rootTurnActive = isTopicRunning(loading)`（与输入栏停止钮 / `AgentWorkingIndicator` 同源）。只读 store（`useSyncExternalStore`，不依赖 Provider）。导出 `topicLoadingOf` 供复算。 |
| `ClusterTreeTrigger.tsx` Entry | `rootTurnActive = useClusterRootTurnActive(rootSessionId)`；`rootActive = rootTurnActive \|\| activity.running>0`（后者只喂 `useRootTurnMeta` tick / F1a）；`generatingForPhase = rootTurnActive \|\| currentTurnChildCount>0 \|\| pendingIntents>0`。 |
| Entry `hasProgress` | 换为**回合级**：`lastProgressAt >= turnStartAtMs`（或本回合子节点 / toolCount）——会话级 `rootActivity` 会让第二个回合永远 `hasProgress=true`。 |
| `useClusterIntentBridge.ts` | 新增 `lastProgressAt`（会话级时间戳，宿主按回合起点裁剪）；`rootActivity` 保留并标 `@deprecated`（只作兼容）。 |
| PanelHost | `generating`（VM 根状态输入）改 `rootTurnActive`；`rootActive = rootTurnActive \|\| childActive`。`deriveRootPhase` 三值契约与九态不变。 |

### 1.3 红先证（真实两跑 · 消融法）

消融：临时把 Entry 的活跃源改回 `runtime.generating`（agents 会话 = false），跑 `ClusterTreeTrigger.r9phase.test.tsx`：

| 轮次 | rc | 计数 | 关键失败 |
|---|---|---|---|
| **RED（消融回旧口径）** | **1** | 2 passed / **3 failed** | ①`expected 'idle' to be 'preparing'`（loading 真实在跑却判 idle）；②历史 running 场景 `expected 'idle' to be 'preparing'`；③reload `expected 'idle' to be 'working'` |
| **GREEN（还原实现）** | **0** | **5 passed / 5** | 消融文件 MD5 与备份一致（`0719CA7618D7B6B94DC38CF9286EBFD1`） |

用例内另含反事实断言（`expect(() => expect(...).toBe(...)).toThrow()`），判据非恒真。

## 二、usage 宿主装配（R9-3）

### 2.1 新增 `hooks/useClusterUsageInstances.ts`

纯函数（可单测 + 可复算）：

| 导出 | 职责 |
|---|---|
| `parseTaskIdArgument(value)` | `task_id` 三形态：object `{task_id}` / JSON 字符串 / 裸 id；非法 ⇒ `null`（不猜）。 |
| `collectTaskUsages(messages, blocksById, boundaries)` | 只认 `type===TOOL && toolName==='task'`；按消息顺序归到最后一条 `RootTurnBoundary.originInputId`；`turnId = originInputId`（不新增 turnKey）；`atMs = block.createdAt`。 |
| `planHostUsage({messages, blocksById, boundaries, children})` | `turns[i].endedAtMs = boundaries[i+1].startedAt`（当前回合 = null）；`children[].createdAtMs` 注入防 origin 误标；`planUsageInstances` → `annotateUsageNodes(instances, 当前回合 origin)`；输出 `instanceIds / annotations / currentReuseSessionIds / reuseIntervals{firstSeenAt,lastSeenAt,workTimeMs} / usageInstanceCount`。 |
| `useClusterUsageInstances(...)` | 只读 store（当前 topic 的 messages + blocks），无数据 ⇒ 空计划（不抛）。 |

### 2.2 宿主接线（`ClusterTreeTrigger.tsx`）

| 点 | 实现 |
|---|---|
| 当前树可见性 | `allowedChildKey = currentTreeChildIdSet ∪ usage.currentReuseSessionIds` ⇒ **当前回合复用的旧 child 加回当前树**；`nodeId` 仍 = `childSessionId`（SUP-R9-06：instanceId 不得当 nodeId）。 |
| 单一解析器 | `sessionIdOf(nodeId) = annotations[nodeId]?.sessionId ?? nodeId`；终止（`resolvedActions.terminateNode`）、导航（`handleNavigate` 的 `childSessionId` 与 `navChain`）、详情（`useClusterChildDetail` / `terminalFacts`）全部经它解析。 |
| HUD 工时 | 复用 child 的 span = `[firstSeenAt, firstSeenAt + workTimeMs]`；`workTimeMs` 不可判定 ⇒ **从聚合剔除**（不得用旧 `created_at`、不伪 0）。 |
| 呈现注记 | `<ClusterTreePanelShell usageByNodeId={usage.annotations} usageInstanceCount={usage.usageInstanceCount}>` → Panel/Iso/Canvas（V 叶实现 `data-r9-instance-id` / `data-r9-usage-count` / `data-r9-usage-session` / `data-r9-usage-total`）。 |
| 归档 | `buildTurnSnapshot` 仍只用真实 id 子集（历史回合 origin 保留），不注入复用节点 ⇒ `buildTurnArchive` 不抛；跨 origin 分组证据走 `planUsageInstances().instances` 的 `instanceId` 集合（V3 断言）。 |

### 2.3 诊断环（P 叶依赖，已补）

`useClusterIntentBridge.ts` 新增有界环 `window.__R9_INTENT_TIMINGS__`（≤50 FIFO）：
`{intentKey, parentKernelSessionId, childKernelSessionId?, intentAt, startAt?, revealedAt?, restored?}`。
- intent 帧到达写 `intentAt`；start 帧写 `startAt/restored`（不覆盖既有 `intentAt`）；ghost 首次 visible 写 `revealedAt`（每 key 一次）。
- P 叶报告称「产品 grep 0 命中」——那是本轮修改前的状态；现已落地，并加了断言（intent 帧后环内可检索 + `intentAt` 为数字）。
- 探针只读；产品不消费；有界、不抛。

## 三、通道 A（命令 / 计数 / 墙钟）

命令（`run_pnpm.py` 无窗；单次 ≤5min）：

```powershell
# H 新增/修改 3 文件
python D:\eureka_agent\run_pnpm.py exec vitest run --project renderer-browser `
  src/renderer/src/pages/agents/components/__tests__/ClusterUsageInstances.r9.test.ts `
  src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx `
  src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9intent.test.tsx
```

| 批次 | files | tests | rc | 墙钟 |
|---|---|---|---|---|
| H 新增/修改 3 文件 | 3 | **23 passed / 23** | 0 | 29.6s（含浏览器启动） |
| ClusterTree 全族（12 文件） | 12 | **102 passed / 102** | 0 | <5min |
| AgentChat / Delegation / Actions（9 文件） | 9 | **94 passed / 94** | 0 | <5min |
| module12 全量（V 叶改动回归） | 12 | **198 passed / 198** | 0 | 5.89s |
| module12 `tsc --noEmit` | — | — | **0** | 5.80s |
| cherry `typecheck:web` | — | **3 errors（全为基线，非本波）** | 2 | — |

`typecheck:web` 3 条（均为既有基线，位于本波之前创建的文件）：
`R2C1DetailSafe.r2c1.test.tsx` ×2（`clusterIso` 缺 `ISO_DEPTH_FACTOR`/`ISO_SLOT_FACTOR`，2026-10-25 文件）；
本波内 P0 测试 1 条未使用 import（已由本叶顺手清除，复跑后仍剩 2 条上述基线）。
**按 HD10：本波不宣称 cherry 全仓 typecheck 绿；H 文件零错误。**

## 四、残余 / 未闭合（三值）

| # | 项 | 状态 | 归属 |
|---|---|---|---|
| 1 | V2a 标定 / V2b 6 例 / V3 / V4 live | **未执行**（dev-14 未就绪；不得用 baseline） | 主线程起 dev-14 后由本 lead 续接 |
| 2 | ghost hover 人类语义签收（6 条文案） | 未闭合（V 叶已实现，待 CP-V 人类 [V] / 人类活测） | 人类 |
| 3 | 真实跨回合复用的**实测**（task_id resume） | 当前不可判定（代码/纯函数已就绪，无 live 证据） | V3 |
| 4 | `endByTurn` 口径：当前回合 `endedAt` 恒为 null ⇒ 复用实例 HUD 工时当日志内为 null | 设计内（诚实：不伪造）；回合结束后若需要数值，应在下一回合边界出现时才有区间 | 设计 |
| 5 | `topicLoading` 与 user 消息落 store 的先后竞态（首帧可能 working→preparing 一次） | **当前不可判定**（需 live 采样）；deriveRootPhase 未改，避免二次语义变更 | V2a 标定 |
| 6 | 孙辈复用（非直接子） | 未做（Q3-B/C 后续） | R9 后续 |
| 7 | cherry 全仓 typecheck 绿 | 未达成（2 条基线错误，HD10） | 后置批 |

**明确不宣称**：R9-1/R9-3 闭合；V2/V3/V4 通过；cherry typecheck 全绿；W1-β 闭合。

## 五、三段交接

- **(1) 工程过程**：读 PLAN/CP-V/P-1/P-2/P-4 与宿主现状 → 确证 `runtime.generating` 非真实源 → 新建 `useClusterRootTurnActive`（topic loading）+ 回合级 `lastProgressAt` → 根相位/VM 根状态换源 → 新建 `useClusterUsageInstances`（task block 双形态 → 回合 → 实例 → 注记/区间）→ 宿主接线（复用 child 回树、单一解析器、HUD 区间、Shell props）→ 诊断环（P 叶依赖）→ 写 2 个新测试 + 更新 P-4 测试 mock → 通道 A 绿（23/23、102/102、94/94）→ 消融红先证（3 failed → 还原 5/5）→ module12 198/198 + tsc 0 → cherry typecheck 基线核对。
- **(2) 交接状态**：H 范围内**代码 + 通道 A + 红先证完成**；**live 未跑**（等待 dev-14）；**R9-1/R9-3 未闭合**；**不越级宣称 R9/W1-β 闭合**。
- **(3) 最终结果**：5 个源文件（含 2 个新建 hook）+ 2 个新测试 + `vitest.config.ts` 2 行 + 本报告；证据 = 本报告 §一/§三 + `test_reports/f27/r9/t3t5/{V_REPORT.md,P_REPORT.md}`。

---

## 六、G-T2b 修正批（r2，2026-10-27 18:40，追加；上文保留为历史）

> 触发：GN-004 G-T2b（`ses_e8350b1b0ffeN233wTTf5OmSwE`）判 BLOCK（仅 V2b live 门）——P0-1 诊断环 start 侧不可达；P1-7 相位契约、P1-8 真实 hook 未测。

### 6.1 P0-1（诊断环 start 侧）——已修

- `useClusterIntentBridge.ts`：
  - `IntentTimingRecord.intentAt` 改为**可选**，新增 `childSessionId?`；
  - `recordFrameTiming` **先 guard 后入环**（P1-9 一并消除）；
  - start 分支**按 `childKernelSessionId` 关联既有 intent 记录**（真实 start 帧无 `intentKey`/`parentKernelSessionId`，见 `EurekaAgentService.ts:1919-1927/3484/6944`）；命中只写 `startAt/restored/childSessionId`（合并分支丢弃传入 `intentAt`，不覆盖）；未命中写 **start-only**（不写 `intentAt`，不伪造差值）。
- 测试：`ClusterTreeTrigger.r9intent.test.tsx` 用真实 start 帧形状断言 `startAt` 存在且 `intentAt` 未被覆盖。
- 消融/反事实：`expect(startTiming?.startAt).toBeUndefined()` 必抛。

### 6.2 P1-7（相位活跃口径）——已修（契约澄清待登记）

- `ClusterTreeTrigger.tsx`：新增 `currentTurnRunningChildCount`（本回合 `created_at ≥ 起点` ∧ registry `isRunning` ∧ 无 terminalFact）；
  `generatingForPhase = rootTurnActive || currentTurnRunningChildCount>0 || pendingIntents>0`。
- 依据：CP-V §2.1 退出规则「`generating=false` 且无**活动**子节点 ⇒ idle」；避免回合结束后 chip 永远 working。
- **登记待办**：CP-V 原文只写「generating===false ⇒ idle」，本口径（generating 含本回合活动子节点）属**宿主口径澄清**（P 级、非视觉），已按 GN-004 要求在 `CP_V_ERRATA.md` 追加候选条目（未生效）。
- 测试：已结束本回合子节点 + loading=false ⇒ idle；loading=true + 已结束子节点 ⇒ working（各含反事实）。

### 6.3 P1-8（真实 hook 测试）——已修

- 新增 `ClusterRootTurnActive.r9.test.tsx`：**不 mock**，真实 store `setTopicLoading` 翻转 → hook 翻转；`topicLoadingOf` 键语义（含空 topic / 缺键）。

### 6.4 复跑（r2 后）

| 批次 | 计数 | rc |
|---|---|---|
| H 5 文件（含既有 Trigger 回归） | **50 passed / 50** | 0 |
| module12 全量（V r2 后） | **200 passed / 200** | 0 |
| module12 `tsc --noEmit` | — | 0 |
| cherry `typecheck:web` | 3 → **2 errors（均为 2026-10-25 基线）** | 2 |

> P0 测试的未使用 import 已顺手清除（跨叶写面已披露）；剩余 2 条为 `R2C1DetailSafe.r2c1.test.tsx` 的既有基线，按 HD10 不宣称全绿。

### 6.5 r2 残余

- GN-004 r2 新增 **P0-3（探针证据窗口起点）**：不在 H 写面，已由 P 叶 r3 修（见 `P_REPORT.md §十三`），待 r3 复审。
- `data-r9-node-kind` / `data-r9-turn-visibility`（SUP-R9-07）仍未落 DOM；CP-V hover 文案 5 vs 6 条待人类 [V]。
- `buildTurnArchive` 在复用数据下「不抛」仍无直接测试（V3 前补）。
