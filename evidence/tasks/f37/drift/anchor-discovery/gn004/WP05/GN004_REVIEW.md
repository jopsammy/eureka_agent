# GN-004 独立审查 · WP-05（变更源四值）

> 审查角色：GN-004 独立审查叶（无知之幕）；只读产品/只写本目录。
> 日期：2026-11-15（本地 UTC+8；运行信号为 UTC）。
> 审查对象：WP-05 交付与证据全集（非 eureka spec 规划产物本身；四锚仅作基线读取）。
> 结论等级：**警示放行（CAUTION-PASS）**；无 HARD 阻断、无 SOFT_BLOCK；**3 项必改（[V] 前）**、**8 项观察**、**1 项人类裁决**。
> **不宣称 WP-05 已闭合**；闭合归人类 `[V]`。

---

## 1. 审查对象

- 阶段：f37-anchor-discovery · W4 · WP-05（L2/`[P3]`，GL-A 主持）「变更源四值」：
  `count==0`→overflow+rebaseline、目录事件分类、周期对账预算、四值状态机、runtime 单点接线。
- 交付：`landing/GL_A/WP05/{GROUP_CONTRACT.md, RESULTS.md, CLOSEOUT.md, ledger.json, probes/**, evidence/**}`、
  `verify/{VERIFY_REPORT.md, probe_independent_wp05.py, runs/20261115T142648Z_WP05/**}`、
  变更档 `.trae/documents/20261115_模块14_WP05_变更源四值.md`。
- 产品（只读）：`cui/core/freshness.py`（822 行）、`cui/core/runtime.py`（8 处接线）、
  `cui/adapters/{test/event_source.py, opencode/events.py, eurekaagent/events.py}`、
  `gap/wp4_source/rdcw_watcher.py`（GAP-S1 原始缺陷点）。
- 判据基线：`topology.md §10.3`、`spec.md` C-AD-4/8/9/11/12 + §13.3.3/§13.3.4、
  `checklist.md` C-AD-4/8/9/11/12、`gap-plan.md §1.4`、`lifecycle-plan.md §2.1–§2.3`/LIFE-02、
  `note.md` ADR-2。

## 2. 读取实体（独立读取，非执行者摘要）

**文档全文**：`GROUP_CONTRACT.md`(113)、`RESULTS.md`(125)、`CLOSEOUT.md`(73)、`ledger.json`(62)、
`verify/VERIFY_REPORT.md`(232)、变更档(167)；`tasks.md` §2/§2.3/§3.1/§3.2（原文）、
`checklist.md` §1（原文）、`spec.md` §13.3/§7 C-AD 表、`topology.md §10.3`（原文）、
`gap-plan.md §1.1–§1.4`、`lifecycle-plan.md §2.1–§2.3`/§3.2/LIFE 表、`note.md` ADR 段。

**代码事实（只读）**：`freshness.py` 全 822 行逐段读（四值常量/op 归一/`ReconcileBudget`/
`on_attach`/`on_overflow`/`on_reconcile`/`on_rebaseline`/`observe_event`/`signal`/`_compute_state`/
`snapshot`）；`runtime.py:41,323-326,373-386,700-715,761-763,821-833,941-942,2094-2130`；
`test/event_source.py:44-51`（`status()` 返回 `source=scripted`）；`opencode|eurekaagent/events.py`
`status()`（`source=self._name` ∈ `opencode/opencode_db_replay/opencode_sse`、`eurekaagent/u1/governance`）；
`gap/wp4_source/rdcw_watcher.py:206`。

**运行信号原文**：`evidence/wp05_freshness_contract/{result,resources,time_wall,cmd,orphans}.json + stdout.log`、
`evidence/f38_regression/stdout.log`、`evidence/adapter.log`、`evidence/summary.json`、
`verify/runs/20261115T142648Z_WP05/{independent,f38,redteam}/**`、`WP09/verify/.../redteam_aoss05/stdout.log`；
mtime：`freshness.py 11-15 22:22:02`、`runtime.py 11-15 22:08:21`、tests 全 `2026-11-04`。

