# 委派条状态幂等加固批 — 独立验证报告（2026-12-15）

- 角色：独立验证叶（只读生产代码；未改生产代码/既有测试；临时对抗用例已删除）
- 对象：2026-12-15「委派条状态幂等红队 → 加固批」
- 依据文档：
  - `.trae/documents/20261215_模块8_委派条状态幂等红队剧本.md`
  - `.trae/documents/20261215_模块8_委派条状态幂等加固批.md`
  - `test_reports/redteam_delegation_idempotency_20261215/{renderer,main,bridge}_REPORT.md`（含 §六/§七/§八 加固结果）
  - `.trae/documents/20261215_模块8_委派运行条运行态与UX增强.md`
  - `.trae/specs/s5-finalization/cherry-write-surface.md` BA / BB 行
- 纪律：未启停实例、未碰真实 DB、未跑 CDP 活测；未改 `public/**` / `.trae/rules/**` / `.eureka/rules/**` / `vitest.config.ts` / preload / `IpcChannel*` / `current-note.md`。仅新增本报告；临时对抗测试文件运行后已删除（不留在仓库）。

## 一、结论表

| 验证项 | 结果 | 证据摘要 |
|---|---|---|
| 渲染层红队 4 文件 | ✅ **91 passed / 0 failed**（EXIT 0） | `stateIdempotency.redteam` 29、`SubagentIdempotency.redteam` 26、`delegationRunningIdempotency.redteam` 15、`AgentChat.delegationIdempotency.redteam` 21 |
| 主进程红队 2 文件 | ✅ **48 passed / 0 failed**（EXIT 0） | `EurekaAgentService.stateIdempotency.redteam` 38、`ChildSessionCoordinator.idempotency.redteam` 10 |
| 桥红队套件 | ✅ **32 passed / 1 xfailed / 0 failed**（3.94s） | xfail 为 schema 残余，见 §三-3 |
| 关键既有回归（渲染） | ✅ **16 files / 249 tests / 0 failed** | 含 `AgentChat.test`、`f20b3authority`、`delegatedBarUX`、`delegationGeneration`、`useSubagentRunning.r7`、`SubagentResumedRun`、`terminalFacts.*`、`subagentState`、`subagentTerminal*` |
| 关键既有回归（主进程） | ✅ **15 files / 163 tests / 0 failed** | 含报告所列 14 套件 + `c13ShortCircuit`（13/13）；`c13ShortCircuit` 隔离复跑 **13/13 passed**（本次未复现计时 flaky） |
| 关键既有回归（桥） | ✅ **7 suites / 93 passed / 0 failed**；adapter F40 **PASS rc=0** | axes / failed_tolerance / 两侧 handshake / run_start_seq / fetch_busy_shape_drift / compat_reconcile；adapter 经唯一入口 `test_entry_adapter.py` |
| 红队测试未被弱化/隐藏 | ✅ 通过（无 skip/only/todo 等；断言实质） | §二 |
| RECLASSIFIED 合理性 | ✅ 合理（原 R-B07 基准用例仍保留且通过） | §三-1 |
| `delegatedBarUX` hidden 断言修改合理性 | ✅ 合理，未弱化原判据 | §三-2 |
| 桥 1 xfail 合理性 | ✅ 可接受（adapter 已拒，残留在 schema/validate_contract 侧） | §三-3 |
| 独立对抗抽查（4 新反例） | ⚠️ **4/4 发现问题（残余 GAP，非本方红队判据回归）** | §四（4 条新残余 + 建议） |
| 写面/禁写核查 | ✅ 本批窗口内授权范围；另观察到 15:02 后他线改动 | §五（含 concurrent 改动提示） |
| 是否建议进入活测 | ⚠️ **建议先由人类裁决 §四 残余（4 条均为边缘/乱序/时钟偏差面）**；红队三套与既有回归全绿，核心加固成立；未发现红队判据被弱化或隐藏。若人类接受按残余跟踪，可进活测并同时登记 §四 | — |

