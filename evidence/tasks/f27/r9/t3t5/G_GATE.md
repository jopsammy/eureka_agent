# G-GATE · R9 最终代码冻结 / r4 P1 / GUI 路径契约测试（W1-β R9）

> 执行者：G-GATE（组级 lead）· 2026-10-27（本地）
> 范围：**代码面收口**——对 20:46:55–20:58:14 的 bridge/main 改动逐项定性、修 r4 P1、补 GUI 路径端到端契约测试、跑门禁、拉 G-T2b r5。
> 不在范围（明确不做）：dev/live/baseline/共享核/桥；`public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`src/domain/**`；build module12；无界循环；可见窗。
> 不宣称：R9-1~R9-5 任一闭合、W1-β 闭合、可进入 live（live 需 r5 结论 + E-ENV 起 dev-14 后另行判断）。

---

## 〇、一句话结论

**r4 之后的 bridge/main 改动已逐项定性：产品行为修复（intent/start carve-out、lastProgressAt）保留并补契约测试；`readStartHoldMs` 仅测试 seam（无全局零行为），补边界测试；r4 P1（ghost-only raw 帧穿透消息管线）已修并红先证；r5 进一步指出 start 在 SSE-bound 会话仍有第二管线，已按最小修补齐（SSE-bound 早退 / channel-bound 放行）并红先证。GUI 路径端到端契约测试已建立（真实 store + 真实 root/ghost hooks）；门禁 module12 200/200、tsc 0、cherry 相关 browser/main 全绿、typecheck:web 仅 2 条 2026-10-25 基线。代码在 r5 修复后重新冻结，**G-T2b r6 = CAUTION-PASS（代码门无 P0/P1；证据门需在冻结代码上重取）**。

> r5/r6 结论见 §六；本文件不代表 R9/W1-β 闭合、不代表人类活测就绪。

---

## 一、20:46–20:58 改动逐项定性

| 改动 | 代码位置 | 定性 | 处置 | 理由 / 测试 |
|---|---|---|---|---|
| `readStartHoldMs` + start 延迟消费分支 | `useClusterIntentBridge.ts:247-252, 378-401` | **测试 seam（非产品语义）** | **保留** | 仅当 `globalThis.__R9_GHOST_START_HOLD_MS__` 为正有限数才延迟**渲染层消费**；缺省/0/负/NaN/Infinity/字符串 ⇒ 0，与无 seam 代码路径完全一致（不触碰核/主进程帧、不改状态机）。边界测试 `ClusterTreeTrigger.r9intent.test.tsx`「seam 边界」「无 seam 与生产同构」；证据必须标 injected（V2b replacement/concurrency）。若未来判定生产语义被改变 ⇒ 回退到「无 seam」形态（结论：当前不成立，见测试）。 |
| `shouldPublishChunkToBus` / `emitChunk` 走 helper | `EurekaAgentService.ts:361-385, 1196-1214` | **产品行为修复** | **保留** | GUI 会话 `publishToBus=false`（防文本双渲染）会把 intent/start 一并抑制 → 渲染层 ghost 不可见（live 实证）。carve-out 仅放行**非文本**帧（intent/cancel/start）+ 既有 U6 信号；文本仍不上 bus。契约测试 `EurekaAgentService.R9BusContract.test.ts` 驱动真实 `runInvocation`/`emitChunk`：SSE 全量、bus 仅 4 个非文本帧、文本不在 bus（不双渲染）、U6 不回归。 |
| `lastProgressAt`（会话级时间戳 + 回合起点裁剪） | `useClusterIntentBridge.ts:350-351, 371-374, 462-468`；`ClusterTreeTrigger.tsx:788-793` | **产品行为修复** | **保留** | `rootActivity` 是会话级布尔（第二回合永远 true，吞掉 preparing）；改为时间戳后按 `>= turnStartAtMs` 裁到本回合。测试：`ClusterTreeTrigger.r9phase.test.tsx`「历史 progress 不把本回合钉成 working」+ GUI E2E（真实 store/hook）。 |
| 诊断环 start-only 合并/去重 | `useClusterIntentBridge.ts:139-227` | **诊断-only（产品不消费）** | **保留** | 只影响 `__R9_INTENT_TIMINGS__` 探针环（有界 FIFO，不抛）；真实帧形状 start-only 关联测试见同文件「诊断环 start 关联」。 |

**未发现需要回退的项。** 唯一需要防线的是 start-hold 被误用为产品延迟：已用「无全局 ⇒ 0 + 同帧消费」测试钉死；V2b 使用该 seam 的用例必须在证据里标 `injected`。

---

## 二、r4 P1 修复（ghost-only raw 早退）

- 缺陷：`AgentSessionMessages.tsx` 对 `subagent-intent` / `subagent-intent-cancelled` 无早退。它们穿过 `mayConsumeChunk` → `getOrCreateStream()`，每回合凭空开一条流；回合收敛时物化空 UNKNOWN 块/哨兵（消息级抑制只挡显示，不挡落库/额外 assistant）。
- 修复：`AgentSessionMessages.tsx:568-586`，位序在 **U6 / terminal 特判之后**、`mayConsumeChunk` **之前**：
  - `subagent-intent` / `subagent-intent-cancelled` 一律早退；
  - `subagent-start` **仅 SSE-bound**（`getBindingKind(sessionId)==='sse'`）早退——SSE 路径已建块，bus 副本只喂 ghost bridge；**channel-bound / null 放行**（bus 是唯一建块路径，F3 委派块语义保留）。
- 红先证（真实移除修复，非纸面）：修前跑 `AgentSessionMessages.f19e5.test.tsx` → **3 failed**（A: streamCreations 1≠0；B: intent 单独开流；C 暴露替身 action 非纯对象，已修正）；修后 **10 passed**。r5 P1-1 补丁另有 **P1-D 红→绿**：SSE-bound start 修前开流（`expected 1 to be 0`）→ 修后 11/11。
  - 红日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\r9p1_red.log` / `r9p1d_red.log`
  - 绿日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\r9p1_green.log` / `r9p1d_green.log`
- 覆盖：A（intent+cancel+complete ⇒ 零流/零 assistant）、B（intent/cancel 不进流；start 进流；文本照常；channel/null 放行）、C（U6 信号仍先消费，不被 R9 早退吞掉）、D（SSE-bound start 不二次开流；channel-bound 仍开流）。

---

## 三、GUI 路径端到端契约测试（A+ 核心）

文件：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9e2e.test.tsx`（已登记 `vitest.config.ts` renderer-browser include）。

**真实性**：不 mock `useClusterRootTurnActive`、不 mock `useRootTurnMeta`、不 mock `useClusterIntentBridge`。真实 store（`messages.loadingByTopic` + user 消息回合边界）→ 真实 hooks → ClusterTreeEntry 相位 → DOM 锚点。只 mock 数据服务（useRuntime 会话选择 / useDelegatedSessions 子树 / 面板动作 / EventService）。`runtime.generating` 刻意置 **false**——若回退旧活跃源，preparing 不可能出现。

**链路**：loading → preparing → 注入 intent（150ms hidden 期仍 preparing）→ 揭示 working/pending=1/ghost DOM → 注入 start（ghost→real 同帧归零）→ 文本进展 working → 本回合 running 子节点在 loading 结束后保持 working → 子节点 settling→succeeded ⇒ idle。

- GREEN：**1 passed**（`C:\Users\jopsa\AppData\Local\Temp\opencode\r9e2e_3.log`；两次前置运行日志 `r9e2e_1/2.log` 记录了实现期发现的期望修正）。
- RED（移除修复变异）：临时把 `rootTurnActive = useClusterRootTurnActive(...)` 改为恒 false（模拟旧活跃源）→ **失败 `expected 'idle' to be 'preparing'`**（`r9e2e_mutation_red2.log`）；恢复后文件 SHA256 回到 `DB225C…E157BB`（与备份逐字一致）。
- 反事实断言（用例内）：preparing 期断言 working 必抛；揭示期断言 preparing/无 ghost 必抛；start 后断言 idle（子节点 running）必抛；终态后断言 working 必抛。

---

## 四、门禁计数（2026-10-27 23:49–23:57 本地）

| 门 | 命令 | 结果 |
|---|---|---|
| module12 全量 | `pnpm --dir modules/模块12_集群树可视化 exec vitest run` | **200/200 passed**（12 files，4.89s） |
| module12 tsc | `pnpm --dir … exec tsc --noEmit` | **exit 0** |
| cherry browser（R9 相关 + 回归） | 逐文件 `--project renderer-browser` | `f19e5` **11/11**（r5 补丁后；r5 时 10/10）、`r9intent` 15/15、`r9phase` 7/7、`r9e2e` 1/1、`ClusterTreeTrigger` 22/22、`ClusterRootTurnActive.r9` 3/3、`ClusterUsageInstances.r9` 8/8、`AgentSessionMessages.f19e4` 5/5、`r14e` 6/6、`r15f` 4/4、`snapshotLoop` 6/6、`sb5Idempotency` 3/3 — **全绿** |
| cherry main | `--project main` | `R9Intent` **13/13**、`R9BusContract` **1/1** |
| cherry typecheck:web | `pnpm run typecheck:web` | **仅 2 条 2026-10-25 基线错误**（`R2C1DetailSafe.r2c1.test.tsx` 的 `ISO_DEPTH_FACTOR` / `ISO_SLOT_FACTOR`）；**HD10：不称全绿** |
| 主进程 carve-out 红先证 | 变异为仅 U6 carve-out 后跑 R9BusContract | **失败 `expected ['eureka-u6-signal'] to deeply equal [4 non-text]`**（`r9bus_mutation_red.log`）；恢复后 SHA256 `4FF6D3…851E1` |

日志目录：`C:\Users\jopsa\AppData\Local\Temp\opencode\`（`m12_r9gate.log`、`m12_tsc_r9gate.log`、`r9_typecheck_web.log`、`gate_*.log`、`r9*_red/green/mutation*.log`）。

---

## 五、baseline / 实例 / 越界

- **本轮未启动任何 dev/live/baseline/共享核/桥**；未向 UI 注入 prompt；未跑 9333/5173/23333；未 build module12。
- baseline 偏差与 V1/V2a 的 baseline 9333 证据属 **R9 lead 历史**（见 `audit/R9_LEAD_AUDIT.md` §三/§四），本次不重写、不补跑；r5 审查范围**不含 live 证据**。
- 本批许可写面：`cherry-studio-v1.9/src/**`（product: AgentSessionMessages；tests/config：见变更档）、`.trae/documents/**`、`test_reports/f27/r9/**`。未触 `public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`src/domain/**`。

---

## 六、G-T2b r5 / r6（GN-004 独立审查）

- 审查会话：GN-004 `ses_e8350b1b0ffeN233wTTf5OmSwE`（r1–r6 同一会话；r5/r6 续接）。
- **r5 = CAUTION-PASS**（2026-10-28 00:2x）：无 P0；**P1-1** = r4 P1 只修一半——`subagent-start` 在 SSE-bound 会话仍进消息管线（第二条流/UNKNOWN/哨兵副本，不可见但落库；channel-bound 必须保留）。**P1-2** = 既有 live 证据产生于冻结前代码 + baseline 偏差，不能作为冻结代码证据。P2 见下。
- **r5 处置**：按 r5 给出的最小修（`getBindingKind(sessionId)==='sse'` 时早退 start；channel/null 放行）已实施，并补红先证用例：
  - `AgentSessionMessages.tsx:568-586`；`r9RawType` 早退 intent/cancel；SSE-bound start 早退；channel-bound/null start 放行。
  - 测试 `AgentSessionMessages.f19e5.test.tsx` R9-P1-D：SSE-bound start ⇒ 零流零 assistant；channel-bound start ⇒ 开流（F3 保留）。**红先证**：修前 `expected 1 to be 0`（`r9p1d_red.log`）→ 修后 **11/11**（`r9p1d_green.log`）。
- **r5 P2 处置**：① V2b start-hold 的 `s2d` 不得当产品时延（已入 `G_T2B.md` §六）；② LEDGER 状态已更正（live 确已执行）；③ 变更档补 5 处 vitest 登记与状态说明；④ 早退位序注释已写明 exchangeGuard 不复位；⑤ r9intent hold 用例 afterEach 已清全局；⑥ E2E 分段覆盖已在 §三声明；⑦ 其余（rootActivity 死字段 / IPC 段 / HD4 / hover 6 vs 5）登记为残余，不属本批。
- **r6 = （待回填）**：对 r5 P1-1 修复后的最终代码复审（含 P1-D 红先证、门禁复跑、冻结哈希）。
- r4 结论（历史，来自 GN 会话，未落档）：**CAUTION-PASS（无 P0；P1 = 第二渲染管线副作用；要求 live 前受控 reload、live 期间零代码改动）**；本轮 P1 即针对该条。

### 六.1 r5 原文要点（转录）

- 结论 CAUTION-PASS；P0 无；P1-1 start 第二管线；P1-2 证据版本错位；P2-1 seam/s2d、P2-2 LEDGER、P2-3 变更档、P2-4 exchangeGuard、P2-5 全局残留、P2-6 rootActivity/lastProgressAt 性能、P2-7 E2E 非 main→IPC 全链、P2-8 审计遗留、P2-9 红先证计数含器械假红。
- 可进入 live 的代码条件成立（CAUTION-PASS）：E-ENV 起 dev-14、受控 reload + 冻结指纹、live 零改码、首轮副作用审计、V2b/V3 证据重取。
- 自行复跑：module12 200/200、tsc 0、f19e5 10/10（r5 时）、r9intent 15/15、r9phase 7/7、r9e2e 1/1、R9Intent 13/13、R9BusContract 1/1、typecheck:web 2 条基线。

### 六.2 r6 回填（2026-10-28 00:43，GN-004）

- **结论：CAUTION-PASS（代码门无 P0/P1；证据门仍需在冻结代码上重取）**
- **P0：无。P1（代码）：无。** r5 P1-1 已消除：SSE-bound start 不再进消息管线；channel/null 保留 F3；三种 kind 全覆盖（D 用例 `sse → 0` / `channel → 1` / B 无 spy 真 coordinator=null → 1）。
- **P1（证据，非代码）：1 条**——V2a/V2b/V3 证据产生于冻结前代码（≤21:14 vs 冻结 00:33:33），不能作为最终代码闭合证据；不阻断再跑 live，阻断闭合。
- **`getBindingKind===null` 竞态**：判 P2/环境条件——channel 会话 start 为首帧、null ⇒ 放行（正确）；SSE/GUI 发送早期已注册 `kind:'sse'`，不会 null；唯一残余 = `connectionRecovery='off'` 消融时 SSE 不注册 binding（默认 ON）。live 须记录 flag ≠ off。
- **exchangeGuard 不复位**：无可观测副作用（intent 后必有 start/tool/text 帧复位；意图帧仍更新 lastProgressAt）。
- **P1-D 真实可红**：红跑 00:33:16 < 产品修复 00:33:33，断言命中新分支，非纸面。
- **冻结哈希全部一致**：`AgentSessionMessages 30F4C0…5B437`、`f19e5 77CC59…A9AC7`、`r9intent 981B94…D386E`、`EurekaAgentService 4FF6D3…851E1`、`ClusterTreeTrigger DB225C…E157BB`、`useClusterIntentBridge FFD6EA…CA2C`。GN 00:43 复核后无 src 改动 ⇒ 冻结成立（产品冻结点 00:33:33，全量 00:35:57）。
- **GN 独立复跑**：module12 200/200、tsc 0、f19e5 11/11、r9intent 15/15、r9phase 7/7、r9e2e 1/1、R9Intent 13/13、R9BusContract 1/1、typecheck:web 仅 2 条基线。
- **r6 残余 P2**：① `connectionRecovery='off'` 消融下 SSE start 旧第二管线（环境条件，live 记录）；② 探针 payload 只有 `ghost_vars_injected`（含变量），无独立 `start_hold_injected` 布尔（建议后续加字段，现有证据不失真）；③ post-terminal relay 开流属既有 F3 行为；④ r9intent 建议 afterEach 同时清 timings（低风险）；⑤ E2E 非 main→IPC 全链（分段覆盖）；⑥ 四锚回写未做（收口）；⑦ 其余 r5 已登记残余（rootActivity / buildTurnArchive / DOM 锚点 / hover 6 vs 5 / HD4 / typecheck 基线）。
- **可进入 live（仅代码门）**：可，条件 = E-ENV 起 dev-14 + 受控 reload + 冻结指纹 + live 零改码 + `connectionRecovery != off` + 首轮副作用审计 + V2b/V3 在冻结代码上重取。**本文件不宣称 R9/W1-β 闭合，不宣称人类活测就绪。**

### 六.3 G2-FIX 批（2026-10-28，L-LIVE 后解冻）

- 触发：L-LIVE 暴露 V3 `usage_total=0` / resumed child 不在当前树；f34_t3 深链 DOM 缺失。
- 代码改动（详见 `G2_FIX.md` §二 / 变更档 §3.2/§6.5）：宿主 metadata 读取 + late-fill + 合并 + origin-unassigned；view 锚点 + 复用徽标；归档 instanceId 投影分组（domain 零改动）；`useChildSessions` 孙辈刷新。
- 门禁：module12 **206/206**、tsc **0**；cherry browser 34/55/60、main 14/14；`typecheck:web` 仅 2 条 2026-10-25 基线。
- **代码冻结哈希见 `G2_FIX.md` §五**（`ClusterTreeTrigger`/`AgentSessionMessages`/`EurekaAgentService`/`useClusterIntentBridge`/`turnArchive` 均不变）。
- **G-T2b r7 / r8 / r9**：全新独立 GN-004 会话 ses_e7e2092cbffeu5KLjuUkTynsV8（**未复用** r5/r6 的 ses_e8350b1b0ffeN233wTTf5OmSwE）。r7 CAUTION-PASS（P1-1/2/3）→ r8 CAUTION-PASS（P1-1 部分、P2）→ **r9 CAUTION-PASS（P1-1 已消除；仅 P2/残余）**。详见 G_T2B.md §七 / G2_FIX.md §九。
