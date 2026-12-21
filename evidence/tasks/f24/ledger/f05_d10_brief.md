# F05-D10 · B03-D10 组合修复 brief（生产侧时序 + 消费侧兜底）

> **角色**：F05-D（人类裁决 F-05 = D 组合）。**日期**：2026-11-08。
> **入口**：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）。
> **写面**：产品码（模块0 两文件 + cherry `EurekaAgentService.ts`）+ 测试码；证据域 `test_reports/f24/d10_fix/**`；brief = 本文件（+ `.trae/specs/f24-golden-baseline/ledger/` 副本）。
> **未触碰**：`23333`（人类 Cherry）、`public/**`、`current-note.md`、用户 `DECISION_SHEET.md`；**共享核 4096 / 共享桥 8770 全程未重启/未替换**。
> **不宣称**：B2 / GB1 / 136↔65 / 基线可信闭合。**不伪造 PASS**；FAIL/BLOCKED/UNDECIDABLE 未写成 PASS。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 通道 A（F40） | **PASS 2/2**（python pytest 全文件 31 passed + vitest 3 文件 49 passed），wall 14.963s |
| 红先证（判据非恒真） | Python：异步延迟基线=0（红侧）/ 同步落地=1（绿侧）pair；TS：R-D10 去掉兜底 ⇒ FAIL（registerChildSession=0），恢复 ⇒ PASS（captured `consumer_redfirst_red.log` / `_green.log`） |
| typecheck:node | **PASS**（tsgo exit 0） |
| 通道 B（MDLT，offset 47，真实委派） | **PASS 3/3 新实例**（v2/v4/v6）；oracle `LIVE1_DOM=true / LIVE2_backfill=true / LIVE3_DB=true / GREEN=true`；parent/child 行 source=governance、委派区可见 |
| 生产侧同步补发 | **单测验证**；**未 live 生效**（共享桥 8770 未重启，仍跑旧码）——见 §五残余 |
| settled-drop 路径 | 通道 A 确定性红→绿（R-D10）；live 侧已用 broadcast 修复 v1 暴露的「DB 已愈但 DOM 空」断点，但**未再捕获到 post-fix DROPPED(settled) 的 live run**（时序竞态），诚实登记 |
| 清理 | 自起 launcher PID（5292 / 23324）`/T /F` 精确树杀（不按名）；5220/9380/23380 全 FREE；共享 4096=21340 / 8770=14904 / 23333=[] owner 前后不变 |
| 墙 | 通道 A case ≤120s；MDLT case 115.313s（v6）/116.196s（v2）/114.281s（v4）≤120s；whole 300s（`--approved-overrun --approval-ref f05d10mdlt`）；无 P0 |

---

## 一、四锚已读 + 输入

- **四锚已读（委派声明）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`.trae/specs/f24-golden-baseline/`）+ `note.md`。本叶按 F-05 裁决执行，不宣任何支线闭合。
- **同读**：`PRE_LIVE_DESIGN_FORKS.md` F-05；`f24_d10_review_brief.md`；`w6g1j_live_brief.md`；D10 证据 `test_reports/f24gb/w6_d10_review/**` + `test_reports/f24gb/channelB/live/d10_recheck_offset.py`；U0 `u0_governance_consumer.py` / `u0_http_bridge.py`；cherry `EurekaAgentService.ts`（turn-listener / relay / SessionRelay）与 `SessionService.ts::registerChildSession`；F40 README。
- **裁决口径**：产品红先证；器械红不得转产品红；FAIL/BLOCKED/UNDECIDABLE 不写成 PASS；不改 oracle。

---

## 二、根因（复核 brief 原文，未改）

B03-D10 产品红：E28 归属补发经桥侧 `asyncio.create_task(_run())` **异步**投递；补发 `subagent-start` 到达时，同回合 `text.ended→step.ended` 已把 turn 标 **settled** → turn-listener `DROPPED(settled)` + relay `SKIPPED(active-turn)` ⇒ `handleSubagentStart` 未执行 ⇒ `registerChildSession` 未调用 ⇒ 委派区「暂无委派」+ DB 孩子 `parent_session_id=null`。