> 注：耗时/资源：开始时系统可用内存 ≈ 8978MB；未启停实例/核/桥；只跑本地 vitest / pytest / F40 适配器；所有 JSON 证据落在 `%TEMP%\opencode\`，不在仓库。

## 二、复跑命令与精确计数

### 2.1 渲染层红队（4 文件）

```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project renderer --reporter=json `
  --outputFile=C:/Users/jopsa/AppData/Local/Temp/opencode/verify_renderer_redteam.json `
  src/renderer/src/services/subagent/__tests__/stateIdempotency.redteam.test.ts `
  src/renderer/src/services/messageStreaming/callbacks/__tests__/SubagentIdempotency.redteam.test.ts `
  src/renderer/src/hooks/agents/__tests__/delegationRunningIdempotency.redteam.test.ts `
  src/renderer/src/pages/agents/__tests__/AgentChat.delegationIdempotency.redteam.test.tsx
```

- `numTotalTests=91 / numPassedTests=91 / numFailedTests=0 / success=true`；`EXIT_CODE = 0`
- 分文件：`stateIdempotency.redteam` 29/0 failed；`SubagentIdempotency.redteam` 26/0；`delegationRunningIdempotency.redteam` 15/0；`AgentChat.delegationIdempotency.redteam` 21/0。

### 2.2 主进程红队（2 文件）

```powershell
& "D:\miniconda3\python.exe" D:\eureka_agent\run_pnpm.py vitest run --project main --reporter=json `
  --outputFile=C:/Users/jopsa/AppData/Local/Temp/opencode/verify_main_redteam.json `
  src/main/services/agents/services/__tests__/EurekaAgentService.stateIdempotency.redteam.test.ts `
  src/main/services/agents/services/channels/__tests__/ChildSessionCoordinator.idempotency.redteam.test.ts
