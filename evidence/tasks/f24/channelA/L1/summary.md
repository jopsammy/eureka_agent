# f24 · 通道 A · L1 进程内逻辑层 · 执行记录（A-02 · 叶执行）

> **锚位**：f24 Route A · 工作包 **A-02**（[P] 组 {A-00..A-06} 之一）｜ **承载判据** = C-f24-2（通道 A 全绿 + 对照基线零劣化；本层分片证据）｜ **上游** = A-00 runbook §三 L1（7 组 ≈96 片）+ §五护栏 + §六陷阱 + §七 L1 自检/红先证要求。
> **执行窗口**：2026-10-17 22:35:19 → 23:14:54（主执行 6 段，含 L1-g 长尾 866.36s）+ 23:15:29 → 23:24:00（复跑消歧重记批）+ redproof。主执行 + 复跑累计 wall ≈ **2597s**（逐段见 §六-7）。
> **环境**：Python 3.13.5（`D:\miniconda3\python.exe`）· pytest 9.0.2 · node v24.18.0 · pnpm 10.27.0｜avail 全程 **16715 → 9180MB**（最低 9180 ≥ 硬门 6144；每片前断言）｜ **共享 dev-default 栈在位**（netstat 实拍：kernel 4096 / vite 5173 / bridge 8770 / cdp 9333 LISTENING；`runtime_ports.json` asOf 2026-10-17T12:24:22Z）——本叶**未启停任何共享面**（只读观察）。
> **写面合规**：只写 `test_reports/f24/channelA/L1/**`；未改测试、测试配置（含 `vitest.config.ts` include）、`public/**`、`.trae/rules/**`、`.opencode/**`、根 `AGENTS.md`、`modules/**`、cherry/核源码、既有 runner（`run_modules_batches.py` / `f13_run_suite.py` / `f13_b2_batch_run.py` 零改动——仅以子进程包装 + 其自带 `--out` 设施复用）。未调用 `question` / GN-004。

---

## 一、逐组结果总表（96/96 片已执行）

> runner = `run_l1.py`（复制/包装既有 runner + L1-a 批定义照抄 T18 runner；内建护栏见 §七）。产物 = 本目录 `<片>.txt`（+ collect/full/rerun 附档）。

| 片 | 组 | 命令（要点） | rc | elapsed | 关键计数 | 状态 | 归因 |
|---|---|---|---|---|---|---|---|
| L1-a-1 | modules 批1 | `pytest` 13 文件（u0 系/黑盒/reanchor）cwd=根 | 1 | 11.90s | collected 265；**264P+1F+14st** | 🔴 | F1（T18.1 9F 白名单·blackbox healthz） |
| L1-a-2 | modules 批2 | `pytest` 桥系 7 文件 | 1 | 48.91s | collected 59；**58P+1F** | 🔴 | 活核环境红 ×1（bridge_errors 502；L2 §4-1 同源） |
| L1-a-3 | modules 批3 | `pytest` 桥重件 4 文件 | 0 | 28.30s | collected 101；**101P** | 🟢 | 与 T18.1 批3 一致 |
| L1-a-4 | modules 批4 | `pytest` http_bridge 1 文件 | 1 | 213.52s | collected 59；**57P+2F** | 🔴 | 活核环境红 ×2（L2 §4-2 登记原对） |
| L1-a-5 | modules 批5 | `pytest` timing 1 文件 | 1 | 1.91s | collected 16；**15P+1F** | 🔴 | F2（T18.1 9F 白名单·fake 缺 server） |
| L1-a-6 | modules 批6 | `pytest` 模块1+2 共 6 文件 | 0 | 1.77s | collected 162；**162P** | 🟢 | 与 T18.1 一致 |
| L1-a-7 | modules 批7 | `pytest "."` cwd=模块3目录内 | 0 | 2.11s | collected 332；**332P** | 🟢 | 与 T18.1 一致（模块3 目录内跑口径） |
| L1-a-8 | modules 批8 | `pytest` 模块4+5+6 共 6 文件 | 1 | 2.41s | collected 209；**202P+7F** | 🔴 | F3-F9（T18.1 9F 白名单·E3 后测试未同步） |
| L1-b-1 | 模块8 | `python f13_run_suite.py module --dir modules/模块8_IDE协同面 run --out …` | 0 | 32.05s | **Test Files 50 passed (50) / Tests 339 passed (339)** | 🟢 | B0 6F/59T → 增长；全绿 |
| L1-c-1 | 模块9 | `… module --dir modules/模块9_IDE监视宿主 run …` | 0 | 275.57s | **32F/203P+2S（205）** | 🟢 | 6a4 flaky 未复现（202P/1F→203P/0F） |
| L1-d-1 | 模块10 | `… module --dir modules/模块10_黑盒真相感知 run …` | 0 | 4.67s | **Test Files 32 passed (32) / Tests 412 passed** | 🟢 | B0 18F/270T → 增长 |
| L1-e-1 | cherry main | `python f13_run_suite.py vitest run --project main --silent --out …` | 1 | 122.37s | **186F：183P+3F；Tests 1978P+3F+8S（1989）** | 🔴 | 2 持续红（登记）+1 flake（LoggerRotation）；详见 §四 |
| L1-f-1 | scripts | `… vitest run --project scripts --silent …` | 0 | 3.96s | **4F / 61P** | 🟢 | B0 3F/55T → +1F/+6T |
| L1-f-2 | aiCore | `… --project aiCore --silent …` | 0 | 4.12s | **13F / 380P** | 🟢 | 与 B0 380T 逐数一致 |
| L1-f-3 | shared | `… --project shared --silent …` | 0 | 2.68s | **6F / 141P** | 🟢 | T9G 141P 精确一致 |
| L1-g-01..81 | renderer-browser | `pnpm vitest --project renderer-browser --run <file>`（BATCH=1，逐文件独立进程，片间冷却 4s） | — | 866.36s（整组） | **81 文件全量；80🟢+1🔴；Σ Tests 532；每文件实收 ≥1** | 见 §二 | 唯一红 = L1-g-79（FV-2 活账，登记在案） |

