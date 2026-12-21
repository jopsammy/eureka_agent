---
timestamp: "2026-10-24 00:30:00"
issue_id: "模块0-20261023-R1-GN004"
review_type: "T2 关键检查点独立审查（GN-004）"
review_target: "W1-β / G1「R1 状态真相」批 + R4-0 并行叶"
verdict: "警示放行（CAUTION-PASS）"
p0_count: 0
related_files:
  - "d:/eureka_agent/.trae/documents/20261023_模块0_R1状态真相批.md"
  - "d:/eureka_agent/test_reports/f27/r1/G1_REPORT.md"
  - "d:/eureka_agent/test_reports/f27/r1/wp-a/REPORT.md"
  - "d:/eureka_agent/test_reports/f27/r1/wp-b/REPORT.md"
  - "d:/eureka_agent/test_reports/f27/r1/wp-c/REPORT.md"
  - "d:/eureka_agent/test_reports/f27/r1/integration/REPORT.md"
  - "d:/eureka_agent/test_reports/f27/r1/r4-0/REPORT.md"
  - "d:/eureka_agent/test_reports/f27/v10_3_contract/m13/contract.md"
  - "d:/eureka_agent/test_reports/f27/red/R0_RED.md"
  - "d:/eureka_agent/.trae/specs/f27-agent-cluster-tree/tasks.md"
  - "d:/eureka_agent/current-note.md"
affected_modules: ["模块0", "模块8"]
---

# GN-004 独立审查 · W1-β / R1「状态真相」批（G1 组 + R4-0 叶）

> 本文件为 GN-004 独立审查输出（不修改任何被审文件；唯一写入 = 本证据文件）。
> 审查口径：`AGENTS.md` 六原则 + 13 条件 + `test_reports/f27/v10_3_contract/m13/contract.md` §2.1 CORE-C1 / §3 / §4 C1 / §6。

---

## 1. 审查对象

| 项 | 内容 |
|---|---|
| 阶段/批次 | S5 · W1-β · R1「状态真相」批（G1 组：R1-1/R1-2/R1-3/R1-4）+ 并行叶 R4-0 |
| 类型 | T2 关键检查点审查（组级收口后、交付主线程/人类前） |
| 基线 | 计划 = `.trae/documents/20261023_模块0_R1状态真相批.md`；契约 = `m13/contract.md`（CORE-C1 / §4 C1 / §6 拒绝条件）；红基线 = `red/R0_RED.md`；任务级锚点 = `.trae/specs/f27-agent-cluster-tree/tasks.md` §R1 |
| 判据 | C1「出生不完成；completed 先有 running/busy 或独立证据；undefined/running/词表外 ⇒ unknown；终态可证」+ R-M13 拒绝条件 + 双通道 / 红先证 / 器械自检 / 写面隔离 |

---

## 2. 读取实体（独立读取，非执行者摘要）

**计划/锚点**
- `.trae/documents/20261023_模块0_R1状态真相批.md`（全文 119 行）
- `.trae/specs/f27-agent-cluster-tree/tasks.md`（尾部 210–224 行 `2026-10-23 V10.3 R1 状态真相批` 节）
- `current-note.md`（149 行 R1 块 + frontmatter）
- `G1_REPORT.md`（全文 208 行）、`wp-a/REPORT.md`、`wp-b/REPORT.md`、`wp-c/REPORT.md`、`integration/REPORT.md`、`r4-0/REPORT.md`

**契约/红基线**
- `test_reports/f27/v10_3_contract/m13/contract.md`（§1–§10 全文 513 行，含 §6 R-M13-01~25）
- `test_reports/f27/red/R0_RED.md`（全文 218 行）

**产品源码（逐行 diff 对照改前快照）**
- `modules/模块0_核适配层/u0_task_subagent_synthesizer.py`（diff 42 行，改前快照 vs 现状）
- `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts`（diff 172 行）
- `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts`（diff 29 行）
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`（diff 125 行）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx`（diff 27 行）
- `cherry-studio-v1.9/vitest.config.ts`（diff 17 行）