责任面：生产侧 `u0_governance_consumer.py::_backfill_ownership_publish`（异步投递时机）；消费侧 `EurekaAgentService.ts` turn-listener settle 门（`DROPPED(settled)`）/ relay active-turn 门 / `registerChildSession`（`SessionService.ts:733` 幂等补锚）。

---

## 三、实现（D 组合最小修复）

### 3.1 生产侧（减少补发晚于 settle）——模块0

**`modules/模块0_核适配层/u0_governance_consumer.py`**
- `_STATE` 新增 `"bus_publish_sync_fn": None`；`configure(...)` 新增同名参数并保存（None 不覆盖，与 `bus_publish_fn` 同语义）。
- 新增 `_publish_subagent_event_sync(session_id, event)`：与 async 版同构（sessionID 定向注入 + probe + 失败降级），但直接调 `bus_publish_sync_fn`。
- `_backfill_ownership_publish`：**绑定同步发布回调时，在 `feed_kernel_event` 同一调用栈内同步写帧**（先 start 后 finish），保证补发帧先于后续 settle 事件入流；未绑定时回退原 `create_task` 异步路径（行为不变）。

**`modules/模块0_核适配层/u0_http_bridge.py`**
- `configure_governance(...)` 增 `bus_publish_sync_fn=_sse_bus_publish_sync`（桥侧同步核心，本身全同步、微秒级帧写出；S4.5 T8 已证 `feed_kernel_event` 上下文直调安全）。

> ⚠️ **本轮约束「共享核/桥不重启」**：上述生产侧改动**只经单测**；运行中的共享桥 8770 仍是旧码，live 未加载该同步路径（见 §五）。

### 3.2 消费侧（兜底最终一致）——cherry

**`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`**
- turn-listener `settled` 分支：`subagent-start` 不再纯 `return`，改调 `sessionRelay.reconcileSubagentStart(event, kernelSessionId)` 做**幂等账本补登记**（不向已 settle 的 turn 发射 turn chunk，不改既有 turn 语义）。
- `SessionRelay` 新增 `public reconcileSubagentStart(event, parentKernelSessionId)`：
  1. 复用 relay 幂等登记链 `handleSubagentStart`（`registerChildSession` 按核 child id 幂等补锚 + `registerChildRelay` + 流桥 + 向父会话 bus 具现帧）；
  2. 成功后 `broadcastSessionsListChanged(agentId)`（**动态 import** `./channels/sessionStreamIpc`）——settled 后 renderer 多已不在本会话总线订阅上，subagent-start 帧可能 no-subscriber 丢弃、`SUBAGENT_MANIFESTED` 不发；列表变更广播触发 renderer `useChildSessions` 幂等 BFS reload（`onSessionsListChanged` 通道，60ms 去抖），DB 权威行回填委派区。
  - **动态 import 理由**：`sessionStreamIpc` 反向 import 本模块，静态 import 成 TDZ 环（§4.8 零容忍，实测 `Cannot access 'terminalRecordListeners' before initialization`）；调用期两模块均已求值，动态加载安全。

> 未改 `SessionService.ts`（`registerChildSession` 既有幂等补锚逻辑已足够：命中 `agent_session_id` 且 `parent_session_id===null` 时补锚 + `source=governance`）。

---

## 四、测试（通道 A 过饱和 + 红先证）

### 4.1 Python（`test_u0_governance_consumer.py`，全文件 31 passed）
- `test_e28_backfill_async_deferral_baseline_red`：**红侧基线**——有 running loop 且未绑同步发布时，`feed_kernel_event` 返回时补发未落（`len==0`），钉住 D10 的异步延迟机理。
- `test_e28_backfill_sync_publish_lands_within_event`：**绿侧**——绑同步发布后，`feed_kernel_event` 返回前 start/finish 已落、`sessionID`/`childSessionId` 正确。
- `test_configure_accepts_sync_publisher`：`configure` 接受并保存 `bus_publish_sync_fn`，未传不覆盖（契约/兼容）。
- 回归：`test_b7_bridge_integration.py` + `test_f37_terminal_fallback.py` + `test_u0_governance_submission.py` = **91 passed**。