**总计**：**96/96 片执行；89 green / 7 red（全部登记归因，0 未归因）/ 0 timeout（主执行）/ 0 undecidable**。
- L1-a 合计：**1191P + 12F + 14 subtests**，Σcollected **1203**（8 批 wall 321.06s）。
- L1-e 分片回退未触发（full 122.37s <300s）。
- L1-g ghost 预检：include 82 / real 81 / ghost 1（`GovernanceQuestionCard.test.tsx`——已知登记，Test-Path 过滤，不判红）。

---

## 二、L1-g renderer-browser 逐片表（81/81）

> 预检：`L1-g_precheck.txt`（include=82、real=81、ghost=1）。每片独立进程、timeout=300s、片间冷却 4s。tests = 该文件 `Tests` 行总数。

| 片 | 文件（去 `src/renderer/src/` 前缀） | tests | elapsed(s) | 状态 |
|---|---|---|---|---|
| L1-g-01 | components/Preview/__tests__/MermaidPreview.f21k1.real.test.tsx | 1 | 9.39 | 🟢 |
| L1-g-02 | components/Preview/__tests__/MermaidPreview.f21k1.test.tsx | 3 | 12.28 | 🟢 |
| L1-g-03 | hooks/__tests__/useStickToBottom.f21r14c.test.tsx | 7 | 6.1 | 🟢 |
| L1-g-04 | hooks/agents/__tests__/Fva4B5UnknownRowIngest.test.tsx | 2 | 2.97 | 🟢 |
| L1-g-05 | hooks/agents/__tests__/SessionMergeMapReconcileIdempotency.test.ts | 1 | 3.75 | 🟢 |
| L1-g-06 | hooks/agents/__tests__/useChildSessions.test.tsx | 8 | 3.85 | 🟢 |
| L1-g-07 | hooks/agents/__tests__/useDelegatedSessions.test.tsx | 11 | 3.26 | 🟢 |
| L1-g-08 | hooks/agents/__tests__/useSessions.r17d5.test.tsx | 2 | 3.76 | 🟢 |
| L1-g-09 | pages/agents/__tests__/AgentChat.f20b3authority.test.tsx | 6 | 6.91 | 🟢 |
| L1-g-10 | pages/agents/__tests__/AgentChat.f20b40fva.test.tsx | 2 | 6.16 | 🟢 |
| L1-g-11 | pages/agents/__tests__/AgentChat.test.tsx | 32 | 6.92 | 🟢 |
| L1-g-12 | pages/agents/__tests__/AgentPage.f21r8f2.test.tsx | 6 | 4.67 | 🟢 |
| L1-g-13 | pages/agents/__tests__/AgentSidePanel.f18a7.test.tsx | 2 | 3.45 | 🟢 |
| L1-g-14 | pages/agents/__tests__/DelegationDrilldownE2E.test.tsx | 2 | 7.52 | 🟢 |
| L1-g-15 | pages/agents/components/__tests__/AgentSessionInputbar.d4canAbort.test.tsx | 6 | 7.27 | 🟢 |
| L1-g-16 | pages/agents/components/__tests__/AgentSessionInputbar.r17j1.test.tsx | 5 | 4.15 | 🟢 |
| L1-g-17 | pages/agents/components/__tests__/AgentSessionMessages.d4fastswitch.test.tsx | 3 | 5.05 | 🟢 |
| L1-g-18 | pages/agents/components/__tests__/AgentSessionMessages.f19e4.test.tsx | 5 | 5.13 | 🟢 |
| L1-g-19 | pages/agents/components/__tests__/AgentSessionMessages.f19e5.test.tsx | 7 | 4.9 | 🟢 |
| L1-g-20 | pages/agents/components/__tests__/AgentSessionMessages.f21r14cStick.test.tsx | 2 | 5.47 | 🟢 |
| L1-g-21 | pages/agents/components/__tests__/AgentSessionMessages.historyPaging.test.tsx | 5 | 10.18 | 🟢 |
| L1-g-22 | pages/agents/components/__tests__/AgentSessionMessages.r14e.test.tsx | 6 | 4.92 | 🟢 |
| L1-g-23 | pages/agents/components/__tests__/AgentSessionMessages.r15e.test.tsx | 6 | 5.41 | 🟢 |
| L1-g-24 | pages/agents/components/__tests__/AgentSessionMessages.r15f.test.tsx | 4 | 5.93 | 🟢 |
| L1-g-25 | pages/agents/components/__tests__/AgentSessionMessages.r17d5.test.tsx | 3 | 5.27 | 🟢 |
| L1-g-26 | pages/agents/components/__tests__/AgentSessionMessages.sb5Idempotency.test.tsx | 3 | 5.2 | 🟢 |
| L1-g-27 | pages/agents/components/__tests__/AgentSessionMessages.snapshotLoop.test.tsx | 6 | 6.15 | 🟢 |
| L1-g-28 | pages/agents/components/__tests__/AgentWorkingIndicator.r14e.test.tsx | 4 | 3.3 | 🟢 |
| L1-g-29 | pages/agents/components/__tests__/ConnectionRecoveryBar.f17r5b4b5.test.tsx | 3 | 4.3 | 🟢 |
| L1-g-30 | pages/agents/components/__tests__/InstanceBadge.f21r8.test.tsx | 8 | 4.24 | 🟢 |
| L1-g-31 | pages/agents/components/__tests__/SelfIterationTrigger.f21e5.test.tsx | 11 | 5.24 | 🟢 |
| L1-g-32 | pages/agents/components/__tests__/Sessions.f18a2.test.tsx | 6 | 5.09 | 🟢 |
| L1-g-33 | pages/agents/components/__tests__/Sessions.f18a3.test.tsx | 8 | 5.64 | 🟢 |
| L1-g-34 | pages/agents/components/__tests__/Sessions.f18a5.test.tsx | 5 | 6.73 | 🟢 |
| L1-g-35 | pages/agents/components/__tests__/Sessions.f20b3delegationArea.test.tsx | 4 | 5.21 | 🟢 |
| L1-g-36 | pages/agents/components/__tests__/Sessions.f21w6.test.tsx | 4 | 6.48 | 🟢 |
| L1-g-37 | pages/agents/components/__tests__/Sessions.r14e.test.tsx | 2 | 7.56 | 🟢 |
| L1-g-38 | pages/agents/components/__tests__/Sessions.test.tsx | 9 | 7.48 | 🟢 |
| L1-g-39 | pages/agents/components/__tests__/SpawnInstanceButton.f21e4.test.tsx | 10 | 8.99 | 🟢 |
| L1-g-40 | pages/agents/components/__tests__/SpawnInstanceButton.f21r4b.test.tsx | 3 | 14.96 | 🟢 |
| L1-g-41 | pages/agents/components/__tests__/SubagentLoadingIndicator.r15e.test.tsx | 4 | 4.95 | 🟢 |
| L1-g-42 | pages/agents/components/idepanel/__tests__/E7AdversarialBrowser.test.tsx | 3 | 12.0 | 🟢 |
| L1-g-43 | pages/agents/components/idepanel/__tests__/IdePanel.test.tsx | 10 | 13.75 | 🟢 |
| L1-g-44 | pages/agents/components/idepanel/__tests__/IdePanelBatch3.test.tsx | 13 | 15.73 | 🟢 |
| L1-g-45 | pages/agents/components/idepanel/__tests__/MarkdownPreview.f21e1.test.tsx | 4 | 10.27 | 🟢 |
| L1-g-46 | pages/agents/components/idepanel/__tests__/MarkdownPreview.r14b.test.tsx | 2 | 8.55 | 🟢 |
| L1-g-47 | pages/agents/components/idepanel/__tests__/MarkdownPreview.r15a.test.tsx | 5 | 8.44 | 🟢 |
| L1-g-48 | pages/agents/components/u6/__tests__/AwaitingElsewhereBanner.test.tsx | 8 | 5.17 | 🟢 |
| L1-g-49 | pages/agents/components/u6/__tests__/E22AdvisoryPresentation.test.tsx | 3 | 8.61 | 🟢 |
| L1-g-50 | pages/agents/components/u6/__tests__/GovernanceVisualSeparation.test.tsx | 1 | 10.39 | 🟢 |
| L1-g-51 | pages/agents/components/u6/__tests__/U6AdjudicationCenter.test.tsx | 16 | 9.6 | 🟢 |
| L1-g-52 | pages/agents/components/u6/__tests__/U6AdjudicationIgnore.test.tsx | 3 | 9.41 | 🟢 |
| L1-g-53 | pages/agents/components/u6/__tests__/U6AwaitingRecovery.test.tsx | 4 | 13.89 | 🟢 |
| L1-g-54 | pages/agents/components/u6/__tests__/U6CommentPassthrough.e5b1.test.tsx | 5 | 8.08 | 🟢 |
| L1-g-55 | pages/agents/components/u6/__tests__/U6QuestionCard.test.tsx | 12 | 7.09 | 🟢 |
| L1-g-56 | pages/agents/components/u6/__tests__/U6QuestionCardList.test.tsx | 12 | 8.28 | 🟢 |
| L1-g-57 | pages/agents/components/u6/__tests__/U6SignalPresenter.test.tsx | 7 | 4.96 | 🟢 |
| L1-g-58 | pages/agents/hooks/__tests__/useClusterTreeActions.test.tsx | 9 | 4.44 | 🟢 |
| L1-g-59 | pages/home/Inputbar/components/__tests__/PinnedTodoPanel.test.tsx | 9 | 6.45 | 🟢 |
| L1-g-60 | pages/home/Messages/Blocks/__tests__/DelegationAbortBadge.test.tsx | 15 | 5.92 | 🟢 |
| L1-g-61 | pages/home/Messages/Blocks/__tests__/DelegationGroup.f18a5.test.tsx | 4 | 5.45 | 🟢 |
| L1-g-62 | pages/home/Messages/Blocks/__tests__/DelegationGroup.f20b4.test.tsx | 3 | 5.4 | 🟢 |
| L1-g-63 | pages/home/Messages/Blocks/__tests__/DelegationNxMAdversarial.test.tsx | 18 | 7.92 | 🟢 |
| L1-g-64 | pages/home/Messages/Blocks/__tests__/ExecutionGroupSubagentVisibility.test.tsx | 31 | 7.82 | 🟢 |
| L1-g-65 | pages/home/Messages/Blocks/__tests__/F20B6C1StopIntent.test.tsx | 9 | 6.31 | 🟢 |
| L1-g-66 | pages/home/Messages/Blocks/__tests__/R14ESubagentRunning.test.tsx | 5 | 4.83 | 🟢 |
| L1-g-67 | pages/home/Messages/Blocks/__tests__/SubagentBlock.f20b3anchor.test.tsx | 5 | 5.54 | 🟢 |
| L1-g-68 | pages/home/Messages/Blocks/__tests__/SubagentBlock.test.tsx | 11 | 5.29 | 🟢 |
| L1-g-69 | pages/home/Messages/Blocks/__tests__/ThinkingBlock.nearEmpty.f21r11.test.tsx | 7 | 5.14 | 🟢 |
| L1-g-70 | pages/home/Messages/Tools/MessageAgentTools/__tests__/ToolDispatch.test.tsx | 5 | 9.35 | 🟢 |
| L1-g-71 | pages/home/Messages/Tools/__tests__/AskUserQuestionCard.v7d.test.tsx | 5 | 9.29 | 🟢 |
| L1-g-72 | pages/home/Messages/Tools/__tests__/KernelQuestionCard.e5b3.test.tsx | 5 | 10.83 | 🟢 |
| L1-g-73 | services/__tests__/BlockFieldLevelIdempotency.test.ts | 6 | 4.9 | 🟢 |
| L1-g-74 | services/messageStreaming/callbacks/__tests__/Fva1B1ReconcileUnknown.test.ts | 2 | 4.71 | 🟢 |
| L1-g-75 | services/messageStreaming/callbacks/__tests__/R18J2OrphanFinishBuffer.test.ts | 9 | 4.94 | 🟢 |
| L1-g-76 | services/messageStreaming/callbacks/__tests__/SubagentBlockPersistIdempotency.test.ts | 5 | 4.84 | 🟢 |
| L1-g-77 | services/messageStreaming/callbacks/__tests__/SubagentCallbacks.f20b4framestamp.test.ts | 4 | 5.1 | 🟢 |
| L1-g-78 | services/messageStreaming/callbacks/__tests__/SubagentOwnershipKeys.test.ts | 6 | 5.32 | 🟢 |
| L1-g-79 | services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts | 2 | 5.53 | 🔴 |
| L1-g-80 | services/subagent/__tests__/subagentTerminal.serialization.test.ts | 4 | 5.26 | 🟢 |
| L1-g-81 | services/subagent/__tests__/subagentTerminal.test.ts | 18 | 5.24 | 🟢 |

