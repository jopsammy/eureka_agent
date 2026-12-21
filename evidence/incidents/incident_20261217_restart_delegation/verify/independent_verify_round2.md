# 第二轮修复独立复核报告（2026-12-17 事故 · C1 裁决 + 问题 2/3/4/5 收口）

- 复核角色：第二轮修复独立复核叶（不同主体；未改任何生产源码/测试，未重启/终止任何进程，未写 current-note，未调 Homura，未 git commit）
- 复核时间：2026-12-17 23:04–23:12（独立执行）
- 复核对象：
  - 人类裁决 2026-12-17「改 Cherry C1（推荐）」：canonical `interrupted`（含 `terminal_resumable=true/false/null`）一律不得映射为 running/等待自动续跑；`resumable=true` 呈现「已中断·可续」非运行态；内核 W2 语义不变（不自动续跑）
  - 上轮复核问题 2（桥 24h 豁免）、问题 3（内核 tail fail-closed catch_up/空投影）、问题 4（tail_fresh+prelude）、问题 5（restored running 无 fact 不重开 replay 块）
  - 三叶实现报告：`verify/c1_main_impl_report.md`、`verify/c1_renderer_impl_report.md`、`verify/bridge_kernel_round2_report.md`
- 独立重跑日志：`verify/_round2_py.log`、`verify/_round2_py_w2.log`、`verify/_round2_main_vitest.log`、`verify/_round2_main_vitest.json`、`verify/_round2_renderer_vitest.log`

---

## 0. 复核结论（含 2026-12-17 23:12–23:14 R1 回修后补验，最新）

**最终判定：PASS**（针对 R1 回修及前序 F1/F2/F3 收口的代码/测试/构建层独立复核；回归已消除，指定复跑与相邻回归全绿。运行时端到端闭合仍待重启 + MDLT/活测 → 该层面为 UNDECIDABLE/残余，见 §6/§9。）

- R1 回修已核对：`settleRestoredInterruptedBlocks`（`subagentCallbacks.ts:753-774`）在 `nextStatus===CANCELLED` 时允许改写 `UNKNOWN/SUCCESS/ERROR`（legacy 污染态），其它真实终态（DONE/FAILED/CANCELLED）仍 `continue` 不降级；`subagentCallbacks.canonicalAxes.test.ts` 独立重跑 **7 passed**，先前失败用例（UNKNOWN×false→CANCELLED）已转绿。
- 本轮独立重跑 8 个 renderer 文件合计 **75 passed / 0 failed**（指定 5 文件 47 passed：canonicalAxes 7 + 4 个 restored 相关 27；相邻回归 3 文件 41 passed：useSubagentRunning.r7 24 + delegationRunningIdempotency 15 + Fva1B1ReconcileUnknown 2），`EXIT_CODE=0`（`verify/_round2c_renderer_vitest.json`）。
- `out/` 再次重建：main mtime 23:12:41（27,246,209 bytes）、renderer `useAgentClient-cTtf8dmR.js` mtime 23:12:57（12,512,642 bytes），均晚于最新源码 23:12:24；`build_out.log` `built in 16.42s` / `EXIT_CODE = 0 elapsed=25.05s`；新标记均命中。窗口内仅 `subagentCallbacks.ts` 改动；`public/.trae/rules/.eureka/current-note` 未动；变更档仍未同步（残余）。
- 历史记录：§7 为第一轮 round2（F1/F2/F3 → FAIL）；§8 为 23:10 回修后补验（R1 回归 → FAIL）；§9 为本轮 R1 修复复验（最终 PASS）。残余（运行时重启/活测待执行、AgentChat/delegationAbort 单参 `mapMadokaStatus`、变更档同步等）保留，不阻塞本次代码层 PASS。

> 以下 §1–§7 为回修前记录原文，保留溯源；最终结论以本节与 §9 为准。

---

## 1. 独立重跑证据（原始数字）

### 1.1 Python（任务指定命令，逐字）

```
D:\miniconda3\python.exe -m pytest "modules/模块i_EurekaProkaryon/session/test_redteam_20261217_tail_snapshot.py" "modules/模块0_核适配层/test_bridge_tail_replay_filter_20261217.py" "modules/模块0_核适配层/test_bridge_global_sse_tail.py" -q
```

结果：**29 passed in 28.03s**，`EXIT_CODE=0`（日志 `verify/_round2_py.log`）。

补充（验证内核 W2 冻结语义未受影响，任务外自加）：

```
D:\miniconda3\python.exe -m pytest "modules/模块i_EurekaProkaryon/session/test_kernel_read_death_p0.py" -q
```

结果：**12 passed in 0.73s**，`EXIT_CODE=0`（含 `test_w8_4_stale_busy_heals_interrupted_without_resume_or_new_run`，日志 `verify/_round2_py_w2.log`）。

### 1.2 Cherry main vitest（任务指定 4 文件）

经 `D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project main ...`（cwd 由脚本固定 cherry-studio-v1.9）：

| 文件 | 结果 |
|---|---|
| `EurekaAgentService.c1InterruptedRuling.test.ts` | 9 passed |
| `EurekaAgentService.canonicalAxes.test.ts` | 24 passed |
| `ChildSessionCoordinator.attachBusy.test.ts` | 2 passed |
| `ChildSessionCoordinator.test.ts` | 11 passed |

合计：**4 files / 46 passed / 0 failed**，`success=true`，命令 `EXIT_CODE=0`（`verify/_round2_main_vitest.json` / `.log`）。

### 1.3 Cherry renderer vitest（任务指定 4 文件）

| 文件 | 结果 |
|---|---|
| `SubagentRestoredRunningNoReopen.test.ts` | 1 passed |
| `SubagentRestoredReplayMark.test.ts` | 4 passed |
| `SubagentRestoredReplay.test.ts` | 10 passed |
| `useSubagentRunning.r7.test.tsx` | 24 passed |

