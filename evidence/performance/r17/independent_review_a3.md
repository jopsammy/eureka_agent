# R17-A3 独立观察（GN-004）— `independent_review_a3.md`

> 角色：**R17-A3 独立观察者（GN-004）**。只读审查；**不发放“通过”**、不闭合、不改执行者产物。
> 审查时间：2026-11-20（Asia/Shanghai）。审查对象：R17-A3 组级交付（W10/W11/W12/W14/W15/W16 + A3 GATE/REPORT）及其产品/核 diff。
> 方法：G0（lelouch/Zero）→ popper-sword（六步）→ popper-sword-coding（Action Flow）；**先布探针后判定**；红归因锚；四值；探测候选不写成结论。
> 本文件是**观察输入**，不是闭合凭据。硬阻断/风险须由人类裁定。

---

## 0. 召回台账（每个节点显式召回）

| 节点 | G0（lelouch） | TSL（石心十人） | M4（翁法罗斯之环） | 执行卡/条款 | 本节点产物 | 证据落点 |
|---|---|---|---|---|---|---|
| N0 加载/边界 | 独立观察者（上级显式指定，非主线程业务攻坚） | 已召回；本节点无跨线动作 | **不适用**（单线独立观察，无父中层跨线修复拓扑） | 只读；不闭合；六字段输出 | 读取计划与写边界 | 本文件 §0/§2 |
| N1 四锚原文 | 独立观察者 | 已召回；未触发 | N/A | 独立读原文（不读摘要） | 四锚冲突/缺口清单 | §3.10；`spec/topology/tasks/checklist/note` |
| N2 产品/核 diff | 独立观察者 | 已召回；未触发 | N/A | 证据勘察（file:line） | lease/commit mark/R-PANEL 代码证据 | §3.1–§3.3 |
| N3 A3 证据 | 独立观察者 | 已召回；审查对象 W14 的共享实例冲突按 TSL 停手（记录在 `R_PANEL_REPORT.md` §7） | N/A | 证据勘察 + 红归因锚核对 | lease/commit/R-PANEL/C0/W12/W16 计数与矛盾 | §3.1–§3.6 |
| N4 独立探针 | 独立观察者 | 已召回；未触发 | N/A | 先布探针：日志全文扫描/DB 只读/mtime/九件套/算术复算 | 独立计数与反例 | §3.3/§3.5/§3.8/§3.9/§7 |
| N5 判定/写文件 | 独立观察者 | 已召回；未触发 | N/A | P5（输出可被审查） | 本文件 | 本文件 |

> **M4 统一记录**：不适用。本次为单一支线的只读观察，不成立“父中层主持 + 权威支线代表”的跨线修复拓扑。
> **TSL 统一记录**：已召回；本次观察动作不触碰他线资产。审查对象中 **W14** 发现 dev-70 被他叶重新拉起并 re-provision（`arms/clean/userData/Data/agents.db` 121→1 行）后**停止注入、报 `BLOCKED(shared_instance_in_use)`**，符合 TSL 的“停手不扰动”要求（`R_PANEL_REPORT.md` §7）。

---

## 1. 审查对象

| 层 | 对象 |
|---|---|
| 计划基线 | `.trae/specs/r17-dtotal-under-300/{spec.md §9, topology.md §11–12, tasks.md §9–10, checklist.md §8, note.md §8}` |
| A3 证据 | `test_reports/r17/arms/{lease_wire,commit_mark,r_panel,c0_main}/**`；`test_reports/r17/paired/{w12,w16}/**`；`test_reports/r17/_harness/**`；`test_reports/r17/{REPORT.md,GATE.json}` |
| 产品/核 diff | `modules/模块i_EurekaProkaryon/session/server.py`（lease 传参）；`cherry-studio-v1.9/src/renderer/src/services/subagent/{f02Probe.ts,terminalFacts.ts,clusterTerminalFactsStore.ts}`；`.../components/ClusterTreeTrigger.tsx` |
| 只读旁证 | `EurekaAgentService.ts` / `SessionService.ts`（主进程契约，只读）；`session/config.py` / `event/lease.py` / `event/gateway.py` / `session/event_port.py` |

---

## 2. 读取实体（独立读取；非执行者摘要）

### 2.1 文档/证据（逐份读原文）

- 四锚与 note：`.trae/specs/r17-dtotal-under-300/spec.md`、`topology.md`、`tasks.md`、`checklist.md`、`note.md`。
- A3 叶报告：`arms/lease_wire/REPORT.md`、`arms/commit_mark/W11_EVIDENCE.md`、`arms/r_panel/{R_PANEL_REPORT.md,GATE_PACKAGE.md,db_snapshot_transcript.md,shape_evidence.json}`、`arms/c0_main/W15_REPORT.md`、`paired/w12/W12_REPORT.md`、`paired/w16/{W16_REPORT.md,W16_V2_REPORT.md,batchA_v2_summary.json}`、`arms/{ARMS.md,NINE_PIECE_AUDIT.md}`、`REPORT.md`、`GATE.json`。
- 原始 JSON/日志：`paired/w12/cases/w12b1-006-c2/timing_decomp.json`、`paired/w16/cases/w16-p01-c2/timing_decomp.json`、`paired/w12/cases/w12b1-007-c0/timing_decomp.json`、`paired/w16/cases/w16a2-007-c2/timing_decomp.json`、`paired/w16/cases/w16a2-001-c2/timing_decomp.json`、`paired/w12/rejudge_w12.json`、`paired/w16/chunk_*.json`、`arms/lease_wire/{redfirst,green}/*.json`、`arms/lease_wire/f40/**`、`arms/clean/logs/dev70_stdout.log`（724,419,120 bytes）。
- 产品源：`server.py`（全文 170 行）、`config.py:91/138–140`、`event/lease.py:35`、`event/gateway.py:186/208`、`session/event_port.py:267–273`、`f02Probe.ts:145–239`、`terminalFacts.ts:320–325`、`clusterTerminalFactsStore.ts:297–300`、`ClusterTreeTrigger.tsx:1685–1689`、`EurekaAgentService.ts:9634/9637/9659/9695/9701/9702/9764/7849/6945/6972`、`SessionService.ts:1452/1515/1553–1568`。
- 测试器械：`_harness/timing_decomp_r17.py`、`_harness/term_timing_r17.py`、`_harness/stop_pilot_r17.py.CORRUPT_20261120`（当前无 `stop_pilot_r17.py` 源文件）、`paired/w16/batch_driver_w16.py`、`paired/w12/batch_driver_w12.py`、`arms/lease_wire/probe_lease_ttl.py`。