**测试源码（反向锁逐条 diff）**
- `test_u0_task_subagent_synthesizer.py`、`test_u0_subagent_state.py`
- `R18J2OrphanFinishBuffer.test.ts`、`SubagentBlockPersistIdempotency.test.ts`、`SubagentRestoredReplay.test.ts`、`SubagentReloadRestoreDedup.f19r4b.test.ts`（无快照 → 仅读现状）、`subagentState.test.ts`
- `EurekaAgentService.f19e2.test.ts`、`f20b3.test.ts`、`f20b3nest.test.ts`、`r15bc.test.ts`（无快照 → 仅读现状）

**证据日志（逐份读原文）**
- `wp-a/{red,green}_f-c1-birth.log`、`green_existing_py.log`
- `wp-b/red_r0red_f1.log`、`green_r0red_f1.log`、`red_r1_new_A4A5A6.log`、`green_r1_new_A4A5A6.log`、`pre_subagentRestoredReplay_renderer.log`、`probe_renderer_project.log`、`followup_subagentState_red.log`
- `wp-c/red_r1AbsentUnknown.log`、`green_r1AbsentUnknown.log`、`green_main_r15bc.log`
- `integration/logs/{red_a7_absent_prechange,green_a7_integration,green_a7_integration_after_typefix,final_py,final_batch_callbacks,final_batch_f27,final_batch_renderer_services,final_batch_hooks,final_batch_main,final_typecheck_web,final_typecheck_node,verify_f1,verify_main,verify_web,verify_node}.log`
- 运行器源码：`integration/run_vitest.py`、`integration/run_typecheck.py`
- 快照清单：`snapshots/pre/MANIFEST.sha256.json`（30 文件）、`snapshots/pre/r4-0/MANIFEST.json`（4 文件）

**独立复跑（本次审查自跑，非执行者日志）**
- `python -m pytest test_u0_task_subagent_synthesizer.py test_u0_subagent_state.py -q` → rc=0 / **50 passed**
- `vitest run --project renderer-browser`（R0RedF1Finish + R1FinishEvidence + ClusterTreeStateIntegration）→ rc=0 / **3 files / 16 passed**
- `vitest run --project main`（r1AbsentUnknown + f20b3 + f19e2）→ rc=0 / **3 files / 32 passed**
- `tsgo --noEmit -p tsconfig.web.json` → rc=0 / **0 error**；`tsconfig.node.json` → rc=0 / **0 error**
- SHA256 对账：30 文件逐条比对（脚本输出 SAME/CHANGED 明细）
- mtime 扫描：`public/**`（2 命中，均早于本批）、`opencode/**`（6374 文件，0 命中）、`opencode/packages/{schema,opencode,core}` 三目录 0 命中

---

## 3. 核心证据（逐核验点：结论 + 证据）

### 3.1 契约符合性（C1 + R-M13）→ **通过（无新增违约）**