合计：**4 files / 39 passed / 0 failed**，`EXIT_CODE=0`（`verify/_round2_renderer_vitest.log`）。

### 1.4 变更面核对（mtime 窗口 22:55–23:10）

- 本轮实现文件：`EurekaAgentService.ts`(22:59:50)、`ChildSessionCoordinator.ts`(22:59:36)、新/改测试、`subagentCallbacks.ts`(23:02:01)、`useRunningDelegatedSessions.ts`(23:00:54)、`useSubagentRunning.ts`(23:02:01)、`router.py`(22:58:39)、`u0_http_bridge.py`(22:59:31)、3 个 Python 测试。
- 同窗口另有 `SessionService.ts`(22:56:17，属并行工作线「会话列表分页修复」，不在本轮复核归属)。
- **未触碰**：`public/**`、`.trae/rules/**`、`.trae/specs/**`、`current-note.md`（mtime 20:57:04）、`.eureka/.anchors/**`（`.eureka` 下仅运行中产生的 `sessions.index.db*`、`mode_switch.jsonl` 运行时文件）。
- 冻结测试未改：`ChildSessionCoordinator.test.ts`(mtime 11-18)、`SubagentRestoredReplay.test.ts`(10-23)、`test_kernel_read_death_p0.py`(12-15)；`canonicalAxes.test.ts` 仅按人类裁决更新了 5 处冲突期望（见 §2.1）。
- 变更档 `.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md` mtime 22:48:50，**未同步第二轮**（最终结果段仍写「设计分叉未改/待裁决、问题 2/4/5 待后续」），属文档 closeout 残留（低，见 F7）。

---

## 2. C1 裁决逐环审阅

### 2.1 已核对满足的部分

| 环节 | 代码/测试证据 | 结论 |
|---|---|---|
| main task truth | `EurekaAgentService.ts:7712-7752` `interruptedSettlement`：canonical `true→status:'interrupted'` + `terminal_resumable/resumable:true`（decision 含「已中断·可续（非运行态，需显式 resume；内核不自动续跑）」）；`false→status:'interrupted'` + false（永久不可续）；`null→status:'unknown'` + `terminal_resumable/resumable:null`；legacy 无 canonicalSignal 保持 `interrupted` 非运行且不臆造字段 | PASS（非 running） |
| `getGovernanceChildStatus` 透传 | `queryGovernanceChildStatusChain` → `settleTaskChildFromKernelTruth` (`if(kernelStateSettled) return`) → 原对象返回；`sessionStreamIpc.ts:642` 直接返回；`writeGateChildNegative` 仅对 `ok===false` 的无证据失败入负缓存（`EurekaAgentService.ts:6080-6084`），新增附加字段原样透传。新测试 `c1InterruptedRuling.test.ts:158-223` 经 `getGovernanceChildStatus` 直接断言双字段 | PASS |
| watchdog / reconcile | `reconcileTurnState` (`3189-3214`) `interrupted-resumable/unknown/permanent` 三态仍返回；watchdog (`2761-2789`) 对 true/null 改 `settleReject`（不 abort、不等待、不 fail-close abort），false 原 reject；null 也 reject（测试 `canonicalAxes.test.ts:486/559`） | PASS（行为非 running）；文案残留见 F5 |
| subscribeTurn 事件路径 | `3003-3036`：显式 canonical 三态在场时 true/null/false 一律 `settleReject`，不 abort、不成功结算；legacy 保留旧 reject | PASS |
| 协调器 live 终态 | `classifySubagentTurnTerminal` (`4796-4833`)：`interrupted` 显式 true/null → `{kind:'interrupted'}`，false → `settle cancelled`，legacy 无字段返回 null 走旧 failed；`ChildSessionCoordinator.ts:493-496` 将 interrupted 迁到 `unknown`（非运行、不冒充三终态），`settleInterrupted` (`398-404`) 同投影 | PASS |
| 协调器 attach busy | `ChildSessionCoordinator.ts:250-283`：活跃但无订阅返回 typed `EUREKA_CHILD_SESSION_BUSY`，不再 `beginRun→opening`；`attachBusy` 2 tests pass | PASS（上轮问题之外，回归通过） |
| renderer 映射表 | `subagentState.ts` `mapInterruptedStatus` (`328-334`)：true→blocked、false→cancelled、null→null（不臆测、不改冻结表）；`mapMadokaStatus` 显式传 resumable 走三态、单参保持 legacy cancelled；`blocked` 投影 `isRunning=false`（`deriveProjections` 118/186） | PASS（映射非 running；`blocked` 属非终态等待） |
| renderer restored/hooks 消费 | `subagentCallbacks.ts:808-849`（status=interrupted 三态消费：true→blocked+未终态块 UNKNOWN、false→CANCELLED、null→非运行停靠 UNKNOWN）；`1461-1500/1627-1638` restored 新建块按三态落盘；`useSubagentRunning.ts:266-267` 权威 blocked 不被 replay UNKNOWN 冲掉；`useRunningDelegatedSessions.ts:187-214` 权威反查三态 | true/false 对 task truth 可达成；**null 见 F1/F2** |
| restored running 无 fact 门（问题 5） | `subagentCallbacks.ts:850-896`：无 fact 且 `freshRun!==true` 且 `evidence===null` 时直接拒绝，不再 `reopenChildBlocksAsRunning`/不再驱动 running；`SubagentRestoredRunningNoReopen.test.ts` 1 pass；`SubagentRestoredReplayMark.test.ts` 既有标记保留测试仍 pass | PASS（既有块早退路径）；新建块路径残留见 F3 |
| 内核 W2 | `router.py` 仅新增 catch_up 健康位/durable 探针/snapshot 判定；W2 `heal_stale_busy_sessions` 仍写 `interrupted(resumable=True)` 且不 adopt/不续跑；`test_kernel_read_death_p0.py`（mtime 12-15 未改）12 passed（含 w8_4） | PASS（未改 W2 语义/冻结测试） |
| 非 C1 冻结测试未被误伤 | 指定 main/renderer/Python 套件全绿；`canonicalAxes.test.ts` 改动集中在裁决推翻的 5 条（L394/L441 协调器、L486/L559 watchdog、L813 task truth、L906 subscribeTurn），保留非运行/不 abort/不误判成功等强断言；lease fencing 测试（`L685-767`）保持原语义且绿 | PASS |