**统计**：Σ Tests = **532**；单文件耗时 2.97→15.73s（均值 ≈6.7s）；全组 wall 866.36s（含 4s×80 冷却）；逐文件独立进程（BATCH=1）规避多文件同进程 0 passed 挂死前科（f13 B2 实证）。

---

## 三、数字链 vs 基线（对照 R-00 §2.1/2.2；差异全数归因）

### 3.1 L1-a modules（vs T18.1 2026-10-13）

| 口径 | 本次（运行） | T18.1（运行） | Δ | 归因 |
|---|---|---|---|---|
| 用例（collected） | **1203** | 1194（1185P+9F） | **+9** | 批1 **+5** / 批4 **+4**（新增用例，全数通过；L2 §4-2 同源观察批4 59 vs 55）；其余 6 批逐数一致 |
| passed | **1191** | 1185 | **+6** | =新增 +9 全过 − 3 项既有用例因活核在场翻红 |
| failed | **12** | 9 | **+3** | 批2 ×1 + 批4 ×2 = **活核环境条件红**（U0 测试债；L2 §4-1/§4-2 登记同源；T18.1 干净环境未复现） |
| subtests | **14** | 14 | 0 | 精确一致 |
| 9F 白名单 | 逐名一致 | F1/F2/F3-F9 | 0 | 批1 F1 + 批5 F2 + 批8 F3-F9 逐名同（redproof G3 机器核对） |