### 2.2 独立探针（本审查自己跑的只读动作）

| 探针 | 动作 | 目的 |
|---|---|---|
| P-1 | 全文扫描 `dev70_stdout.log`（Python 流式，170s 上限） | 计数 `payload shape invalid` / `no-op` / `record produced`，并定位 00:40–00:55 窗口 |
| P-2 | `sqlite3 mode=ro` 查 `arms/clean/kernel-data/truth_eureka.db` | 复核 `aep_lease` span；查 006 的 post-hoc `event_id` 是否存在 |
| P-3 | 算术复算 `timing_decomp.json` 的 `applied_at/committed_at/t_ui/t_main` | 复核 `D_commit`/`D_DOM`/`A_main`/`B_render`/`D_total` |
| P-4 | 递归扫描 `test_reports/r17/**` 中含 `result.json` 的目录 | 九件套独立审计（K15） |
| P-5 | `Get-ChildItem` mtime 全树扫描（cut=2026-11-19 19:00） | 写面/爆炸半径独立核验（K16/C7） |
| P-6 | `git status --porcelain` + `git grep` | 核/产品改动面与调用点 |
| P-7 | 源文件逐行读（`server.py`/`f02Probe.ts`/`ClusterTreeTrigger.tsx`/`batch_driver_w16.py`） | 判定语义、默认值、零副作用、时间墙 |

> 器械自检（本审查自身）：`read`/`grep`/Python 的 file:line 计数一致；**PowerShell `Get-Content` 在 UTF-8 中文源上出现行号/编码偏移（曾把 1689 行显示为 CSS）**，故本审查一律以 `read`/`grep`/Python 的 `splitlines()` 为准（自检发现，记录为工具陷阱，不据此判产品）。

---

## 3. 核心证据（逐条；每条标注条件编号）

### 3.1 lease 接线（观察清单 1）[HC-1][SC-2][EC-3]

**结论：接线成立，默认 30000 未变，fencing/token/drain 语义未动；但“RED=AssertionError”为**格式化字符串**，不是真实断言。另：env 的技术影响面不限于测试实例。**

| 检查 | 独立证据 | 判定 |
|---|---|---|
| 默认 30000 逐字不变 | `modules/模块i_EurekaProkaryon/session/config.py:91` `lease_ttl_ms: int = 30000`；`event/lease.py:35` `DEFAULT_LEASE_TTL_MS = 30000`；`server.py:40` 形参、`:45` `WriteGateway(..., lease_ttl_ms=lease_ttl_ms)`、`:62` 调用处；`event/gateway.py:186/208` `lease_ttl_ms` → `LeaseStore(ttl_ms=...)` | PASS |
| 未设 env 的实例 span=30000 | `arms/lease_wire/green/default.json` `db_snapshot.span_ms=30000`；`arms/lease_wire/instance/default_ttl/result.json`（W10 报告 §5） | PASS |
| env=180000 生效 | `arms/lease_wire/green/extended.json` `wiring_param_present=true`、`db_snapshot.span_ms=180000`；`arms/lease_wire/instance/extended_busy/result.json` `span_ms=180000/180045`、`busy_not_reclaimed=true`、`lease_expired_events=0`；独立 `sqlite3` 查当前保留的 `arms/clean/kernel-data/truth_eureka.db`（**非 W12 原始断面**）`aep_lease` span=180007/180015ms | PASS |
| 8/13 `lease_expired` 消失 | W8 报告 8/13（`arms/instrument/w8/W8_REPORT.md:74–84/90/164`）→ W12/W16 `samples_*.jsonl` 中 `lease_expired` 计数 **0**（独立 `Select-String`） | PASS |
| fencing/token/drain 未动 | `event/lease.py` 与 `event/gateway.py` mtime 分别 2026-11-10/11-11（早于 A3）；本次 diff 仅 `server.py` 2 处；`test_gateway.py` 17 passed、`test_tx6_fencing.py` 1 passed、`test_r15_e12_lease_reclaim.py` 8 passed、`test_aep_capacity.py` 8 passed（四份 F40 `result.json` status=PASS，stdout 末行分别 `17/1/8/8 passed`） | PASS |
| 红先证“真 AssertionError” | **`arms/lease_wire/probe_lease_ttl.py` 全文 `assert` 计数 = 0、`raise AssertionError` = 0**；`:166` 以 `verdict = PASS if span == expected else FAIL` 判定；`:168–189` 的 `defect_stack` 是含 `"AssertionError: ..."` 的**格式化字符串**。RED 的判别力来自 `default`（改前 PASS, 30000）与 `extended`（改前 FAIL, 30000 → 改后 PASS, 180000）的双跑，**不是**字面断言 | **观察项 OBS-1**（K12 字面未满足；判别力仍成立） |
| env 只影响测试实例 | 代码路径对**任何**设置 `EUREKA_LEASE_TTL_MS` 的实例生效（`config.py:138–140` → `server.py:62`）。W10 只要求“测试实例使用”，但**无技术隔离**；默认路径（未设 env）不变 | **观察项 OBS-2**（语义正确、影响面需明示） |
| 单元红先证是否绕过 `build_runtime` | `probe_lease_ttl.py:123/125` 直接调用 `_start_inline_gateway`，未走 `build_runtime`；但 `probe_instance_ttl.py` 启动**真实 `session/server.py` 进程**（`instance/extended_busy/result.json.launch.cmd`），覆盖了 `build_runtime` 集成路径 | 观察项（单元/实例两层互补，非阻断） |

> 补充事实（独立读码）：`session/event_port.py:267–273` 的 `GatewayEventPort.acquire` 接收 `ttl_ms` 但**未传给** `self._client.acquire_lease`（`:270` 只传 session/executor/shard）。这解释了为何必须在内联网关的 `LeaseStore` 侧接线；也意味着**远端网关路径的 ttl 旋钮仍被静默忽略**（既有缺陷，A3 未改，符合授权边界）。

---

### 3.2 commit mark（观察清单 2）[HC-1][SC-3][EC-3]

**结论：mark 落点/结构/只读性成立；`D_commit`/`D_DOM` 可从 `capture.commit_marks` 逐项复算；零副作用代码路径成立（未复跑浏览器测试）。**