### 2.2 未闭环的 C1 缺口（本次判 FAIL 的直接依据）

#### F1（高）C1 null 腿在 T-03 不收口 → coordinator 仍停留 running

- 位置：`EurekaAgentService.ts:7747-7751`（canonical `interrupted(resumable=null)` 返回 `status:'unknown'` + 双字段 null）与 `EurekaAgentService.ts:5634-5643`（T-03 仅判 `if (result.status === 'interrupted')`，其余落 `mapMadokaStatus(result.status)`）。
- 机制：`startChildStreamBridge` 先 `void attach()`（新 run → running）；T-03 反查得到 `status:'unknown', terminal_resumable:null, resumable:null`：
  - `result.status === 'interrupted'` 为 **false**；
  - `mapMadokaStatus('unknown')` 为 **null** → `.then` 直接返回，**不调用 `settleInterrupted`**；
  - coordinator 停留在 `running` 且订阅保持。
- 对照实现报告声称「T-03：`resumable===true/null` → `childSessionCoordinator.settleInterrupted(...)`」——该 null 分支实际不可达；`c1InterruptedRuling.test.ts` 的 T-03 两个用例只覆盖 true/false（L346/L368），无 null 用例。
- 影响：重启后对 `interrupted(resumable=null)` 子会话（legacy/未回填 canonical 的 interrupted）在 T-03 快速收口窗内（无 live terminal 事件）主进程协调器仍判 running，与裁决「含 null 一律不得映射为 running」的全链路要求相悖。
- 建议：T-03 对 `status==='unknown'` 且 `governanceStatusResumableOf(result)===null`（字段显式在场，与「字段缺失 legacy」区分）走 `settleInterrupted`；并补 T-03 null 用例。

#### F2（中）renderer hooks 的 null 停靠分支以 `status==='interrupted'` 为键，生产不可达；stale running 不被停靠

- 位置：`useRunningDelegatedSessions.ts:187-199`（`if (result.status === 'interrupted' && resumable === null)` 才 `driveTo('blocked')`），而 main task truth 对 null 实际返回 `status:'unknown'`（F1 同源）。
- 机制：`mapMadokaStatus('unknown', null)` 返回 null；`ingestMadokaStatus(childId,'unknown',undefined,null)` 因 `mapMadokaStatus` 无该 token 直接 return（`renderer/subagentState.ts:972-981`）。若该 child 已处运行投影（如 stale WRITING 经块回灌/`reconcileRestoredTerminal` 曾写回 running），权威 null 结果不会将其停下。
- 补充：`reconcileRestoredTerminal` (`subagentCallbacks.ts:1130-1136`) 对 `status==='interrupted' && resumable null/undefined` 直接 return；对 main 的 `status:'unknown'` 也落 `settle=null` 直接 return——在 restored 新建块初始 UNKNOWN/registry unknown 场景下结果仍非运行（故事故主场景不复发），但「hooks 全链路不呈现 running」对 null + 已运行投影不成立。
- 建议：增加 `status==='unknown' && readCanonicalResumable(result)===null` 的非运行停靠分支（或让 main 在 null 时保持 `status:'interrupted'` 以对齐 renderer 现有三态消费面），补对应 hook/restored 用例。

---

## 3. 问题 2/3/4/5 收口审阅

### 3.1 问题 2（桥 24h 豁免）——主体收口，残留低风险边界

- `u0_http_bridge.py:6327-6357`：`_TAIL_REPLAY_MAX_AGE_MS` 与 `age > 24h → False` 分支已删除；`_is_old_replayed_raw` 仅保留 `tail_fresh && raw dict && appended_at_ms int` 时 `age > 5000ms` 丢弃（无上限豁免）。新增 48h 用例 + `connected_at_ms` 注入用例红先证/绿。
- `connected_at_ms`：仅构造函数显式参数，缺省 `int(time.time()*1000)`；生产调用链（`connect_event_stream` 6607-6615）未传入、无 env/旁路后门；仅测试使用。**接受**。
- 测试夹具改动核对：`test_bridge_global_sse_tail.py` mtime 22:59:38；固定 `1_700_000_000_000` 已全部移除（`Select-String` 0 命中），`_HistoryPort._clock_ms`(L53)、`_raw_row`(L513)、`_row`(L704/L1174)、L954/L1214 均改为 `int(time.time()*1000)`；其余断言未见放宽；生产代码无测试专用放行开关。**夹具改动只影响测试**。
- 残留（低）：`appended_at_ms` 缺失/非 int 仍返回 False（fail-open，旧核/形状漂移兼容，报告已登记）；同机时钟偏差 >5s 可误丢 live 帧或漏丢历史帧（无时钟同步机制）。

### 3.2 问题 3（内核 tail fail-closed catch_up/空投影）——方向正确，覆盖主体，边界残留

