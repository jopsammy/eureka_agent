# N13-FIX · 终止记录→UI 投影 5s 延迟：根因 / 修复 / 复测

> **身份**：N13-FIX（f34 终止→UI 投影延迟根因/修复叶）｜2026-11-08｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096 / 共享桥 8770 / 人类 Cherry 23333 只读 attach）。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md`；`w5l5c_live_brief.md`、`w3i_measurement_design.md`、`w5l5c/**` 证据。读取时间 2026-11-08。
> **写面**：本文件 + `test_reports/f34/w3i/n13fix/**`（launch/log/F40 证据）+ `test_reports/f34/w3i/w5l5c/n13fix/**`（timeline）+ 产品码：`modules/模块12_集群树可视化/src/domain/state.ts`、`cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts`、`cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` + 两个测试文件。**未改** public / current-note / 用户 DECISION_SHEET / 共享核 / 共享桥 / 人类 Cherry；**未改跨进程契约**（无 s0601）。
> **性质**：根因 + 修复 + 实测。**不宣称 T3-5 闭合、不宣称 <300ms 达标、不据残差判产品终态、不批 2G/预终止。** 六值 `PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT` 按 F40。

---

## 〇、首屏结论（诚实）

1. **根因已钉死（两条结构性缺陷，非单点）**：
   - **缺陷① 慢链**：集群树节点的「已终止」投影依赖 `eureka:cluster-terminal` 事件，而该事件由 `useClusterTreeActions` 在 **`await clusterTerminateNode(...)` 全量返回之后**才派发（含整棵级联，实测 +2.25s）；**目标确认即达**的快速终态帧（`subagent-terminal`，+0.3s）**未接入** `terminalFacts`。
   - **缺陷② 陈旧快照覆盖**：`stateOfChild = runStateFromOwnActivity(...) ?? stateOfChildStatic`，**stale 子树活动快照**（在 `confirmedAt` 附近/之后采集、仍报 busy）会把已确认终态**压回 running**，直到 1500ms 轮询刷新。
   - **证据（W5-L5c 主进程日志 general_g1 idx0）**：`t_decide 04:50:08.512 → t_record(confirmedAt) 04:50:11.100 → F20 terminal frame emitted 04:50:11.425 → cascade completed 04:50:13.350（frozenDescendants=[]，纯 busy 快照+核树查询 ≈1.9s）→ DOM flip 04:50:15.276`。record 早于核 message.completed（D_record 恒负），故**不是 guard/record 慢**，而是投影链。
2. **修复（两处，渲染层，事件驱动，无契约变更）**：
   - **A. 帧→事实桥接**：`handleSubagentTerminal` 收到 `cancelled/failed` 帧且携带 `terminalProjection.confirmedAt` 时，**同 tick**派发 `eureka:cluster-terminal`（与全量 IPC 之后那发同事件、同 run 同 endedAt ⇒ `rememberTerminalFact` 幂等），使 `terminalFacts` 在**目标确认**时即收敛，不再等级联 IPC。
   - **B. 终态优先门**：新增 `runStateFromOwnActivityGuarded`；当存在**生效终态事实**且静态终态时，活动快照的 running **不得覆盖**，除非可证新 run（runId 不同，或活动 `observedAt > endedAt + 2000ms` 静默窗之外）。保留 T10「旧终态被新 run 重激活」语义（无事实/新 run 时原样放行）。
3. **复测（最终代码，general 10 + extreme 10 有效）**：**D_total（人类可感主指标）两档 10/10 全部 <1s**，N13「D_total≥1s」缺陷线**不再越过** → 两档判 **OBSERVABLE**（非 PASS）。D_proj 大幅下降但未全 <1s（见 §三）。
4. **未达目标的部分（不掩饰）**：**`D_proj`（record→UI）general 8/10 <1s（2 例 1135.7/1365.7ms），extreme 10/10 ≈1.14–1.36s（全 ≥1s）**；**<300ms 目标未达**；extreme D_proj 残余 ≈ +0.5s（疑为级联负载下帧投递+React commit 延迟，且 `confirmedAt` 在帧发射前 ~0.3s 落戳，构成 D_proj 结构下限）。
5. **重尾 / reload / repeat**：本批**未跑**（时间/资源权衡；W5-L5c 同类曾 4/4 UNDECIDABLE anchor0）⇒ **UNDECIDABLE**。**T3-5 未闭合**；2G/预终止态**当前不可判定**。
6. **清理 PASS、0 崩溃**：5218/9378/23378 全 FREE；共享核 4096(9892)/桥 8770(9636)/Cherry 23333(16492) owner 前后一致；按自记 launcher PID 37264 `/T /F` 精确终止；未按名/端口模糊杀。

---

## 一、根因链（证据 → 代码路径）

### 1.1 实测时间线（W5-L5c 主进程日志，general_g1 idx0）

| 时刻 | 事件 | 证据 |
|---|---|---|
| 04:50:08.512 | 人类点确认（t_decide） | timeline `confirm.decide` |
| 04:50:11.100 | 终止记录确认（`cancelReason.terminal.confirmedAt` = t_record） | timeline `record_info.confirmedAt`；`stop-confirmed` 日志 |
| 04:50:11.411 | 核 `message.completed`（t_kernel，**晚于 record**，D_record=−311ms） | probe 读核 sqlite |
| 04:50:11.425 | **快速终态帧发射**（`F20 terminal frame emitted`，childSessionId=目标，terminal=cancelled） | 主进程日志 |
| 04:50:13.350 | `f27 WP-D subtree cascade completed`（`frozenDescendants=[]`、`children=[]`——空级联仍 ~1.9s：busy 快照 + 核树查询） | 主进程日志 |
| 04:50:15.276 | DOM flip（`data-state=cancelled` / `data-cluster-terminated=true`）= t_ui | probe MutationObserver |

⇒ `D_proj = t_ui − t_record = 4176ms`。分解：**target→fact 缺口（帧未接管，等 IPC 全量）≈2.3s + 陈旧快照轮询 ≈1.9s**。

### 1.2 代码路径（修复前）

- 投影唯一驱动：`useClusterTreeActions.terminateNode` → `await clusterTerminateNode(...)` → **之后**才 `window.dispatchEvent('eureka:cluster-terminal')` → `useClusterTerminalFacts` → `terminalFacts` → `stateOfChildStatic` → `node.state` → DOM。
- 状态合并：`ClusterTreeTrigger.stateOfChild = runStateFromOwnActivity(sessionIdOf(id), subtreeActivities[id]) ?? stateOfChildStatic(id)`；`subtreeActivities` 由 **1500ms** 有界轮询（`subtreeRefreshTick`）刷新；终止后短窗内快照仍报 busy ⇒ running 覆盖终态。
- 快速帧 `subagent-terminal` 仅被 `AgentSessionMessages`→`handleSubagentTerminal` 消费（更新 block/registry），**未写 terminalFacts / 未驱动树投影**。

---

## 二、修复 diff（渲染层，事件驱动；无 public/契约变更）

| # | 文件 | 变更 | 语义 |
|---|---|---|---|
| A1 | `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentTerminal.ts` | 新增 `SubagentTerminalFrameProjection`；新增 `bridgeTerminalFrameFact()`；`handleSubagentTerminal` 受理后对 `cancelled/failed` + 合法 `confirmedAt` 帧派发 `eureka:cluster-terminal`（同事件复用，幂等） | 目标确认即投影；不再等级联 IPC；`succeeded`/缺 projection/非法时刻不桥接（fail-closed） |
| A2 | `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/subagentTerminal.test.ts` | +2 案（桥接正/负 + 红先证反事实） | — |
| B1 | `modules/模块12_集群树可视化/src/domain/state.ts` | 新增 `ActivityOverrideGate` / `TERMINAL_FACT_ACTIVITY_GRACE_MS=2000` / `runStateFromOwnActivityGuarded` | 生效终态下 stale 快照不得压回 running；runId 不同或超静默窗的新 run 仍可重激活 |
| B2 | `cherry-studio-v1.9/.../components/ClusterTreeTrigger.tsx` | `stateOfChild` 改用 `runStateFromOwnActivityGuarded`（传入 `terminalFacts[id]`） | 终态优先 |
| B3 | `modules/模块12_集群树可视化/src/__tests__/f39NodeActivity.test.ts` | +7 案（stale/静默窗/runId 新 run/时间新 run/无事实保留/无自带 run/红先证） | — |

**不变量保留**：帧载荷校验 fail-closed、禁降级（DONE/FAILED/CANCELLED 保护集）、`rememberTerminalFact` 单调幂等、T10 run incarnation（新 run 不同 runId 或超静默窗仍覆盖）、无 `public/` 改动。

**测试**：module12 domain `25/25 pass` + `tsc --noEmit RC0`；cherry `subagentTerminal.test.ts` `22/22 pass`（含新增 N13 桥接两案与红先证）。

---

## 三、修复前后数据（ms；最终代码实测）

> 采集：复用 W5-L5c collector（`probe_w3i_measure_c.py`）经 **F40 唯一入口** `test_entry_adapter.py`（case≤120s / whole≤300s `--approved-overrun` / stall30s）。样本目录 `test_reports/f34/w3i/w5l5c/n13fix/{general_r2b,general_r3,general_r4,extreme_e1,extreme_e2,extreme_e3}`；F40 证据 `test_reports/f34/w3i/n13fix/*_f40/`。**r1b 属 add-grace 前代码，不计入最终集。**

### 3.1 修复前（W5-L5c 基线，同口径）

| 档 | 指标 | n | min | max | mean |
|---|---|---|---|---|---|
| general | D_proj | 10 | 3733.5 | 7181.4 | **5063.0** |
| general | D_total | 10 | 3370.5 | 6845.4 | **4636.2** |
| extreme | D_proj | 11 | 2990.0 | 11489.3 | **5408.3** |
| extreme | D_total | 11 | 1844.0 | 10671.3 | **4579.7** |

### 3.2 修复后（最终代码）

**general（n=10 有效；另 2 UNDECIDABLE=器械 inject_failed）**

| 指标 | n | min | p50 | mean | max |
|---|---|---|---|---|---|
| D_abort（仅归因） | 10 | 1971.2 | 2290.1 | 2306.7 | 2789.6 |
| D_record | 10 | −552 | −382.5 | −395.3 | −320 |
| **D_proj（record→UI）** | 10 | 777.8 | 873.9 | **924.5** | 1365.7 |
| **D_total（人类可感）** | 10 | 422.9 | 464.1 | **529.2** | 993.7 |

**extreme（n=10 有效；另 2 UNDECIDABLE=器械 inject_failed/ui_anchor_zero）**

| 指标 | n | min | p50 | mean | max |
|---|---|---|---|---|---|
| D_abort（仅归因） | 10 | 2503.5 | 2866.6 | 2908.1 | 3547.7 |
| D_record | 10 | −887 | −739.5 | −760.5 | −676 |
| **D_proj（record→UI）** | 10 | 1138.3 | 1286.4 | **1268.0** | 1364.8 |
| **D_total（人类可感）** | 10 | 416.1 | 483.0 | **507.5** | 622.8 |

### 3.3 判定（按 w3i_measurement_design 阈值 + probe judge）

- **D_total**：general 10/10 `<1s`（max 993.7）；extreme 10/10 `<1s`（max 622.8）⇒ **N13「D_total≥1s」缺陷线不再越过**；两档整体 **OBSERVABLE**（300ms–1s，非 PASS）。
- **D_proj**：general `8/10 <1s`（2 例 1135.7 / 1365.7）；extreme `0/10 <1s`（≈1.14–1.36s，均 ≥1s）。**严格「record→UI <1s」在 extreme 未全达标**；`<300ms` 目标两档均未达。
- **D_record** 恒负（record 早于核 message.completed，与基线同向）⇒ 记录链不慢；**D_abort**（1.97–3.55s）未变/与基线同量级 ⇒ 本次修复只动投影链，未动中止传播。

### 3.4 改善幅度

- general：D_proj 5063 → 924.5（**−82%**，≈5.5×）；D_total 4636 → 529（**−89%**，≈8.8×）。
- extreme：D_proj 5408 → 1268（**−77%**，≈4.3×）；D_total 4580 → 507（**−89%**，≈9.0×）。

---

## 四、残余（显式，不掩饰）

| # | 残余 | 证据/判读 | 性质 |
|---|---|---|---|
| R1 | **D_proj extreme ≈1.27s ≥1s**，general 2/10 ≥1s | §3.2；`confirmedAt` 在帧发射前 ~0.3s 落戳（D_proj 结构下限）+ 级联负载下帧投递/React commit | 产品面残余；`<300ms` 未达 |
| R2 | **D_proj 下界**：t_record 早于 kernel idle（D_record<0），帧发射已在 record 后 ~0.3s；D_proj 无法低于「帧投递+commit」实际链时延 | §1.1 | 结构性下限；若要 <300ms 需改「record 落戳时刻 = 帧可消费时刻」的语义（跨进程时序，另案） |
| R3 | **重尾/reload/repeat 未跑** | 本批未执行；W5-L5c 同类 4/4 UNDECIDABLE(anchor0) | **UNDECIDABLE**（样本不足） |
| R4 | 器械事件：每轮 1–2 例 `inject_failed` / `ui_anchor_zero` | F40 stdout；非产品红/绿 | 器械/时序（不判产品） |
| R5 | **T3-5 闭合 / 2G / 预终止态** | 未宣称 | **UNDECIDABLE / 未评估** |

---

## 五、复测设置、器械自检、资源与清理

- **前置（launch_n13fix.py）**：avail 14024MB；instance 5218/9378/23378 FREE；shared 4096/8770/23333 在线；launcher detached+无窗。dev-45 ready 后 warm-up ~60–90s（冷启 renderer 重，首轮 eval 超时属器械/时序，非产品）。
- **F40**：唯一入口 `test_entry_adapter.py`；每 case `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref <run>`（≤5min，符合 §4.13/§4.16）；stall 30s；child 无窗。
- **红先证**：各 timeline 内建 `red_first()`（GREEN 170=PASS；RED 1500=DEFECT；RED 500=OBSERVABLE；RED anchor0 / 无核 / 时钟偏差=UNDECIDABLE；非恒真）`all_ok=true`；新增单测内含反事实红锚。
- **器械自检**：有效样本均满足 kernel/guard/ui/clock 四面（probe judge selfcheck）；`inject_failed`→UNDECIDABLE（未判产品红/绿）。
- **崩溃**：`dev45_n13fix_stdout.log` 崩溃/Redux 超时行计数 **0**。
- **清理**：launcher 37264 `/T /F` 精确终止（含 electron 36924 / vite 36176 及子 PID）；instance 三口干；shared owner 前后一致（4096=9892 / 8770=9636 / 23333=16492）；未按名/端口模糊杀。

---

## 六、三段交接（rules-5）

### (1) 工程过程
读齐指定输入 → W5-L5c 分段 + 主进程日志定位两条投影缺陷 → 实现 A（帧→事实桥接）+ B（终态优先门）+ 单测（module12 25/25、cherry 22/22、tsc RC0）→ 起 dev-45 → 首轮冷启 eval 超时（器械/时序，重启+warm-up）→ add-grace 后重启 → general r2b/r3/r4（10 有效）+ extreme e1/e2/e3（10 有效）→ 聚合 → 精确清理 → 本简报。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| 根因定位（两条缺陷，含日志证据） | **已闭合** |
| 修复 A（帧→事实桥接）+ 单测 | **已闭合** |
| 修复 B（终态优先门）+ 单测/typecheck | **已闭合** |
| general ≥10 复测 | **已取得（10 有效；D_total 10/10<1s；D_proj 8/10<1s）** |
| extreme ≥10 复测 | **已取得（10 有效；D_total 10/10<1s；D_proj 10/10≈1.14–1.36s）** |
| 目标 <300ms | **未闭合（未达）** |
| 重尾/reload/repeat | **未闭合（未跑；UNDECIDABLE）** |
| T3-5 闭合 | **未宣称（UNDECIDABLE 长尾）** |
| 清理 / 共享面 | **已闭合（owner 前后一致）** |

### (3) 最终结果 / 接续入口
- **产物**：本文件；`test_reports/f34/w3i/n13fix/{launch_n13fix.py,launch.json,dev45_n13fix_stdout.log}`；`test_reports/f34/w3i/n13fix/{general_r1b,general_r2,general_r2b,general_r3,general_r4,extreme_e1,extreme_e2,extreme_e3}_f40/**`；`test_reports/f34/w3i/w5l5c/n13fix/{general_r2b,general_r3,general_r4,extreme_e1,extreme_e2,extreme_e3}/timeline.json`；产品码 3 文件 + 测试 2 文件。
- **接续（若要把 D_proj 压到 <300ms）**：① 评估把 `terminalProjection.confirmedAt` 落戳与「帧可被 renderer 消费」对齐（跨进程时序语义，可能需 s0601/人类裁决）；② 定位 extreme 残余 +0.5s（帧投递/IPC 队列 vs React commit；建议 renderer 侧时间戳探针，不改语义）；③ 重尾/reload/repeat 需先补齐 anchor0 器械再测。
- **不得**把 2 例 UNDECIDABLE 当产品红/绿；**不得**据 D_total<1s 宣称 T3-5 闭合；**不得**把 OBSERVABLE 写成 PASS；**不得**批 2G/预终止。

---

*N13-FIX｜2026-11-08｜dev-45 offset 45｜根因=慢链(帧未接入,等级联IPC)+陈旧活动快照覆盖｜修复=帧→事实桥接+终态优先门(渲染层,无契约变更)｜general 10 + extreme 10 有效：D_total 20/20 <1s (OBSERVABLE)，D_proj general 8/10<1s、extreme≈1.27s｜<300ms 未达、重尾 UNDECIDABLE、T3-5 未闭合｜清理 PASS、共享面 owner 前后一致｜0 崩溃*