| 检查 | 独立证据 | 判定 |
|---|---|---|
| 落点 file:line | `terminalFacts.ts:322–323`：`facts.set(id, normalized)` 后、`notify()` 前调用 `f02CommitMarkApplied(id)`；`clusterTerminalFactsStore.ts:298–299`：桶更新后、`refreshAllBuckets(true)` 前调用 `f02CommitMarkNotified(id)`；`ClusterTreeTrigger.tsx:1687–1689`：`useLayoutEffect([terminalFacts])` 内 `f02CommitMarkCommittedForFacts(terminalFacts)` | 与 W11 报告 323/299/1689 一致 |
| 只写 `globalThis.__r17commit` | `f02Probe.ts:125–137` 只创建/读取 `globalThis[__r17commit]`；`:145–202` 仅改 `store.byId/order`；`:222–230` 只读快照；**无 setState / 无 notify / 无 localStorage**；`isF02InstrumentEnabled()` 关闭时全部早退 | PASS（代码级） |
| 零副作用证据 | `W11_EVIDENCE.md` §3 的浏览器测试 `W11-ZERO-SIDE-EFFECT`：OFF vs ON 的 `renders`/`notifies` 计数相等；`W11-OFF` 下 `__r17commit=null`；`W11-WIRING` 断言业务事实键不含 mark 字段 | 基于测试记录；**未独立复跑** |
| `D_commit/D_DOM` 可复算（006） | `timing_decomp.json`：`commit_mark.applied_at=1795106859282.9001`、`committed_at=1795106859389.1` → `D_commit=106.1999≈106.2`；`t_ui=1795106859409.4001` → `D_DOM=20.3001≈20.3`；`D_total=757.0`、`A_main+B_render=378.6+378.4=757.0` | PASS |
| `D_commit/D_DOM` 可复算（p01） | `commit_mark.applied_at=1795110948178.3`、`committed_at=1795110948326.8` → `148.5`；`t_ui=1795110948355.8` → `29.0`；`D_total=638.4`、`A_main+B_render=111.6+526.8=638.4` | PASS |
| 语义配对 | p01 的 `commit_mark.target_id` 是 **root**（`session_1795110867888_tahl24kkz`），而 `t_ui_policy=first_nonroot`（`session_1795110931664_7xsyxt8tj`）；本例三个 mark 的 `committed_at` 同为 `1795110948326.8`，故 `D_DOM=29.0` 恰好成立。**若 root 与 first_nonroot 不在同一 React commit，当前实现会把 root 的 commit 与 child 的 flip 相减** | **观察项 OBS-7**（潜在跨节点配对；本例未致病） |

> 备注：W11 叶自报“真实 live 样本 null+reason（本叶未跑 dev）”，W12/W16 已产出 live 值（106.2/148.5、20.3/29.0），与 tasks/note 的“live 待 W12”一致，不构成缺口。

---

### 3.3 R-PANEL 归因（观察清单 3）[HC-1][HC-2][EC-3]

**结论：主进程 `legacy /session` 解析契约漂移是**真实缺陷**（真实 payload + file:line + 运行时日志均可复算）；但**“唯一/充分原因”不成立**——同一 fail-closed 窗口内 006 仍渲到 10。W16 v2 的“agents.db 11–16”缺乏持久证据。**

| 检查 | 独立证据 | 判定 |
|---|---|---|
| 真实 payload | `arms/r_panel/shape_evidence.json:3–14`：`GET /api/session?limit=3` → 404；`GET /session?limit=3` → 200，`{"sessions":[...],"next_cursor":...}`，行键 `session_id`、`created_at_ms/updated_at_ms`、`parentID`。`selfcheck_ok=true` | 真实 |
| 主进程解析不兼容 | `EurekaAgentService.ts:9701` 只取 `Array` 或 `body.data`；`:9702` 非数组即 `throw 'kernel session list payload shape invalid'`；`:9637` 行投影 `asString(r.id)`（真实行只有 `session_id` → null）；`:9764–9768` v2 404 → legacy 降级 | 真实 |
| 运行时日志实锤 | 独立全文扫描 `dev70_stdout.log`：`payload shape invalid` **6,320 行**（首 17:13:53，末 02:47:21）；`list source unreachable` 6,298；`delegation backfill` 6,122；`global stop no-op` 3；`root human record produced` 7。**00:40–00:55 窗口内 379 行**（首 00:41:50，末 00:52:44） | 真实且持续 |
| 与 006 的反例 | 006 在 **00:47:39** 产出 `f39 W2 global stop root human record produced`（`dev70_stdout.log:8628614`），同窗仍持续 fail-closed；`db_snapshot_transcript.md` 006 递归子树=10（root+3 child+6 grandchild 全可遍历）。⇒ **fail-closed 不是 DOM≥10 的必要条件** | **观察项 OBS-5**（“primary/唯一”表述过强） |
| 013 断链 | `db_snapshot_transcript.md` 013：6 个孙行 `parent_session_id=NULL`、`configuration.parentKernelId` 正确、父行已存在；递归子树=4；登记滞后 ~79s | 真实（D-T5：DB 已被 re-provision，转录非可重放） |
| kernel 10–21 vs DOM 1–9 可复算 | `batchA_v2_summary.json`：001 kernel=10/DOM=9；003 12/8；004 14/6；006 9/3；007 **21/3**；008 17/1；009 14/1；010 10/1。逐案 `timing_decomp.json.inner.poll_trace_summary.max_node` 可复算（007 `max_node=3`、`polls_with_node_ge_10=0`） | 可复算 |
| “agents.db 子树行 11–16” | `W16_V2_REPORT.md` §3.1 文字声称 007=11、001=16；**但** 007 的 `inner.last_poll.db_nodes=0`、`inner.root_mapping.struct.candidates[0].subtree=1`；`samples_w16.jsonl` 无该字段；无独立 DB 转录。W12 已登记 `dbn` 恒 0 的 D-T2-a | **观察项 OBS-6**（中层证据未持久化；与现有 trace 矛盾） |
| 是否过度外推为唯一原因 | W14 自己把“精确竞态”标 `当前不可判定`；W16 v2 §3.2 保留“实例状态退化 vs 产品 fail-closed”两候选。**但 lead `note.md:190–192` / `GATE.gate_reason` 把它写成单向“根因链”**，并把 `R-PANEL` 标为 primary。按严格证据：parser 漂移是**已证缺陷 + 强有力的使能因素**，不是**已证的充分/唯一原因** | 观察项（表述层） |

> 结论：`G-PANEL-LIST` / `G-PANEL-REPARENT` 作为闸门包是合理的；但在做“修 parser → 复测 6 次”的对照实验前，不应把 `R-PANEL` 当作已闭合的单因果结论。

---

### 3.4 R-ROOT-NOOP（观察清单 4）[HC-3][SC-3][EC-3]

**结论：C0 `t_main` 缺失是产品侧 `finalizeHumanGlobalStopInner` 的 no-op，不是器械读取差异；证据链成立；“为何 no-op”的精确竞态仍为当前不可判定（n=1）。**

