---
timestamp: "2026-10-23 23:59:00"
issue_id: "模块0-20261023-R1-04"
status: "R1 组交付（叶级可判闭合；未宣称 W1-β 闭合）"
related_files:
  - "d:/eureka_agent/.trae/documents/20261023_模块0_R1状态真相批.md"
  - "d:/eureka_agent/test_reports/f27/r1/wp-a/REPORT.md"
  - "d:/eureka_agent/test_reports/f27/r1/wp-b/REPORT.md"
  - "d:/eureka_agent/test_reports/f27/r1/wp-c/REPORT.md"
  - "d:/eureka_agent/test_reports/f27/r1/integration/REPORT.md"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_task_subagent_synthesizer.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
affected_modules: ["模块0", "模块8"]
---

# G1 状态真相组（W1-β · R1）组级收口报告

> **性质**：G1（group lead = 子代理承载）在自身委派范围内的 R1 组收口包。
> **本报告不宣称 W1-β 闭合**；不包含 R2/R3/R4/R5、MDLT/通道 B、共享核/桥/dev 实机运行。
> 只做桥 / 渲染层 / 主进程的状态真相与组件接线；**未写 `public/**`、未改 `opencode/**`、
> 未改 `.trae/specs/**`、`AGENTS.md`、`current-note.md`**。

## 0. 结论

- **R1-1 / R1-2 / R1-3 三叶：叶级可判闭合**（证据见各 REPORT；RED→GREEN 均成立）。
- **R1-4 集成：可判闭合**（真 callbacks→registry→clusterTree→Panel 装配；0.5s 出生窗不 completed；
  缺席/未知 → unknown 桶）。
- **R1 组：在本委派范围内可判闭合**（组级契约「状态来源阶梯 + 终态必须带证据 + unknown 一等终态」
  在桥 / 渲染 callbacks / 主进程 / 树投影四处落地，合并批复跑全绿）。
- **未闭合/不可判定**：通道 B（MDLT）按波次归 R5；R2/R3/R4 不在本组范围；残余见 §7。

## 1. 组级契约（三叶共享，已落地）

1. 出生（`session.created` / 首次登记）**不得**产生 `completed/succeeded` 证据；`busy` 只能来自
   真实 `session.status=busy` 观测。
2. `completed/succeeded` 仅在**先有 running/busy 证据**，或父侧 task part `completed` / 协调器终态 /
   持久块 DONE 等**独立证据**时成立。
3. `undefined` / `running` / 词表外 token / 无证据 idle ⇒ `unknown`（fail-closed），不得默认成功。
4. 无证据不可用「超窗 / 缺席 / 不在 busy」洗成 `succeeded`。
5. 不新增 `cause` 到 `subagent_state`；不改 schema；不新增第二状态源；不伪造证据。

## 2. 子代理 task_id（逐字）

| 叶 | subagent_type | actual task_id（逐字） | 状态 |
|---|---|---|---|
| R1-1 桥出生 latch | `general` | `ses_e969acbc5ffeMYVShCFg118ZLS` | 叶级可判闭合 |
| R1-2 finish 证据门 | `general` | `ses_e969aa340ffeO29iwoXma56iOK` | 叶级可判闭合（含同 id 追补 `has()`） |
| R1-3 主进程缺席→unknown | `general` | `ses_e969a7b98ffeNHRt0U9XxivehZ` | 叶级可判闭合 |

> 追补说明：R1-4 需要区分「registry 有记录 / 缺席」，经**同一 `task_id`**
> （`ses_e969aa340ffeO29iwoXma56iOK`）续接 R1-2 追加 `SubagentStateRegistry.has()`（纯查询）。
> 三叶写面互不相交；`vitest.config.ts` 由 G1 lead 单点登记（2 行）。

## 3. 实际改动（file:line）

### 3.1 R1-1（叶 A）