**本审查自建第三证据源（经 F40 唯一入口）**：`probe_gn004_wp05_audit.py` →
`evidence/gn004_wp05_audit/**`（`run_id=20261115T145815Z_27896`，PASS，1.053s/120s，
child_rss_max 30.34MB，avail_min 10345.0MB，orphans=[]）。

## 3. 核心证据（逐项标注条件编号）

### 3.1 四值语义：**已闭合**（三证据源一致）

| 断言 | 独立核验方式 | 结果 | 条件 |
|---|---|---|---|
| 默认 `UNKNOWN`（reasons `no_source/unarmed`） | 我直跑 `FreshnessTracker()` | `UNKNOWN` ✓ | HC-1 |
| `FRESH` 仅当 13 项前置全真 | **15,360 组合穷举真值表** vs 我按契约文本独立重写的 oracle | **mismatch=0 / violation=0**；仅 3 组可达 FRESH（`kind∈{persistent,git,other}` 且 persistent∈True） | HC-1 / EC-3 |
| watcher-only **永不** FRESH | 穷举 + API（`on_attach({"source":"watcher"})`→DEGRADED；再 shards+reconcile 仍 DEGRADED，`persistent=false`） | 成立（`_is_watcher_only` 先于 FRESH 分支，且 FRESH 硬要求 `_persistent`；**双结构封锁**） | C-AD-11 |
| 无静默 FRESH | 变异体红先证：`_compute_state` 恒 FRESH → 我的审计**捕获 15,357 处违反**；watcher→FRESH 变异体亦被捕获 | 判据有区分力，非恒真 | EC-3 |
| overflow 仅 TRUE+零字节 | `{"read_ok":True,"count":0}`→STALE(`overflow_count=1`,`rebaseline_required=true`)；`{"kind":"empty","count":0}`→overflow_count=0、仍 FRESH、记 `overflow_ignored` issue | 成立（普通空批不溢出、且留显式 issue） | C-AD-4 |
| overflow 后仅 reconcile **不清零** | `on_reconcile(covered=True,lag=0)` 后 `overflow_count` 仍 1、state 仍 STALE；`on_rebaseline()`→STALE；再 reconcile→FRESH | 成立（代码 `:464-466` 只清 `rebaseline/stop`，不清 overflow） | C-AD-4 |
| 停机窗口 50 → STALE | `on_stop_window(50)`→STALE(`stop_missed=50`) | 成立 | C-AD-11 |
| 无源/未 armed/closed → UNKNOWN | 穷举给出 `UNKNOWN ⟺ (closed ∨ ¬armed ∨ kind==none)` 双条件成立；`close()`→UNKNOWN/unarmed | 成立 | C-AD-4 |
| 非法 signal 不静默 | `signal("frobnicate")` 抛 `CuiError` | 成立 | EC-5 |

### 3.2 捕获率 / 回归 / 红队（数值复核）

| 项 | 实现叶 | L4 独立 | 我的复核 | 条件 |
|---|---|---|---|---|
| 1e4 runtime ingest | 10000/10000, ratio 1.0, `{"add":10000}`（1.889s） | 10000/10000/1.0（1.094s，独立探针） | 读两包**原文 stdout** 逐字一致；未复跑 | HC-1 |
| 1e5 tracker 直测 | 100000/1.0（0.570s） | 100000/1.0（0.300s） | 同上一致 | HC-1 |
| 四值矩阵 | 10 行 | **13 行**（增 overflow→仅 reconcile 仍 STALE、lag_recovery_watcher、shards_incomplete） | 我的穷举覆盖同一语义 | C-AD-4/11 |
| f38 四文件 | 103 passed + 37 subtests（16.86s） | 103 + 37（10.71s，独立 run） | 两包 stdout 原文一致；**tests mtime 全 2026-11-04 未改** | EC-3 |
| redteam | 未自跑（RESULTS §5A 引 L4） | A-OSS-05 单测 PASS（1 test/1 subtest） | **`14 passed, 45 subtests` 实存于 WP09 包**（`20261115T2248Z`，晚于本叶 14:08Z 约 8.7h） | EC-3 |
| 目录归一/预算 | add4/modify2/delete2/rename1、issues 2；5 片/覆盖 | 同 + 超额整轮 flagged + 非法预算抛错 | 我抽测 `plan_round(1e5,200MiB)`→5 片、covers=true | C-AD-4 |
| core 无 host 名 | — | 扫描 12 文件 hits=[] | 我独立 grep `eureka|cherry|opencode|崔判官` on `cui/core/*.py` → **0 命中**；`freshness.py` 仅 import stdlib + `..errors` | EC-2 |