| 检查 | 独立证据 | 判定 |
|---|---|---|
| 代码分支 | `EurekaAgentService.ts:7849–7853`：`if (!activity.active && !activity.activityUnknown) { logger.info('f39 W2 global stop no-op: ...'); return null }`；`computeSubtreeActivity` `:6945` root busy 命中、`:6972` `active = runningRuns>0 || kernelOnly>0 || activityUnknown || inGrace` | 真实 |
| 同刻日志 | `dev70_stdout.log:8742673`（00:49:51.883）`F20-MIRROR-DIAG seed { n: 1, busy: [ 'ses_m4jwsykcqntvgp245p6m3iz5' ] }`；`:8742674`（.886）`f39 W2 global stop no-op ... sessionId: 'session_1795106955875_2ajbupo40'`（同 007 root）；`:8742663` 证明 C0 stop 已到主进程 | 真实 |
| 双读通道排除器械 | W15 新增 `term_timing_r17.py` store 直读（`terminalRecordStore.list`），C0 store `records_n=0`；推送侧 `records=0/events=0`；`red_first_store.pair_ok=true`（真实 `assert`，`term_timing_r17.py:487–503`） | PASS（器械层） |
| 归因 | 可推 `:6945 busy.has(kernelRootSessionId)` 未命中（`preBusy` 在 IPC `:545` 先采，停止瞬间 mirror 已 busy）；W15 明确标“探测候选、非结论；仅 n=1 → 当前不可判定” | 正确未越权 |

---

### 3.5 n / 分母诚实（观察清单 5）[HC-1][SC-3][EC-3]

**结论：`<300ms` 未被判 PASS，未下调 gate；但 `C2 n=2 / C0 n=0 / pairs=0` 与 `rejudge_w12.json` 的 `rejudged_valid_d_total=true`（C0 007）与 `paired[0]` **术语口径未统一**，必须显式重列。**

| 项 | 证据 | 独立判断 |
|---|---|---|
| C2 样本 | 006 `D_total=757.0`（`w12b1-006-c2/timing_decomp.json`）；p01 `D_total=638.4`（`w16-p01-c2/timing_decomp.json`） | 2 个 **operationalised**（006 为 rejudge、p01 为 first_nonroot） |
| C0 样本 | 007 `D_total=1076.3`（`w12b1-007-c0` adopted first_nonroot，`t_main=null`）；W16 C0 全 invalid | **D_total-only 1；full-valid 0** |
| pair | `rejudge_w12.json.paired[0]`：C0 007 vs C2 006，Δ=−319.3ms；`note` 明确 n=1 不具统计力 | **D_total-only 1 对；full-valid 0 对** |
| GATE/REPORT | `GATE.product_kpi`：“C2 n=2, C0 n=0, 0 pairs”；`REPORT.md:18/57` 同 | 采用 **full-valid**（t_main+器械自检）口径，但未在 GATE 写“C0 D_total-only=1 / pair D_total-only=1” |
| 严格器械 | 006 顶层 `verdict=PASS`、`inner.verdict=UNDECIDABLE(selfcheck_failed)`；p01 顶层 `PASS`、`inner=UNDECIDABLE(no_terminal_dom_flip_observed)`、`t_ui_root=null`；W12 自认“机器严格判据仍记 0 valid”（`W12_REPORT.md:100`） | **strict valid = 0**（2 个都依赖 post-hoc/operationalised 口径） |
| `<300` | `GATE.lt_300=false`；638.4/757.0 均 >300；n=2 无统计力 | **未达成、未 PASS**（正确） |
| gate 是否下调 | `node≥10 ∧ label≥2 ∧ root_busy` 未变；W16 v2 明确“不调 gate、不充数”（`W16_V2_REPORT.md` §6） | 未下调 |
| invalid 分层/不 retry 同号 | W12 14 attempts / 2 gate（14%）；W16 v1 7/1（14.3%）；W16 v2 10/0；case 号各自唯一；invalid 原因分层（gate_not_reached/root_idle/root_not_resolved/wall） | 基本成立 |
| clean 池（sessions=0） | 各报告未给出“clean = sessions 0”的独立取证；A2 GN-004 OBS-10 已提出，A3 未补 | **观察项 OBS-10**（K30 的 clean 池口径未取证） |

> 口径建议（见 §6）：统一声明 `valid_full`（gate + t_main + t_ui + 器械自检）与 `valid_d_total`（gate + t_ui adopted，D_total 可算）两列；把 006 标 `rejudged`、p01 标 `operationalised`、007 标 `C0_d_total_only`。在统一前，`C2 n=2 / C0 n=0 / pairs=0` 不能被当作唯一可复算口径。

---

### 3.6 迭代（观察清单 6）[HC-1][SC-2]

**结论：V4a–V4e 真实存在于器械源；V4c 负收益正确回滚为默认 OFF；未发现“为通过而通过”的 ms 级产品优化；但 A3-4 的“产品性能迭代”实际未进入（报告如实承认）。**

| 轮 | 源证据 | 判断 |
|---|---|---|
| V4a 长总结 1800 字 | `stop_pilot_r17.py.CORRUPT_20261120:196` `summary_chars=1800` | 存在；仅 parallel 模板 env 化；增益未证（报告自认） |
| V4b scene switch | `:475` 仅 `R17_SCENE_SWITCH=current` 时点；默认 OFF | 存在；013/014 无改善；默认关 |
| V4c kernel refresh | `:530` 仅 `R17_PANEL_REFRESH=kernel` 时 `_kernel_new_count`；默认 OFF；1.5s 限速 | **负收益已回滚为默认 OFF**（003/004 抖动 12–13 次→面板 1） |
| V4d truth terminal wait | `:784` `_truth_terminal_wait`；默认 ≤16s | 存在；仅器械 |
| V4e poll trace | `R17` 器械 `poll_trace`/`poll_trace_summary`（`w16a2-007` `inner.poll_trace` 200 条） | 存在；只读 |
| 产品 ms 优化 | `GATE.cumulative_gain.product_ms_optimizations_applied=false`；`this_round` 仅器械 | 未进入（BLOCKED 下的合理停手，非假称） |

---

### 3.7 写面（观察清单 7）[EC-2][EC-1]

**结论：核改动仅授权 additive；主进程行为未改；`public/`、桥、`current-note.md` 均未触（mtime 独立核验）；W16 编码事故已登记，但 `stop_pilot_r17.py` 源文件当前缺失，证据再生依赖 pyc。**