- `modules/模块0_核适配层/u0_task_subagent_synthesizer.py:239-242`：删除出生 `feed_kernel_event(..., "busy")`。
- 同文件 `:274-286`：删除 `proj_state in ("running","spawning","settling") ⇒ settle succeeded` 分支；
  首帧 idle 无 busy 证据 ⇒ `settle_session(child,"unknown")`（`:285`）。
- `_seen_busy` 唯一写点 = `_consume_status` 的真实 `session.status=busy`（`:259-260`）。
- `u0_subagent_state.py`：**零改动**（MD5 改前=改后）。
- 测试：`test_u0_task_subagent_synthesizer.py` 新增 `F-C1-BIRTH-NO-COMPLETE-01` /
  `F-C1-BIRTH-COMPLETE-NEG-01`；反向锁两处（synthesizer + state W3）留旧引文后反转。

### 3.2 R1-2（叶 B）

- `subagentCallbacks.ts:423-441`：`nextStatus` 完成族白名单
  （`completed/succeeded/done/success ⇒ DONE`；其余含缺省/`running`/词表外 ⇒ `UNKNOWN`；
  失败族/显式 unknown/priorTerminal 幂等/correction 保留）。
- `subagentCallbacks.ts:498-519` + `:781` / `:795`：restored 早退（message 级 / topic 级）消费权威
  `status`（running ⇒ registry 运行态，必要时既有 `reopenMadokaStatus`；succeeded/failed ⇒
  `ingestMadokaStatus`；缺省/词表外不伪造）。
- `subagentState.ts:474-475`：新增 `SubagentStateRegistry.has(sessionId)`（纯存在性查询；追补）。
- 新增 `R1FinishEvidence.r1.test.ts`（A4 正例 / A5 restored 权威 / A6 finish 先到）。
- 反向锁（留旧引文）：`R18J2OrphanFinishBuffer`、`SubagentBlockPersistIdempotency`、
  `SubagentReloadRestoreDedup.f19r4b`、`SubagentRestoredReplay`（后者为**改前既有红**，按 F20 写回语义更新）。

### 3.3 R1-3（叶 C）

- `EurekaAgentService.ts:4157-4172`（原 `:4152`）：守卫 null（无独立收口证据）⇒
  `{ ok: true, status: 'unknown', decision: '核态对账：task 类子会话无独立收口证据（unknown，fail-closed）' }`。
- 保留：协调器终态采信、busy 含 ⇒ running、父 task part completed ⇒ succeeded、出生宽限窗 ⇒ running。
- 注释纠正（旧口径原文引文保留）：`:4037-4043`（null = 无证据）、`:4102-4109`（超窗 ⇒ unknown）。
- `useRunningDelegatedSessions.ts`：**未改**（unknown 经 `mapMadokaStatus` 为 no-op；读面只认
  spawning/running/settling；15s 冷却/unknown 放行反查/running 重开逐字保留）。
- 新增 `EurekaAgentService.r1AbsentUnknown.test.ts`；反向锁（留旧引文）：
  `f19e2.test.ts`（派单写 `e1e2`，实际锁在该文件）、`f20b3` R-A-7/R-A-8、`f20b3nest` A4、`r15bc` 三处。
- `asOf`：不涉及（未新增 registry 时间戳写面）。

### 3.4 R1-4（G1 lead 自做）

- `ClusterTreeTrigger.tsx:238`：`stateOf` 改为 `has(id) ? projectSubagentState(id).state : 'unknown'`
  （缺席 fail-closed，不落伪 requested；不新增状态源）。
- `clusterTree.ts`：**零改动**（`unknown` 桶语义已就位）。
- 新增 `ClusterTreeStateIntegration.r1.test.tsx`（A7-01/02/03/04/05 + CTRL）。
- `vitest.config.ts`：G1 lead 单点登记 2 行（`R1FinishEvidence.r1.test.ts`、
  `ClusterTreeStateIntegration.r1.test.tsx`）；叶未改本文件。