### 3.3 红先证 / 器械自检 / 证据链（EC-3）

- 实现叶与 L4 均用 `expect_assertion_error(fn)`（先断言错期望、必得 `AssertionError`，否则自身 raise）：
  `red_capture_9999`、`red_empty_as_overflow`、`red_unreconciled_fresh`、`red_watcher_fresh`、
  `red_rename_without_from`、`red_over_budget`、`red_close_fresh`、`red_capture_1e5_minus_1` 全 `true`。
- 器械自检：`instrument_observed_gt_0`、`instrument_transitions`、`instrument_op_total`/
  `instrument_op_total_9`、`instrument_scanned_gt_0`、`red_seeded_host_name_detected` 全真。
- 九件套齐全（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）；
  六值状态无 TIMEOUT/STALL/BLOCKED/UNDECIDABLE；`orphans=[]`；两 case 均经 F40 适配器（`adapter.log` 逐行可追）。
- **L4 独立性成立**：独立探针文件（不复用实现叶探针）、独立 run 目录、独立自写 walls
  （Deadline 110s/StallGuard/assert_rss）；且**反向纠错**——指出 `RESULTS.md §1` 把
  `status()`(2128-2129) 与 `_health_view()`(832-833) 行号标签互换（**我核对属实**，文档瑕疵）。

## 4. 结论等级

**警示放行（CAUTION-PASS）** — 硬性红线通过；四值语义、无静默 FRESH、watcher-only 永不 FRESH、
overflow 判据、停机 STALE、目录归一、预算、runtime 单点接线、core 无 host 名，均经**三个独立证据源**成立。

**SOFT_BLOCK 判定**：SB-A 方向漂移=否（四值方向一致且更保守）；SB-B 假闭合=**否**
（`RESULTS/CLOSEOUT` 明确「不宣称闭合」，残差逐条列出）；SB-C 批量模板化=否。→ **无 SOFT_BLOCK**。

### 4.1 三值状态

| 检查点 | 三值 | 依据 |
|---|---|---|
| C-AD-4 四值显式 / 无静默 FRESH | **已闭合**（core 判据层） | 15,360 组合真值表 + 双探针 + 变异体红先证 |
| C-AD-11 watcher-only 永不 FRESH / 停机 STALE | **已闭合** | 双结构封锁 + stop50 case + 13 行矩阵 |
| 1e4/1e5 捕获 100%、f38 103/37 | **已闭合** | 两包原文 + mtime（tests 未改） |
| C-AD-8（Homura 停摆 DEGRADED，与 WP-08 共担） | **未闭合（无任何证据）** | topology §10.3 列为 WP-05 验收项；本包无停摆注入 case |
| C-AD-9（8 态 + 40/16 迁移表外拒绝，与 WP-01 共担） | **未闭合（无交付物）** | topology §10.3 输出④ 要求 `transition()` 白名单 + `transition_56.json`；**均不存在** |
| C-AD-12（D1–D8 每类闭环，与 WP-08 共担） | **未闭合（无证据）** | 本包无 D1–D8 8 案 |
| overflow 端到端（GAP-S1 真实丢事件点） | **未闭合（残差，已披露）** | `gap/wp4_source/rdcw_watcher.py:206` 仍 `if count.value > 0:` 静默跳过 |
| 8 态机 / 40 迁移 / Status 五值等 | **未开始（残差）** | 归 LIFE-02（`lifecycle-plan.md` LIFE-02 确有此 WP） |