- `router.py:710-712, 2862-2871` 新增 `_readmodel_catchup_failed` / `_readmodel_last_catchup_error`（异常置位、成功清零）；`2923-2943` 新增只读 durable 探针（`SELECT 1 FROM event WHERE type='session.created' LIMIT 1`，返回 True/False/None，失败 None）；`4038-4111` snapshot 在「`rm_rows==[]` 且内存 `_meta` 空」时依次：catch_up_failed→`EUREKA_NOT_READY`；rounds==0→`EUREKA_NOT_READY`；`_durable_has_session_evidence() is not False`→`EUREKA_NOT_READY`。仅 durable 确证无 `session.created`（False）返回 `{}`。新测试 3 条通过（含真正零会话用例）。
- fail-closed 方向符合要求；未改 W2 冻结语义；`_durable_has_session_evidence` 只读不写。
- 边界残留（低，F4）：
  1. fail-closed 判定仅在 `rm_rows == []` 分支生效；若 readmodel 已有旧投影（非空）但本次 `catch_up` 失败（flag=True），snapshot 不 fail-closed，返回不完整快照（未投影会话在调用方 floor=-1 下仍可能从 0 回放，依赖桥 B1 启发式兜底）。
  2. 「真正零会话」只在 readmodel 可用且账本库存在并可被只读打开（`_ensure_readmodel` 成功、catch_up rounds≥1、`_durable_has_session_evidence()===False`）时放行；全新系统尚无账本库 / readmodel 被关闭 / 账本只读打开失败时，tail=1 均 503 `EUREKA_NOT_READY`（fail-closed，可能属可接受权衡，但属新增行为需知悉）。

### 3.3 问题 4（tail_fresh + prelude）——收口

- `u0_http_bridge.py:12082-12094`：remembered 锚点 HTTP 400 回落 tail 分支显式 `auto_resume_cursors=[]` + `resume_anchor_meta=None`；`6390-6401`：`aiter()` prelude 消费路径新增 `_is_old_replayed_raw` 过滤（仅 `_tail_fresh` 生效，兜底）。
- 测试：`test_tail_fresh_prelude_does_not_inject_history`（单元）+ `test_bridge_remembered_anchor_400_fallback_tail_clears_prelude`（集成，断言 `prelude_calls==[]` 且不注入）均通过（在 29 passed 内）；`test_reconnect_prelude_is_not_filtered_as_replay` 确认非 tail_fresh 的 Last-Event-ID/prelude 不被误滤。无回归。
- 残留（低）：同问题 2 的 `appended_at_ms` 缺失 fail-open；集成用例用 monkeypatch `_global_resume_prelude` 断言不调用，真实 prelude 数据路径仍由既有 prelude 测试覆盖（已通过）。

### 3.4 问题 5（restored running 无 fact 不重开 replay 块）——既有块路径收口；新建块残留（F3）

- `subagentCallbacks.ts:850-896`：`status==='running'` 且 `fact` 为空、`evidence===null`、`freshRun!==true` → 直接拒绝（早退，不 `reopenChildBlocksAsRunning`、不 `reopenMadokaStatus/ingestMadokaStatus('running')`）；两处早退调用传入 `{resumable, freshRun:isResumed}`（1408/1429）；既有 fact 门保留。`SubagentRestoredRunningNoReopen.test.ts`（DONE 块 + succeeded registry × restored running 无 fact）通过；`SubagentRestoredReplayMark.test.ts` 既有「restored 消费保留 eurekaRestored」用例仍通过；`useSubagentRunning.ts:267` 防 blocked 被 replay UNKNOWN 冲刷，`useSubagentRunning.r7` G-B4 用例通过。
- **F3（中）** 新建块路径未覆盖 + main 恢复帧不送 interrupted：
  - `subagentCallbacks.ts:1455-1476` `stamped` 仅认 `'running'|'succeeded'|'failed'`，restored 新建块若帧带 `status:'running'`（非 `status:'interrupted'`）仍落 `WRITING` + decision「历史重放仍在运行，已恢复运行态」+ registry 运行投影；`reconcileRestoredTerminal` 对 `interrupted(resumable=true)` 只 `ingestInterruptedWaiting`（registry→blocked）后 return（1114-1129），**不降级已 WRITING 的块**；对 null/unknown 直接 return（1130-1136/1148）；其 `coverable` 仅含 `UNKNOWN/SUCCESS/ERROR`（1164-1166），不含 `WRITING`。
  - main 侧 `resolveRestoreFrameStatus`（`EurekaAgentService.ts:12770-12805`）返回类型仅 `'running'|'succeeded'|'failed'|null`，绝不发 `status:'interrupted'`（来源：busy mirror / `settleFromParentTaskPart`；后者对父 task part `pending/running` 或出生宽限窗返回 running，见 7576-7632）。因此 renderer 新增的 restored-interrupted 帧消费分支（`subagentCallbacks.ts:808-849/1461-1500/1627-1638`）在生产 restore 帧上**不可达**（仅测试/未来主进程改动能触发）；被 W2 自愈为 interrupted 的子会话若父 task part 仍为 running（重启中断父回合的常见形态），restore 帧可带 `status:'running'`。
  - 结果：该场景下新块 `SubagentBlock.tsx` 按 `block.status==='writing'` 渲染「委派中」且 `data-subagent-running="true"`（视觉/锚点仍呈运行中），registry 虽可被权威拉回 blocked（true）或保持/取消（false/null 视覆盖条件），块面呈现未满足 C1「不呈现 running / 已中断·可续非运行态」。
- 说明：renderer 叶报告已把新建块路径列为残余 #2，但主进程叶未把 `resolveRestoreFrameStatus` 扩为可送 interrupted/terminal_resumable，两侧未真正对接；属链级缺口而非单叶违约。

---

## 4. 其余发现（按严重度）