> R-00 §2.1 备注「静态近似 ≠ 运行收集」适用：静态近似 1194 vs 运行 collected 1203（近似度差 <1%，R-00 校准口径在案）；批1/批4 的增长为 10-13 之后各支线追加（明细归 A-07/A-08 台账）。

### 3.2 L1-b/c/d 模块 8/9/10（vs f13 B0 2026-09-23）

| 组 | 本次 | B0 | Δ | 归因 |
|---|---|---|---|---|
| m8 | **50F / 339P** | 6F / 59T | +44F/+280T | f8/f20/f21 等支线新增套件（T14.5 后 50 文件目录全量）；全绿 |
| m9 | **32F / 203P+2S（205）** | 32F / 202P+1F+2S（205） | **1F→0F** | 6a4 风暴 flaky（B0「202P/1F/2S」）**本次未复现** → 全绿（较 B0 改善；复跑复核转绿条件自动满足） |
| m10 | **32F / 412P** | 18F / 270T | +14F/+142T | 黑盒支线（f13/F19/F20）新增套件；全绿 |

### 3.3 L1-e cherry main（vs T9G 2026-09-28；B0 为含环境面旧口径）

| 口径 | 本次 | T9G | Δ | 归因 |
|---|---|---|---|---|
| Tests 总数 | **1989**（1978P+3F+8S） | 1379（1362P+9F+8S） | **+610** | 09-28 以来各支线（f20/f21/f22/f23 等）新增用例（量级一致）；文件 186 vs 当时 150+ |
| failed | **3**（首跑）/ **2**（复跑） | 9（全归因） | — | 2 项持续红为**既有登记**（非本轮新增）：providersReadFailure（T-18 多批登记）+ EurekaInstanceLauncher.r8（f21/r17/d5 隔离 A/B 确凿基线）；1 项 flake（LoggerRotation，详见 §五） |