## 4. RED → GREEN 证据

### 4.1 各叶（摘要；完整日志见各 `wp-*/`）

| 叶 | RED | GREEN |
|---|---|---|
| R1-1 | `wp-a/red_f-c1-birth.log`：exit 1 / `2 failed, 21 deselected`（均 `AssertionError`）/ 墙钟 2.96s | `wp-a/green_f-c1-birth.log`：exit 0 / 2 passed / 2.54s；既有 `green_existing_py.log` 50 passed |
| R1-2 | `wp-b/red_r0red_f1.log`：exit 1 / `4 failed \| 2 passed (6)`（4/4 `AssertionError`）/ 5.464s；`red_r1_new_A4A5A6.log` `3 failed \| 1 passed` | `wp-b/green_r0red_f1.log` 6 passed；`green_r1_new_A4A5A6.log` 10 passed；`wp-b/typecheck_web.log` exit 0 |
| R1-3 | `wp-c/red_r1AbsentUnknown.log`：exit 1 / `3 failed \| 4 passed (7)` / 4.4s（实际 succeeded） | `wp-c/green_r1AbsentUnknown.log` exit 0 / 7 passed / 4.4s；node/web typecheck 0 |
| R1-4 | `integration/logs/red_a7_absent_prechange.log`：exit 1 / `1 failed \| 5 passed (6)` / Duration 6.41s（`expected 'requested' to be 'unknown'`） | `integration/logs/green_a7_integration_after_typefix.log` exit 0 / 6 passed / 5.77s |

### 4.2 G1 合并批复跑（本报告作者亲跑）

| 批次 | 命令（摘要） | exit | 计数 | runner 墙钟 | vitest Duration | 日志 |
|---|---|---|---|---|---|---|
| Python 目标文件 | `python -m pytest modules/模块0_核适配层/test_u0_task_subagent_synthesizer.py modules/模块0_核适配层/test_u0_subagent_state.py -q` | 0 | **50 passed** | 2.19s | 0.52s | `integration/logs/final_py.log` |
| renderer-browser callbacks | `run_vitest.py final_batch_callbacks renderer-browser <6 files>`（R0RedF1Finish / R1FinishEvidence / R18J2 / SubagentBlockPersistIdempotency / f20b4framestamp / Fva1B1） | 0 | **6 files / 36 passed** | 5.51s | 3.61s | `integration/logs/final_batch_callbacks.log` |
| renderer-browser f27 组件+集成 | `run_vitest.py final_batch_f27 renderer-browser <7 files>`（f27b1 / Trigger / Actions.f27f / PanelF6 / Viewport / Arbitration / R1-4 集成） | 0 | **7 files / 48 passed** | 9.38s | 7.37s | `integration/logs/final_batch_f27.log` |
| renderer（未登记于 browser include 的 service 测试） | `run_vitest.py final_batch_renderer_services renderer <12 files>` | 0 | **12 files / 95 passed + 1 skipped** | 5.88s | 3.94s | `integration/logs/final_batch_renderer_services.log` |
| renderer-browser hooks | `run_vitest.py final_batch_hooks renderer-browser <3 files>`（Fva4B5 / useDelegatedSessions / Sessions.f20b3delegationArea） | 0 | **3 files / 17 passed** | 6.78s | 4.91s | `integration/logs/final_batch_hooks.log` |
| main | `run_vitest.py final_batch_main main <6 files>`（r1AbsentUnknown / c13ShortCircuit / f20b3 / f20b3nest / e1e2 / f19e2） | 0 | **6 files / 60 passed** | 9.64s | 7.55s | `integration/logs/final_batch_main.log` |
| `typecheck:web` | `run_typecheck.py final_typecheck_web tsconfig.web.json` | 0 | 0 error | 3.33s | — | `integration/logs/final_typecheck_web.log` |
| `typecheck:node` | `run_typecheck.py final_typecheck_node tsconfig.node.json` | 0 | 0 error | 3.77s | — | `integration/logs/final_typecheck_node.log` |