| 契约要点 | 证据 | 判定 |
|---|---|---|
| 出生不完成 | `u0_task_subagent_synthesizer.py:239-242`：出生 `feed_kernel_event(..., "busy")` 已删除（diff 原文可见「原先的出生喂 busy 会让首帧 idle 无证据地落 succeeded」）；`:274-286` 中 `proj_state in ("running","spawning","settling") ⇒ settle succeeded` 分支已整段删除 | ✅ |
| busy 只来自真实观测 | `_seen_busy.add` 全文件唯一写点 = `:259-260`（`data.get("status")=="busy"`）；`:297` 仅 discard | ✅ |
| 无证据 idle ⇒ unknown | `:281-286` else ⇒ `settle_session(child_id,"unknown")` | ✅ |
| 合法完成路径保留（终态可证） | `:308-315`（真实 busy 分支）仍 `settle_session(...,"succeeded")`；`:275-280` 预结算终态派生；`test_a_idle_without_cause_stays_completed`（`:227-234`，先 busy 后 idle ⇒ completed）与 `test_a_finish_status_covers_pre_settled_*`（预结算=独立证据）均绿 | ✅ |
| finish 缺省/running/词表外 ⇒ UNKNOWN | `subagentCallbacks.ts:423-441`：`eventCompleted = completed/succeeded/done/success` 白名单，其余（含 undefined / running / 词表外）一律 `MessageBlockStatus.UNKNOWN`；失败族仍 `FAILED`、`priorTerminal && !correctionAllowed` 幂等保持 | ✅ |
| restored 权威状态必须消费 | `subagentCallbacks.ts:484-519` 新增 `consumeRestoredAuthorityStatus`，`:780-782`（message 级早退）/`:795`（topic 级早退）调用；`running` 用**既有** `reopenMadokaStatus`（`:611-616`，F20 批4 原语）绕开未授权 `unknown→running` 边 | ✅ |
| 主进程缺席/超窗不洗成功 | `EurekaAgentService.ts:4159-4172`：守卫 null ⇒ `{ok:true,status:'unknown',decision:'…无独立收口证据（unknown，fail-closed）'}`；协调器终态 / busy 含 / 父 part completed / 宽限窗 四条合法路径原样保留（diff 仅 2 处注释 + 1 处返回） | ✅ |
| 树投影缺席 fail-closed | `ClusterTreeTrigger.tsx:234-238`：`has(id) ? projectSubagentState(id).state : 'unknown'`（单点接线，无第二状态源） | ✅ |
| 不新增第二状态源 | `subagentState.ts` diff 仅 +`has()`（`:469-476`，纯 `records.has`，零副作用）；`TRANSITIONS` / `ingestMadokaStatus` / `reopenMadokaStatus` 零改动；`isTerminalState` 为既有导出（预存，非新增） | ✅ |
| 不改 schema / 不加 cause | `public/schema/subagent/subagent_state.schema.json` mtime **2026-10-22 00:11**（早于本批）；`subagent_signal` / `subagent_tree` mtime 2026-10-15 —— 均未被本批触碰 | ✅ |
| R-M13-01~06 / 12~19（终止记录域） | R1 未触碰任何终止记录/父留言/`/prompt`/`human_aborted` 写入点（`EurekaAgentService` diff 全文核对，无此类改动）；R-M13-14/15（state 加 cause / signal 加 terminal）无触发 | ✅ 不适用/未违约 |

> 说明：`public/schema/subagent/subagent_cluster_actions.schema.json` mtime = 2026-10-23 **22:11:53**、`CHANGELOG.md` 22:20:13，**均早于**本批快照采集（23:31）与计划时点（23:30），归属 R0/包 A 的既有 public 1.1.0 写入（`current-note` frontmatter 登记：人类显式授权 + GN-004 `ses_e96eb55b1ffeLQaX6pU0w1PMjh` 警示放行）。**非本批行为**。

### 3.2 RED→GREEN 真实性 → **通过**

| 日志 | 失败形态（原文） | 计数 | 判定 |
|---|---|---|---|
| `wp-a/red_f-c1-birth.log` | 2/2 `AssertionError`：`'completed' != 'unknown'`、`'completed' == 'completed'`（反事实） | exit 1 / `2 failed, 21 deselected` | ✅ 判据能红 |
| `wp-a/green_f-c1-birth.log` | 同命令 → `2 passed, 21 deselected` | exit 0 | ✅ 同判据转绿 |
| `wp-b/red_r0red_f1.log` | 4/4 `AssertionError`：`expected 'done' to be 'unknown'`×3 + `expected 'succeeded' not to be 'succeeded'` | exit 1 / `4 failed \| 2 passed (6)` | ✅ |
| `wp-b/green_r0red_f1.log` | 同文件（`R0RedF1Finish.r0red.test.ts` SHA256 与 R0 快照**完全一致**，判据未被改）→ `6 passed (6)` | exit 0 | ✅ 同判据转绿 |
| `wp-b/red_r1_new_A4A5A6.log` | 3/3 `AssertionError`（A5×2 `expected 'succeeded' not to be 'succeeded'`、A6 `expected 'done' to be 'unknown'`）；1 passed = A4 正例（非恒真对照） | exit 1 / `3 failed \| 1 passed (4)` | ✅ |
| `wp-c/red_r1AbsentUnknown.log` | 3 处 `AssertionError`，实际值 `{ok:true,status:'succeeded'}` vs 期望 `unknown` | exit 1 / `3 failed \| 4 passed (7)` | ✅ |
| `integration/logs/red_a7_absent_prechange.log` | `AssertionError: expected 'requested' to be 'unknown'` | exit 1 / `1 failed \| 5 passed (6)` | ✅ |
| `integration/logs/green_a7_integration_after_typefix.log` | 6 passed (6) | exit 0 | ✅ |

