---
timestamp: "2026-12-15 21:00:00"
issue_id: "模块8-20261215-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useRunningDelegatedSessions.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useSubagentRunning.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/blackbox/index.ts"
affected_modules: ["模块8"]
---

# 模块8 · Cherry 渲染层 canonical 状态对齐（anyaforger-full-wiring U1a）

> 写前闸门（s0401）：工程交接锚点（`.trae/documents/`）→ 格式校验通过（命名 `YYYYMMDD_模块N_变更简述.md` + frontmatter 齐 + 四章齐）→ `ALLOWED`。
> 授权依据：`.trae/specs/s5-finalization/cherry-write-surface.md` BG-1 / BG-3 / BG-4（逐文件列名）；四锚 `anyaforger-full-wiring` spec FC4/FC7、topology §三 U1a。

## 第一章：问题分析

- **问题现象**：
  1. `useSessionStatusView.ts` 只读 `session_state_view` 1.3.0 的顶层 6 轴键，未消费 1.4.0 新增的 `axes` canonical 结构化投影（`axes` 在场时应为权威）；legacy `lifecycle='suspended'` / `'abnormal'`（`SessionLifecycle` 兼容并集）与 canonical `lifecycle` / `transport` 轴的边界未显式投影：`abnormal` 是 transport-only 词而非 lifecycle。
  2. `subagentState.ts` 的 `mapMadokaStatus('interrupted')` 一律映射 `cancelled`，registry 无 `resumable` 三态入口：`interrupted(resumable=true)`（自动续跑等待/可重开）被静默压成永久取消；`interrupted(resumable=null)`（不可判定）同样被臆测为永久。
  3. `subagentCallbacks.ts` / `useRunningDelegatedSessions.ts` / `useSubagentRunning.ts` / `terminalFacts.ts` 的治理反查与 finish 收口链路不透传 `resumable` / `terminal_resumable` 三态。
  4. `blackbox/index.ts` 存在滞后注释（ring 保留 10 份，实际 `RING_KEEP=240`），且缺少「观测词汇 ≠ canonical lifecycle 真相 / 仅观察不判死」的成文对齐声明。
- **影响范围**：Cherry renderer 会话状态徽标、委派子会话状态机/运行条/终态事实、blackbox 主进程词汇对齐与注释；不涉及 main 业务状态机（C1 写面）与模块12/模块10（U1b 写面）。
- **根因分析**：状态展示/编排词汇在 12-13～12-15 的多次修复中按旧载荷逐点补丁（顶层键 / `interrupted→cancelled` 三源同表），未按 `session_state_view` 1.4.0 / `session_lifecycle` 2.0.0 / `state_envelope` 1.0.0 的 canonical 四轴 + `terminal_resumable` 三态统一消费。

## 第二章：修复方案

- **方案描述**：
  1. `useSessionStatusView.ts`：新增 `deriveSessionStatusAxes`（`axes` 在场为权威结构化投影，缺 `axes` 兼容顶层 6 轴键，再兼容 legacy `state/terminal`；不臆造缺失轴）；读取 `run_id`/`axes.transport`；snapshot 增 `runId` / `axesSource` / `lifecycleUndecided`；legacy `suspended` 投影为 `running+suspended`，`abnormal` 永不作为 lifecycle（transport-only）；缺 lifecycle 证据/`unknown`/`unavailable` 返回 null 且显式标记 undecided（不当终态/死亡）；保留 `stale=true` 守卫。
  2. `subagentState.ts`：新增 `mapInterruptedStatus` 三态映射（true→`blocked` 自动续跑等待/可重开非终态；false→`cancelled`；null→`null` 不可判定不臆测），`mapMadokaStatus(status, resumable?)` 第 2 参显式传入时走三态、缺省保留旧三源同表兼容；`ingestMadokaStatus`/`reopenMadokaStatus` 透传 `resumable`；新增 `readCanonicalResumable`（axes→terminal_resumable→resumable）；`mapCanonicalTerminal`/`ingestCanonicalTerminal` 消费 interrupted 三态（resumable=true/null 非终态等待 `blocked`，legacy 无字段保留 `cancelled` 兼容，false→`cancelled`）。
  3. `subagentCallbacks.ts` / `useRunningDelegatedSessions.ts` / `subagentTerminal`-相邻链路：治理结果与 finish 帧透传三态；`interrupted(resumable=true)` 不落 terminal/cancelled、registry 进 `blocked` 等待并与 `resumed` 重开帧自洽；`resumable=false` 走 `cancelled`；`null/缺省` fail-closed 不臆测永久；保留 run 门 / terminalFacts 幂等与单调语义。
  4. `terminalFacts.ts`：成文「只承载永久终态事实（cancelled/failed）；可续中断与不可判定中断不写 fact」边界，行为零改动。
  5. `AgentSessionMessages.tsx`：透传 `liveness`/`suspendKind` 及新字段（`runId`/`axesSource`/`lifecycleUndecided`，additive spread 兼容模块12 未扩展 props）；保留 r13d 模型归因/分段区段不动。
  6. `blackbox/index.ts`：仅观察不判死，新增 `BLACKBOX_LEXICON_ALIGNMENT` 声明与词汇映射；修正 ring 注释 10→`RING_KEEP=240`；不改探针执行/契约行为。
- **替代方案**：直接改 main 镜像 `channels/subagentState.ts`（越界，属 C1 写面，否决）；直接扩展 `SessionLifecycle` 并集（越界，属 U1b 模块12 写面，否决）；改 `mapMadokaStatus('interrupted')` 缺省行为（破坏既有三源同表/幂等基线，否决）。
- **风险评估**：新增可选参数/字段为 additive，旧调用/旧测试路径保持原语义；`interrupted(resumable=true)→blocked` 为非终态，需确认不触发 terminal fact 压制；测试用隔离 vitest，不动活栈。