| 检查 | 独立证据 | 判定 |
|---|---|---|
| 核改动仅 additive | `server.py:40/45/62` 两处；`_start_inline_gateway` 调用点全仓仅此一处（`grep`：活跃文件 2 处，`_freeze/E2B_20261111` 为旧快照）；默认 `config.py:91=30000`、`lease.py:35=30000` | PASS（范围） |
| 主进程未改 | `cherry-studio-v1.9/src/main/**` 自 2026-11-19 19:00 起 **0 个文件** mtime 变化；`EurekaAgentService.ts` 2026-11-18 14:11、`SessionService.ts` 11-18 10:32 | PASS |
| 主进程行为未改 | `GATE.write_surface_check.main_process_behavior_change_in_a3=false`；R-PANEL/R-ROOT-NOOP 只出闸门包 | PASS |
| `public/` 未触 | `public/**` 自 19:00 起 **0 个文件**；最新 `public/schema/anchor/CHANGELOG.md` 2026-11-19 12:00 | PASS |
| `current-note.md` 未触 | `current-note.md` mtime 2026-11-19 **19:57:54**（早于 A3 执行；A3 W10 起 00:02） | PASS（与 G2 边界一致） |
| 桥/共享核未重启 | `modules/模块0_核适配层/u0_http_bridge.py` mtime 2026-11-19 12:14；`runtime_ports_dev-70/71.json` 为运行期文件；各叶报告 owner 10508/23188 前后一致 | PASS（基于报告 + mtime） |
| renderer 写面 | 19:00 后仅 W6 测试（21:35–21:39）+ W11 的 `f02Probe.ts`/`terminalFacts.ts`/`clusterTerminalFactsStore.ts`/`ClusterTreeTrigger.tsx`/`ClusterTreeTrigger.test.tsx`（00:08–00:17）+ `cherry-studio-v1.9/vitest.config.ts`（00:15:57） | 与 W11 自报一致；**GATE 的 `write_surface_check` 未列 `vitest.config.ts`**（观察项 OBS-11） |
| W16 编码事故 | `W16_V2_REPORT.md` §2 如实登记 PS `Get-Content|-replace|Set-Content` 导致 `stop_pilot_r17.py` 中文污染；`.CORRUPT_20261120`（48,956B，2:17:32）保留；从 `__pycache__/stop_pilot_r17.cpython-313.pyc`（1:50）无源加载 | 已登记 |
| 源文件现状 | **`_harness/stop_pilot_r17.py` 当前不存在**（glob 仅 `.CORRUPT_20261120`）；`timing_decomp_r17.py:56–66` 静默从 `__pycache__/*.pyc` 加载 | **观察项 OBS-12**（可复算/可重跑性缺口；不改变已记录计时值） |

---

### 3.8 四值 / 九件套 / 器械（观察清单 8）[EC-3]

| 检查 | 独立证据 | 判定 |
|---|---|---|
| 九件套（K15） | 独立递归扫描：含 `result.json` 的目录 **202** 个；其中 **198** 个为 F40 适配器 case 且九件齐全；**4** 个为 `arms/lease_wire/instance/{default,extended}_{ttl,busy}`（探针自定义 result，非适配器，不计入） | 198/198 齐；4 个非适配器目录
| 四值 | 各叶大量使用 `UNDECIDABLE`/`BLOCKED`；`GATE.gate=BLOCKED`；`lt_300=false` | 未把 BLOCKED 写成 PASS |
| 器械自检 | `shape_evidence.selfcheck_ok=true`；W16 p01 `selfcheck.ok=true`；006 **读时** `selfcheck_failed`（`terminal_ingress=false`）→ 顶层 PASS 是 post-hoc rejudge；p01 `inner=UNDECIDABLE(no_terminal_dom_flip_observed)` 但顶层 PASS | **K13 边缘**：006/p01 的 `verdict=PASS` 与 `inner` 矛盾（见 §3.5/OBS-4） |
| 时间墙 | 单案 wall 均 ≤118s；但**批级**见 §3.9 | **硬阻断** |

---

### 3.9 时间墙（**独立发现；硬阻断候选**）[HC-1][EC-1][EC-3]

**结论：W16 驱动把批级整轮墙从 W12 的 285s 放宽到 1180s；实际产生 3 个 >300s（其中 3 个 >5min）的 chunk；无审批记录。按 spec §6 / checklist K14 / AGENTS §4.13 v46 与 §4.16，这是未获批超墙的**第一等工程事故候选**（P0），A3 不能以“合规证据”闭合。**

| 证据 | 内容 |
|---|---|
| 墙常量 | `test_reports/r17/paired/w16/batch_driver_w16.py:152` `ap.add_argument("--whole-s", type=float, default=1180.0)`；`:176–178` `if elapsed > a.whole_s: stop_reason="whole_deadline..."; break` |
| 对照（W12） | `test_reports/r17/paired/w12/batch_driver_w12.py:174` `--whole-s default=285.0`（≤300s）；W12 chunk 最大 `chunk_b1_07_09=222.0s` |
| 实际 chunk | `paired/w16/chunk_b1.json` `wall_total_s=359.2`（4 cases）；`chunk_a2_1.json` `361.7`（5 cases）；`chunk_a2_2.json` **`541.9`**（5 cases，9.03min）；三者的 `stop_reason` 未因墙中断（a2_1/a2_2 为 null；b1 为 stall） |
| 审批 | chunk JSON 无 `approved_overrun`/`human_approved`/`approval_ref`；W16/W16_V2 报告也未登记 >300s 审批 |
| 单案墙 | 各 `f40_*/time_wall.json` `case_timeout_s=118`、`whole_timeout_s=120`；单案确 ≤120s（这部分成立） |
| 规则 | `spec.md:113` “单案 ≤120s；单批 ≤300s；step ≤30s；stall ≤30s”；`checklist.md:25` K14 / `:50` HG-4；AGENTS §4.13 v46 “未获批而超过时间墙 = 第一等工程事故”；§4.16 “批处理按分片，每片 ≤5min” |

**口径说明（从严）**：若把“批”解释为 **adapter 的单案 whole（120s）**，则单案不超；若把“批”解释为驱动的 **chunk（其 schema 即 `r17.w16.batch.v1`）**，则 359.2/361.7/541.9 全部超 300s，541.9 超 5min。**两种解释必须由人类裁定**；在裁定前按 v46 从严登记为未获批超墙。**该问题不影响已记录数值的算术复算，但影响 W16 批次（含唯一完整 C2 样本 p01）的流程合规性。**