> 排除项：`R0RedF2ClickV103` / `R0RedH3Origin` / `R0RedH2Terminate` / `R0RedF4ParentSurface` /
> `R0M13TerminateRecord` 为 R0 红基线中**本组不负责修复**的项，未纳入本批；`R0RedF1Finish`
> 已单独证明 4 RED → 全绿（见上表 callbacks 批）。
>
> 口径偏离（登记）：11 个既有 callbacks/state 测试文件**不在** `renderer-browser.include`
> 显式白名单内，无法按该 project 选择；以 `--project renderer`（glob）复跑全绿（纯 service/state，
> 非 React 组件；`1 skipped` 为既有跳过）。若要严格 browser project，需后续单点扩白名单，
> 本组**未**越权修改（除 G1 lead 预登记的 2 行）。

## 5. 产物 / 证据索引

- 叶报告：`wp-a/REPORT.md`、`wp-b/REPORT.md`（含 §9 追补 `has`）、`wp-c/REPORT.md`、
  `integration/REPORT.md`
- 日志/运行器：各 `wp-*/` 目录 + `integration/logs/` + `integration/run_vitest.py` /
  `run_typecheck.py` / `red_absent_prechange.py`
- 改前快照：`snapshots/pre/**` + `snapshots/pre/MANIFEST.sha256.json`（30 文件）
- 新增测试：
  - `modules/模块0_核适配层/test_u0_task_subagent_synthesizer.py`（新增 2 例）
  - `.../callbacks/__tests__/R1FinishEvidence.r1.test.ts`
  - `.../agents/components/__tests__/ClusterTreeStateIntegration.r1.test.tsx`
  - `.../main/services/agents/services/__tests__/EurekaAgentService.r1AbsentUnknown.test.ts`
  - `.../services/subagent/__tests__/subagentState.test.ts`（+`has` 1 例）
  - `.../callbacks/__tests__/R18J2OrphanFinishBuffer.test.ts`（+R7b 负例）
  - `.../callbacks/__tests__/SubagentBlockPersistIdempotency.test.ts`（+缺省负例）
  - `.../callbacks/__tests__/SubagentReloadRestoreDedup.f19r4b.test.ts`（配对用例补显式完成）

## 6. 反向锁处理（旧期望引文 → 新期望；未删测试/未放宽断言）

| 文件 | 旧期望（逐字引文已入注释） | 处理 |
|---|---|---|
| `test_u0_task_subagent_synthesizer.py` | `assertEqual(out[0]["status"], "completed")` / `project_session == "succeeded"` | 改 `unknown`（旧口径：出生已 feed busy） |
| `test_u0_subagent_state.py`（W3） | `assertTrue(project_session("child-z")["isRunning"])`（出生即 running） | 出生不 running → 真实 busy 后 running → idle completed |
| `R18J2OrphanFinishBuffer.test.ts` | `status:'已闭合'` + 多处 `DONE` | 配对夹具改显式 `completed`；新增 R7b 断言词表外/缺省 ⇒ UNKNOWN |
| `SubagentBlockPersistIdempotency.test.ts` | 无 status finish + 期望 `DONE` | 夹具补 `completed`；新增缺省 ⇒ UNKNOWN 负例 |
| `SubagentReloadRestoreDedup.f19r4b.test.ts` | 无 status + 期望 `DONE`（T4） | 补显式 `completed`（配对意图不变） |
| `SubagentRestoredReplay.test.ts` | 改前既有红（C4 running 期望不写回） | 按 F20 R-1/B1 现行语义更新（非本叶回归；改前快照红日志在案） |
| `f19e2.test.ts`（派单误写 e1e2） | `ok:true succeeded + kernel idle` | 改 `unknown`（超窗/缺席旧口径） |
| `f20b3.test.ts` R-A-7 / R-A-8 | 超 GRACE / 父锚 NULL + 超 GRACE ⇒ `succeeded` | 改 `unknown`；R-A-4/5/6 合法路径锚不动 |
| `f20b3nest.test.ts` A4 | aged ⇒ `succeeded` | 改 `unknown`（宽限窗内仍 running） |
| `r15bc.test.ts` 三处 | 同族 succeeded 锁 | 改 unknown（派单未列，叶 C 已登记） |