**合并批计数与报告一致性（逐行复算，非采信）**

| 批 | 报告声称 | 我从日志复算 | 一致 |
|---|---|---|---|
| Python | 50 passed | `final_py.log` = `50 passed` | ✅ |
| callbacks | 6 files / 36 | 6 文件 36 例（2+6+11+4+9+4） | ✅ |
| f27 组件+集成 | 7 files / 48 | 7 文件 48 例（9+5+9+1+6+10+8） | ✅ |
| renderer services | 12 files / 95 + 1 skipped | 12 文件 95 + 1（R12B 内 `RED 反事实` 既有 skip，文件未改） | ✅ |
| hooks | 3 files / 17 | 3 文件 17 例（2+11+4） | ✅ |
| main | 6 files / 60 | 6 文件 60 例（13+8+9+16+7+7） | ✅ |
| typecheck web/node | 0 error | 日志无诊断 + **本审查独立复跑 rc=0 / 0 error** | ✅ |

> 公平性补注：`final_typecheck_*.log` 只写 `(no output = 0 error)`，**不含 exit code**（运行器 `run_typecheck.py:39` 在无输出时无条件写该文案）。因此"0 error"原本只能靠执行者自述；本次审查已用**独立复跑**（rc=0 / errors=0）闭合该环（见 §3.7 P2-1）。

### 3.3 反向锁处理 → **通过（无静默削弱），附 P1 证据缺口**

逐文件 diff 结果：

| 文件 | 旧期望引文 | 断言强度 | 判定 |
|---|---|---|---|
| `test_u0_task_subagent_synthesizer.py` | ✅ 逐字保留（`:318-319`、`:320-321` 两处 `旧期望（原文保留，历史引文）`） | 未降低；新增 2 条 `F-C1-BIRTH-*` 判据 | ✅ |
| `test_u0_subagent_state.py`（W3） | ✅ `:402-403` 保留 `assertTrue(isRunning)` 旧文 | **增强**：出生⇒`requested`/非 running，再注入真实 busy ⇒ running，idle ⇒ completed（正向路径未丢） | ✅ |
| `R18J2OrphanFinishBuffer.test.ts` | ✅ `:140-149` 旧口径块（`status:'已闭合'` + 多处 DONE） | 配对/幂等/TTL 意图不变；**新增 R7b 两个负例**（词表外/缺省 ⇒ UNKNOWN）；9→11 例 | ✅ |
| `SubagentBlockPersistIdempotency.test.ts` | ✅ `:191-195`/`:223-224` 旧文（无 status + DONE） | 夹具补 `status:'completed'`；**新增缺省 ⇒ UNKNOWN 负例**；8→9 例 | ✅ |
| `SubagentRestoredReplay.test.ts`（C4 running） | ✅ `:274-281` 旧断言逐字 | 期望**变强**（由"不覆盖/unknown" → "权威 running 被消费 ⇒ writing + registry running"）；**改前既有红的证据在案**：`wp-b/pre_subagentRestoredReplay_renderer.log` 显示改前产品已输出 `{status:'writing', decision:'权威对账：子会话仍在运行，已恢复运行态'}`，旧断言 `not.toHaveBeenCalled()` 因此红 ⇒ 属陈旧锁修正，非掩盖新回归 | ✅ |
| `EurekaAgentService.f19e2.test.ts` | ✅ `:111-114` 引文 | 改 `unknown` + `not.toBe('succeeded')` + 计数断言不变 | ✅ |
| `f20b3.test.ts` R-A-7/R-A-8 | ✅ 两处引文 | 同上；R-A-4/5/6 合法路径锚未动 | ✅ |
| `f20b3nest.test.ts` A4 | ✅ 引文 | aged ⇒ unknown + `not.toBe('succeeded')`；fresh running + msgHits=1 不变 | ✅ |
| `r15bc.test.ts`（3 处） | ✅ 引文（`:375/:411/:442` 附近） | 改 unknown，`gov/busy` 计数断言不变（被证对象 = TTL/单飞） | ✅（但**无改前快照**，见 P1-1） |
| `SubagentReloadRestoreDedup.f19r4b.test.ts` | ✅ `:283-289` 引文 | T4 补 `status:'completed'`，配对断言 `:301-303` 未动 | ✅（但**无改前快照**，见 P1-1） |