**附：止损口径也被放宽（同批观察）**：W12 的 4-consecutive non-valid 止步（`W12_REPORT.md` §3）在 W16 v2 未触发——`chunk_a2_1.json` 5 attempts / 0 valid、`stop_reason=null`，`chunk_a2_2.json` 5 attempts / 0 valid、`stop_reason=null`；W16 v2 以预定义“10 案批、0/10<5/10 停”解释。该停法与 W12 的连续 4 次止步不是同一规则，**须与 HB-1 一并说明/重列**；不得把它当作“未超止损”。

---

### 3.10 四锚一致性 / 台账（K1）[HC-3][SC-3][EC-3]

| 检查 | 独立证据 | 判定 |
|---|---|---|
| 四锚齐备 | `spec/topology/tasks/checklist/note` 均存在 | 齐备 |
| 互不冲突 | `tasks.md:133–134` 仍写 **W13 “待回填”/P10a “待启动”**；`topology.md:168–171` A3 台账 **W10–W13 全部“待回填/待启动”**；但 `REPORT.md` 3:01:35 已以“叶 W13”产出、`GATE.json` 3:02:41 已含 A3 结论；`note.md` §8.3 未列 W13。tasks/note mtime 2:49/2:50，均早于 REPORT/GATE | **K1 部分不成立**（观察项 OBS-8） |
| actual_agent_id | `REPORT.md:3` 自称“叶 W13”，但 `REPORT.md`/`GATE.json` 无 `task_id`/`ses_...`；`tasks.md` 未回填 W13 | **台账缺口**（rules-7-a §四） |
| `file_line_drift_verified` | `GATE.file_line_drift_verified.server_py` 写 `old 40/45/62 → current 36/41/58`；**实际当前仍是 40/45/62**（`read`/`grep` 一致）。commit_mark 写 `old 323/299/1689 → current 322/298/1686`；**实际仍是 323/299/1689** | **观察项 OBS-9**（漂移说明本身反向/错误；实质代码与叶报告一致） |

> 其他锚点：`spec §9` 的 write surface、`checklist §8` 的 K26–K32 与 GATE 的 `invariants` 基本对应；但 GATE **未覆盖 K12/K13/K14/K15/K16/K17**，只列 A3 专项 + K20/K25。K14 的缺失与 §3.9 的超墙叠加，不能视为“全 gate 通过”。

---

### 3.11 跨线协同（TSL）与共享面 [EC-2][EC-6]

| 检查 | 证据 | 判定 |
|---|---|---|
| 共享核/桥只读 | W12/W16 报告 §8/§7：owner 10508/23188 前后一致、未重启；`run_r17 --stop` `residue=[]` | 符合 |
| W14 共享实例冲突 | dev-70 被他叶重新拉起；`arms/clean/userData/Data/agents.db` 121→1；W14 **未注入**、报 `BLOCKED(shared_instance_in_use)` | 符合 TSL（停手、不扰动） |
| 跨线通告 | W14 报告 §7 登记了共享面事实与影响；W16 报告记录“他线 dev-59 未触碰” | 基本符合；未见显式协同锚点（episode），但风险已被阻断 |
| M4 | 不适用（单线观察） | — |

---

## 4. 结论等级

### 4.1 硬阻断（流程红线 / P0 事故候选）

**HB-1 批次时间墙超限（§3.9）**：`batch_driver_w16.py:152` 批级整轮墙 = **1180s**（W12 为 285s）；实际 chunk **359.2 / 361.7 / 541.9s**，其中 541.9s 超 5min；无审批。按 spec §6 / K14 / HG-4 / AGENTS §4.13 v46，属**未获批超墙**，须停手、保现场、上报人类，不得作为合规闭合证据。**不影响已记录数值的算术复算；影响 W16 批次（含 p01）的流程合规性。** 口径歧义（adapter 单案 vs driver chunk）须人类裁定；未裁定前从严。

> 说明：这是**流程红线**，不是“产品 KPI 红”。产品 KPI 由执行者自报 `BLOCKED(R-PANEL_DOM)`、`<300` 未达，本审查不改写。

### 4.2 软阻断

**无满足 SB-A/SB-B/SB-C 门槛的软阻断。** 两项接近 SB-B 边缘，但均被报告显式披露且未形成“<300 PASS”的假闭合，故登记为**高优先观察项**而非 SOFT_BLOCK：
- **OBS-3**（n/口径未统一，见 §3.5）：`GATE` 的 `C2 n=2/C0 n=0/pairs=0` 与 `rejudge_w12.json` 的 `rejudged_valid_d_total=true`（C0 007）/`paired[0]` 并存；须用统一口径重列。
- **OBS-4**（`verdict=PASS` 与 `inner=UNDECIDABLE` 并存，见 §3.8）：006/p01 的 case 级 PASS 依赖 post-hoc/operationalised 口径；须显式标注 `PASS_REJUDGED`/`PASS_OPERATIONALISED` 或保留 `UNDECIDABLE` 另列。

### 4.3 观察项（均附证据）