- **F5（低，文案/注释残留）**：
  - `EurekaAgentService.ts:3202-3203`：`reconcileTurnState` 对 `interrupted(resumable=true)` 的 `detail.failedMessage` 仍写「等待自动续跑」；watchdog 新分支不使用该字段（改用自身 reject 文案），但直接调用 reconcile 的消费者会看到与裁决相悖的文案。
  - `EurekaAgentService.ts:2588-2635` `waitThroughUnknown` 的 `interruptedState` 分支（含「等待自动续跑」）已无调用方传参（dead branch，冻结 lease 测试走 `reclaimed` 不经该字段）；`2808-2809/6530-6534` 注释仍写「核 v2 回收…自动续跑」。
  - `subagentCallbacks.ts:1486` restored 新建块 `resumable=true` 的 decision 文案为「已中断·可续（非运行，等待续跑）」（含「等待续跑」，建议改「需显式 resume」以对齐裁决/主进程文案）；`1124` 日志仍写 `waiting auto-resume`；`subagentState.ts` 多处注释仍写「自动续跑等待」（行为 blocked 非运行，未改冻结表）。
  - `ChildSessionCoordinator.ts:43/495` 注释与 `subagentCallbacks.ts:208/543/806` 注释仅描述「不得等待自动续跑」，无行为影响。
- **F6（低）** `getGovernanceChildStatus` 的 governance 直通路径（`queryGovernanceChildStatusChain:6144-6157`）若 bridge 治理响应带 `status:'interrupted'` 且 kernel `/state` 返回 null（不可达/idle），构造 `governanceResult` 时只保留 `ok/status/decision`，丢失 bridge 可能带的 `terminal_resumable/resumable`；renderer 侧将按 legacy 单参映射 cancelled（非 running，但丢失三态信息）。不属于本次运行态事故主路径。
- **F7（低，文档 closeout）** 变更档 `20261217_模块0_重启后委派运行态异常精准修复.md` 未更新第二轮（mtime 22:48:50 早于本轮实现 22:58–23:02；最终结果/残余段仍称设计分叉未改、问题 2/4/5 待后续），需主线程按 rules-6/rules-5 补记并更新 `status/related_files`（本轮已含 C1 与 2/3/4/5 修复项）。
- 已确认合理且无后门：`ChildSessionCoordinator.attach` busy 守卫（返回 typed BUSY，不改既有状态；唯一调用方 `void` 忽略）；`skippedRoot` 为 additive；`preserveReplayMark` 仅在 restored 权威消费传入；`useSubagentRunning`/`useRunningDelegatedSessions` replay 块不作为新 run 证据；`canonicalAxes.test.ts` 的 5 处更新全部紧贴裁决并注明「人类 2026-12-17 裁决改 Cherry C1」。

---

## 5. `out/` 新产物核对

- `cherry-studio-v1.9/out/main/index.js`：27,246,181 bytes，mtime **2026-12-17 23:02:52**
  - 含新标记：`settleInterrupted` ×2、`terminal_resumable` ×12、`Eureka 回合已中断·可续` ×2、`已中断·可续（interrupted` ×1、`resumable=null；可续性不可判定` ×2（`interrupted(resumable=true) -> non-running reject` 属模板字符串拼接未整串命中，不影响判断）。
- `cherry-studio-v1.9/out/renderer/assets/useAgentClient-YfuIltAm.js`：12,505,019 bytes，mtime **2026-12-17 23:03:02**
  - 含新标记：`freshRun` ×3、`no terminal fact and no fresh-run evidence` ×1、`权威状态戳：已中断·可续（非运行）` ×1、`已中断·可续` ×3、`parkInterrupted` ×2、`eurekaRestored` ×3。
- 源码最新 mtime 为 23:02:01（`subagentCallbacks.ts`/`useSubagentRunning.ts`），**out 产物 mtime 均晚于源码**；`build_out.log` 尾部 `built in 10.13s` / `EXIT_CODE = 0 elapsed=16.09s`（与交付摘要一致）。
- 旁注：本轮 out 同时包含 22:56:17 并行工作线 `SessionService.ts` 的改动，非本事故修复独占（与上轮同类情况一致）。

---

## 6. 残余风险 / 未闭合（交付主线程/人类）

1. **运行时生效与活测未执行**：内核/桥/Cherry 均未重启（按约束）；`out/` 只在磁盘重建。设计裁决已改（C1），但未实证：重启后冷启动是否不再重放 20 会话 / 18 假 `subagent-start`、broken 子会话是否不再显示 running / 停止按钮常驻是否消除，需重启 + MDLT/活测确认 → 该层面当前 UNDECIDABLE。
2. **C1 null 腿未闭环（F1/F2）**：`interrupted(resumable=null)` 在 T-03 与 renderer hooks 存在实际运行投影残留路径；建议补齐后再判 PASS。
3. **restored 新建块 status=running → WRITING 呈现（F3）**：主恢复帧不送 interrupted 且 renderer 新建块/`coverable` 不覆盖 WRITING；若父 task part 仍 running（重启后常见），首开视图新块可短暂/持续呈「委派中」，直到其他路径改写块状态。
4. **桥过滤启发式边界**（问题 2/4 残留）：`appended_at_ms` 缺失/非 int 放行；同机 5s 时钟偏差可能误丢 live 或漏丢历史；未能以显式回放标记/游标替代（上轮建议，本轮以测试注入时钟方案落地）。
5. **router fail-closed 边界**（F4）：catch_up 失败但 readmodel 非空时不 fail-closed；无账本/readmodel 关闭的全新零会话系统 tail=1 会被 fail-closed 拒（503），需确认是否接受该启动行为。
6. **上轮问题 1（丢弃帧不推进 anchor）**：本轮 report 称「属上一轮已修」——已核对 `u0_http_bridge.py:6402-6411` 先判 `_is_old_replayed_raw` 再 `_accept_raw`，且 prelude 路径同样先判；该条已实质收口（此前报告残留为问题 1，本轮已顺带修复）。注：`_is_old_replayed_raw` 判定用于 prelude 时同样不会推进 anchor。
7. **上轮其余遗留**：`delegationAbort.ts` 对 `status:'interrupted'` 仍单参 `mapMadokaStatus` → cancelled（非 running，报告已登记）；块级「已中断·可续」专属视觉未加（沿用 UNKNOWN + decision，`SubagentBlock` 第三态文案为「历史重放·未判定」）；`mapInterruptedStatus(null)` 冻结单测保留（消费面另行停靠）。
8. **现场症状证据缺口未变**：首条原始指令召回异常缺 GetHistory 首帧原文；停止按钮常驻缺 renderer runIntent/hasActiveAssistant 运行时快照（未由本轮改动直接覆盖/证实）。