## 7. 未闭合 / 当前不可判定（显式，不沉默）

1. **通道 B（MDLT）未跑**：出生→idle / 出生→busy→idle 的真实 SSE 时序、真实核 busy 表、reload
   冷启动、树 DOM 实机行为均未取证（按 R1 计划归 R5）。
2. **块层 vs registry 残余**：R1-2 restored 早退只消费 registry，不回写块层 `DONE→WRITING`；
   R1-4 集成判据落在 registry→tree 投影（组级契约）；块层一致性留后续（不冒充已闭合）。
3. **`asOf` 单调**：R1-3 不涉及；R1-2 未改 registry 时间戳；R1-4 无写面。
4. **11 个 service 测试的文件级 project 口径**：以 `renderer` 项目替代 `renderer-browser`
   （未在白名单），非产品红。
5. **`_seen_busy` 生命周期**：仅 busy 未 idle 的条目留存与改动前一致（未扩大），非本组范围。
6. **R2/R3/R4/R5 未启动**：终止语义、回合/治理、视觉、双通道不在 G1 组范围。

## 8. 回退点

- 文件级快照：`test_reports/f27/r1/snapshots/pre/**`（30 文件 + SHA256 清单）。
- 各叶回退 = 用对应快照覆盖自身写面；R1-4 回退 = `ClusterTreeTrigger.tsx` 快照 + 删除
  `integration/**` 与新增测试。
- **缺口登记（GN-004 P1-1）**：`SubagentReloadRestoreDedup.f19r4b.test.ts`、`EurekaAgentService.r15bc.test.ts`
  被改但不在 30 文件快照内 ⇒ 该两件回退按文件内旧期望引文 + 本报告 §6 人工重建，**不冒充快照回退**；
  详见 `test_reports/f27/r1/snapshots/MISSING_PRE.md`。
- 工作区无 commit（V=0），不冒充 git 回退。

## 9. 三段交接

### (1) 工程过程
读 R1 批计划 / M13 契约 C1 / R0 红基线 / merged_plan A1~A7 → 建证据域 + 预登记 include +
采集 30 文件改前快照 → 并行派 3 叶（写面隔离）→ 逐叶核对 RED/GREEN 日志与计数 →
R1-2 同 task_id 追补 `registry.has()` → G1 lead 做 R1-4（Trigger 单点 + 集成测试，先红后绿）→
合并批复跑（Python / renderer-browser / renderer / main / typecheck）→ 本报告。

### (2) 交接状态
- R1-1 / R1-2 / R1-3 / R1-4：**叶级/集成级可判闭合**。
- R1 组：**在本委派范围内可判闭合**；**不宣称 W1-β 闭合**。
- 下一入口：主线程核验 + GN-004 检查点审查；若进入 R2/R3，须消费本组「终态必须带证据 /
  unknown 一等终态 / 缺席 fail-closed」口径。

### (3) 最终结果
- 状态真相四处落地：桥出生不喂 busy、无证据 idle ⇒ unknown；finish 缺省/词法外 ⇒ UNKNOWN；
  主进程缺席/超窗 ⇒ `ok:true,status:'unknown'`；树投影缺席 ⇒ unknown 桶。
- 合法完成路径全部保留（真实 busy、父 task part completed、协调器终态、显式 completed 词表）。
- 合并批：Python 50 passed；renderer-browser 36 + 48 + 17 passed；renderer 95 passed + 1 skipped；
  main 60 passed；typecheck:web/node 0 error。
- 证据/快照/日志路径见 §5。
