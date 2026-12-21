# B3-P2 修复：`useDelegatedSubagentBlocks` 订阅面收窄（红先证两跑制）

> 执行者：B3-P2 主会话（本批修复）；日期：2026-10-09 17:39 ~ 17:53
> 工作目录：`D:\eureka_agent\test_reports\f17_r4\d\r6\b3\p0\`（下称 `B3`）
> 纪律：波普尔红先证两跑制；slot 0 串行独占；探针只落 `B3\`；**不 commit**；env 失败≠产品判定。
> 器械（复用 + 本批新增）：`b3p2fix_live.py`（**新**：launch dev + ST1B_HOOK doc-start + `#/agents` 就绪门 + 合成目标 + root_ms 采测；单会 ≤~1.5min）。
> 变更档：`.trae/documents/20261009_模块0_F17R7B3P2订阅窄化修复.md`。

---

## 0. TL;DR

1. **根因（前批钉死）**：`hooks/agents/useDelegatedSubagentBlocks.ts:32-35` 订阅**整张 `messageBlocks.entities` map**（引用相等），而真实语义只依赖 `type===SUBAGENT` 的块。
2. **修复**：改为 `useAppSelector((s) => selectDelegatedSubagentBlocks(s, topicId), shallowEqual)`——只订阅派生 SUBAGENT 数组；无关块更新时派生数组元素引用不变 ⇒ 返回引用稳定 ⇒ 调用点不重渲。**返回数组语义与改前逐项相同**（同块/同序/同引用，单测锁定）。
3. **红先证（RED）**：改前（过宽订阅）合成单提交，**目标消息提交 `total`（=root_ms）= 73.4 / 87.1 / 74.9ms**、**孤儿块提交 = 57.5ms**；目标提交内 **`AgentChat`+`AgentSessionInputbar` 双双重渲**（`inputbar=1`）。
4. **红先证（GREEN）**：改后（窄订阅）同法跑，**目标提交 = 11.9 / 17.7 / 13.7ms**（另一次 15.3/14.0/10.5）、**孤儿块提交 = 2.0ms**；目标提交内 **`inputbar=0`/`agentchat=0`**（调用点**不再**重渲）。
5. **差异归因**：调用点重渲的固定成本 = RED−GREEN ≈ **60–70ms**；**孤儿块 57.5 → 2.0ms（~27×）**为最纯对照（孤儿块不被任何消息渲染）。
6. **等价护栏**：单测 6/6 绿（无关块更新 `shallowEqual=true` 引用稳定 / SUBAGENT 更新 `false` 且内容正确）；全量回归 combo 97/6 · thunk 63/3 · browser 26 绿 · tc web/node 0/0 · lint 0。

---

## 1. 修复 diff 摘要（`useDelegatedSubagentBlocks.ts`）

```diff
-import { useAppSelector } from '@renderer/store'
+import type { RootState } from '@renderer/store'
+import { useAppSelector } from '@renderer/store'
 ...
-import { useMemo, useRef } from 'react'
+import { shallowEqual } from 'react-redux'

+const EMPTY_DELEGATED_BLOCKS: SubagentMessageBlock[] = []
+
+// 只派生「当前 topic 的 SUBAGENT 块数组」（同块/同序/同引用）
+export const selectDelegatedSubagentBlocks = (state: RootState, topicId: string | null): SubagentMessageBlock[] => {
+  if (!topicId) return EMPTY_DELEGATED_BLOCKS
+  const messages = selectMessagesForTopic(state, topicId)
+  if (!messages || messages.length === 0) return EMPTY_DELEGATED_BLOCKS
+  const blockEntities = messageBlocksSelectors.selectEntities(state)
+  const result: SubagentMessageBlock[] = []
+  for (const message of messages)
+    for (const blockId of message.blocks ?? []) {
+      const block = blockEntities[blockId]
+      if (block && block.type === MessageBlockType.SUBAGENT) result.push(block)
+    }
+  return result
+}

-  const messages = useAppSelector((state) => (topicId ? selectMessagesForTopic(state, topicId) : []))
-  const blockEntities = useAppSelector(
-    (state) => messageBlocksSelectors.selectEntities(state),
-    __b3AblateDelSub ? () => true : undefined   // 旧：整表订阅
-  )
-  const prevRef = useRef<SubagentMessageBlock[]>([])
-  return useMemo(() => { /* 整表遍历 + prevRef 稳定返回值 */ }, [messages, blockEntities])
+  return useAppSelector(
+    (state) => selectDelegatedSubagentBlocks(state, topicId),
+    __b3AblateDelSub ? undefined : shallowEqual   // 默认=窄订阅；门控开=引用相等（复现过宽）
+  )
```