```

- `numTotalTests=48 / numPassedTests=48 / numFailedTests=0 / success=true`；`EXIT_CODE = 0`
- 分文件：`EurekaAgentService.stateIdempotency.redteam` 38/0；`ChildSessionCoordinator.idempotency.redteam` 10/0。

### 2.3 桥红队

```powershell
python -m pytest modules/模块0_核适配层/test_state_idempotency_redteam.py -q
```

- **32 passed, 1 xfailed, 0 failed**（3.94s）。
- xfail 用例：`test_residual_rd05_schema_validator_run_id_trailing_newline`（`@pytest.mark.xfail(strict=False, reason=...)`）。

### 2.4 关键既有回归（抽核）

**渲染（16 文件 / 249 tests）**：`AgentChat.test` 37、`AgentChat.f20b3authority` 14、`AgentChat.f20b40fva` 2、`AgentChat.delegatedBarUX` 6、`AgentChat.delegationGeneration` 5、`useSubagentRunning.r7` 22、`SubagentResumedRun` 11、`terminalFacts.r8e4` 31、`terminalFacts.resumeRun` 6、`terminalFacts.batch.r15` 5、`subagentState.test` 62、`subagentTerminal.test` 31、`subagentTerminal.f2batch.r15` 3、`subagentTerminal.flushSync` 3、`subagentTerminal.blockFirst.r17` 6、`subagentTerminal.deferBlock.r17` 5 —— **全部 passed / 0 failed**（EXIT 0）。

**主进程（15 文件 / 163 tests）**：`delegationRunResume` 14、`taskTruthKernelState` 8、`terminalFrame` 20、`ChildSessionCoordinator.test` 11、`subagentState.main` 13、`f19e2` 9、`w13HostViews` 15、`f19r4` 5、`f20b3` 16、`f20b3nest` 7、`subagentRestoredReplay` 3、`delegationBackfill` 17、`w14IdMap` 6、`f20b4m` 6、`c13ShortCircuit` 13 —— **全部 passed / 0 failed**（EXIT 0）。`c13ShortCircuit` 单独复跑亦 **13/13 passed**（EXIT 0）；主进程叶提到的 `P-3` 计时敏感 flaky 本次批跑与隔离跑均未复现。

**桥（7 suites / 93 tests）**：`test_u0_compat_state_axes_passthrough.py`、`test_u0_terminal_failed_tolerance.py`、`test_activation_handshake_bridge.py`、`modules/模块i_EurekaProkaryon/session/test_activation_handshake.py`、`test_u0_bridge_run_start_seq.py`、`test_u0_fetch_busy_shape_drift.py`、`test_u0_bridge_compat_reconcile.py` → **93 passed / 0 failed**（24.89s）。`test_u0_terminal_adapter.py` 经 `test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate off`，临时 out/evidence）→ **PASS rc=0**（counts PASS=1，total_wall=2.684s）。

## 三、红队测试未弱化 / 隐藏 核查

### 3.1 扫描结果（6 个 TS 红队文件 + 1 个 Python 红队文件）

- 6 个 TS 红队文件：`.skip` / `.only` / `todo` / `xit` / `xdescribe` 命中 **0**；`expect(true)` / `assert True` 命中 **0**；测试数与断言数：
  - `stateIdempotency.redteam`：it 29 / expect 124
  - `SubagentIdempotency.redteam`：it 26 / expect 92
  - `delegationRunningIdempotency.redteam`：it 15 / expect 69
  - `AgentChat.delegationIdempotency.redteam`：it 21 / expect 127
  - `EurekaAgentService.stateIdempotency.redteam`：it 38 / expect 196
  - `ChildSessionCoordinator.idempotency.redteam`：it 10 / expect 50
  - 抽查 `toBeTruthy()` / `toBeDefined()` 出现点均为对真实返回值/对象的断言（如 `terminalFactOf(child)`、`minimal?.rawValue`），非恒真桩。
- Python 红队文件：GAP 用例已按加固结果改写断言（B01/B02/B03/B04 adapter 转绿）；无 `pytest.mark.skip` / `skipif`；唯一 `xfail` 为 `strict=False` 的 schema 残余用例（见 §3.3）。
- 4 个 GAP 红灯在加固后均改为断言「期望（已修）行为」，未删除任何原判据；B02 夹具旧问题（把 `TerminationError` 误计 accepted）已修正，现显式校验所有非法输入抛 `TX_UNAVAILABLE` 且合法 int 保持投影。

### 3.2 RECLASSIFIED 与 hidden 断言

- **RECLASSIFIED（1 条）合理**：`AgentChat.delegationIdempotency.redteam.test.tsx:532-579`。
  - 原 R-B07 基准用例（`:534`，0→N→0→N，同组件 rerender）**原样保留并通过**：归零清 sessionStorage + 复位 summary + 新批条目清干净。
  - 仅新增发散用例 `:554`（预置 `sessionStorage=hidden` + 新挂载首帧）在原口径「旧批残留应 summary」与 RG-15「同批刷新/首挂载不得清偏好」在同一输入上直接矛盾；因存储键仅含 session、无批次标识，无法区分「旧批残留」与「同批刷新」。实现采纳 RG-15（存续语义），该新增用例改名 `【加固 RECLASSIFIED】` 并断言 hidden 保留；同 describe 内另有 `:567` 同批刷新 GAP 用例断言 hidden。**结论：未放宽任何原剧本基准判据，属合理口径收束（不是弱化）**；仅提示 `:554` 与 `:567` 现为同输入同期望的重复用例（可后续合并，非缺陷）。
- **`AgentChat.delegatedBarUX.test.tsx:472-477` hidden 断言修改合理、未弱化**：
  - 修改前（据报告）hidden 时断言 list 不存在/items=0；修改后断言 `hiddenList` 存在 + `hasAttribute('hidden')=true` + `not.toBeVisible()` + items=3。视觉隐藏仍被 `hidden` + `not.toBeVisible()` 双重钉住，同时满足 RG-16 机判锚点可采样（hidden 态条目/child 可机判）；同用例其余断言（level=hidden、count=3、restore 把手、title/aria-label、navEmits=0）均未动。**结论：不弱化原 UX 判据，属 RG-16 要求的合理最小兼容**。
- **bridge xfail 合理可接受**：`test_residual_rd05_schema_validator_run_id_trailing_newline`（`test_state_idempotency_redteam.py:1050-1057`）断言 `validate_contract.validate_payload("state", view)` 应拒绝 `run_id="rs3\n"`；当前 jsonschema Python `re.search` 接受 → xfail 成立。adapter 网关已用 `_TERMINAL_RUN_ID_RE.fullmatch`（`u0_kernel_adapter.py:4025,5004`）拒绝；schema 文本 `pattern "^rs[0-9]+$"`（`public/schema/terminal/session_state_view.schema.json:97-104`）按 ECMA-262 fullmatch 语义本身拒绝，仅 Python 校验器存在行为差异。属 schema/`validate_contract` 侧残余，需 Geass s0601；不阻塞 adapter 路径。提示：`strict=False` 未来 schema 修复后 XPASS 不会报错，可后续改 strict=True（非本轮缺陷）。

## 四、独立对抗抽查（4 个新反例；非照抄红队）

> 方式：新增临时 vitest 用例（renderer 2 + main 2），运行后已删除；JSON 证据落 `%TEMP%\opencode\verify_adv_{renderer,main}.json`。四条均以「期望正确行为」断言，结果 **4/4 failed**，证明以下残余 GAP 真实可复现（非原红队判据回归；红队三套仍全绿）。

### ADV-1（渲染，RG-17 时间投毒）：「未来 endedAt + 权威 running」把 runStart 推到 2099+，后续真实终态 fact 被判过期而不可见

- 位置：`R/pages/agents/AgentChat.tsx:873-878`、`:948-955`（`runEvidenceAt = Math.max(Date.now(), oldEndedMs + 1)`）；`R/services/subagent/terminalFacts.ts:253-271`（`noteRunStartEvidence` 持久化该 ms）、`:413-420`（`rememberTerminalFact` 以 `endedMs < knownRun` 标 superseded）。
- 最小复现（临时用例 ADV-1）：`rememberTerminalFact(c,{state:'cancelled', endedAt:'2099-01-01T00:00:00.000Z', runStartedAt:'2026-10-25T09:00:00.000Z'})` → `noteRunStartEvidence(c, Date.parse('2099...')+1, 'authority-running')` → `rememberTerminalFact(c,{state:'failed', endedAt:now})` → 实测 `terminalFactOf(c)` 为 `undefined`（期望 `'failed'`），失败输出 `expected undefined to be 'failed'`。该 `currentRunStart` 还会经 `persistRunStart` 写入 localStorage，跨 reload 残留。
- 影响：时钟偏差/被投毒的未来 `endedAt` 经权威 running 分支可将该 child 的 runStart 固定到未来，使之后真实 run 的终态 fact 一律被标过期 → 读面长期 running（反向撒谎）。
- 建议：`runEvidenceAt` 不得取自 `oldEndedMs+1` 的无界未来值——对 `oldEndedMs > now + 容差` 的未来 fact 先按异常处理（失活/忽略/限幅到 now），或 `noteRunStartEvidence`/`rememberTerminalFact` 拒绝未来 runStart 压制实时终态；补红先证（未来 endedAt + 真实终态可见）。

### ADV-2（渲染，跨 run 旧 finish 重放）：新 live-start（无新 runId 证据）后旧 run 的 finish 重放仍结算当前新 run 块

- 位置：`R/services/messageStreaming/callbacks/subagentCallbacks.ts:1156-1173`（新 live-start 仅 `noteRunStartEvidence`，未清/轮换 `currentRunId`）；`:477-489`（`isStaleFinishFrameForChild` 仅比对 `currentRunId`）；`:520`、`:551-571`（旧 runId 相等 → `newRunFinish=false`，块被改终态）。
- 最小复现（临时用例 ADV-2）：块 `task='run1'` WRITING → `finish {status:'completed', runId:'rs-old'}` → DONE（`currentRunId=rs-old`）→ 同 child 新 `live-start {task:'run2'}`（非 replay、任务不同）→ WRITING（`currentRunId` 仍 `rs-old`）→ 迟到旧 `finish {status:'cancelled', runId:'rs-old'}` → 块变 `cancelled`（期望保持 `writing`），失败输出 `expected 'cancelled' to be 'writing'`。
- 影响：跨 callback 重放/迟到旧 run finish 可把新 run 块错结算为旧 run 终态（或误杀运行中），`currentRunId` 未随新 run 边界轮换。
- 建议：真新 live-start（非 replay 且既有块终态/新 task）时清除或轮换该 child 的 `currentRunId`（例如新增 reset/epoch 原语），并让旧 runId finish 在无匹配当前 run 身份时按 stale 处理；补跨 run 重放红先证。

### ADV-3（主进程，M01/M07 旁路）：restore-running 新 run 后迟到旧 run busy 仍无条件覆写 `childCurrentRunId`

- 位置：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4863-4864`（`if (eventRunId) this.childCurrentRunId.set(childCherryId, eventRunId)` 在 `duplicateLatchedRun` / 是否 bump 判定之前，且不比较当前 running run 身份）；`:8377` terminal 帧回退取值。
- 最小复现（临时用例 ADV-3）：busy(rs1) → terminal completed(rs1) → `publishChildRunResumedForRunning(runId:'rs2')`（currentRunId=rs2）→ 迟到旧 busy(rs1) → 实测 `getChildCurrentRunId` 由 `rs2` 回退为 `rs1`（期望 `rs2`），失败输出 `expected 'rs1' to be 'rs2'`；随后无 run_id 的 terminal 事件帧将携带旧 `rs1`。
- 影响：旧 run 迟到事件污染当前 run 身份，削弱渲染层 run 边界过滤（terminal/finish 旧帧识别），M07 的 runId 透传可靠性受损。
- 建议：仅在新 run 被确认（bump/publish）时更新 `childCurrentRunId`；或对已处于 runningSeen 的 epoch/新 run 比较 `eventRunId` 与当前 running run 身份（保存 childRunningRunId）后再决定是否覆盖；陈旧旧 run 事件不改写身份。

