# F24-D10 复核叶 brief（B03-D10 真伪裁定 + onboarding fixture 设计 · offset 47）

> **角色**：f24 **F24-D10 复核叶**（1 个 live 窗口 offset 47）。**日期**：2026-11-08。
> **入口**：`test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）；`--approved-overrun --approval-ref f24d10review`。
> **写面**：`test_reports/f24gb/**` + `.trae/specs/f24-golden-baseline/{ledger,tasks,note,checklist}.md`（append）+ `OFFSET_REGISTRY.md`（append）。
> **不宣称**：B2 / GB1 / 136 / 基线可信闭合。**不伪造 PASS**；未把 UNDECIDABLE/TIMEOUT 写成 PASS。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| **B03-D10 最终裁定** | **FAIL（产品红 / 真实 FAIL）**——agent 在 **15.8s** 内完成（`main_text="第一步已完成"`，`lastStatus=success`），DOM 与 DB 在完成后 **~98s 仍 false**（100s 观测窗）；主进程日志铁证 `[probe] DROPPED(settled)`。 |
| 上一轮 `D-T4 caveat`（“仍在 reasoning”） | **证伪**：为 **D-T2 器械误读**——旧探针 `lastText` 取 `blocks[0]`（=thinking 块），未取 `main_text` 块。本轮 blocks=`[thinking, main_text]`，主文本已产出。 |
| 红先证（X7 补齐） | **pair_ok=true**（oracle block sha16=`7c94417801e92dbf`）：RED 反事实断言触发 `AssertionError`、GREEN 正向通过、三项判别力检查全过。 |
| 观测窗 | `--poll-s 105`（case wall **114.287s ≤120s**）；t_decide=**15.8s** / t_kernel=**15.8s** / t_record=**null** / t_ui=**null**。 |
| 对 65/136 计数影响 | **无变化**：前轮派生已按 D10=FAIL 计；本轮**确认 FAIL**，路径 FAIL=1、点 FAIL=2（覆盖/严格各 2）维持；**未闭合**、`mapping_verified=false`。 |
| onboarding fixture | X1/X2 根因已定位；给出**可执行修法设计**（测试实例 userData 边界 + 红先证 + 回滚）；改共享 `pw_e2lib` / 产品 = **设计分叉候选，不擅自改**。 |
| 清理 | launcher 4140 `/T /F` 精确树杀；5220/9380/23380 **全 FREE**；共享 4096(29888)/8770(24132)/23333(16492) **owner 前后不变**；offset 47 已释放。 |

---

## 一、四锚已读 + 输入

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-08 全文）+ `note.md`。
- **同读**：`ledger/{f24_shardlive_brief,f24_shard_static_brief,b2_run_20261108_brief}.md`；`test_reports/f24gb/w6_shardlive/**`（`case_verdicts.json` / `selfcheck.json` / `red_first.json` / `defects.json` / `integrity.json` / `counts_recompute*.json` / `adapter_runs/B03-D10_act_settle_r2/**` / `_inspect_*.py`）；`test_reports/_harness/README.md`；原始 oracle `test_reports/f13_t9n_e28_live.py`；scheduler `test_reports/f24gb/channelB/live/run_long_shard_offset.py`；`test_reports/instances/{launch_instance,preflight_offset}.py`（实际位于 `test_reports/f24gb/live_window/`）。
- **决策口径**：修复器械=第一等工作流；器械红不得转产品红；`FAIL/BLOCKED/UNDECIDABLE/TIMEOUT` 不得写成 PASS；不改 oracle。

---

## 二、前置门与环境

- offset 47 领用（`OFFSET_REGISTRY.md` append）；领用前 5220/9380/23380 实测 **FREE**；avail ≈13.6GB。
- `launch_instance.py --offset 47` → launcher **4140**（11:10:22）；三口 LISTEN（runtime pid **24148**；vite 30804）。
- `preflight_offset.py --offset 47` → **PASS 14/14**（instance_ownership / ports_match_spectrum / ports_owned_live / owner_matches_instance / human_cherry_untouched / kernel_api / agent_api / route_agents / textarea_ready / madoka_eureka / provider_model_key / avail_floor / probe_rss / instance_rss）。
  - owners：4096=**29888** / 8770=**24132** / 23333=**16492** / 5220=30804 / 9380=24148 / 23380=24148。证据 `w6_d10_review/preflight_47.json`。
- **共享面只读 attach**：核 4096 / 桥 8770 / 人类 Cherry 23333 全程未启停/替换。

---

## 三、红先证（X7 / D-T1，真实两跑，经 F40）

- **做法**：从原始 `f13_t9n_e28_live.py` 内**逐字提取判定块**（`# ---- 判定 ----` → `GREEN = ...`，dedent 后执行），对合成观测输入跑 oracle，确保语义零漂移。
- **证据**：§八 F40 case `B03-D10_redfirst`（PASS，wall 0.536s）+ `w6_d10_review/static/d10_redfirst_f40.json`。
- **结果**：

| 检查 | 期望 | 结果 |
|---|---|---|
| GREEN（全真源：DOM+backfill+owned+DB governance 且 parent=sess） | `GREEN=true` | ✅ true |
| RED（全空源；反事实断言 `GREEN is True`） | 触发 `AssertionError` | ✅ `AssertionError()` |
| 判别力-1（仅 DOM） | `GREEN=false` | ✅ |
| 判别力-2（DB+backfill，无 DOM） | `GREEN=false` | ✅ |
| 判别力-3（DOM+backfill，无 DB） | `GREEN=false` | ✅ |

- **结论**：判据**非恒真、能红能绿**；上一轮“缺 D-T1 红先证”缺口已闭合。
- **观察（D-T1，不阻断）**：原 oracle `GREEN = dom_ok and backfill_log and db_ok` 未纳入 `owned_republish_probe`（仅 LIVE2 纳入），故 GREEN 可能比 `all(LIVE1,2,3)` 略松；本案例 GREEN=false，不受影响。**未改 oracle**。

---

## 四、D10 live 复核时间线（真 oracle，未放宽）

命令（经 F40）：`d10_recheck_offset.py --execute --offset 47 --poll-s 105`（case wall 114.287s / whole 114.848s / approveref `f24d10review`）。

### 4.1 原始时间线

| 时刻（相对 t0；t0≈11:11:02.66） | 事件 | 证据 |
|---|---|---|
| t=4.42s（11:11:07） | 注入真实 prompt（`insertText+Enter`，`send.ok=true remaining=0`） | `recheck_result.json.t_sent` / `send` |
| 11:11:08 | 内核会话创建 `ses_e46dc9565ffe…` + prompt submitted | 主进程 app log |
| t=8.53s | poll#1：`processing=1`，blocks=`[thinking]` | `polls[0]` |
| 11:11:11.836 | 桥侧 `E28 归属补发`（child=`ses_e46dc9c11ffe…`, owner=`ses_e46dc9565ffe…`）；`subagent-start` 事件 `childSessionId=ses_e46dc9c11ffe… parentSessionId=ses_e46dc9565ffe…` | `backfill_lines` / `owned_republish_lines` |
| 11:11:12 | 核 `session.next.text.ended` → `step.ended` → **turn 被 settle** | 主进程 app log |
| 11:11:12 | **`[probe] DROPPED(settled)`（consumer=turn-listener, type=subagent-start, child=ses_e46dc9c11ffe…）**；relay 路径 `SKIPPED(active-turn)` | 主进程 app log |
| 11:11:12 | `Eureka stream finished`（kernel `ses_e46dc9565ffe…`） | 主进程 app log |
| **t=15.8s**（11:11:18.5） | **t_decide**：`processing=0`，`lastStatus=success`，blocks=`[thinking, main_text]`，**`final_text="第一步已完成"`** | `polls` / `t_decide` |
| t=15.8s | **t_kernel**：主会话 kernel id 不在 `/session/status`（turn 结束） | `t_kernel` |
| t=18.84s…t=113.45s | DOM `delegatedN=0`（body="Delegated · 委派\n暂无委派"）、`db_children=0`、`db_ok=false` **持续 ~98s** | `polls[3..]` |
| **t_record** | **null**（无 governance child 行绑定 sess） | — |
| **t_ui** | **null**（委派区无条目） | — |

### 4.2 真 oracle 结果

```json
{"LIVE1_delegation_dom_entry": false, "LIVE2_backfill_log_evidence": true,
 "LIVE3_db_governance_child_row": false, "GREEN": false}
```

### 4.3 判定层（不改 oracle）

`agent_completed=true`（t_decide=15.8s）且 `GREEN=false` → **`path_verdict=FAIL`**（产品红）。观测窗（105s）在 agent 完成后仍保留 ~98s，排除“窗口截断”。

---

## 五、根因证据（产品侧 drop，非窗口/器械）

三条独立证据同时成立：

1. **主进程消费侧丢弃（铁证）**
   - `[probe] SKIPPED(active-turn)`（consumer=relay, type=subagent-start, child=`ses_e46dc9c11ffe…`）
   - `[probe] DROPPED(settled)`（consumer=turn-listener, type=subagent-start, child=`ses_e46dc9c11ffe…`）
   - 紧随 `Eureka stream finished`（kernel=`ses_e46dc9565ffe…`）。
   - 机理：E28 补发经 `asyncio.create_task(_run())` **异步**投递；补发 `subagent-start` 到达时，同一 `text.ended→step.ended` 已把 turn 标记 **settled**，turn-listener 对 settled turn 的具现事件 `DROPPED(settled)`，relay 对 active-turn 也 `SKIPPED(active-turn)` ⇒ `handleSubagentStart` 未执行 ⇒ `registerChildSession` 未被调用。

2. **DB 形态（孩子未挂父/未正名）**
   - 主会话 `session_1794107462989_c7v9nz1ey` → kernel `ses_e46dc9565ffe…`；`parent=null`；子行查询 `[]`。
   - 孩子 kernel `ses_e46dc9c11ffe…` → 行 `session_1794107466761_4m8vl20mj`，`configuration={"kind":"kernel-mirror","mirror":true}`，`parent_session_id=null`，`source="user"`。
   - 本轮**无新增 governance-child 行**（`db_new_governance_after_live=[]`）。
   - 对照 `registerChildSession` 的幂等补锚逻辑（`SessionService.ts:747-779`）：命中 `agent_session_id` 且 `parent_session_id===null` 时应 `update parent + source=governance`；**该 update 从未发生** ⇒ 未调用。

3. **DOM**
   - `delegated-section` 在场但恒 `delegatedN=0`、`body="暂无委派"`——因为子会话未登记进本会话的子行、也未建委派块。

### 5.1 责任定位（owner）

- **生产侧（异步投递时机）**：`modules/模块0_核适配层/u0_governance_consumer.py::_backfill_ownership_publish`（`asyncio.create_task(_run())`，11:11:11.836 投递）。
- **消费侧（settle 闸门）**：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts::handleSubagentStart` 的 turn-listener settle 门（`DROPPED(settled)`）；`registerChildSession` 位于 `SessionService.ts:733`。
- **裁定**：产品缺陷（E28 归属补发与 turn settle 的**次序竞态**，当前稳定丢失：2/2 复现——上一轮 80s + 本轮 105s 均 `LIVE1/LIVE3=false`）。
- **D-T4 caveat（诚实登记）**：丢失源于“补发 vs settle”的时序竞态；若某轮补发先于 settle 则可登记成功。但**功能结果**（委派区不可见）在 2/2 观测中稳定失败，且 agent 已完成、窗口充分 ⇒ 按任务判据记 **FAIL（产品红）**，**不记 UNDECIDABLE**。

---

## 六、对 65 / 136 计数的影响

- **路径 65**：维持 **PASS 32 / FAIL 1 / UNDECIDABLE 16 / BLOCKED 14 / — 2**（D10 原即 FAIL，本轮**确认**，无变化）。
- **点 136（派生视图）**：覆盖口径 **PASS 71 / FAIL 2 / UND 28 / BLOCKED 35**；严格口径 **PASS 51 / FAIL 2 / UND 43 / BLOCKED 40**（D10 关联点维持 FAIL 2）。
- **口径**：以上为**派生视图**，权威 `chains` 未覆写；**136 / B2 / GB1 均未闭合**；`mapping_verified=false`。**本轮不重算/不改写 65/136 权威源。**

---

## 七、器械自检（观测动作发生性）

| 观测类型 | 证据 | 成立 |
|---|---|---|
| 注入 | prompt 真实 `insertText+Enter`；`send.ok=true`；随后内核 `msgN=2`、`main_text="第一步已完成"`；内核会话 `ses_e46dc9565ffe…` 创建 | ✅ |
| DOM | `[data-testid="delegated-section"]` 命中（`hasSection` 隐含于 body 文本“Delegated · 委派”），逐 poll 读到 `delegatedN=0` | ✅（读到 0 是**观测结论**，非“命中 0 报渲染缺陷”） |
| 进程/端口 | 实例 runtime pid 24148；5220=30804 / 9380=24148 / 23380=24148；共享 4096=29888 / 8770=24132 / 23333=16492（双栈去重） | ✅ |
| 消费侧 | 主进程 app log `DROPPED(settled)` / `SKIPPED(active-turn)` / `stream finished` 同刻对齐 | ✅ |
| 墙/资源 | case 114.287s≤120s；whole 114.848s≤300s；adapter RSS 27.4MB / child 49.6MB<1024；avail≥11360MB；`orphans=[]`；无 P0 | ✅ |
| 证据契约 | run 级 `summary.json` + 每 case 9 件（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）齐 | ✅ |

---

## 八、证据索引（F40）

- 适配器 run：`test_reports/f24gb/w6_d10_review/adapter_runs/`
  - `summary.json`（run 级；2 cases；counts PASS1/FAIL1）
  - `B03-D10_redfirst/`（9 件；status PASS）
  - `B03-D10_recheck/`（9 件；status FAIL，wall 114.287s）
- 重跑结果：`test_reports/f24gb/channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/recheck_result.json`
- 红先证 json：`test_reports/f24gb/w6_d10_review/static/d10_redfirst_f40.json`（+ `d10_redfirst.json`）
- 前置门：`test_reports/f24gb/w6_d10_review/preflight_47.json`
- 复核探针源码：`test_reports/f24gb/channelB/live/d10_recheck_offset.py`（不改原 oracle；oracle 块 sha16=`7c94417801e92dbf`）

---

## 九、onboarding fixture barrier 可执行修法设计（静态，不执行）

### X1「实例模型未绑定」

- **根因（已证）**：dev-47 实例 `agents` 表 eureka 行 `agent_1794011167968_wt6t3s65j` 的 `model=''`（plan/small model 为 null）。UI 新建活动会话继承空 model → 发送被「未绑定模型」拦截。D10 的 `create_session` 显式带 `model=deepseek:deepseek-flash`，故 **D10 不受此障碍**（本轮已证 agent 正常完成）。
- **修法（推荐，测试实例内，需授权）**：
  - 目标文件：`test_reports/instances/dev-<offset>/userData/Data/agents.db`（**仅测试实例 userData**）。
  - 操作：`UPDATE agents SET model='deepseek:deepseek-flash' WHERE id='<instance eureka agent id>' AND type='eureka'`（只改该行 `model` 列）。
  - **边界**：绝不触碰人类 Cherry DB（`%APPDATA%/…/agents.db`）、共享核 4096、桥 8770、产品码、`public/**`。
  - **红先证**：RED = 未绑定态对 E12 注入 → 内核 nonce 命中 0（发送被阻）；GREEN = 绑定后重跑 E12 → nonce 命中 ≥1。**本轮不执行**（任务要求静态）。
  - **回滚**：操作前 `copy agents.db agents.db.bak.<ts>`；回滚=恢复备份或 `UPDATE agents SET model='' WHERE id=…`。
- **替代（推荐并行，零 DB 写）**：f24gb 侧 fixture `create session(model=deepseek:deepseek-flash)` + 真实 UI 激活后供 E12/E13 使用（复刻 D10 已证路径）。写面在 `test_reports/f24gb/**`，无实例 DB 写。
- **preflight 覆盖缺口（D-T2-08）**：现有 `provider_model_key` 只查共享核配置，查不到实例 agent 空 model。建议给 `preflight_offset.py` 增 `instance_agent_model` 检查：空 → `BLOCKED(instance_agent_model_unbound)`，避免 E12/E13 运行中假 UNDECIDABLE。

### X2「onboarding-completed key 漂移」

- **根因（已证）**：`test_reports/f16_live/pw_probe/pw_e2lib.py:264 prepare()` 硬要求 `localStorage['onboarding-completed']=='true'`，否则 `ok=false reason="onboarding 屏障"`。而该 key 仅由 `migrate.ts:3375`（迁移）或 `ConfigSeedService.applySeed`（仅 UI 多开 seed 路径，`onboardingCompleted=true`）写入；**start_dev 直起的 dev 实例不跑 seed 迁移 → key 恒 null**，但 agents 路由/输入框实际可用（本轮 preflight `route_agents/textarea_ready=true`）。属 **D-T5 stale fixture**（产品不再以此 key 硬门，或 dev 直起路径不置位）。
- **修法（推荐，f24gb 内，零共享/产品改）**：新增 `test_reports/f24gb/channelB/live/fixture_prepare.py::prepare()`：
  1. 记录 `onboarding_flag`（null/true）为证据，**不作硬门**；
  2. 断言 `#/agents` + textarea ready（真实 UI）；
  3. 需要时确保 model-bound 活跃会话（衔接 X1 替代）；
  4. F01–F05 / E12/E13 改用该 wrapper（不再 import 共享 `pw_e2lib.prepare`）。
  - **红先证**：RED = 旧 `pw_e2lib.prepare` 对 null-key → `ok=false`（屏障真实）；GREEN = 新 `fixture_prepare` 同态 → `ok=true` 且 textarea 命中>0（去障且未碰产品）。`pair_ok = RED.block ∧ GREEN.pass`。
  - **回滚**：新文件独立，删除即回退；不触及 `pw_e2lib`。
- **设计分叉候选（不擅自改，需人类授权）**：
  - **F-X2-A**：改共享 `test_reports/f16_live/pw_probe/pw_e2lib.py:prepare`（把 key 降为 advisory）→ 影响其他分支（f16/f39），超 f24gb 写面。
  - **F-X2-B**：产品/启动器侧（start_dev / dev 实例）保证写入 onboarding key → 产品/启动器变更。
  - 两者均列入**设计分叉候选**，本轮**未改**。

---

## 十、残余（逐条）

| # | 项 | 性质 | 处置 / owner |
|---|---|---|---|
| X1 | 实例 agent 未绑定模型 | D-T3 fixture | 修法设计见 §九（需授权写实例 userData，或 f24gb 替代）；owner GB-LIVE lead |
| X2 | onboarding key 漂移 | D-T5 fixture | 推荐 f24gb-local `fixture_prepare`；共享/产品改动=分叉候选；owner GB-B lead |
| X3 | **B03-D10 FAIL** | **产品红**（E28 补发 vs settle 竞态 drop） | owner 模块0 U0 `_backfill_ownership_publish` + cherry `EurekaAgentService.handleSubagentStart` settle 门；**本支线不改产品码** |
| X4 | observation case-id 碰撞（B05-E06 vs B04-F06） | D-T2 命名 | 未修；owner GB-B lead |
| X7 | D10 无内建红先证 | D-T1 | **本轮已闭合**（pair_ok=true） |
| 新 D-T2 | 旧 `lastText=blocks[0]`（thinking）误判“仍 reasoning” | D-T2 器械 | 本轮探针已按 `main_text` 判定；建议旧探针修正（超写面，登记） |
| 计数 | 65/136 派生不变、未闭合、`mapping_verified=false` | 状态 | 不宣称闭合 |

---

## 十一、清理 / 完整性

- **launcher 4140 `/T /F` 精确树杀**（runtime 24148 electron + 子进程；vite 30804 + 子进程）；未按名/端口模糊杀。
- 清理后：5220/9380/23380 **全 FREE**；launcher 4140 存活数 0；avail 12.7GB。
- **共享面 owner 前后不变**：4096 = 29888→**29888**；8770 = 24132→**24132**；23333 = 16492→**16492**（只读 attach，未启停/替换）。
- offset 47 已在 `OFFSET_REGISTRY.md` append 领用 + 释放两行；证据 `test_reports/f24gb/w6_d10_review/**`。
- **未写面**：`public/**`、`.anchors/**`（仅共享桥 S2 检查点按原语义写 `S2_步1.json`，属共享桥固有行为，非本叶直写）、`current-note.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae` 证据根。**未用 700s；无 P0。**

---

## 十二、三段交接

- **(1) 工程过程**：读四锚+briefs+w6_shardlive 证据+F40 README+原始 oracle → 补内建红先证（pair_ok）→ 领用 offset 47 / launch 4140 / preflight 14/14 → 经 F40 跑 redfirst+recheck（poll 105s）→ 逐 poll 记录 t_decide/t_kernel/t_record/t_ui → 主进程日志+DB 定位 drop 根因 → 精确清理/释放 → 写 brief + append 锚点。
- **(2) 交接状态**：**D10 = FAIL（产品红，确认）**；红先证已闭合；65/136 派生不变且**未闭合**；onboarding 修法设计已给（静态，未执行）。
- **(3) 最终结果**：D10 真伪裁定=产品红（E28 补发被 turn-settle drop）；证据 10 件+3 件齐；共享面零扰动；不宣称任何闭合并未伪造 PASS。