**未发现**：删用例、放宽断言、把 `it.fails` 改成 `it`、跳过用例、把断言改成 `expect(true)`。

### 3.4 写面与保护面 → **通过**

| 项 | 证据 | 判定 |
|---|---|---|
| `public/**` | mtime 扫描：全树仅 2 文件晚于 2026-10-23 18:00（`subagent_cluster_actions.schema.json` 22:11 / `CHANGELOG.md` 22:20），**均早于**本批快照（23:31）/计划（23:30） | ✅ 本批未写 |
| `opencode/**`（内核） | 全树 6374 文件扫描，**0 个** mtime 晚于 18:00；`packages/{schema,opencode,core}` 三目录 0 命中 | ✅ 零改动 |
| `.trae/specs/**` | `checklist` 18:24 / `note` 19:30 / `spec` 22:28 / `topology` 22:27 → 均早于本批；仅 `tasks.md` 00:09 晚于 G1 报告（00:07），其内容含「主线程独立复跑」段 ⇒ **推定主线程回填**（见 §5 未独立验证项） | ⚠️ 归因推定 |
| `AGENTS.md` | mtime 2026-10-21 10:29（未变） | ✅ |
| `vitest.config.ts` | diff = **仅 2 条 include 路径 + 2 行注释**（`R1FinishEvidence.r1.test.ts`、`ClusterTreeStateIntegration.r1.test.tsx`），无既有条目删改 | ✅ 符合"G1 lead 单点登记 2 行" |
| `u0_subagent_state.py` | SHA256 `58f775cb…` 与改前快照**完全相同**（23705B） | ✅ 零改动 |
| `clusterTree.ts` | SHA256 `b60b5568…` **相同**（14034B） | ✅ 零改动 |
| `useRunningDelegatedSessions.ts` | SHA256 `1eae3db8…` **相同**（5885B） | ✅ 零改动 |
| 实际发生变更的文件 | 27 项：生产 5（synthesizer / callbacks / subagentState / EurekaAgentService / Trigger）+ 测试 9 改 + 新增 4 测试 + vitest.config + 证据域 | ✅ 与计划写面一致（无越界） |

### 3.5 残余诚实性 → **通过**

`G1_REPORT.md §7` 六项残余（MDLT 未跑 / 块层 vs registry / `asOf` / 11 文件 project 口径 / `_seen_busy` 生命周期 / R2–R5 未启动）与各叶 §残余（`wp-a §5` 4 条、`wp-b §7` 5 条、`wp-c §9` 4 条、`integration §5` 3 条、`r4-0 §8` 5 条）逐条核对：

- **未被写成闭合**：G1 §0 明写「不宣称 W1-β 闭合」；`tasks.md:215-224` 用「叶级可判闭合（待 GN-004/主线程核验）」三值口径 + 残余 4 条；`current-note:149` 写「R1 组叶级可判闭合；W1-β 未闭合；下一步 = GN-004 → R2∥R3」。
- **披露到位**：`wp-c §9` 主动登记「`r15bc.test.ts` 不在 pre 快照范围」；`wp-b §4.2` 主动登记 11 文件 project 偏离；`wp-b §5.4` 主动登记 `SubagentRestoredReplay` 为「改前既有红」（并有红日志佐证）。
- **未发现**「把残余写成闭合」或「不可判定伪装为通过」。