### ADV-4（主进程，M03 覆盖缺口）：stop-confirmed/cascade 终态帧不递增 `noteChildTerminalObserved` 序号，迟到 `/state running` 探针仍可复活 resumed

- 位置：`EurekaAgentService.ts:4681-4687`（`noteChildTerminalObserved` 定义）、`:4889-4892`（仅在 relay 订阅收到 kernel terminal 事件时递增）；`:8336-8400` `emitChildTerminalFrame` 及 stop-confirmed 发射点 `:8623-8659`、cascade `:10764/10795/10863/10872` 均未递增；`:12259-12266`（restore 探针只比较该 seq）。
- 最小复现（临时用例 ADV-4）：`restoreDelegationBlocksForView` 发起延迟 `/state` 探针 → 先发 `emitChildTerminalFrame({terminal:'cancelled', cause:'stop-confirmed'})`（终态帧已到）→ 再返回 `state='running'` 探针响应 → 实测发出 1 帧 resumed（期望 0），失败输出 `expected [ {channel:'cherry_main2', …} ] to have a length of 0 but got 1`。
- 影响：M03 修复只覆盖「kernel terminal 事件经 relay 订阅」路径；在 stop-confirmed/cascade 先发终态帧而 kernel terminal 事件未（或尚未）经 relay 到达时，迟到 `/state running` 探针仍会把已终止子会话重新广播为 running（乱序复活）。
- 建议：在 `emitChildTerminalFrame`（或所有终态帧发射点，含 stop-confirmed/cascade）统一调用 `noteChildTerminalObserved(childSessionId)`；或探针校验同时比对终态帧 latch/epoch 快照，任何终态帧发射即令在途探针失效。