- **门控语义对齐红先证口径**：默认关 = 新窄订阅（绿）；`window.__b3_ablate_delsub === 1` = 引用相等（每次通知返回新数组 ⇒ 复现旧过宽唤醒 = 红）。命中计数 `__b3_abl_hit_delsub` 保留。
- **删除 a2 `prevRef`/`useMemo`**：其「稳定返回值」职能已由订阅层 `shallowEqual` 承接，且更彻底（在**订阅层**收窄，而非返回层去重——a2 的注释已自陈其不足以阻止调用点重渲）。

---

## 2. 红先证两跑制（波普尔）

### 2.1 标的与操作（两跑一致）

- 实例：slot 0（vite 5175 / cdp 9334 / api 23335）；tag `B3P2RED2`（改前）/ `B3P2GREEN4`（改后）。
- 就绪门：`#/agents` + `textarea` 在场（`ready_default.ta=2`）+ `window.store` 就绪。
- 合成目标：注入合成 assistant `main_text` 块（6000 字符，落 store、不入核）→ `window.__b3_target_bid`。
- 操作：`store.dispatch(updateOneBlock)`（目标块 +pad）与孤儿块（`main_text`，无消息引用）各测；同时刻 `PerformanceObserver('longtask')` + `__st1b.commits[].root_ms/total/mb`。
- 判别量：**目标提交**识别 = `__st1b.commits[].mb` 含合成 mid（`synth_asst_179…`）；`total` = 该提交全渲染组件 `actualDuration` 之和；`inputbar/agentchat` = 该提交内 `AgentSessionInputbar` / `AgentChat` 是否重渲（`comps` 命中）。

### 2.2 RED（改前 · 过宽订阅）— `runs/B3P2RED2/`

| 相位 | `mb` 含目标? | 主提交 `total`(=root_ms) | `AgentSessionInputbar` 重渲 | `AgentChat` 重渲 |
|---|---|---|---|---|
| TGT-0 | 是 | **73.4ms** | **1（是）** | **1（是）** |
| TGT-1 | 是 | **87.1ms** | **1** | **1** |
| TGT-2 | 是 | **74.9ms** | **1** | **1** |
| **ORP** | 否（孤儿块） | **57.5ms** | **1** | **1** |

> 旁证：同批（首采，简器）`runs/B3P2RED/` 改前目标 `root_ms` 首值 = 45.9 / 43.5 / 38.3ms、孤儿 41.1ms，`longtask` 66–73ms（`delsub_hits=0`，门控关）。两采同量级，差异源于「主提交」识别口径（首值 vs `mb` 命中位）。

### 2.3 GREEN（改后 · 窄订阅）— `runs/B3P2GREEN4/`（另 `B3P2GREEN2/` 旁证）

| 相位 | `mb` 含目标? | 主提交 `total`(=root_ms) | `AgentSessionInputbar` 重渲 | `AgentChat` 重渲 |
|---|---|---|---|---|
| TGT-0 | 是 | **11.9ms** | **0（否）** | **0** |
| TGT-1 | 是 | **17.7ms** | **0** | **0** |
| TGT-2 | 是 | **13.7ms** | **0** | **0** |
| **ORP** | 否 | **2.0ms** | **0** | **0** |

> 旁证 `B3P2GREEN2`：目标 15.3 / 14.0 / 10.5ms（`inputbar=0`）、孤儿 2.1ms；`B3P2GREEN3`（该会合成目标未挂载）：环境提交 1.4–2.2ms。

### 2.4 对照判读

- **调用点重渲翻转**：同一 `updateOneBlock`，改前提交含 `AgentChat`/`AgentSessionInputbar`（`inputbar=1`），改后不含（`inputbar=0`）——**订阅源修复的直接证据**。
- **孤儿块（最纯对照）**：孤儿块不被任何消息渲染，其提交成本**只**来自过宽订阅广播 ⇒ **57.5ms → 2.0ms（~27×）**。
- **目标块**：改后残余 11.9–17.7ms = 目标消息**自身** MessageBlockRenderer/Markdown 子树渲染（`inputbar=0` 证非调用点）——属合法且**本修复范围外**（本刀只收订阅面，不抑制目标块渲染）。
- 与 `B3P2_78MS.md §5.3` 消融（恒等 eqFn → ~1.4ms）一致：当目标块不在重渲集中时，残余降至 ~1.4–2.2ms（`B3P2GREEN3` 复现）；消融的 1.4ms 是**下界**（其测得时点目标块未在重渲集中），非「同挂载目标」的对照值。**原文保真登记此口径差异**。