### 3.4 L1-f cherry scripts/aiCore/shared（vs B0 / T9G）

| 组 | 本次 | B0 | T9G | 归因 |
|---|---|---|---|---|
| scripts | **4F / 61P** | 3F / 55T | — | +1 文件/+6 用例（增长）；全绿 |
| aiCore | **13F / 380P** | 13F / 380T | — | **逐数一致**（零漂移）；全绿 |
| shared | **6F / 141P** | 5F / 122T | 141P | **与 T9G 141P 精确一致**；全绿 |

### 3.5 L1-g renderer-browser（vs B0 22F/155T、T9G 27F/188P）

- 本次 **81F / 532T**（include 82 − ghost 1）：较历史 155→188→**532**（F18~F21 渲染层红锚大批追加）；**80🟢 + 1🔴**。
- 唯一红 = `Fva2B3UnknownRunningEdge.test.ts`（FV-2 活账，by design，见 §四-7）。

### 3.6 零劣化裁定（对照 runbook §4.4 四条）

| 条 | 判定 |
|---|---|
| ① 集合一致 | ✔ 96 片 = runbook §二 L1 分片清单（7 组）+ ghost 过滤 1 条（已登记） |
| ② 逐片判定 | ✔ 89 green；7 red 全数归因（白名单逐条引用，无批量套用） |
| ③ 存在性对照 R-00 §2.1 | ✔ 文件数零减少（modules 51 / m8 50 / m9 32 / m10 32 / include 82 实 81）；新增（用例增长）允许并归因 |
| ④ 数字链落盘 + 可复算 | ✔ `run_l1_results.json` + `numbers.json`（§4.3 格式）+ 逐片 artifact 可打开 |