| # | 观察项 | 证据 | 条件 |
|---|---|---|---|
| OBS-1 | lease 的“RED=AssertionError”是格式化字符串，不是真实断言 | `probe_lease_ttl.py` `assert` 计数 0；`:166/169–173/193–195` | HC-1/EC-3 |
| OBS-2 | `EUREKA_LEASE_TTL_MS` 无“仅测试实例”技术隔离 | `config.py:138–140` → `server.py:62` | SC-2/EC-2 |
| OBS-3 | n/分母口径未统一（C2 2 / C0 0 / pairs 0 vs rejudge C0 1 / pair 1） | `GATE.product_kpi`、`rejudge_w12.json`、`W12_REPORT.md:100`、`W16_REPORT.md` §3 | HC-1/SC-3/EC-3 |
| OBS-4 | case 级 PASS 与 `inner=UNDECIDABLE` 并存 | `w12b1-006-c2/timing_decomp.json`、`w16-p01-c2/timing_decomp.json` | HC-1/EC-3 |
| OBS-5 | R-PANEL 被写成“primary/单向根因链”，但 006 同窗 DOM=10 | `dev70_stdout.log` 00:40–00:55 379 行 fail-closed；`:8628614` record；`db_snapshot_transcript.md` 006 子树=10 | HC-1/HC-2/EC-3 |
| OBS-6 | W16 v2 “agents.db 11–16”无持久证据；现有 trace `db_nodes=0` | `W16_V2_REPORT.md` §3.1；`w16a2-007` `last_poll.db_nodes=0`、`struct.subtree=1` | EC-3 |
| OBS-7 | D_DOM 的 mark 选取是 target(root)，t_ui 可能是 first_nonroot；本例同 commit 未致病 | `w16-p01-c2` `commit_mark.target_id` vs `t_ui_first_nonroot_id`；三条 mark `committed_at` 相同 | HC-1/EC-3 |
| OBS-8 | 四锚/台账不一致：W13 已在 REPORT/GATE 产出，但 tasks/topology 仍“待启动/待回填”；W13 无 task_id | `tasks.md:133–134`、`topology.md:168–171`、`REPORT.md:3`、mtime 3:01/2:49 | HC-3/SC-3 |
| OBS-9 | `file_line_drift_verified` 的 old/current 映射反向/错误 | `GATE.file_line_drift_verified.server_py` vs 实际 `server.py:40/45/62`；commit_mark 323/299/1689 | EC-3 |
| OBS-10 | clean 池（sessions=0）未取证 | A2 OBS-10 未在 A3 补；各报告无 sessions=0 证据 | SC-3 |
| OBS-11 | GATE 写面清单漏 `vitest.config.ts` | `W11_EVIDENCE.md` §7；`GATE.write_surface_check` 5 文件列表 | EC-2/EC-3 |
| OBS-12 | `_harness/stop_pilot_r17.py` 源文件缺失，`timing_decomp` 静默加载 pyc | glob 仅 `.CORRUPT_20261120`；`timing_decomp_r17.py:56–66` | EC-1/EC-3 |
| OBS-13 | 006 的 post-hoc terminal 事件已不可独立复核（truth DB 重开） | `rejudge_w12.json` 引 `evt_490388e3529043b7a940fc68`；独立 `sqlite3` 查 `arms/clean/kernel-data/truth_eureka.db` **无此 event_id / 无 006 aggregate terminal** | EC-3 |
| OBS-14 | W16 v2 的 4-consecutive 止步未触发（5 attempts/0 valid 仍续跑），以“10 案批 0/10”停 | `chunk_a2_1.json`/`chunk_a2_2.json` `stop_reason=null`；`W12_REPORT.md` §3 的 4-consecutive 规则 | EC-3 |

### 4.4 当前不可判定

| # | 项 | 原因 |
|---|---|---|
| UND-1 | R-ROOT-NOOP 的精确竞态是否为 C0 系统性 | W15 仅 n=1；C2 同刻成功；W15 自己标“当前不可判定” |
| UND-2 | R-PANEL 的 parser 漂移是否为**充分/唯一**原因 | 006 同窗 DOM=10；W16 v2 保留“实例退化”候选；缺“修 parser 后复测”对照 |
| UND-3 | 006 的 post-hoc terminal 事件是否真实存在 | DB 已重开；仅转录（见 OBS-13） |
| UND-4 | W16 v2 DOM 1–3 是产品 fail-closed 还是实例/面板状态退化 | W16 v2 §3.2 明示两候选；区分实验未做 |
| UND-5 | `<300ms` 是否可达 | C2 n=2（638.4/757.0），无统计力；产品优化未进入 |
| UND-6 | 批次时间墙“批=chunk 还是 adapter 单案” | 需人类裁定（§3.9） |
| UND-7 | `max_label=0` / label 读面是否器械缺陷 | W16 v2 全案 `dom_max_label=0`；p01 trace label 0 但 gate label 3（fullscreen 后）；未独立复跑 |
| UND-8 | `stop_pilot_r17.py` 的 pyc 与污染源是否逐字一致 | 无 hash 对照；源文件缺失 |

### 4.5 总体

- **不发放“通过”**。
- 产品 KPI：执行者已自报 **`BLOCKED(R-PANEL_DOM)`、`<300` 未达、GN-004 A3 前置未闭合**；本审查确认该表述与证据一致，**没有发现把 `<300` 写成 PASS 的假闭合**。
- 但 **HB-1（批级时间墙）** 使 A3 交付不能以“流程合规”闭合；须人类裁定/立案后再议。

---

## 5. 未独立验证项（仅基于声明的判断；不得伪装已证伪）

| # | 未独立验证 | 声明来源 | 影响 |
|---|---|---|---|
| U-1 | W12/W16 的 live 计时未重跑；数值来自 `timing_decomp.json` 与日志 | 叶报告 | 算术可复算；运行期未复现 |
| U-2 | commit mark 的浏览器零副作用测试未复跑 | `W11_EVIDENCE.md` | 代码级只读路径已读；测试未重跑 |
| U-3 | 006 的 post-hoc terminal 事件（`evt_490388e3529043b7a940fc68`）在保留 DB 中**不存在** | `rejudge_w12.json` | 该 rejudge 的物理依据不可独立复核；只能以转录为据 |
| U-4 | W16 v2 “agents.db 11–16”无 DB 转录 | `W16_V2_REPORT.md` §3.1 | 三层计数缺中层证据 |
| U-5 | C0 no-op 的 `preBusy` 竞态未复跑 | `W15_REPORT.md` §3 | n=1；原因不可判定 |
| U-6 | `stop_pilot_r17.py` 的 pyc 是否为正确版本 | 无源/无 hash | 重跑性存疑 |
| U-7 | `public/`、`current-note`、主进程“未触”仅 mtime/文件系统级 | 无内容 hash 基线 | 未发现变化，但不能排除同 mtime 改写（未见迹象） |
| U-8 | W16 批次的实际 `--whole-s` 值未写入 chunk JSON；1180 来自源码默认 | `batch_driver_w16.py:152` + chunk wall | 若运行显式传了更小值，结论需修正；但 541.9 > 300 已客观存在 |
| U-9 | `max_label=0` 的器械含义未独立复跑 | W16 trace | 不影响 node<10 的主结论 |
| U-10 | W14 的 dev-70 被他叶 re-provision 的“他叶”身份未独立确认 | `R_PANEL_REPORT.md` §7 | 共享面事实已登记，责任方未核 |
| U-11 | 未逐份逐行读 202 个 case 的全部 JSON；关键样本（006/007/p01/a2-007/a2-001）逐字段读，其余以 `chunk_*.json`/`samples_*.jsonl`/九件套扫描聚合 | — | 未覆盖的单案细节可能另有异常；本审查计数以聚合为主 |

---

## 6. 后续动作 / 送达建议

### 6.1 必须送达人类（硬阻断）