### 3.6 R4-0 零行为 diff → **通过（抽样复算）**

| 声称 | 我的独立复算 | 判定 |
|---|---|---|
| 7 files / 45 passed，基线=改后且用例集合相同 | 解析 `vitest-baseline.log` 与 `vitest-final2.log` 的 45 条 `✓` 用例名（file+tests 名）做集合差：**only baseline = 0，only final = 0**，两侧均 `Test Files 7 passed / Tests 45 passed` | ✅ |
| 薄壳/导入面保持 | `ClusterTreeIso.tsx`（109 行）仍 `export interface ClusterTreeIsoProps` / `export const ClusterTreeIso` / `export default ClusterTreeIso`；`ClusterTreePanel.tsx` SHA256 `bcf6a167…` 与快照**相同**（未改） | ✅ |
| 未改视觉（图例/锚点不删） | 从 `snapshots/pre/r4-0/.../ClusterTreeIso.tsx` 提取 `data-*` 锚点名（50 个），对 8 个新文件并集比对：**missing = []、added = []**；`LegendCube` 仍存在于 `ClusterTreeHud.tsx`（未删） | ✅ 结构性零漂移 |
| typecheck 0 | `typecheck-*.log` 为 **0 字节**（无内容），仅报告声明 rc=0；本次审查独立复跑 `tsconfig.web.json` = rc 0 / 0 error | ⚠️ 原始日志本身不承证（P2-3） |
| 越界改视觉 | 未见图例删除、状态语法替换、文案改动；R4-0 自述 1 处真实差异（空态 `HeaderHint`）**已自行发现并修正**，属诚实披露 | ✅ |

### 3.7 审查自身可复现性 / 器械自检

- 器械自检（观测动作发生性）：本审查的每次复跑均取 rc + 计数 + 用时（见 §2「独立复跑」），非"未见异常即通过"。
- 红先证：抽查的每条新判据都有反事实腿（`F-C1-BIRTH-COMPLETE-NEG-01`、`R1-C1-A3-N1`= `it.fails`、`R1-4-A7-04`= `it.fails`、`R0GREEN-*` 对照），非恒真。
- 我的检查脚本与输出可复算（命令已列 §2；脚本置于临时目录，不入仓）。

---

## 4. 结论等级

### **警示放行（CAUTION-PASS）— P0 = 0**

**无阻断项**。逐条排除 P0 判据：

| P0 触发器 | 是否命中 | 依据 |
|---|---|---|
| 报告声称绿但日志不成立 | ❌ 未命中 | 5 个合并批 + 4 个 RED/GREEN 逐份核对，计数/形态/文件名全部对得上；且关键批由本审查**独立复跑**复现（16 / 32 / 50 / typecheck 0） |
| 旧测试被静默削弱 | ❌ 未命中 | 9 个反向锁文件逐条 diff：引文在位、断言未放宽、并新增负例；`SubagentRestoredReplay` 的期望变**强**且有改前红日志佐证 |
| 越界写 `public/` / 内核 | ❌ 未命中 | `public` 命中项 mtime 早于本批；`opencode` 6374 文件 0 命中 |
| 把残余写成闭合 | ❌ 未命中 | G1 / 三叶 / integration / r4-0 / tasks / current-note 六处均用三值口径并显式列残余 |

**SOFT_BLOCK 三类均未触发**：SB-A（方向偏离）无——R1 四处落地与计划 §2.1 工作包一一对应；SB-B（假闭合证据）无——实体文件/测试输出与声明一致；SB-C（批量模板化确认）不适用（本批无 `[V]` 人类确认节点）。

### P1（需在下一检查点前处理，或由人类裁定接受）