## 第三章：实现步骤

- [x] 1. 先落 4 个新测试文件 + 更新 BG-3 `useSessionStatusView.anyaforger.test.ts` 断言，跑旧实现取 RED 日志（`test_reports/anyaforger_full_wiring/cherry/U1a/red_before_green/RED_*.log`）。
- [x] 2. 改 `useSessionStatusView.ts`（`deriveSessionStatusAxes` / legacy 投影 / axes 消费 / snapshot 新字段）与 `AgentSessionMessages.tsx` 透传。
- [x] 3. 改 `subagentState.ts`（三态映射 / registry 透传 / canonical terminal 三态）、`subagentCallbacks.ts`、`useRunningDelegatedSessions.ts`、`useSubagentRunning.ts`、`terminalFacts.ts` 边界注释。
- [x] 4. 改 `blackbox/index.ts`（词汇对齐声明 + 滞后注释修正）。
- [x] 5. 跑 GREEN 目标套件 + 相邻回归（记录既有失败基线）+ tsc 相关范围，落证据。

## 第四章：预期效果

- **验证方式**：`vitest run` 目标 5 文件 GREEN；相邻 `subagentState.test.ts` / `canonicalTerminal.d6.test.ts` / `terminalFacts.*` / `subagentState/stateIdempotency.redteam.test.ts` 无新增失败；tsc 相关范围不新增错误；证据日志落 `test_reports/anyaforger_full_wiring/cherry/U1a/**`。
- **回滚方案**：`test_reports/anyaforger_full_wiring/cherry/U1a/before/` 保存改动前逐文件副本 + `before_hashes.json`；按文件还原。
- **最终结果**：
  - 红先证：`test_reports/anyaforger_full_wiring/cherry/U1a/red_before_green/RED_*.log`（旧实现 5 文件均 RED：`useSessionStatusView.canonicalAxes` 14 failed、`subagentState.canonicalAxes` 12 failed/4 passed、`subagentCallbacks.canonicalAxes` 6 failed/1 passed、`lexiconAlignment` 4 failed、`useSessionStatusView.anyaforger` 4 failed/21 passed）。
  - GREEN 目标套件（5 文件）：`logs/GREEN_*.log` 全部 rc=0（`useSessionStatusView.canonicalAxes` 14 passed、`useSessionStatusView.anyaforger` 25 passed、`subagentState.canonicalAxes` 16 passed、`subagentCallbacks.canonicalAxes` 7 passed、`lexiconAlignment` 4 passed）。
  - 相邻回归：`logs/REG_*.log` 13 文件 rc=0（`subagentState.test` / `canonicalTerminal.d6.test` / `canonicalTerminal.d6.redfirst.test` 重跑 / `stateIdempotency.redteam.test` / `terminalFacts.{r8e4,batch.r15,resumeRun}.test` / `subagentTerminal.test` / `SubagentResumedRun.test` / `SubagentCallbacks.p0cancelled.r9.test` / `Fva1B1ReconcileUnknown.test` / `SubagentIdempotency.redteam.test` / `delegationRunningIdempotency.redteam.test`）；其中 1 次因 `avail=6139.1MB < 6144MB` 触发资源门 `BLOCKED`（`REG_canonicalTerminal.d6.redfirst.test.log`），资源恢复后重跑 rc=0（`REG_canonicalTerminal.d6.redfirst.test.rerun.log`）。
  - tsc：`logs/TSC_web.log` rc=2（20 个既有错误，含 `AgentChat.tsx:926/1005` 等；**本次改动文件与新增测试 0 命中**）；`logs/TSC_node.log` rc=2（既有错误 + 并行叶 C1 测试错误；**`blackbox/index.ts` 与 `lexiconAlignment.test.ts` 0 命中**）。
  - 映射表：`test_reports/anyaforger_full_wiring/cherry/U1a/mapping.md`；改动前副本/hash `before/` + `before_hashes.json`、改动后 `after_hashes.json`、`changes.diff`。
  - 未闭合/残差：正式通道 A 适配器复跑归 V1；renderer-browser 组件套件/通道 B 活测未跑（不启 GUI/不动活栈）；legacy `SessionLifecycle` 类型本体归 U1b（模块12）清理，U1a 仅做兼容投影与边界声明；`W1-β` 等他项不属本叶。

## 第五章：实际修改与最终结果（D1 收口补充 2026-12-15）

- **实际修改**：见第四章「最终结果」（7 个 renderer 文件 + `blackbox/index.ts`；本叶未改主镜像 `channels/subagentState.ts`）。
- **V1 独立核验（FC7）**：`U1A_RENDERER_NEW` 4 files / 62 passed、`U1A_MAIN_LEXICON` 4 passed、`U1A_RENDERER_REG`（C1 HARD-1 返修后）13 files / 245 passed（`verify.md` §8/§10；`runs/adapter_evidence/cherry2/20261215_222602/**` 与 `runs/adapter_evidence/fix1/20261215_225526/**`）；`TSC_CHERRY_WEB` 20 条既有错误（改动/新增文件 0 命中，2048MB 例外审批引用 AGENTS-4.16-cherry-web-typecheck-2026-11-16）。
- **未闭合 / 残余**：renderer-browser 组件套件未跑；`out/` 未重建；通道 B = BLOCKED（资源门，`lived/BLOCKED.md`）；人类活测 V6 未发生；本档仅叶级闭合，非全局闭合。