---

## 7. 复核清单

- [x] 独立重跑任务指定 Python 测试：29 passed（28.03s）；补跑 W2 冻结套件：12 passed（0.73s）
- [x] 独立重跑任务指定 main vitest：4 files / 46 passed / 0 failed
- [x] 独立重跑任务指定 renderer vitest：4 files / 39 passed / 0 failed
- [x] C1 全链路源码审阅（main task truth / 透传 / 协调器 / watchdog / subscribeTurn / T-03 / renderer 映射/hooks/restored / W2 冻结）
- [x] 问题 2/3/4/5 收口核对（含桥测试夹具仅改测试、无生产回放宽免后门确认）
- [x] `out/` 新标记与 mtime、构建日志 rc=0 核对
- [x] 未改任何生产源码/测试、未重启进程、未写 current-note、未调 Homura、未触碰 public/rules
- [ ] C1 null 腿闭环（F1/F2）——**未满足**
- [ ] restored 新建块 WRITING 呈现缺口（F3）——**未满足/残余**
- [ ] 运行时重启 + MDLT 活测（F1/F3 + 事故端到端复验）——未执行，当前 UNDECIDABLE

---

## 8. 回修后补验（2026-12-17 23:10–23:13，最终结论区）

> 角色/边界同上：独立复核叶，只读，不改源码/测试，不重启进程，未写 current-note，未调 Homura。

### 8.1 回修内容核对（源码阅读）

| 项 | 回修位置与核对结果 |
|---|---|
| F1/F2 main task truth | `EurekaAgentService.ts:7747-7751`：canonical `interrupted(resumable=null)` 现返回 `status:'interrupted'` + `terminal_resumable:null, resumable:null`（不再是 `'unknown'`）；`true/false` 分支不变。`governanceStatusResumableOf` (`6424-6435`) 从结果读取显式 null。 |
| F1 T-03 | `EurekaAgentService.ts:5634-5643` 的条件 `result.status === 'interrupted'` 现对三态均可命中：`resumable===false` → `settleFromEvidence(cancelled)`；`true/null` → `settleInterrupted`（投影 `unknown` 非运行）。旧报告所述「null 落 unknown 绕过 T-03」已消除。 |
| F2 renderer hooks | `useRunningDelegatedSessions.ts:187-199` 的 `result.status === 'interrupted' && resumable === null` 分支现由 main 真实返回形态可达（空值分支 `driveTo('blocked')` 非运行停靠）；`reconcileRestoredTerminal` (`subagentCallbacks.ts:1114-1168`) 的 null 走 `parkInterruptedUndecidable` + `settleRestoredInterruptedBlocks(UNKNOWN)`。 |
| F1/F2 测试更新 | `EurekaAgentService.c1InterruptedRuling.test.ts:207-223` 断言 null → `status:'interrupted'` + 双字段 null；`EurekaAgentService.canonicalAxes.test.ts:847-863` 同步改断言并标注人类裁决。注意：T-03 用例仍只覆盖 true/false（`c1InterruptedRuling.test.ts:346-386`），无显式 T-03 null 用例；renderer hook 亦无 null 专测（代码路径已读核可达）。 |
| F3 reconcile 降级 | `subagentCallbacks.ts:1114-1168`：`reconcileRestoredTerminal` 的 interrupted 分支三态现均调用 `settleRestoredInterruptedBlocks`（true→UNKNOWN、false→CANCELLED、null→UNKNOWN）后 return，可把「restored 新建时误落 WRITING」的块降为非运行。 |
| F3 测试变更 | `SubagentCallbacks.f20b4framestamp.test.ts`（mtime 23:08:58）新增/更新 `BZ2 裁决后：restored running 无 terminal fact 无 fresh-run 证据 ⇒ 不重开终态块（复核问题5）`（L342-355，cancelled 块不被重开）；`R3-1`（L134-158）仍保留「restored running 新建块 ⇒ WRITING + registry running」——该用例无 authority API（`window.api` 未注入），reconcile 无证据即跳过，属 F20 R-3 出生戳保留（实测 12 passed）。 |
| 越界核对 | 23:05–23:20 窗口内修改仅：`EurekaAgentService.ts`(23:08:34)、`canonicalAxes.test.ts`(23:08:35)、`subagentCallbacks.ts`(23:08:38)、`c1InterruptedRuling.test.ts`(23:08:41)、`SubagentCallbacks.f20b4framestamp.test.ts`(23:08:58)，以及并行工作线 `SessionService.ts`/`useSessions.ts`/`SessionService.sessionDirectory.test.ts`/`useSessions.reorderWorkspace.test.tsx`/`Sessions.tsx`/`Sessions.runIntentPromote.test.tsx`；`public/**`、`.trae/rules/**`、`.eureka/**`、`current-note.md` 无改动（mtime 20:57:04）；内核 W2 冻结测试 `test_kernel_read_death_p0.py` mtime 仍 12-15；变更档 mtime 仍 22:48:50（未补第二轮/回修记录）。 |

### 8.2 回修后独立重跑（任务指定）

1) **Python 三文件**：
```
D:\miniconda3\python.exe -m pytest "modules/模块i_EurekaProkaryon/session/test_redteam_20261217_tail_snapshot.py" "modules/模块0_核适配层/test_bridge_tail_replay_filter_20261217.py" "modules/模块0_核适配层/test_bridge_global_sse_tail.py" -q
```
→ **29 passed in 26.84s**，`EXIT_CODE=0`（`verify/_round2b_py.log`）。