- **P1-1 两个被改测试文件无改前快照 ⇒「逐字引文」不可复算、回退点不成立**
  `SubagentReloadRestoreDedup.f19r4b.test.ts`、`EurekaAgentService.r15bc.test.ts` 均在本批被改（mtime 23:55:31 / 23:48:44），但**不在** `snapshots/pre/MANIFEST.sha256.json` 的 30 文件清单内。
  - `wp-c §9` 已登记 `r15bc`（诚实）；但 `wp-b §5.3` / `G1_REPORT §6` **未登记** `f19r4b` 的快照缺口。
  - 后果：`G1_REPORT §8`「各叶回退 = 用对应快照覆盖自身写面」对这两个文件**不成立**；其"旧期望逐字引文"无法独立核验（我只能确认现状引文存在、断言未放宽）。
  - 建议：补两文件改前副本入快照域，或把 `G1_REPORT §8` 改为「4 文件（含 f19r4b / r15bc）回退依据 = 引文替换」。
- **P1-2 R1-3 的语义后果未登记：DB-only/缺席行不再自动收口**
  翻转后，`治理真无记录 + busy 不含 + 守卫 null` 恒返回 `unknown`。`gateState.ts:620`（`status === 'unknown'` ⇒ fail-closed）与 `mapMadokaStatus('unknown') → null`（no-op）已核对成立，但**这些行将不再像以往那样被结算为 succeeded**；其对 UI（委派区行是否长期滞留/永不消失）的影响未在残余中显式登记，仅由"通道 B 未跑"间接覆盖。建议 R5/R2 消费面显式评估（或登记为"已知语义后果"）。
- **P1-3（已登记，确认不升级）块层可能长期落后于 registry**
  `consumeRestoredAuthorityStatus` 只写 registry，不回写块层 `DONE→WRITING`，故 A5 判据只覆盖 registry 面。`wp-b §7-2` + `G1_REPORT §7-2` 已显式登记为残余，**不算隐瞒**；但须在 R1-4/R2 面向"块层一致性"补判据，否则同一 child 的块显示与投影可能分叉。
- **P1-4（留痕）变更档 `20261023_模块0_R1状态真相批.md` 与执行状态不同步**
  §三「实现步骤」6 个 checkbox **全部未勾选**（实际已执行），§四 仍为"预期效果"且无「实际修改 / 测试结果 / 经验教训」章节，frontmatter `status: 进行中`。依 `rules-6 §三/§5.2` 须在审查/批准后补齐结果章节并推进状态（当前"进行中"在待审阶段尚可解释，但不应在交付前保持未勾选）。

### P2（观察项）

- **P2-1 typecheck 日志不含 exit code**：`run_typecheck.py:39` 在无输出时无条件写 `(no output = 0 error)`，若某次真实 exit≠0 而输出为空，该文案会误导。建议日志头统一写 `exit=<code>`。本次已由独立复跑补强。
- **P2-2 误跑日志残留**：`integration/logs/green_a7_integration.log` 实为启动错误（`No projects matched the filter "rerun_after_typefix"`），与真正的 `green_a7_integration_after_typefix.log` 并存，易误读；建议标注或移入 `logs/obsolete/`。
- **P2-3 R4-0 的 typecheck 日志为 0 字节**，且复算脚本（`r4_0_harness.py` / `r4_0_static_equiv.py`）在临时目录不入仓 ⇒ 该叶 typecheck 证据**本身不自承证**（我用独立复跑补上）。建议把 harness 与 `exit/--listFiles` 摘要落证据域。
- **P2-4 `has()` 追补的 RED 形态 = `TypeError: reg.has is not a function`**（非 `AssertionError`）。`wp-b §9.2` 已如实披露。对"新增方法"属合理红形态，但与 §4.13「红先证 = 期望 AssertionError」字面口径有差；建议 M13 口径补一句"新增 API 允许 TypeError 形态并须显式标注"。
- **P2-5 11 个 service 测试以 `renderer` project 复跑**（不在 `renderer-browser` 白名单）。已披露；这些文件本来就是 renderer 项目常态运行，非本批降级。但与 `AGENTS §4.8`「renderer 测试只走 renderer-browser」字面口径存在张力，建议后续单点扩白名单（需人类/lead 授权改 config）。
- **P2-6 桥侧旁路仍在**：`u0_subagent_state.map_kernel_event('session.idle') → succeeded` 及 `_seen_busy` 未 idle 条目的生命周期（`wp-a §5-2/§5-4` 已登记）。若未来有其它调用方直连该映射，仍可产生无 busy 的 succeeded；建议在 R2/R5 收口时点补判据。