---

## 四、红/绿归因清单（7 red，全登记；0 未归因）

> 结构化版 = `attribution_notes.json`（numbers.json 的 `vs_r00.attributed_known` 同源）。每片均经**单点复跑 1 次**消歧（flake/真红）。

1. **L1-a-1** = T18.1 已登记 9F · F1（blackbox healthz exact-keys 断言陈旧；`modules_summary.md §三-F1` 三处铁证）。复跑同败。
2. **L1-a-2** = 活核环境红 ×1（bridge_errors `test_g2_kernel_unreachable_maps_502`：共享核 4096 在场 → 重锚送达活核 404；L2-a-1 §4-1 同源同项）。复跑同败。
3. **L1-a-4** = 活核环境红 ×2（http_bridge kernel_unreachable/SSE 两项；L2-a-3 §4-2 登记「2 例既有环境红」原对）。复跑同败（见 §六-5 delayed-exit 登记）。
4. **L1-a-5** = T18.1 已登记 9F · F2（timing fake 缺 `server` 属性；L2-a-4 §4-3 同项）。复跑同败。
5. **L1-a-8** = T18.1 已登记 9F · F3-F9 ×7（gn004_config ×3 + gn004_permissions ×3 + s3b_e2e ×1；F20 E3 后测试未同步）。复跑同败。
6. **L1-e-1** = 2 持续红（**登记**：`OpenCodeKernelManager.providersReadFailure.test.ts` = T-18 既有稳定红，多批在案，f21/r9 GN-004 复核；`EurekaInstanceLauncher.r8.test.ts` = f21/r17/d5「6 档 × 失败用例逐一相同 = 确凿基线」）+ 1 flake（LoggerRotation，§五）。
7. **L1-g-79** = **FV-2 活账**（有意红）：契约 `unknown→running` 边待 s0601 专项授权；2026-10-13 人类批准 F20 批4 闭合时口径 =「FV-2 保持红 = 活账」（`20261013_模块0_F20UNKNOWN栖息不达本质调查.md` §残余① / `20261013_模块8_F20批4渲染层修复批.md` L125 / f20 note L574/579）。复跑同败（by design）。