### 4.2 TypeScript（`EurekaAgentService.d10SettledReconcile.test.ts`，3 tests；含回归 49 passed）
- `R-D10 红→绿`：同一 tick 内先 dispatch `step.ended`（settle）再 `subagent-start`（微任务未 flush ⇒ settled 真、activeTurns 仍在，确定性复现 D10）→ 断言 `registerChildSession(cherry-d10, ses-child-d10, Homura)` 被调用 + 向父会话 bus 投递 `subagent-start` 帧。
- `G-D10a`：settled 后非 `subagent-start` 事件不触发登记。
- `G-D10b`：settled 后缺归属 `subagent-start` fail-closed，不登记（不静默挂根）。
- **红先证**：临时移除兜底 → `R-D10` 失败（`registerChildSession` 0 次，`consumer_redfirst_red.log`，exit 1）；恢复 → 3 passed（`consumer_redfirst_green.log`，exit 0）。
- 回归：`delegationBackfill.test.ts` + `timing.test.ts`（46 passed）+ 本文件（3）= **49 passed**。

### 4.3 F40 证据（唯一入口）
- `test_reports/f24/d10_fix/adapter_channelA_v3/{channelA_pytest,channelA_vitest}/`（9 件证据齐）：**PASS 2/2**，total_wall 14.963s。
- runner：`run_pytest_d10.py` / `run_vitest_d10.py`（直调 node.exe + `--pool=forks --singleFork --no-file-parallelism` 降 RSS，避免重载 runner 的 1024MB 资源门；仍是 F40 入口）。
- `typecheck:node`：`PASS`（`typecheck_node_final.log`，tsgo exit 0）。

---

## 五、通道 B（MDLT，offset 47，真实委派）

前置门：offset 47 领用（`OFFSET_REGISTRY.md`）；5220/9380/23380 领用前 FREE；`launch_instance.py --offset 47` → 三口 LISTEN；`preflight_offset.py` **PASS 14/14**（`preflight_47*.json`）；共享 4096/8770/23333 只读 attach，**未启停/未替换**。