2) **main 两文件**（json reporter 固化）：
- `EurekaAgentService.c1InterruptedRuling.test.ts`：9 passed
- `EurekaAgentService.canonicalAxes.test.ts`：24 passed
- 合计 **33 passed / 0 failed**，`success=true`，`EXIT_CODE=0`（`verify/_round2b_main_vitest.json`）。

3) **renderer 四文件**（任务指定）：
- `SubagentRestoredRunningNoReopen.test.ts`：1 passed
- `SubagentRestoredReplayMark.test.ts`：4 passed
- `SubagentRestoredReplay.test.ts`：10 passed
- `SubagentCallbacks.f20b4framestamp.test.ts`：12 passed
- 合计 **4 files / 27 passed / 0 failed**，`success=true`，`EXIT_CODE=0`（`verify/_round2b_renderer_vitest.json`）。

### 8.3 新回归发现（本轮回修引入）——R1（高/中，FAIL 直接原因）

- **失败测试**：`src/renderer/src/services/messageStreaming/callbacks/__tests__/subagentCallbacks.canonicalAxes.test.ts:229-246`
  - 用例：「restored 治理反查 · interrupted(resumable) 透传 > resumable=false：用户显式 stop ⇒ restored 块覆盖为 CANCELLED + registry cancelled」
  - 结果：**1 failed / 6 passed**（单独运行与组合运行一致，`EXIT_CODE=1`），断言 `expected 'unknown' to be 'cancelled'` at L244。
  - 组合回归命令（额外自加）：4 files（`subagentCallbacks.canonicalAxes.test.ts`、`Fva1B1ReconcileUnknown.test.ts`、`useSubagentRunning.r7.test.tsx`、`delegationRunningIdempotency.redteam.test.ts`）→ 47 passed / 1 failed（其余 3 文件分别 2/24/15 passed）（`verify/_round2b_renderer_extra.json`）。
- **根因**：`settleRestoredInterruptedBlocks`（`subagentCallbacks.ts:753-766`）首行 `if (deriveProjections(coerceLegacyState(block.status)).isTerminal) continue`；renderer 状态机中 `unknown` 属终态（`isTerminal=true`，见 `SubagentRestoredReplay.test.ts:184-193`）。restored 新建块在无帧状态戳时以 `UNKNOWN` 诞生（`subagentCallbacks.ts:1464-1476`）；当权威反查返回 `status:'interrupted', terminal_resumable:false` 时，新代码在 `reconcileRestoredTerminal:1137-1155` 提前调用 `settleRestoredInterruptedBlocks(..., CANCELLED)` 并 `return`：
  1. `settleRestoredInterruptedBlocks` 跳过 `unknown` 块 → 块状态停留 `UNKNOWN`；
  2. 原通用终态覆盖路径（`coverable` 含 `UNKNOWN/SUCCESS/ERROR`，L1190-1211）因提前 return 不再执行 → 块不被置为 `CANCELLED`。
  - 同理 `consumeRestoredAuthorityStatus` 的 false 分支（L826-840）对「既有 UNKNOWN 块」也会跳过（现有 `SubagentRestoredReplayMark` 用例 seed 的是 WRITING 块，未覆盖该组合）。
- **影响**：`resumable=false` 的 restored 块呈现「历史重放·未判定」第三态而非「已取消」；且破坏一条既有非 C1 测试（回修前 7/7 绿）。
- **修复建议**（只读，未改）：让 `settleRestoredInterruptedBlocks` 对 `nextStatus===CANCELLED` 允许覆盖 `UNKNOWN`（`UNKNOWN` 是第三态、非 DONE/FAILED/CANCELLED 保护对象），或 false 分支改走既有 `coverable` 路径（含 UNKNOWN）后再 ingest；并为 `consumeRestoredAuthorityStatus` false × UNKNOWN 块补一例。

### 8.4 其它观察（残余，不改变本次 FAIL 判定）

- **F1/F2/F3 主体**：F1/F2 已验证收口；F3 对 WRITING 块的降级已验证（`reconcileRestoredTerminal` 调 `settleRestoredInterruptedBlocks`），但见 R1。
- **F4/F5/F6/F7 残余均未变**：桥 `appended_at_ms` 缺失 fail-open 与 5s 时钟偏差；router 仅空投影分支 fail-closed、无账本/readmodel 关闭的零会话边界 503；watchdog/reconcile 文案残留（`EurekaAgentService.ts:3203` 等）、`subagentCallbacks.ts:1486` 「等待续跑」；governance 直通丢字段；变更档未同步。
- **新增观察 R2（中/低，语义保真）**：main 现对 `interrupted(resumable=true/null)` 统一返回 `status:'interrupted'`；尚未改造的消费点仍用单参 `mapMadokaStatus(result.status)`，会把 `interrupted`（含 true/null）按 legacy 表映射为 `cancelled` 终态：
  - `AgentChat.tsx:877`（自愈对账；在 `capturedReopenEligible` 分支可把 restored 块纠成 `CANCELLED`）；
  - `delegationAbort.ts:176`（停止确证轮询；写 `FAILED/human_aborted` 路径）。
  结果虽非 running，但丢掉「已中断·可续/不可判定」呈现；此前仅 true/false 命中，回修后 null 也会命中。建议后续统一传 canonical resumable。