---

## 五、Flaky / 真红 / 不可判定清单

| 类别 | 项 | 证据 |
|---|---|---|
| **真红（持续）** | L1-a 12F（5 片）+ L1-e 2F + L1-g-79 2F = **16 failed** 全数复跑同败 | `flake_rerun_results.json`（7 条全持续红）+ 逐片 `.rerun.txt` |
| **Flake（1 红/3 绿）** | `LoggerRotation.test.ts`（E32/OB-17 lock injection 自愈）：首跑红（17.7s，全程并发负载下）；复跑#1 绿、复跑#2 绿、单点复核 `3 passed (3)` | `L1-e-1.rerun.full.txt`（2F 不含 LR）+ `L1-e-1.flakecheck-LoggerRotation.full.txt` |
| **Flaky 未复现（改善）** | m9 6a4 风暴（B0 1F/2S 前科）：本次 203P/0F/2S 全绿 | 主跑 + 复跑同绿（L1-c-1 两轮） |
| **不可判定** | **0**（96/96 片观测动作发生性成立；无 0-passed-无计数行情形） | `selfcheck.md` + `redproof_green.txt` G1/G2/G4/G5 |
| **器械异常** | 0 例 | 同上 |

> 附注：L1-e 首跑 3F（含 LR）vs 复跑 2F——**差分恰为 LoggerRotation**，为其 flake 定性的直接对照（红绿对照）。

---

## 六、器械与命令层校正登记（防漂移）

1. **f13 包装器 stdout 截尾**：`f13_run_suite.py` 仅打印末 25 非空行（Test Files 摘要不在内）→ 首冒烟 L1-b「undecidable（36.99s）」为**解析面**而非产品面。校正 = 经其**自带 `--out` 设施**落全量输出（原 runner **零改动**）→ L1-b 重跑 green（32.05s）。首冒烟记录被同 id 重跑替换（事实登记于此）。
2. **`--only` 合并后 totals 陈旧**（同类 L2 §六-3 前科）：修复 `run_l1.py` 合并逻辑（totals 重算于合并后全集）+ 就地重算 `run_l1_results.json`（note 已记）→ 现 totals = 96 片全集（89/7/0/0）。redproof G6 与 numbers 导出均**逐片重算**（不信任汇总字段）。
3. **flake JSON 覆写缺陷**：flake 模式初版无 merge → L1-g-79 复跑曾覆写前批记录；已补 merge（同 id 替换）+ 复跑#2 重记（23:15:29–23:24:00）。当前 flake JSON = 7 条（a×5 + e + g-79），复跑#1 原始记录被覆写之事实登记于此（其结论与复跑#2 逐项一致）。
4. **GBK 崩溃（直调包装器，非经 runner）**：直调 `f13_run_suite.py` 未设 `PYTHONIOENCODING` 时其 tail 打印可崩（中文+✓ 输出）；**经 `run_l1.py` 全链固定 `PYTHONIOENCODING=utf-8`，无此问题**（runner 内建）。目标 `--out` 文件不受影响。
5. **L1-a-4 复跑#2 墙钟 timeout**：测试面已完成 `2 failed, 57 passed in 141.45s`（`L1-a-4.rerun.txt`），进程收尾 >300s → 树杀 + 判 timeout——**W10-2 已登记 delayed-exit 指纹**（reconcile 线程 join / 非 daemon 收尾，`20261008_桥容量参数化增强.md` §4；T18.1 批4 同形态 216.31s vs 60.05s）。非产品语义、非新增缺陷；主跑（213.52s）与复跑#1（191.48s）均正常完成。
6. **rubric 级修正**：redproof G6 初版误用合并前 totals 字段、G7 正则 `^FAIL` 未容前导空格 → 已修正（逐片重算 + `^\s*FAIL`），修正后 GREEN 全过。