---

## 5. 未独立验证项（不得当作已证伪）

1. **`tasks.md`（00:09:02）与 `current-note.md`（00:09:14）的写入主体**：内容含「主线程独立复跑」段且时间戳晚于 `G1_REPORT`（00:07），**推定为根线程回填**；因工作区 `main` 无 commit（`git log` = "does not have any commits yet"），**无法用 diff 证明 G1 lead 未写 `.trae/specs/**`**。我只能证明：被改文件数量 = `tasks.md` 一件，且其内容不含越权闭合声明。
2. **两文件"逐字引文"**（`r15bc` / `f19r4b`）：无改前快照，**无法复算引文是否逐字**；只能确认现状引文存在且断言未放宽（P1-1）。
3. **R4-0 的 154 条 CSS 声明 / 75 条文案"全量同多重集"**：仅抽样复算 `data-*` 锚点（50/50 无缺失）与 45 用例集合（集合差 0）；**未逐条比对全部 CSS/文案**。
4. **通道 B（MDLT）/ 真机**：本批与本次审查均未跑；真实 SSE 下「出生→busy→idle」「出生→idle（短任务）」的帧序、真实核 busy 表、reload 冷启动、树 DOM 实机行为 = **当前不可判定**（执行者已如实登记，归 R5）。
5. **R1-3 对 UI 的实际影响**（行永久滞留/消失时机）：未做真机观测；只做了静态消费面核对（`gateState.ts:620` fail-closed、`mapMadokaStatus('unknown')→null`）。
6. **`r15bc` 未进入 G1 合并批**：只在叶级 `wp-c/green_main_r15bc.log`（15 passed）跑过；`final_batch_main` 的 6 文件不含它（报告表未声称含，故非误报，但合并批覆盖面确实少一件）。

---

## 6. 后续动作

1. **可继续**：R1（含 R4-0）在本检查点判「警示放行」，可进入 R2 ∥ R3 的规划与派发；但 R2/R3 **必须**消费本组三口径：终态必须带证据 / `unknown` 一等终态 / 缺席 fail-closed。
2. **P1 需处理**（在 R1 正式闭合登记前）：
   - P1-1：补 `f19r4b` / `r15bc` 改前副本入快照，或修订 `G1_REPORT §8` 回退口径；并在报告中登记 `f19r4b` 缺口（`r15bc` 已登记）。
   - P1-2：把「DB-only/缺席行不再自动收口」的 UI 语义后果写入残余或 R5 用例。
   - P1-3：在 R1-4/R2 补「块层一致性」判据，或显式延后并标注归属。
   - P1-4：变更档补齐「实际修改 / 测试结果 / 经验教训」+ 勾选实现步骤 + 推进 `status`。
3. **人类裁定点**（本审查不替代）：R1 组是否按「叶级可判闭合（警示放行级）」登记闭合 —— 属价值判断/验收，归人类。
4. **送达要求**：本审查 P1-1/P1-2 为 **SOFT_BLOCK 三类之外的观察项**（SB-A/SB-B/SB-C 均未触发），须由执行者/根线程在 `question` 或收口报告中呈现给人类知悉后再推进 R2/R3。

---

## 附：审查可复现命令

```powershell
# 独立复跑（本审查实际执行）
python C:\Users\jopsa\AppData\Local\Temp\opencode\gn004_r1_verify.py tests   # 16 passed / 32 passed / 50 passed
python C:\Users\jopsa\AppData\Local\Temp\opencode\gn004_r1_verify.py tc      # web rc=0 / node rc=0

# 快照对账（30 文件 SHA256）
python -c "import json,hashlib,os;m=json.load(open('test_reports/f27/r1/snapshots/pre/MANIFEST.sha256.json',encoding='utf-8'));[print('SAME' if hashlib.sha256(open(p,'rb').read()).hexdigest()==v['sha256'] else 'CHANGED',p) for p,v in m.items()]"

# 写面扫描（public / opencode）
# 见 §3.4；opencode 6374 文件 0 命中
```