1. **HB-1 批级时间墙**：把 `batch_driver_w16.py:152`（1180s）与 `chunk_b1=359.2 / chunk_a2_1=361.7 / chunk_a2_2=541.9` 原文送达；请人类裁定：
   - 选项 A：按 spec §6/§4.16 认定“chunk = 批” → **未获批超墙，P0 事故**，W16 批次（含 p01）不作为合规闭合证据；登记事故、保留 partial 证据、不得重试扩大。
   - 选项 B：认定“批 = adapter 单案” → 记录口径解释，补一份“批级墙口径”说明；但驱动仍应在代码内设 ≤300s 的 chunk 墙，不得留 1180s 默认。
   - 建议：无论 A/B，先把 `batch_driver_w16.py` 的默认 `--whole-s` 降回 ≤300s（或显式要求 `--approved-overrun`），否则同类超墙会复发。

### 6.2 执行者/父层须修正（不闭合）

1. **n/口径**：按 §3.5 统一重列 `valid_full` / `valid_d_total`；把 `rejudge_w12.json` 的 C0 007（1076.3）与 pair 显式标注；GATE/REPORT 的“C2 n=2 / C0 n=0 / pairs=0”加注“full-valid；D_total-only 另计 1/1”，禁止两种口径并存无说明。
2. **case 级 PASS**：006/p01 的 `verdict=PASS` 改为 `PASS_REJUDGED`/`PASS_OPERATIONALISED`（或保留 `UNDECIDABLE`，另列复核值），避免下游把 `inner=UNDECIDABLE` 的样本当 strict valid。
3. **lease 红先证**：把 `probe_lease_ttl.py` 的 `defect_stack` 字符串改为真实 `assert span == expected`（或把文案改为“判定 FAIL”而非“AssertionError”），使 K12 字面成立。
4. **R-PANEL 表述**：把 `note.md:190–192` / `GATE.gate_reason` 的“根因链”降为“已证缺陷 + 主要使能因素”；在对照实验（修 parser / 重启实例）前保留“充分性不可判定”。
5. **W16 v2 中层证据**：补 `agents.db` 子树计数转录（含 root/cherry id、SQL、时间），或删除“11–16”声明；不得以 `db_nodes=0` 的旧器械读面为据。
6. **四锚/台账**：回填 W13 的 `task_id`（或注明“主线程内联”）、更新 `topology.md §11–12` 与 `tasks.md §9–10`、修正 `GATE.file_line_drift_verified`（server.py 实际 40/45/62；commit mark 323/299/1689）。
7. **器械源**：恢复 `_harness/stop_pilot_r17.py` 源（或提供 pyc 的 hash/版本证明），移除 `timing_decomp` 的静默 pyc 回退（改为显式失败+原因），避免后续复跑加载未知版本。
8. **写面清单**：GATE `write_surface_check` 补 `cherry-studio-v1.9/vitest.config.ts`（W11 已自报）与 `_harness` 器械文件。
9. **clean 池**：K30 补 `sessions=0` 的独立取证（或显式标 `UNDECIDABLE(clean_pool_not_evidenced)`）。
10. **R-PANEL / R-ROOT-NOOP**：保持闸门包，不在 A3 授权内改主进程；由人类决定是否开 A4 修主进程（G1/G2/G-ROOT-NOOP）。

### 6.3 不得做的事

- 不得把本审查的“硬阻断”改写成“产品 KPI 红/绿”；产品 KPI 仍是 `BLOCKED(R-PANEL_DOM)` / `<300` 未达。
- 不得用 `verdict=PASS` 的 006/p01 直接宣称 `n≥21` 或 `<300` 可达。
- 不得在未裁定的情况下把 W16 批次当合规证据重跑/扩量；先处理 HB-1。
- 不得修改执行者产物来“消除”本审查发现；只允许补证/重算/登记。

---

## 7. 计数摘要（可复算）

| 计数 | 值 | 来源 |
|---|---|---|
| F40 case 目录（含 result.json） | 202 | P-4 扫描 |
| 九件套齐全的适配器 case | **198 / 198** | P-4 |
| 非适配器 `instance/*` 目录 | 4 | P-4（lease instance） |
| `payload shape invalid` 日志行 | **6,320** | P-1 |
| 其中 00:40–00:55 | **379** | P-1 |
| `global stop no-op` 行 | 3 | P-1 |
| `root human record produced` 行 | 7 | P-1 |
| lease 单元/实例 span | 30000（默认）/ 180000（env）/ 180194（W12 root） | P-2/JSON |
| fencing/gateway 回归 | 17+1+8+8 = **34 passed** | F40 结果 |
| C2 operationalised 样本 | **2**（006 757.0 / p01 638.4） | JSON |
| C0 D_total-only 样本 | **1**（007 1076.3） | JSON/rejudge |
| pair（D_total-only / full） | **1 / 0** | rejudge vs GATE |
| gate 命中 | W12 2/14、W16 v1 1/7、W16 v2 0/10；合计 **3/31（9.7%）** | chunk JSON |
| 超 300s 的 chunk | **3**（359.2 / 361.7 / 541.9） | chunk JSON |
| 驱动批级墙 | W16 **1180s** vs W12 **285s** | 源文件 |
| 核改动 | 1 文件 2 处（`server.py:40/45/62`） | 读码 |
| 主进程/public/current-note 写 | 0 / 0 / 0（A3 窗口） | P-5 |
| 四锚冲突 | tasks/topology 仍“待启动/待回填”，REPORT/GATE 已出（W13 无 task_id） | §3.10 |

---

## 8. 审查自身可证伪性

- 后续审查者读本文件 + 相同实体文件，应能复算 §3.1–§3.10 的每个计数；关键复算命令/入口：
  - 日志计数：Python 流式扫描（本文件 §2.2 P-1 描述；模式 `payload shape invalid` / `global stop no-op`）。
  - lease span：`sqlite3 file:.../truth_eureka.db?mode=ro` `SELECT acquired_at_ms,expires_at_ms FROM aep_lease`。
  - D_commit/D_DOM：`timing_decomp.json` 的 `capture.commit_marks.byId[target_id]` 与 `metrics`。
  - 时间墙：`chunk_*.json.wall_total_s` + `batch_driver_w16.py:152`。
- 本审查的**未独立验证项**已列 §5；不得把 §5 的声明当作已证事实。
- 本审查**未**修改任何执行者产物；唯一写入 = 本文件。

---

> 结论一句话：**A3 的 lease/commit 前置接线与 R-PANEL/R-ROOT-NOOP 的缺陷定位大体成立，`<300ms` 未被假报 PASS；但 W16 驱动把批级墙从 285s 放宽到 1180s 并实际跑出 359.2/361.7/541.9s 的 chunk（无审批）——按 v46 属第一等工程事故候选（硬阻断）；n/valid 口径与 rejudge 源证据未统一（高优先观察）；R-PANEL 的“唯一根因”表述过强，006 同窗 DOM=10 是反例；W16 v2 的 agents.db 11–16 无持久证据。**