## 七、护栏实况（§4.16 / runbook §五，全部内建非纸面）

- **单片 300s 硬限**：每片 subprocess `timeout=300`；触发 **1 次**（L1-a-4 复跑#2 → 树杀 + 判 timeout + 停该片、其余片继续〔brief 口径〕）；0 次寻常用例超时。
- **迭代上限**：`MAX_ITER=110`；单次调用最大枚举 81 片（L1-g）——无 `while True`、无无界循环。
- **全局 deadline**：按选中片理论上界计算（全量 96 片 ≈ 29304s；L1-g 81 片 24804s）；未触发。
- **资源阈值断言**：每片前 `avail ≥ 6144MB`；实测全程最低 **9180MB**（最高 16715MB）；0 abort。
- **无窗**：全链 `creationflags=0x08000000`（pytest/vitest/collect/taskkill 全部）；无可见窗。
- **清场**：仅 1 次树杀（自有 PID 子树 `taskkill /F /T /PID`，禁按名）；收尾进程核验**零残留**（本叶）。
- **串行 + 冷却**：全程串行；L1-g 片间 4s 冷却（×80）。
- **共享面零触碰**：未启停共享核 4096 / 桥 8770 / 任何 dev 实例（只读 netstat / runtime_ports.json 观察）。
- **vitest 纪律**：一律 `run`（经 pnpm 经 Python subprocess）；`--shard` 回退在 runner 内建（未触发）。
- **触发探针**：未调 `question` / GN-004；L1 全进程内。

## 八、三段交接（rules-5 §二）

- **(1) 工程过程**：读 A-00 runbook §三 L1/§五/§六/§七 + spec §6.2/§七 + checklist §2.2 + `AGENTS.md §4.8/§4.9/§4.10/§4.16` + R-00 基线 + T18.1/f13 数字链 → 写 `run_l1.py`（L1-a 批定义照抄 T18 runner；b–f 包装 f13 runner〔含 --out 复用〕；g 逻辑复制 f13_b2〔BATCH=1 + ghost 预检〕；护栏内建）→ 冒烟（L1-b，暴露解析面缺陷 → --out 校正）→ 主执行 6 段（a→b/c/d→e→f→g）→ 红色片单点复跑消歧（×2 批）→ `redproof_l1.py` 两跑（GREEN/RED 双 0）→ `selfcheck.md` / `numbers.json` / 归因 → 本记录定稿。
- **(2) 交接状态**：**本层执行已完成，未闭合**（待 A-07 覆盖审计/白名单化与 A-08 全量复跑汇总判定）。96/96 片在案；89 green + 7 red（全部登记归因，0 未归因）+ 0 undecidable；红线（资源/无窗/写面/共享面/不调 question）全合规。**建议动作**：将 §四 7 条 + ghost + m9 改善 纳入 `channelA/known_diffs.md` 白名单（逐条引用本文件与 `attribution_notes.json`）。
- **(3) 最终结果**：产物 = 本 `summary.md` + `run_l1.py` / `redproof_l1.py` + `run_l1_results.json`（96 片） + `flake_rerun_results.json`（7 条） + `numbers.json`（§4.3 格式） + `attribution_notes.json` + `selfcheck.md` + `redproof.md`/`redproof.json`/`redproof_green.txt`/`redproof_red.txt` + 96 片运行 txt（+ collect/full/rerun 附档）+ `L1-g_precheck.txt`。核心数字：**96 片 / 89 green / 7 red-attributed / 0 undecidable**；L1-a 1191P+12F+14st（Σcollected 1203）；cherry 七片合计 3514P+3F+10S；renderer 81F/532T（80🟢/1🔴）；两跑制 RED 5/5 + GREEN 全过。

---

*文件：`test_reports/f24/channelA/L1/summary.md`｜产出：f24 A-02（2026-10-17）｜状态：已执行，待 A-07/A-08 收口*
