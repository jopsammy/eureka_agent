# 事故后续 C1 裁决 · Cherry renderer 线实现报告

- 角色：叶节点（事故后续 C1 裁决 · Cherry renderer 线实现叶）
- 时间：2026-12-17
- 依据：人类 2026-12-17 裁决「改 Cherry C1（推荐）」；基线文档 `.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md`；调查 `test_reports/incident_20261217_restart_delegation/A_renderer_findings.md`；独立复核问题 5
- 边界：未重启/终止任何进程；未写 current-note；未调 Homura；未改 `public/**`、`packages/shared/**`、主进程/内核/桥；未 git commit。仅改白名单 renderer 源码与测试文件。

---

## 一、改动清单

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts` | ① `consumeRestoredAuthorityStatus`（L797）增加 interrupted 三态分支：`resumable=true` → registry `blocked`（非运行）+ 未终态块落 `UNKNOWN`（不落 WRITING）；`false` → `CANCELLED`/`cancelled`；`null/缺失` → 非运行停靠（`parkInterruptedUndecidable`，仅 running 投影时落 `blocked`）+ 未终态块落 `UNKNOWN`。② 新增 `settleRestoredInterruptedBlocks`（L753）与 `parkInterruptedUndecidable`（L772）。③ 问题 5：`status==='running'` 无 terminal fact 且无 fresh-run 证据（`freshRun !== true && evidence === null`，L875）时 fail-closed 拒绝，不重开 replay/终态块、不驱动 registry running；两处早退调用传入 `{ resumable: readCanonicalResumable(event), freshRun: isResumed }`。④ `writeBackUnknownToRunning` 入口防御：`kernelStatus === 'interrupted'` 直接拒绝（L1014）。⑤ restored 新建块路径消费 `status='interrupted'` 三态（L1461-1500：true/null → `UNKNOWN` 非运行、false → `CANCELLED`），并在建块 ingest 按三态落 registry（L1627-1637）。 |
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useRunningDelegatedSessions.ts` | 权威反查消费：`result.status === 'interrupted' && resumable === null`（L189）时若非终态仍处运行投影则落 `blocked` 停靠并返回，保证 null 不留在 running 集合；true/false 既有 `mapMadokaStatus(…, resumable)` 路径保留（true→blocked、false→cancelled）。 |
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useSubagentRunning.ts` | 写面回灌守卫扩展（L267）：权威 `blocked`（已中断·可续）不得被 restored replay 第三态块（`UNKNOWN`）冲成 `unknown`。 |
| `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentRestoredRunningNoReopen.test.ts`（新） | 问题 5 红先证：已完成子会话（DONE 块 + registry succeeded、无 terminal fact）× restored `status=running` ⇒ 块保持 DONE（非 WRITING）、registry 保持 succeeded（非 running）、不新建块。 |
| `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentRestoredReplayMark.test.ts` | 新增 C1 interrupted 三态消费测试 3 条（true/null→块不落 WRITING 且 registry 非运行；false→CANCELLED/cancelled）+ afterEach 清理 registry/facts。 |
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/__tests__/useSubagentRunning.r7.test.tsx` | 新增 C1 G-B4 测试 2 条：restored replay UNKNOWN 块 × 权威 `blocked` 不入运行集合且 blocked 保持；委派区反查返回 `interrupted(resumable=true)` 不入运行集合、registry=blocked。 |

未改动（核对通过）：`subagentState.ts`（`readCanonicalResumable` / `mapMadokaStatus` / `mapInterruptedStatus` 既有三态语义已正确：true→blocked、false→cancelled、null→null 无转移、缺失 legacy→cancelled；registry `blocked` 投影 `isRunning=false`）、`useSessionStatusView.ts`（canonical `lifecycle='interrupted'` + `resumable` 保真，不走 running；无需改动）。

---

## 二、关键语义

1. **G-B4（canonical interrupted / resumable=true）非运行**：
   - `getGovernanceChildStatus` 返回 `status:'interrupted'` + `terminal_resumable/resumable:true`：
     - `reconcileRestoredTerminal` → `ingestInterruptedWaiting`（registry `blocked`，非终态、非运行）；
     - `useRunningDelegatedSessions` → `blocked`（非运行，不入 running 集合）；
     - `consumeRestoredAuthorityStatus`（重复 restored 帧早退路径）→ `blocked` + 未终态块落 `UNKNOWN`（不再停留 WRITING）；
     - restored 新建块 → `UNKNOWN`（非 WRITING）+ registry `blocked`。
   - `resumable=false` → `cancelled` / 块 `CANCELLED`。
   - `resumable=null/缺失` → 非运行停靠（不重开 running、不产生运行集合项；运行中的旧投影落 `blocked`）。
   - `writeBackUnknownToRunning` 对 interrupted 直接拒绝，不产生 WRITING。
2. **问题 5（restored running 无 fact 不重开）**：
   - `consumeRestoredAuthorityStatus(status='running')` 无 terminal fact 且无 fresh-run 证据（`freshRun` 或非 replay live 块 `evidenceAtMs`）⇒ 直接拒绝；不再 `reopenChildBlocksAsRunning` 改 WRITING，不再 `reopenMadokaStatus/ingestMadokaStatus('running')`。
   - 有 terminal fact 时保留既有门（fact 对本 run 仍有效 → 拒绝；`evidence===null` → 拒绝；`evidence > fact.endedAt` → `noteRunStartEvidence` 后放行）；`freshRun` 由 `isResumed` 透传。
   - 既有终态块不被重开；registry 不进入 running 集合。