| run | 实例 | verdict | oracle(L1/L2/L3) | t_decide | t_record | t_ui | 路径观察 |
|---|---|---|---|---|---|---|---|
| v2 | 新实例 | **PASS** | T/T/T | 15.74 | 8.33 | 12.71 | 补发在 turn 活跃期 **delivered**（非 settled-drop） |
| v4 | 新实例 | **PASS** | T/T/T | 21.22 | 7.98 | 12.13 | delivered |
| v6 | 新实例 | **PASS** | T/T/T | — | 11.59 | 11.59 | delivered |
| v1（broadcast 前对照） | 新实例 | **FAIL** | F/T/**T** | 21.78 | 12.04 | null | **DROPPED(settled)**：DB 已愈（fallback 生效）但 DOM=0 → 暴露 broadcast 缺口 |

- DB 形态（PASS run）：孩子行 `parent_session_id=<父 cherry>`、`source=governance`、`configuration={"kind":"kernel-mirror","mirror":true}`；委派区 `delegatedN=1`、`body="Delegated · 委派\nNew session - …"`。
- **诚实登记（路径口径）**：3 次 fresh-instance PASS 均为 **delivered**（补发在 turn settle 前到达，走既有 turn-listener 正常登记路径）；`DROPPED(settled)` 计数=0。即 **live PASS 未直接落在 settled-drop 路径**。settled-drop 的登记+具现由通道 A `R-D10`（确定性构造）红→绿承证；broadcast 修复的正是 v1 暴露的「DB 已愈但 DOM 空」。
- `v5` 为**同一长寿命共享桥上的第二次连跑**：`S2:步1` 的 pending/`ownership_republished` 幂等态被前次污染 → 补发不再发生（`mirror row healed 0`）；判 **无效（非产品红）**，不计入。

---

## 六、残余 / 未落（逐条，不伪造）

| # | 项 | 性质 | 处置 / owner |
|---|---|---|---|
| R1 | 生产侧同步补发**未 live 生效**（共享桥 8770 未重启，仍旧码） | 部署缺口（受本轮「桥不重启」约束） | 单测已锁（Python 双跑红绿）；待桥受控重启批（F-03/协调）后 live 复取；owner 模块0 |
| R2 | **post-fix `DROPPED(settled)` 的 live PASS 未捕获** | 时序竞态（旧桥异步路径 + 模型时长波动，delivered/dropped 约 2:1） | settled-drop 路径由通道 A `R-D10` 确定性红→绿 + renderer `useChildSessions` 既有 `onSessionsListChanged`→reload 测试承证；建议桥新码上线后复跑取 settled-drop live |
| R3 | 同一共享桥上连跑多次 D10 会污染 `S2:步1` 幂等态 | 器械/环境（D-T3） | 每次 live 用**新实例**；已登记于本 brief 与 OFFSET_REGISTRY |
| R4 | 委派区标题为「New session - …」而非 `写治理锚点: S2:步1` | 命名口径（非本修复范围） | 属 f29 命名链残余；不影响 D10 oracle（delegatedN>0 即 LIVE1） |
| R5 | onboarding fixture X1/X2（实例 model / onboarding key） | 独立夹具授权点 | 本修复未触；D10 用显式 `model=deepseek:deepseek-flash` 规避 X1 |
| R6 | B2 / GB1 / 136↔65 / 基线可信 | 全局闭合 | **未宣称闭合**；本叶只修 D10 产品红并留证据 |

---

## 七、墙 / 资源

- 通道 A：case 墙 120s（pytest 1.7s / vitest 13.2s），whole 300s（`--approved-overrun --approval-ref f05d10channelA`）。
- MDLT：case 墙 120s（实际 114.281 / 115.313 / 116.196s），whole 300s（`--approval-ref f05d10mdlt`）；未扩 700s；无 P0。
- 资源：adapter RSS ~27MB、child 均 < 1024MB（vitest 直调 node + singleFork 后）；avail ≥ 9.6GB。

---

## 八、清理 / 边界

- 自起 launcher PID（5292 / 23324）`taskkill /PID <pid> /T /F` 精确树杀；**未按名/端口模糊杀**。
- 清理后：5220/9380/23380 **全 FREE**；共享 4096=**21340** / 8770=**14904** / 23333=**[]** owner 前后不变；offset 47 已 append 领用 + 释放两行（`OFFSET_REGISTRY.md`）。
- **未写**：`public/**`、`.anchors/**`、`current-note.md`、`DECISION_SHEET.md`、rules、根 `AGENTS.md`。

---

## 九、三段交接

### (1) 工程过程
读必读（F-05 / D10 复核 / F40）→ 定位生产侧 `_backfill_ownership_publish` + 消费侧 turn-listener/relay → 实现生产同步发布 + `configure`/桥接线 → 实现消费 settled 兜底 `reconcileSubagentStart` + 列表变更广播（动态 import 破 TDZ 环）→ 补 Python/TS 单测与红先证 → F40 通道 A 2/2 PASS → typecheck PASS → offset 47 领用/launch/preflight → D10 MDLT v1(FAIL 对照)/v2/v4/v6(PASS，v5 无效) → 精确清理/释放。

### (2) 交接状态
**D10 产品红修复已落（组合）**：通道 A 2/2 PASS + typecheck PASS；MDLT 3/3 fresh PASS（delivered 路径）；settled-drop 由通道 A 确定性红→绿承证；broadcast 修复 v1 暴露的 DOM 缺口。生产侧同步补发**未 live 生效**（桥未重启），残余 R1/R2 见 §六。**未宣任何全局闭合**。

### (3) 最终结果
改动文件：`modules/模块0_核适配层/u0_governance_consumer.py`、`modules/模块0_核适配层/u0_http_bridge.py`、`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`、`modules/模块0_核适配层/test_u0_governance_consumer.py`、`cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.d10SettledReconcile.test.ts`。证据：`test_reports/f24/d10_fix/**`（`adapter_channelA_v3`、`adapter_mdlt_v{2,4,6}`、`mdlt_out_v{2,4,6}`、红先证日志、`SUMMARY.json`、`ports_before/after.json`、preflight/typecheck 日志）。

---

**声明：本文件不宣称 B2 / GB1 / 136↔65 / 基线可信闭合；不伪造 PASS。未改 oracle；未写 `public/` / `.anchors/` / `current-note.md` / 用户 `DECISION_SHEET.md`；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未按名杀；MDLT 单案未超 120s。生产侧同步补发仅单测生效（桥未重启），settled-drop 的 live 复取列为残余 R2。**