---

## 3. 归因三件套（红）

```yaml
red_attribution_anchor:
  defect_stack:
    - "订阅点：hooks/agents/useDelegatedSubagentBlocks.ts:32-35 —— useAppSelector((s)=>messageBlocksSelectors.selectEntities(s))（整张 entities map，引用相等）"
    - "调用点：pages/agents/AgentChat.tsx:175（useRunningChildSessions(delegatedBlocks)）/ pages/agents/components/AgentSessionInputbar.tsx:386（useDelegatedSubagentBlocks，未 memo）"
    - "a2 prevRef memo 仅稳返回值，不阻止调用点因 selector 换身份而重渲"
  log_line:
    - "RED 主提交 comps 命中 AgentChat+AgentSessionInputbar（inputbar=1）；GREEN 同提交 inputbar=0"
    - "孤块提交 57.5ms(红) → 2.0ms(绿)；目标提交 73–87ms(红) → 12–18ms(绿)"
  state_snapshot:
    - "注入前（改前默认）：目标/孤儿 updateOneBlock → 主提交 total ≈ 73–87ms / 57.5ms，携带调用点重渲"
    - "注入后（改后默认）：同操作 → 主提交 total ≈ 12–18ms / 2.0ms，调用点不再重渲"
  attribution_argument:
    - "调用点（inputbar/agentchat）在提交描画中 1→0 翻转；孤儿块（不渲染）成本 57.5→2.0；改后残余 = 目标块自身渲染（inputbar=0）。三者共同指向「单条 useAppSelector 整表订阅」为超量成本来源，排除目标内容/markdown（前批已 mdstub 否证）。"
```

---

## 4. 器械自检（观测动作确发生）

| 自检项 | RED (`B3P2RED2`) | GREEN (`B3P2GREEN4`) | 判定 |
|---|---|---|---|
| 就绪门（store + `#/agents` + textarea） | `ready_default.ta=2`（另 `B3P2RED` ta=1） | `ready_default.ta=2` | ✅ |
| 合成目标挂载（`setup_default.ok` + `mb` 含 synth mid） | true + 命中 | true + 命中 | ✅ |
| `__st1b` 仪器在场 | `st1b_present=true`, `commits_n=67` | true, `commits_n`>0 | ✅ |
| 观测区分力（非恒真） | 目标提交 `inputbar=1`（有重渲） | `inputbar=0`（无重渲） | ✅ |
| 门控命中（对照） | gate_on `delsub_hits=26` | gate_on `delsub_hits=25` | ✅ |
| env（rAF 非节流） | env-check raf 119.2/s | env-check raf 120.4/s | ✅ |
| 单会时限（§4.16 v32） | ~1.4min < 5min | ~1.5min < 5min | ✅ |

> 观测动作确发生 + 判据有区分力 + 两跑口径一致 ⇒ **判红绿有效**。

---

## 5. 等价护栏（单测）

文件：`src/renderer/src/hooks/agents/__tests__/useDelegatedSubagentBlocks.equiv.test.ts`（`renderer` 项目，6/6 绿）。

| 用例 | 断言 | 结果 |
|---|---|---|
| 与旧算法逐项相同 | `selectDelegatedSubagentBlocks` == 旧「整表遍历」oracle（同块/同序同引用） | ✅ |
| 无关 MAIN_TEXT 更新 | `shallowEqual(before, after)=true` 且逐项引用相同（⇒ react-redux 返回上一引用 → 调用点不重渲） | ✅ |
| 孤儿块 upsert | `shallowEqual=true`（引用稳定） | ✅ |
| SUBAGENT 更新 | `shallowEqual=false`，内容/状态正确、指向更新后实体、顺序保持 | ✅ |
| 新增 SUBAGENT | `shallowEqual=false`，长度/顺序正确（`['b2','b4']`） | ✅ |
| `topicId=null`/无匹配 | 空数组（稳定引用） | ✅ |