---

## 三、红先证 / 绿证据

### 3.1 红先证（临时禁用三处新门：interrupted 分支 / no-fact 拒绝门 / blocked 防冲 guard）

命令：

```
D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project renderer \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentRestoredRunningNoReopen.test.ts \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentRestoredReplayMark.test.ts \
  src/renderer/src/hooks/agents/__tests__/useSubagentRunning.r7.test.tsx
```

结果：**EXIT_CODE = 1；3 files，5 failed / 29 tests**（红因）：
- `SubagentRestoredRunningNoReopen.test.ts`：1 failed — `expected 'writing' to be 'done'`（修前 restored running 把 DONE 块重开为 WRITING）；
- `SubagentRestoredReplayMark.test.ts`：3 failed — `expected 'writing' to be 'unknown'` / `expected 'writing' to be 'cancelled'` / `expected 'writing' not to be 'writing'`（修前 interrupted 帧被忽略，块仍是 WRITING、registry 仍 running）；
- `useSubagentRunning.r7.test.tsx`：1 failed — 权威 `blocked` 被 replay UNKNOWN 块冲成 `unknown`（guard 修前失效）。

随后恢复三处门（本次最终代码状态）。

### 3.2 绿（最终状态复跑，含既有受影响套件 + 既有 canonicalAxes 回归）

命令：

```
D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project renderer \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentRestoredRunningNoReopen.test.ts \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentRestoredReplayMark.test.ts \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentRestoredReplay.test.ts \
  src/renderer/src/services/messageStreaming/callbacks/__tests__/subagentCallbacks.canonicalAxes.test.ts \
  src/renderer/src/hooks/agents/__tests__/useSubagentRunning.r7.test.tsx \
  src/renderer/src/hooks/agents/__tests__/delegationRunningIdempotency.redteam.test.ts \
  src/renderer/src/pages/agents/hooks/__tests__/useSessionStatusView.canonicalAxes.test.ts
```

结果：**EXIT_CODE = 0；Test Files 7 passed (7)；Tests 75 passed (75)；Duration 7.44s**（原始分文件数字）：
- `useSessionStatusView.canonicalAxes.test.ts`：14 passed
- `SubagentRestoredRunningNoReopen.test.ts`：1 passed
- `SubagentRestoredReplayMark.test.ts`：4 passed
- `SubagentRestoredReplay.test.ts`：10 passed
- `subagentCallbacks.canonicalAxes.test.ts`：7 passed
- `delegationRunningIdempotency.redteam.test.ts`：15 passed
- `useSubagentRunning.r7.test.tsx`：24 passed

补充回归（防止状态机/hook 消费回归）：

```
D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project renderer \
  src/renderer/src/services/subagent/__tests__/subagentState.canonicalAxes.test.ts \
  src/renderer/src/hooks/agents/__tests__/Fva4B5UnknownRowIngest.test.tsx
```

结果：**EXIT_CODE = 0；2 files passed；18 passed**（16 + 2）。

---

## 四、残余问题 / 未闭合项

1. **主进程叶配套改动未在本叶范围**：本叶仅改 renderer；主进程 `settleTaskChildFromKernelState` / restore 帧需由主进程叶返回 `status:'interrupted'` + `terminal_resumable/resumable`（当前主进程仍对 resumable=true 返回 `status:'running'`）。若主进程未改，renderer 收不到 interrupted，本修复对 G-B4 主路径不生效。
2. **restored 新建块 `status='running'` 仍落 WRITING**：问题 5 范围限定于 `consumeRestoredAuthorityStatus`（既有块早退路径）；若主进程 restore 帧仍显式送 `status:'running'`，新建块路径保持既有 F20 R-3 行为（WRITING）。主进程 C1 改动应改为送 `interrupted`（renderer 已按三态消费）；如需彻底封堵，应独立裁决是否改新建块路径（现有冻结测试依赖 restored running 印章）。
3. **块级「已中断·可续」文案未加**：`SubagentBlock.tsx` 不在本叶写面；resumable=true 块以 `UNKNOWN` 第三态 + decision `权威状态戳：已中断·可续（非运行）` 落盘，registry 为 `blocked`（非运行、非终态）；若人类需要卡片上直接显示「已中断·可续」专属视觉，需要另开写面。
4. **`delegationAbort.ts` 停止确证轮询仍单参 `mapMadokaStatus(result.status)`**：当主进程返回 `status:'interrupted'`（含 resumable=true）时单参 legacy 映射为 `cancelled` 终态（非运行，但会把停止确证写为取消/失败路径）。该文件不在本叶可写清单，登记后续处理。
5. **`mapInterruptedStatus(null)` 冻结语义保留**：`subagentState.canonicalAxes.test.ts` 冻结“registry null 不转终态（保持 running）”单测未改；本叶在消费面（hooks / consume）额外做非运行停靠，未改 map 表与冻结测试。
6. 未重建 `out/`、未重启 Cherry/内核/桥（不在本叶任务范围；生效需主线程/人类安排构建与重启后活测）。

---

## 五、报告路径

`D:\eureka_agent\test_reports\incident_20261217_restart_delegation\verify\c1_renderer_impl_report.md`