### 4.2 必改项（人类 `[V]` 前须修正；不阻断其他 WP）

1. **【HC-1/EC-3】四锚对 WP-05 的范围不一致，"已完成"表述失真。**
   `topology.md §10.3` 声明 WP-05 输出 5 项（含 ④「四值/**8 态**状态机（`transition()` 走 40 条白名单，
   表外拒绝且不写状态）」）与验收 5 条（C-AD-4/**8**/**9**/11/**12**）、证据落点含 `transition_56.json`；
   `spec.md`/`checklist.md` 仍把 C-AD-9 归「WP-01/WP-05」；`note.md` ADR-2 明写「**WP-05 实现迁移执行器**」。
   而 `tasks.md`（11-15 更新）把 WP-05 验收收窄为 C-AD-4/11，交付物只有四值机（无 `transition()`、
   无 `transition_56.json`）。→ 三处锚点（tasks vs topology/spec/checklist/note）**互不一致**，
   且收窄未登记为锚点变更、未呈裁（`rules-7-b §三-3`）。须：① 把 WP-05 交付口径改写为
   「四值层已交付；8 态/迁移执行器/C-AD-9 归 LIFE-02」；② 同步修 `topology.md §10.3` 与
   `spec.md`/`checklist.md` 的 C-AD-9 归属（或明确写明「WP-05 仅共担四值半边」）。
2. **【HC-3/EC-3】`tasks.md §3.2` 台账未回填 WP-05 的 `task_id`。**
   实现叶 `ses_e2080d840ffeV3qVl8oqA3muYM`、L4 `ses_e2069485cffeuWA06HM3Lisf` 仅存于
   `landing/GL_A/WP05/ledger.json`；`tasks.md §3.2` 仍为「落地段（未启动）」、WP 行仍「待回填」。
   违反 `rules-7-a §四`「四锚活跃须同步 `tasks.md`」。同 `WP-09` OB-4 同类缺陷，非本叶独有。
3. **【EC-3/SC-3】实现叶证据包与最终产物时序错位（evidence-code skew），须显式标注。**
   `freshness.py` mtime **22:22:02（本地）= 14:22Z**，晚于本叶证据 run **14:08:27Z**、早于 L4
   **14:26:48Z**；该次修改即红队要求的 `_PERSISTENT_KINDS` 移除 host 名（`ledger.json:45` 自述）。
   即：**WP-05 evidence 包不对应最终代码**，最终代码的事实证据只有 L4 run + 本次 GN-004 audit。
   `RESULTS.md`/`CLOSEOUT.md`/变更档均未记录该次改动（仅 `ledger.json` 一行）。须：① 在
   `RESULTS.md`/变更档加「证据早于 22:22 代码修改；最终代码以 L4 run `20261115T142648Z_WP05` 为准」；
   ② 按 `rules-6` 在变更档补该次代码修改（同一变更档追加即可）。

### 4.3 观察项（须人类知悉 / 承接到 LIFE-02；非阻断）

1. **【OB-1 · 语义接口债 · SC-1/SC-2】四值机可达 spec 明列的非法迁移 `STALE→FRESH`。**
   我实测 `transitions=[UNKNOWN→DEGRADED, DEGRADED→FRESH, FRESH→STALE, STALE→FRESH]`；
   停机窗口 50 **仅经一次 reconcile（不必 rebaseline）即回 FRESH**（`stop50_recovery_via=reconcile_only`）。
   而 `spec.md §13.3.3` 把 `STALE→FRESH` 列为非法迁移 #4、§13.3.4 要求「强制插入 `REBUILDING` 中间态」，
   `lifecycle-plan §2.2` 同。当前 `freshness_state` 已进 `status()/healthz`，若下游（WP-08/HTM1）
   拿 `FRESH` 当闭合证据（spec I-4「只有 FRESH 影响闭合」），将**绕过 rebaseline 取证**。
   → 须在 LIFE-02 落地前明确：四值机是「投影」还是「状态权威」；若是投影，消费侧不得直接以
   `FRESH` 作闭合证据（或须同时要求 `rebaseline_required==False` 且 `overflow_count==0` 已取证）。
2. **【OB-2 · 调用方信任边界 · EC-3】`covered=True`（bool）无片证据即得 FRESH。**
   `on_reconcile(True, 0, 5)` → **FRESH**（我实测）；`on_reconcile(3, 0, 5)` → DEGRADED（部分覆盖被拒）。
   代码仅在「片数已知」时校验枚举/计数，bool 直通（`freshness.py:519-522`）。L4 §1.1 有 docstring 级保留，
   但三份文档均未点明「bool `covered` 属调用方强断言」。建议在契约/文档显式声明该信任边界。
3. **【OB-3 · 真实适配器推断失效 · HC-3】`attach()` 对真实源恒判非 persistent ⇒ 运行期恒 DEGRADED。**
   红队 A-OSS-05 要求 core 无 host 名，`_PERSISTENT_KINDS` 已移除 `opencode/eurekaagent`（保留
   `persistent|usn|ledger|journal|durable|sqlite|replay|scripted`）。我核 `opencode/events.py:219-224`
   `source∈{opencode,opencode_db_replay,opencode_sse}`、`eurekaagent/events.py:136-140`
   `source∈{eurekaagent,u1,governance}` ⇒ `canonical_source_kind` 返回原字符串 ⇒ `_persistent=False`。
   方向安全（永不 FRESH），但：① `GROUP_CONTRACT.md §6` 仍写「对 `opencode/eurekaagent/scripted`
   视为持久 replay 源」，**与最终代码不符（文档漂移）**；② FRESH 只能由调用方 `freshness_signal("source",{persistent:true,...})`
   显式注入（= 残差 R-6）。须修 `GROUP_CONTRACT §6`，并把「真实适配器推断链不做 persistent 判定」写入残差。
4. **【OB-4 · 生产路径未接线 · HC-1】C-AD-4「回绕显式」只在 core 判据层成立。**
   `gap/wp4_source/rdcw_watcher.py:206` 仍是 `if count.value > 0:`——GAP-S1 的真实丢事件点未改；
   产品内**无任何**调用 `freshness_signal("overflow")` 的生产者（我全仓 grep：`freshness` 仅出现在
   `runtime.py` 内部）。故「WP-05 完成」不得读作「GAP-S1 端到端修复」。已被残差 R-5 披露，此处仅防误读。
5. **【OB-5 · 契约消费缺失 · EC-2】topology §10.3「接口·契约消费」两项未交付。**
   ①「写 `AnchorRecord.source_state` 与 `ChangeRecord.source`」——`source_state` 在 `cui/**` **0 命中**；
   ②「产出状态→注入行为映射（`allow/annotate/annotate_only/deny`）」——`freshness.py`/`runtime.py`
   **无任何 `annotate/allow/deny` 词表**。属未接线（当前无消费者），但属 topology 明列输出，须登记残差。
6. **【OB-6 · 证据可达性 · EC-3】`redteam 14+45` 的数字证据不在 WP-05 包内。**
   `tasks.md` 两处引用该数字但无指针；实际 artifact 在 `landing/GL_A/WP09/verify/runs/20261115T2248Z_FINAL_PACK_DEFAULT/D_regression/redteam_aoss05/`
   （`14 passed, 45 subtests`，晚于本叶 8.7h，**覆盖最终代码**，故事实成立）。须在 `RESULTS.md` 补一跳指针。
7. **【OB-7 · 锚点滞后 · HC-3】`checklist.md` C-AD-4/11 仍写「未测」。**
   同一文件的 tasks.md 已写「已完成」、证据已落盘。`[V]` 前须把 C-AD-4/11 更新为
   「WP-05 四值层 PASS（run `20261115T140827Z_32620` + L4 `20261115T142648Z_WP05` + GN-004 audit）」，C-AD-8/9/12 保持「未测/未闭合」并注明归属。
8. **【OB-8 · 文档瑕疵 · EC-6】** ① `RESULTS.md §1` 的 `status()`/`_health_view()` 行号标签互换
   （832-833=`_health_view`、2128-2129=`status()`；L4 已披露，我已核对属实）；② 变更档 §5.2 四值矩阵
   摘要漏 `normal_empty_batch` 行（9 行 vs 实 10 行）；③ 变更档 `timestamp` 为 `00:00:00` 占位。

### 4.4 人类裁决项

1. **C-AD-8/9/12 的最终归属与验收时点**：`topology §10.3` 判给 WP-05（C-AD-9 与 WP-01 共担、
   C-AD-8/12 与 WP-08 共担），`tasks.md` 已静默收窄为 C-AD-4/11，而 `lifecycle-plan` 的 LIFE-02
   独立承接 8 态/40 迁移。→ 请裁定：**接受 WP-05 = 四值层、C-AD-9 归 LIFE-02**（并据此改锚点），
   还是**要求 WP-05 补齐 `transition()` 白名单 + `transition_56.json`**。

## 5. 未独立验证项（不得伪装已证伪）

- **未复跑** 1e4/1e5/f38/redteam。纪律理由：正式执行须经 F40 且不重复制造取证；改以
  「两包探针原文逐条核对 + 本审查自建 15,360 组合穷举审计（同源最终代码，14:58Z）」交叉。
  故 1e4/1e5 的**性能/耗时数值**（1.889s/0.570s/1.094s/0.300s）为文档采信，非我复算。
- **runtime 单点接线**只做只读核对（8 处）+ 采信两探针的 wiring case 输出；未单独驱动
  `attach→ingest→status` 全链（我的 audit 直用 `FreshnessTracker`，未建 runtime）。
- **L4 报告 §1.7 的「未改持久化/树/checkpoint」取证边界**：`cui/` 未被 git 跟踪、无 baseline，
  无法机械 diff。我以「`freshness` 符号仅出现于 `freshness.py`+`runtime.py` 的 8 处纯增量接线」
  复核该结论（与 L4 同口径），未做行级 diff。
- **`_PERSISTENT_KINDS` 修改前版本**不可得（无快照/git），故「移除 host 名」只能由
  `ledger.json:45` 自述 + `GROUP_CONTRACT §6` 残留表述 + L4 §1.6 三方互证，非直证。
- **`redteam 14+45`** 的 artifact 属 WP-09 包（时间 22:48 本地），我核对了其 stdout 原文与退出码，
  但**未确认其运行时 `freshness.py` 内容与我此刻所读完全一致**（mtime 22:22 < 22:48，合理但非直证）。
- 未跑 1e6 / dev / live；未验 `heavy_case_lock` 现场（本 WP 单 case 3.1s 未持锁，符合门槛）。

## 6. 后续动作

1. **必改 3 项**（§4.2）在人类 `[V]` 前完成：四锚范围口径统一、`tasks.md §3.2` 台账回填、
   evidence-code skew 标注 + 变更档补记。
2. **人类裁决 1 项**（§4.4）：C-AD-8/9/12 归属与 `transition()` 执行器是否由 WP-05 补交付。
3. **承接到 LIFE-02**：OB-1（`STALE→FRESH` 语义 vs 8 态表）、OB-2（bool covered 信任边界）、
   OB-5（`source_state`/注入映射）须在 LIFE-02 设计与验收中显式处理，不得默认继承。
4. **文档修正（执行侧）**：OB-3（`GROUP_CONTRACT §6` 漂移）、OB-6（redteam 指针）、
   OB-7（checklist C-AD-4/11 状态）、OB-8（行号/矩阵/timestamp）。
5. 上述完成前，**可继续** WP-06/WP-07/WP-08 推进；但 **WP-05 不得写入「已闭合」**，
   且 `[V]` 时人类须同时看到 §4.2 三项与 §4.4 一项。

---

## 附录 A · 本审查自建第三证据源（审计结果原文摘要）

`evidence/gn004_wp05_audit/stdout.log`（`run_id=20261115T145815Z_27896`，PASS，1.053s）：

- `truth_table`：`combos=15360`、`fresh_combos=3`、`mismatch_count=0`、`violation_count=0`。
- 变异体红先证：`mutant_always_fresh_detected=true`（**15,357 处违反被捕获**）、
  `mutant_watcher_fresh_detected=true`、`oracle_persistent_dimension_matters=true`。
- API 事实：`default_state=UNKNOWN`、`persistent_attach=DEGRADED`、`persistent_reconciled=FRESH`、
  `after_overflow=STALE`、`after_overflow_reconcile_only=STALE(count=1)`、`after_rebaseline_reconcile=FRESH`、
  `stop50_state=STALE`、`stop50_after_reconcile=FRESH(via reconcile_only)`、
  `watcher_after_shards_reconcile=DEGRADED`、`bool_covered_no_evidence_state=FRESH`、
  `partial_covered_state=DEGRADED`、`after_close=UNKNOWN/unarmed`、`reattach_after_close=UNKNOWN/unarmed`、
  `unknown_signal_raises=true`、`budget_slice_count=5`。
- 27 项 checks 全 true、`failed=[]`、`status=GREEN`。

## 附录 B · 本审查自身的器械自检（含一次假红排除）

- **假红排除（重要）**：首次用 PowerShell `ConvertFrom-Json` 读
  `evidence/wp05_freshness_contract/result.json` 报「无效 JSON（byte 399）」。经 Python
  `json.load(utf-8)` 复核 **36/36 JSON 全部可解析**、`cwd` 逐字为
  `D:\eureka_agent\modules\模块14_崔判官系统` 且目录存在。→ 该报错是**我的读取工具码页问题**
  （器械假红），**不是证据缺陷**，已撤销该指控、不写入结论。
- **我自身的器械缺口（如实披露）**：audit 探针的 `rss_mb()` 返回 `-1.0`（psapi 结构体签名不匹配）。
  RSS 断言实际由 F40 适配器执行：`child_rss_mb_max=30.34`、`avail_mb_min=10345.0`
  （<1024MB / ≥6144MB 门槛内）。该缺口不影响本报告任何行为结论。
- **审计判据可证伪性**：已用三个变异体证明其能红（见附录 A），故「0 mismatch / 0 violation」不是恒真。

---

### 证据一跳

- 实现叶：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/{RESULTS.md,CLOSEOUT.md,ledger.json,evidence/**}`
- L4 独立：`.../WP05/verify/{VERIFY_REPORT.md,probe_independent_wp05.py,runs/20261115T142648Z_WP05/**}`
- 本审查 audit：`test_reports/f37/drift/anchor-discovery/gn004/WP05/{probe_gn004_wp05_audit.py,evidence/**}`
- 代码事实：`modules/模块14_崔判官系统/cui/core/freshness.py`（`:308-379,382-430,437-468,519-544,658-711`）、
  `cui/core/runtime.py`（`:41,326,373-386,700-715,761-763,832-833,942,2128-2129`）、
  `cui/adapters/{test,opencode,eurekaagent}/events.py`（`status()`）、`gap/wp4_source/rdcw_watcher.py:206`
- 基线：`.trae/specs/f37-anchor-discovery/{topology.md §10.3, spec.md §13.3, checklist.md §1, tasks.md §2/§3.2, note.md ADR-2}`、
  `lifecycle-plan.md §2.1-§2.3/LIFE-02`、`gap-plan.md §1.4`