> `shallowEqual` 即传给 `useAppSelector` 的 equalityFn——「shallow-equal=true ⇒ 返回上一引用」为 react-redux 既有语义；纯 selector 断言该充要条件（不渲染 React，规避 §4.8 jsdom 双实例）。

---

## 6. 全量回归（记录数字与命令）

| 桶 | 命令 | 结果 |
|---|---|---|
| combo | `pnpm exec vitest run --project renderer f17r6b2p3 f17r6b2p2 f17r6b2p1 Markdown.fastlane displayLaneRead connectionRecovery.f17r5b4b5 burstReveal fastTail segmentSplit messageThunk.f17r4 MainTextBlock featureFlags.retire` | **13 files / 97 passed / 6 skipped** |
| thunk | `pnpm exec vitest run --project renderer store/thunk/__tests__` | **12 files / 63 passed / 3 skipped** |
| browser | `pnpm exec vitest run --project renderer-browser AgentChat AgentSessionMessages` | **6 files：5 passed（26 passed）**；`AgentChat.test.tsx` = **pre-existing TDZ**（`Cannot access 'MermaidPreview' before initialization`，F19-E4/F17R4/R8/F21 均已登记，非本改动引入） |
| typecheck web | `pnpm exec tsgo --noEmit -p tsconfig.web.json --composite false` | **exit 0** |
| typecheck node | `pnpm exec tsgo --noEmit -p tsconfig.node.json --composite false` | **exit 0** |
| lint (oxlint) | `pnpm exec oxlint <2 files>` | **0 warnings / 0 errors** |
| lint (eslint) | `pnpm exec eslint <2 files>` | **exit 0** |
| format (biome) | `pnpm exec biome format --write <2 files>` | **Fixed 2 files** |
| 等价单测 | `pnpm exec vitest run --project renderer useDelegatedSubagentBlocks.equiv` | **6/6 passed** |

---

## 7. env / 尝试与时限登记（如实）

- 本批 live 会话（各 ~1.4–1.6min，均 <5min，无 ENV-UNOBSERVABLE）：
  1. `B3P2RED`（首采）：agents 视图未就绪（`setup_default` `store undefined`）→ 该采 default 无效；门控相有效。**登记为器械/就绪门不足的一次尝试**（非产品判定）。
  2. `B3P2RED`（加就绪门后）：valid（目标 45.9/43.5/38.3；门控 1.1–1.2，hits=27）。
  3. `B3P2GREEN`（初版简器）：valid（目标 noisy 0.4–14.7）。
  4. `B3P2RED2`（增强采测，改前）：valid（本报告 RED 主证）。
  5. `B3P2GREEN2`（增强采测，改后）：valid（旁证）。
  6. `B3P2GREEN3`：该会合成目标未挂载（`mb` 未含 synth mid）→ 只作环境提交旁证。
  7. `B3P2GREEN4`（增强采测，改后）：valid（本报告 GREEN 主证）。
- **为在一致口径下重采 RED 增强数据，临时将产品码还原为改前实现一次（run 4）后立即回写修复**——**最终磁盘态 = 修复态**（见 §8 核验）。env 无失败轮（无 DEAD_ROUND/ENV-UNOBSERVABLE）；无他路实例触碰（各 run shutdown 按自有 PID，共享栈守卫 OK）。
- 收尾：实例/桥已精确关停；收尾核查 = 9333–9345 段无监听、无非我 electron、空闲内存 7.41GB（回收完成）。

---

## 8. 回退方式 / 最终态核验

- **回退**：删 `selectDelegatedSubagentBlocks` + `EMPTY_DELEGATED_BLOCKS` + `shallowEqual` 导入，恢复 hook 为 `useAppSelector(selectEntities)` + `useMemo`/`prevRef`（原文见 `B3P2_78MS.md §8` 与 `git` 无；本档 §1 diff 即逐行依据）。默认门控 `undefined` ⇒ 与改前逐字等价。
- **最终磁盘态**（`useDelegatedSubagentBlocks.ts`）：修复态（`selectDelegatedSubagentBlocks` + `shallowEqual`）；门控保留、默认关、可回退。
- **不 commit**。
- **未决 / 已登记现状**：目标块自身渲染残余 12–18ms（本刀范围外，属 F17 后续刀口范围「流式期目标块渲染抑制」，前序 C 刀已否证 markdown）；`AgentChat.test.tsx` browser TDZ = pre-existing（非本批）。