### 残余结论

- 以上 4 条均为**本轮加固未覆盖的边缘/乱序/时钟偏差路径**，不推翻红队三套全绿与 18+8+4 GAP 的主体修复；**未发现红队测试被弱化或隐藏**。建议主线程将 4 条登记为残余（可另起小加固批），由人类裁决是否先修再活测或带残余进活测。
- 另：各叶报告已自陈残余仍存在（未在本轮修复）：`AgentSessionInputbar.tsx:517-519` stop-all 同 child 多块未去重（不在 BA 写面）；主进程跨源 runId 回退不一致 R-M1（`R-C02` 仍锁定当前行为）；渲染层 succeeded 旧块（无 fact）在整页 reload + 同 runId resumed 重放缺终态证据；bridge `_bp2_state_view_problem` 仍未校验 `session_id`/`lease_valid` 类型（adapter 上游已拒）。

## 五、写面 / 禁写核查（mtime + 内容证据）

### 5.1 本批窗口（2026-12-15 14:00–14:56）产物

- **Cherry 生产文件（均在 BA 行逐文件白名单内，且为加固批变更档列名文件）**：
  - `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（14:46:41）
  - `src/renderer/src/services/subagent/terminalFacts.ts`（14:50:08）
  - `src/renderer/src/hooks/agents/useSubagentRunning.ts`（14:52:39）
  - `src/renderer/src/hooks/agents/useRunningDelegatedSessions.ts`（14:52:42）
  - `src/renderer/src/pages/agents/AgentChat.tsx`（14:53:25）
  - `src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts`（14:55:49）
- **Cherry 测试（授权范围内）**：
  - 红队 6 文件：主进程 2 文件 14:17:49 / 14:22:55；渲染 4 文件 14:32:43 / 14:38:29 / 14:38:34 / 14:53:51（BA/BB 行均列名；加固仅最小断言更新，见 §三）。
  - 既有 BA 测试最小兼容：`AgentChat.delegatedBarUX.test.tsx`（14:53:47，仅 hidden 断言区段）。
  - 更早 BA 波（13:29–14:04）改动的生产/测试文件（`ChildSessionCoordinator.ts`、`useDelegatedSubagentBlocks.ts`、`subagentState.ts`×2、`subagentTerminal.ts`、i18n 3 文件、以及各项测试）逐文件核对均落在 BA 行清单内。
- **模块0 桥（人类批准「cherry 写面 + 模块0 桥」+ 加固批授权；非 BA 行但书面授权明确）**：
  - `modules/模块0_核适配层/u0_kernel_adapter.py`（14:45:13，B01–B04 加固）
  - `modules/模块0_核适配层/test_state_idempotency_redteam.py`（14:45:44，红队测试最小夹具/新增 xfail）
  - W1a 早波（14:06）：`u0_http_bridge.py`、`modules/模块i_EurekaProkaryon/session/activation.py`（版本 pin 1.3.0）、`test_u0_compat_state_axes_passthrough.py`、两侧 handshake 测试（均见 UX 变更档 §5.1 登记）
- **变更档/规范化文档**：`.trae/documents/20261215_模块8_委派运行条运行态与UX增强.md`（14:07）、`..._委派条状态幂等红队剧本.md`（14:10）、`..._委派条状态幂等加固批.md`（14:42）、`.trae/specs/s5-finalization/cherry-write-surface.md`（14:10，BA/BB 行登记）、三份红队报告与本报。`.trae/documents/20261215_模块0_锚点系统全链路修复总控.md`（14:55）为本批之外文档，未作生产改动。

### 5.2 禁写 / 受保护面核查

- `public/**`：本日仅 3 个文件修改，时间 14:04:43–14:05:29：`public/schema/terminal/session_state_view.schema.json`（1.3.0）、`public/schema/terminal/CHANGELOG.md`、`public/schema/CHANGELOG.md` —— 与已登记的 Geass s0601 1.3.0（人类 2026-12-15 裁决批准）一致；本加固批未再改 `public/**`。
- `.trae/rules/**`：2026-12-15 12:00 后修改 **0** 文件。
- `.eureka/**`：仅 `.eureka/.anchors/state/2026-12-15_委派运行条运行态与UX增强.json`（14:08:31，Homura 状态锚点）与运行时 DB WAL/SHM 文件；`.eureka/rules/**`/`.eureka/skills/**` 未动。
- `cherry-studio-v1.9/vitest.config.ts`、`src/preload/**`、`packages/shared/IpcChannel*`：2026-12-15 12:00 后修改 **0** 文件。
- `current-note.md`：mtime 2026-12-14 22:38:23（未动）；根 `AGENTS.md`：2026-12-10（未动）。
- 本轮临时对抗测试文件已删除（`Test-Path` 均 False）；仓库无记录留痕。

### 5.3 并行线改动提示（非本加固批）

在验证期间观察到 15:02–15:08 另有文件被修改：`R/pages/agents/components/SpawnInstanceButton.tsx`、其测试与截图、`src/main/config.ts`、`src/main/services/EurekaInstanceLauncher.ts` 及其测试（时间晚于本加固批 14:55 收束）。这些不在本批写面/本报告对象内，疑似并行工作线（f21e4 / 实例启动器）改动；**请主线程确认归属，勿归因于本加固批**。

## 六、证据落点

- 红队复跑 JSON：`%TEMP%\opencode\verify_{renderer_redteam,main_redteam,renderer_reg,main_reg,c13_iso}.json`、`verify_bridge_redteam.xml`、`verify_bridge_reg.xml`、`verify_terminal_adapter_evidence\`。
- 临时对抗 JSON：`%TEMP%\opencode\verify_adv_{renderer,main}.json`（临时测试文件已清理）。
- 本报告：`test_reports/redteam_delegation_idempotency_20261215/verify_hardening_REPORT.md`。

## 七、最终建议

1. **红队三套 + 关键回归全绿**、测试未被弱化/隐藏、RECLASSIFIED/xfail 合理、写面本批在授权范围：主体加固 **成立**。
2. **先裁决 4 条新残余**（§四 ADV-1..4，建议优先 ADV-2/ADV-3 的 run 身份轮换、ADV-4 的 M03 统一计数；ADV-1 未来时间投毒限幅）：可由人类决定「先修再活测」或「带残余进活测 + 独立跟踪」；若带残余，建议在活测清单中加列：跨 run 旧帧重放、stop-confirmed 后 restore 乱序、未来 endedAt/时钟偏差三项。
3. 已知残余（Inputbar 去重、R-M1、bridge `_bp2_state_view_problem`、factless succeeded reload）维持登记，不阻塞本批核心结论。