- **测试覆盖缺口（低）**：T-03 null、renderer hook null、reconcile interrupted × UNKNOWN/WRITING 块无专测；R1 正是该缺口漏出。
- **out/ 新产物核对（回修后）**：
  - `out/main/index.js`：27,246,538 bytes，mtime **2026-12-17 23:09:15**；含 `settleInterrupted` ×2、`terminal_resumable` ×12、`可续性不可判定（非运行态` ×1、`已中断·可续` ×3、`resumable=null` ×6。
  - `out/renderer/assets/useAgentClient-DXhmpNLX.js`（新 hash）：12,505,981 bytes，mtime **2026-12-17 23:09:34**；含 `freshRun` ×3、`no terminal fact and no fresh-run evidence` ×1、`权威状态戳：已中断·可续（非运行）` ×2、`权威状态戳：已中断·可续性不可判定（非运行）` ×3、`parkInterrupted` ×3。
  - `build_out.log` 尾部：`built in 20.30s` / `EXIT_CODE = 0 elapsed=30.32s`；out mtime 晚于最新源码（23:08:41 测试 / 23:08:38 生产源码）。旁注：本轮 out 仍同时包含并行工作线（SessionService/useSessions/Sessions）的改动。
- **运行时残余**：内核/桥/Cherry 未重启、未做 MDLT/活测；真实冷启动不再重放与 G-B4 界面实测仍待执行（UNDECIDABLE）。

---

## 9. R1 回修复验（2026-12-17 23:12–23:14，最终结论区）

> 角色/边界：独立复核叶，只读，不改源码/测试，不重启进程，未写 current-note，未调 Homura。

### 9.1 回修核对

- `subagentCallbacks.ts:753-774` `settleRestoredInterruptedBlocks`：
  - 新增 `upgradableOnCancel = nextStatus === MessageBlockStatus.CANCELLED && (block.status === UNKNOWN || SUCCESS || ERROR)`；
  - 仅当 `terminal && !upgradableOnCancel` 才 `continue` —— 即 `UNKNOWN`（第三态）与 legacy `SUCCESS/ERROR` 污染态在 interrupted(false) 权威下可被改写为 `CANCELLED`；DONE/FAILED/CANCELLED 真实终态仍不降级；
  - 非终态块（如 WRITING）按原逻辑改写为 `UNKNOWN`/`CANCELLED`。
- 调用点核对：`reconcileRestoredTerminal`（L1114-1168）与 `consumeRestoredAuthorityStatus`（L808-849）的 interrupted 三态均经该函数；先前 R1 根因（UNKNOWN 块被 `isTerminal` 跳过且 false 分支提前 return 绕过 `coverable`）已消除。
- 越界核对：23:12 之后仅 `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts`（mtime 23:12:24）改动；`public/**`、`.trae/rules/**`、`.eureka/**` 无改动；`current-note.md` 仍 20:57:04；变更档仍 22:48:50（未同步，残余）。

### 9.2 独立重跑（原始数字）

命令：`D:\miniconda3\python.exe D:\eureka_agent\run_pnpm.py exec vitest run --project renderer --reporter=json --outputFile=... src/renderer/src/...`（cwd cherry-studio-v1.9）

| 文件 | 结果 |
|---|---|
| `subagentCallbacks.canonicalAxes.test.ts`（R1 原失败文件） | **7 passed** |
| `SubagentRestoredRunningNoReopen.test.ts` | 1 passed |
| `SubagentRestoredReplayMark.test.ts` | 4 passed |
| `SubagentRestoredReplay.test.ts` | 10 passed |
| `SubagentCallbacks.f20b4framestamp.test.ts` | 12 passed |
| `useSubagentRunning.r7.test.tsx`（相邻回归） | 24 passed |
| `delegationRunningIdempotency.redteam.test.ts`（相邻回归） | 15 passed |
| `Fva1B1ReconcileUnknown.test.ts`（相邻回归） | 2 passed |

合计：**8 files / 75 passed / 0 failed**，`success=true`，`EXIT_CODE=0`（`verify/_round2c_renderer_vitest.json`）。
其中任务指定 5 文件（canonicalAxes + 4 restored 相关）= 7+1+4+10+12 = **47 passed**；相邻 3 文件 = 41 passed。

### 9.3 `out/` 核对（R1 回修后）

- `out/main/index.js`：27,246,209 bytes，mtime **2026-12-17 23:12:41**；含 `settleInterrupted` ×2、`terminal_resumable` ×12、`可续性不可判定（非运行态` ×1、`已中断·可续` ×3。
- `out/renderer/assets/useAgentClient-cTtf8dmR.js`（新 hash）：12,512,642 bytes，mtime **2026-12-17 23:12:57**；含 `freshRun` ×3、`no terminal fact and no fresh-run evidence` ×1、`权威状态戳：已中断·可续（非运行）` ×2、`权威状态戳：已中断·可续性不可判定（非运行）` ×3、`权威状态戳：已中断·不可续（用户显式终止）` ×3、`parkInterrupted` ×3。
- 产物 mtime 晚于最新源码 23:12:24；`build_out.log` 尾部 `built in 16.42s` / `EXIT_CODE = 0 elapsed=25.05s`。

### 9.4 残余（不阻塞本次代码层 PASS）

1. **运行时生效/活测未执行**：内核/桥/Cherry 未重启，未做 MDLT/活测；冷启动不再重放 20 会话/18 假 subagent-start、G-B4 界面呈现仍待实测 → 运行时层面 UNDECIDABLE。
2. **单参 `mapMadokaStatus` 残余**：`AgentChat.tsx:877`、`delegationAbort.ts:176` 仍单参，`status:'interrupted'`（现含 true/false/null）按 legacy 映射为 `cancelled` 终态——非运行但丢失「已中断·可续/不可判定」呈现（R2）。
3. **变更档未同步**：`.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md` mtime 仍 22:48:50，未记录 round2/回修结果与残余，需主线程补 closeout。
4. **低残余未变**：F4（router fail-closed 仅空投影分支/零会话边界）、F5（文案/注释「等待自动续跑/等待续跑」残留）、F6（governance 直通丢 `terminal_resumable`）、桥 `appended_at_ms` 缺失 fail-open 与 5s 时钟偏差、测试覆盖缺口（T-03 null、hook null、reconcile×WRITING 块专测）、restored-running 新建块在无 authority API 时仍出生 WRITING（F20 R-3 保留）。
