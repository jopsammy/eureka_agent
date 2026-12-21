# GN-004 独立审查 · WP-05 strict（R3 · P2 复验）

> 角色：GN-004 独立审查（无知之幕）。**只读产品/契约**；作者写入仅 `test_reports/f37/drift/anchor-discovery/gn004/WP05_R3/**`。
> 日期：2026-11-16（本地 UTC+8）。审查类型：T2/T3（执行轨迹对照计划基线 + 交付前闭合项复验）。
> 结论等级：**警示放行（CAUTION-PASS）** — 无 HARD 红线、无 SB-B/SB-C；**1 项 P2 残留（B-1，WP-05 闭合前必修/须人类裁定）+ 1 项前次必改未闭合（B-2）+ 6 项观察**。**不宣称 WP-05 闭合**（与交付方 `can_close=false` 一致）。
> G3 仪器未加载：本次审查对象 = WP-05 strict **执行/证据/产品行为**，非 eureka spec 规划产物；`spec/topology/tasks/checklist` 仅作**基线**读取（§6.1 O1）。

---

## 1. 审查对象

- f37-anchor-discovery · W4/W5 · **WP-05 strict hardening（P2 全修）**：`GROUP_CONTRACT_STRICT.md`（人类裁决 2026-11-16）的实装与证据。
- 交付：`landing/GL_A/WP05/{GROUP_CONTRACT_STRICT.md, STRICT_RESULTS.md, ledger.json, CLOSEOUT.md, GROUP_CONTRACT.md, GROUP_CONTRACT_EXT_8STATE.md, RESULTS.md, RESULTS_EXT_8STATE.md, SPEC_ALIGNMENT_EXT_8STATE.md, strict_evidence_20261116_p2/**, verify_strict/**}`。
- 变更档：`.trae/documents/20261115_模块14_WP05_八态迁移扩展.md`（§六 + §6.1）。
- 产品（只读）：`cui/core/freshness.py`（sha256 `3b483347…a0763b`，53325B，mtime 12:17:21）+ 新建 `tests/test_cui_freshness_lifecycle.py`（`9c018be…b7c217`，18088B）。
- 基线：`spec.md §13.3.1-13.3.7 / §13.4 D1-D8 / §13.5 C-AD-8/9/12`、`checklist.md C-AD-8/9/12/4/11`、`tasks.md §2 / §2.13 / §2.14 / §3.2`、前次 `gn004/WP05_R2/GN004_WP05_R2_REVIEW.md`、R1 `gn004/WP05/GN004_REVIEW.md`。

## 2. 读取实体（独立读取；非执行者摘要）

**landing 全文**：`GROUP_CONTRACT_STRICT.md`(48)、`STRICT_RESULTS.md`(65)、`ledger.json`(325)、`CLOSEOUT.md`(84)、`GROUP_CONTRACT.md`(118)、`GROUP_CONTRACT_EXT_8STATE.md`(99)、`RESULTS.md`(127)、`RESULTS_EXT_8STATE.md`(40)、`SPEC_ALIGNMENT_EXT_8STATE.md`(25)、`verify/VERIFY_REPORT.md`(232)、`verify_strict/VERIFY_STRICT.md`(99)、`verify_strict/core_result.json`(390)、`verify_strict/capture_1e4_result.json`、`verify_strict/verify_strict_wp05.py`(1032)。

**运行信号全文**：`strict_evidence_20261116_p2/{adapter.log, summary.json, strict_capture_1e4/**, strict_f38/**}` 九件套；`verify_strict/runs/{p2_core_f40/**, p2_f38_f40/**}` 九件套 + `summary.json/adapter.log`；`impl/wp05/artifacts/{capture_1e4,code_fingerprint,summary}.json`。

**产品/测试全文**：`cui/core/freshness.py`（1425 行逐段）、`tests/test_cui_freshness_lifecycle.py`（470 行）；`runtime.py`/其它 py 仅 grep 关键符号（`freshness_signal` / `on_repair` / `signal("drain")`：生产侧无调用者）。

**变更档全文**；**四锚原文**：`spec.md` §13.3-13.5（行 325-499，含 396 行 I-10 原文）、`checklist.md` 行 32-50、`tasks.md` WP-05 行(60)/§2.13(185)/§2.14(190)/§3.2(204-220)。

**现场复算**：产品/测试 sha256、size、mtime 与 ledger `strict`/`code_fingerprint` **逐字一致**（我现场 `Get-FileHash`）。

**本审查第三证据源（自建，仅 import 产品 + stdlib，经 F40 唯一入口）**：
- `gn004/WP05_R3/probe_gn004_wp05_r3.py` → `audit_r3.json`（**36 checks 全 true**；红队式观察项见 §3.6）。F40 run `20261116T043653Z_9912`，PASS，0.55s，`orphans=[]`。
- `gn004/WP05_R3/probe_gn004_wp05_r3_i10.py` → `i10_r3.json`（**SPEC_VIOLATION**，见 B-1）。F40 run `20261116T043751Z_18440`，FAIL（预期：产品未满足 spec I-10）。
- 29 单测**独立复跑**：F40 run `20261116T043858Z_12060` → `29 passed in 0.21s`（`evidence_unit/wp05_strict_unit_29/stdout.log`）。

## 3. 核心证据

### 3.1 strict 契约符合性：**已闭合（契约口径）** [HC-1/EC-3]

| 判据 | 我的独立实测（`audit_r3.json`） | 结果 |
|---|---|---|
| 8 态 / 56 / 40 / 16；per-from 6/6/4/6/5/6/3/4；16 非法逐条 == EXT 契约 | 硬编码 spec 表比对 | ✅（`legal_table_matches_spec` / `illegal_set_matches_spec`） |
| target 精确（`" fresh "`/`"fresh"`/`"Fresh"`/`""`/`"DRAIN"`/`123`/`None`/`bytes`/`list`/`dict`） | 12/12 blocked `table_out`，状态不变；exact 同态 no-op | ✅ |
| `QUARANTINED→REBUILDING` 授权 | 8 种无授权形式 8/8 blocked `authorized_by_required`；`"  human  "` → REBUILDING 且审计保留原文 | ✅ |
| `on_repair` 前置 | UNKNOWN/FRESH/STALE/DEGRADED/REBUILDING/DRAINING ×（无/有授权）12/12 blocked `repair_requires_quarantined`，标记不变；经 `on_integrity("corrupt")` 进 QUARANTINED 后无授权不清标记、有授权清标记 + `rebaseline`；legacy mapping 仍有效 | ✅ |
| `DEGRADED→FRESH` 证据 | 无 evidence blocked；7 key 各缺 → blocked；13 种坏值 blocked（含 `blind_spots=None`）；完整 7 字段 / `{fields:…}` → FRESH；Homura/shard 自动恢复不回归 | ✅ |
| `drain` | `signal("drain")` → `CUI-E-100`、状态/审计不变；`draining`→DRAINING；`lifecycle target="drain"`→`table_out`；`target="DRAINING"`→落地；`close`→UNKNOWN | ✅ |
| 代码静态 | transition 体 token 无 `strip`/`upper`；双门 @544/@549；`on_repair` 前置 @1061 < 授权门 @1072 < 清标记 @1078；三 key `not in fields` @625/629/633 | ✅ |
| 产品未被本审查修改 | before==after sha256 | ✅ |

> 交叉：独立叶 `verify_strict/core_result.json` 40/40 + F40 `p2_core_f40`（`20261116T042415Z_24720`，PASS=2）+ 我的 36/36，三源同向。**契约书面内容（含 P2-1/P2-2）实装成立。**

### 3.2 数值项 [HC-1/EC-3]

| 项 | 证据 | 判定 |
|---|---|---|
| 29 tests | 交付自述 + **我经 F40 复跑 `29 passed in 0.21s`**（run `20261116T043858Z_12060`） | ✅ 已闭合（此前仅自述，本轮补独立执行证据） |
| 1e4 100% | `impl/wp05/artifacts/capture_1e4.json`（12:18:59，strict 产品指纹）`10000/10000/1.0/add=10000/issue 0` + 独立 `p2_capture_1e4` + 我的 `capture_1e4` | ✅（注：为 in-process 事件注入，非真实 watcher；见 O-5） |
| f38 103/37 | 两套 F40：`strict_f38`（`20261116T041859Z_5344`）与 `p2_f38_rerun`（`20261116T042313Z_23028`）stdout 均 `103 passed, 37 subtests passed`，exit 0；探针断言 expected=103/37 | ✅ |
| 独立 40/40 | `core_result.json` checks=40、failures=[]；F40 PASS；我逐读判据实现（真实产品行为 + 静态锚点 + 台账交叉） | ✅（口径瑕疵见 O-3） |
| 红先证 6/6 | 独立叶 6 类均 `red_assertion_error && green_ok`；我静态核对单测仅 **4 个** `test_red_*`（见 O-3） | ✅（弱口径） |
| `can_close=false` | `ledger.can_close_wp05=false`、`status=…pending_gn004_human`、tasks WP-05 行写“GN-004 R3 待审/人类 [V]” | ✅ 无闭合声明 |

### 3.3 **B-1（必改 · P2 残留）：I-10“拒绝任何迁出”未覆盖 INITIALIZING/DRAINING；且落态与隔离标记自相矛盾** [HC-1/SC-2/SC-3/EC-3]

spec 基线原文（`spec.md:352`、`:396`）：
- `QUARANTINED → INITIALIZING（人类授权硬重置）`；
- “若 current 为 QUARANTINED 且无 authorized_by，**拒绝任何迁出**（I-10）”。

我的实跑（`i10_r3.json`，产品 sha 前后一致）：

| 调用（QUARANTINED，`quarantine_flag=true`） | 结果 | 审计 | 落态后 `classify()` |
|---|---|---|---|
| `transition("INITIALIZING")`（**无授权**） | **INITIALIZING**（落地） | blocked_delta=**0** | **QUARANTINED** |
| `transition("DRAINING")`（**无授权**） | **DRAINING**（落地） | blocked_delta=**0** | **QUARANTINED** |
| `transition("REBUILDING")`（无授权） | QUARANTINED | 1（`authorized_by_required`） | QUARANTINED |
| `transition("INITIALIZING", {"authorized_by":"human"})` | INITIALIZING | — | **QUARANTINED**（`quarantine_flag` 仍 true） |

- **无授权迁出**：2/3 个合法出口未受 `authorized_by` 约束，与 spec I-10 / §13.3.2 冲突；严格契约 §1.2 只把门加在 `→REBUILDING`，**scope 收窄未在人类裁决文本/契约中显式登记**（`tasks.md §2.13` 仅写“authorized_by 必填”）。
- **自洽性**：即便带授权，`→INITIALIZING`/`→DRAINING` 也不清 `_quarantine_flag/_integrity` ⇒ `state=INITIALIZING` 而 `classify()=QUARANTINED`；下一次 `_recompute` 会回弹（我实测 `on_attach` 后回 QUARANTINED）。这是**状态/标记双源不一致**（违反“唯一写入口 + 分类候选”的单一真相意图）。
- 交付方自己的表驱动测试（`test_cui_freshness_lifecycle.py:381-409`）以 `evidence=None` 断言这两对“合法落地”，即缺口被测试固化，不是我的器械假红。
- `signal("close")` 于 QUARANTINED → 状态仍 QUARANTINED 但 `blocked_transitions` **0 条**（非法方向静默无审计；I-5/I-9 审计意图的边角）。

**判定**：按 **spec I-10 口径，`authorized_by` 未“全修”** ⇒ “P2 0”在整体口径上**不成立**；按 **strict 契约狭义口径（仅 REBUILDING）成立**。二者差异须人类裁定（EC-7 选择题见 §6）。

### 3.4 **B-2（前次必改未闭合）：`tasks.md §3.2` 仍未回填 WP-05 叶 `task_id`** [HC-3/EC-3/EC-6]

- `tasks.md` 中检索 `ses_e1d826980…`（strict L1）、`ses_e1d7a0320…`（strict L3）、`ses_e2080d840…`（基线叶）、`ses_e20072a9b…`（EXT L1）→ **全部 false**（`audit_r3.json.observations.tasks_md_wp05_leaf_ids`）。
- R1 §4.2 必改 #2、R2 §4.1/§6 均要求 `[V]` 前回填；当前仍未闭合。属主线程/GL-A 的 G2 锚点义务，非 strict 叶写面，但**阻断 WP-05 闭合声明**。

### 3.5 锚点滞后与历史文档漂移（观察） [HC-3/SC-3/EC-6]

- `checklist.md` **C-AD-8 / C-AD-9 / C-AD-12 仍为“未测”**（行 39/40/43），而 strict 交付已在状态层给出 C-AD-9 的 40/16 + C-AD-8/12 状态层证据；R2 OP-4 未处置。`[V]` 前应更新为“状态机层 PASS（证据指针）/ 真实检测与恢复归 WP-08”，避免锚点与实际相反。
- `SPEC_ALIGNMENT_EXT_8STATE.md` 仍写两条**已作废**语义：①“table-driven no-evidence calls remain whitelist-legal”（行 24）；②“`signal("drain")` remains the legacy close/UNKNOWN alias”（行 25）。
- `RESULTS_EXT_8STATE.md §4` 仍写“I-10 `authorized_by` 未在 `transition()` 强制（P2）”；`GROUP_CONTRACT.md §6` 仍写“`opencode/eurekaagent/scripted` 视为持久 replay 源”（与 `_PERSISTENT_KINDS` 已移除 host 名不符，R1 OB-3/R2 OP-6 遗留）。
- `GROUP_CONTRACT_EXT_8STATE.md` / `RESULTS_EXT_8STATE.md` / `RESULTS.md`（四值）/ `verify/VERIFY_REPORT.md`（如 §2.3 “lag 7→0 STALE→FRESH”）**自身无 “SUPERSEDED by strict” 横幅**；仅 `CLOSEOUT §5B` 与 `ledger.old_four_value_evidence` 声明作废。包内存在**互相矛盾的现行语句**，人类 `[V]` 时易误读。
- `ledger.state_machine.evidence` 指向 `impl/wp05/{artifacts/transition_56.json, verify/table.json}`（00:28/00:35，**strict 前产品**）；表未变且独立 `table_walk` 已在 strict 产品重新求得 40/16，但指针未标注“表未变 / strict 复得”，属 evidence-code skew 的轻量残留。

### 3.6 证据信任边界（观察 · P2-candidate） [EC-3/SC-1]

`DEGRADED→FRESH` 门读的是**调用方 evidence**，不与 `_state_fields()` 交叉（`freshness.py:601-641`）。我的实测（`audit_r3.json.observations`）：

| 形式 | 结果 |
|---|---|
| 真实 DEGRADED(watcher, persistent=false) + 伪造 evidence(`source_kind=persistent` …) | **FRESH**（`evidence_vs_internal_state_mismatch`） |
| `read_only=None`（非 False） | **FRESH**（契约要求“存在且为 false”） |
| `lag=False`（`int(False)==0`） | **FRESH** |
| `source_kind=""`（非 watcher） | **FRESH**（与契约字面一致） |
| `blind_spots={}`（空 dict） | **FRESH**（契约写 list/str） |

- 冻结契约字面是“evidence 五项成立”，未要求与内部状态一致；但 spec §13.3.4(3) 的语义是“**源升级** + 全覆盖对账”，而 watcher-only 能凭自报 `persistent` 直落 FRESH ⇒ 存在**调用方强断言**路径。R1 OB-1/OB-2、R2 OP-1 已登记“FRESH 不得单独作闭合证据”，本项为其在 strict 门上的具体化。
- 建议：要么将 evidence 绑定 `_state_fields()`（或要求经 `on_attach`/`on_reconcile` 驱动），要么在契约/消费侧显式登记该信任边界；`read_only`/`lag`/`blind_spots` 的类型收紧（`is False` / `type is int` / `list|str`）列入下一轮。
- **不判 HARD**：契约字面成立，且未造成“无 evidence 静默 FRESH”；风险须送达人类。

### 3.7 是否假闭合 / 自审替代 [SB-A/SB-B/SB-C]

- **假闭合 = 否**：`STRICT_RESULTS`/`CLOSEOUT`/`ledger`/`tasks` 一律写“不宣称闭合、can_close=false、待 GN-004/人类”；`checklist` 反而保守（未测）。SB-B 不触发。
- **自审替代 = 否（主判据）**：独立叶 `ses_e1d7a0320…` 为独立会话、自写探针、不 import 实现叶探针/测试断言；我另建第三源并复跑 29 单测。**但**独立叶的 40/40 未覆盖 I-10 全出口（§3.3），说明“独立”覆盖不完整，不构成自审替代。
- **方向**：SB-A 不作确认——收窄是否预授权属人类裁定（`tasks.md §2.13` 措辞歧义，strict 契约自行收窄），本审查按 EC-7 呈选择题，不代裁。

### 3.8 D1–D8 真实检测/恢复的边界 [HC-2/HC-3/SC-3/EC-5]

- **WP-05 侧明确**：`ledger.residuals[0]`、`CLOSEOUT §5B`、变更档 §五、`GROUP_CONTRACT_EXT §6`、`RESULTS_EXT §4`、`SPEC_ALIGNMENT` 行 13/17 均写“D1–D8 真实隔离/重建/恢复归 WP-08；本层只验状态层”。
- **WP-08 侧未登记**：`tasks.md` WP-08 行（63）未出现“D1–D8 真实检测/恢复”承接项；`checklist` C-AD-12 仍“未测”，归属“WP-05/08”。⇒ 边界是**单侧声明**，存在“归 WP-08”悬空风险。须主线程在 WP-08 行 / C-AD-12 行显式登记接收，否则 C-AD-12 全体不可闭合。
- C-AD-8 的“A2/A3 仍发现（候选>0）”仍为**调用方注入值**（产品只读 coverage），发现半面未独立验证（R2 OP-2 未变）。

## 4. 结论等级

**警示放行（CAUTION-PASS）**。
- HARD：0。SB-B（假闭合）/SB-C（模板化）：否。SB-A：**待人类裁定**（不代裁）。
- **必改（阻断 WP-05 闭合，不阻断其他 WP）**：
  - **B-1**：I-10 全出口授权缺口（+ 授权后标记不清导致 `state`↔`classify` 双源不一致）。修正方向二选一：① 对 `QUARANTINED→INITIALIZING/DRAINING` 也要求 `authorized_by` 并清隔离标记；② 人类显式裁定“I-10 收窄为仅 REBUILDING”并写入契约/锚点。
  - **B-2**：`tasks.md §3.2` 回填 WP-05 叶 `task_id`（基线叶/L4/EXT L1-L3/strict L1/L3）。
- **观察项（须人类知悉/`[V]` 前处理）**：
  - O-1 checklist C-AD-8/9/12 仍“未测”（锚点滞后）。
  - O-2 历史文档漂移（SPEC_ALIGNMENT 两条作废语义、RESULTS_EXT §4、GROUP_CONTRACT §6、四值 RESULTS/VERIFY_REPORT 无 superseded 横幅）。
  - O-3 红先证口径：STRICT_RESULTS 称 5 类（含非字符串 target），单测实为 4 个 `test_red_*`；独立 6/6 的 RED 与 GREEN 为同一检查函数的互补断言（可失败、但无“旧行为突变”对照）。
  - O-4 `DEGRADED→FRESH` 证据未绑定内部状态 + `read_only=None`/`lag=False`/`blind_spots={}` 放行（P2-candidate）。
  - O-5 D1–D8 边界单侧声明；C-AD-8 发现半面仍为注入值（归 WP-08 未登记）。
  - O-6 strict 契约规划 Leaf-2（探针复跑）在 ledger 无登记（仅 L1/L3）；`ledger.state_machine.evidence` 指针仍指 strict 前 artifact。

### 4.1 三值状态（逐检查点）

| 检查点 | 三值 | 依据 |
|---|---|---|
| strict 契约（target/授权 REBUILDING/证据/drain/表） | **已闭合** | 我的 36/36 + 独立 40/40 + F40 |
| 29 tests | **已闭合** | 我经 F40 复跑 `29 passed` |
| 1e4 / f38 103/37 | **已闭合** | artifact + 两套 F40 + 我的复跑 |
| `can_close=false` 无闭合声明 | **已闭合** | ledger/tasks/checklist |
| **I-10 全出口授权** | **未闭合** | B-1（`i10_r3.json`） |
| `tasks.md §3.2` 台账 | **未闭合** | B-2 |
| checklist C-AD-8/9/12 | **未闭合（锚点滞后）** | O-1 |
| D1–D8 真实检测/恢复 | **未闭合（归 WP-08，WP-08 未登记）** | O-5 |
| 1e6 / dev / live | **未跑（范围外）** | 交付自述 + ledger |

## 5. 未独立验证项（不得伪装已证伪）

- **未复跑独立叶的 1e4/f38 全链**（纪律：正式执行经 F40 且不重复制造取证）；以「九件套原文 + stdout 原文 + 我的 capture 复跑 + 29 单测复跑」交叉。故其 **wall 数值**（0.52s/13.90s/11.40s）为原文采信。
- **未构造派生 `runtime` 全链**（`attach→ingest→status`）：只读 grep 接线点；`runtime.py` 无 strict 改动（`freshness_signal` 单点转发已足够）。
- **未跑真实 watcher 端到端**：1e4 为 in-process 注入；真实 watcher/C-AD-8 发现半面归 WP-08。
- **未验证 evidence 的“真实性”**：产品无法证明调用方 evidence 对应真实源升级（§3.6 已作为信任边界登记，非产品可证伪项）。
- **未跑 1e6/dev/live**（范围外）；未验证 `heavy_case_lock` 现场（本轮 f38 由独立叶持锁，原文采信）。
- 我的 `i10_r3.json` 判据建立在 spec 文本；若人类裁定“I-10 收窄仅 REBUILDING”，本项应从“违规”降为“已裁定口径”，届时 B-1 转为文档登记项。

## 6. 后续动作

1. **人类裁定（EC-7 选择题，B-1）**：
   - **A** 收紧：`QUARANTINED→INITIALIZING/DRAINING` 同样要求 `authorized_by`（并处理隔离标记/`classify` 一致性）——WP-05 修复后重跑 strict 四件（单测/1e4/f38/独立）。
   - **B** 显式收窄：裁定 I-10 仅约束 `→REBUILDING`，并把“INITIALIZING/DRAINING 出口语义”写入契约/锚点（含“授权后标记是否清除”）。
   - **C** 暂停 WP-05 闭合，待 WP-08 状态层整合后再定。
2. **主线程/GL-A**：回填 `tasks.md §3.2` WP-05 叶 `task_id`（B-2）；更新 `checklist` C-AD-8/9/12 与 C-AD-4/11（O-1）；在 WP-08 行登记 D1–D8 接收（O-5）。
3. **执行侧（可并行）**：历史文档加 superseded 横幅/修正作废语句（O-2）；补 strict 后 artifact 指针（O-6）；红先证口径校正（O-3）。
4. **可继续**：strict 契约主体不阻断其他 WP；**WP-05 不得写“已闭合”**，`[V]` 时人类须同时看到 B-1/B-2 + O-1/O-2/O-4/O-5。

---

### 证据一跳

- 交付：`test_reports/f37/drift/anchor-discovery/landing/GL_A/WP05/**`
- 本审查第三源：`test_reports/f37/drift/anchor-discovery/gn004/WP05_R3/{probe_gn004_wp05_r3.py, audit_r3.json, probe_gn004_wp05_r3_i10.py, i10_r3.json, evidence_r3/**, evidence_r3_i10/**, evidence_unit/**}`
- 代码事实：`cui/core/freshness.py:206,507-575,601-641,1042-1085,1185-1242`；`tests/test_cui_freshness_lifecycle.py:381-409`
- 写面自证：本审查作者写入仅 `gn004/WP05_R3/**`；产品/测试 sha256 前后一致；`__pycache__` mtime 仍为 12:17:36（我的运行未改写字节码缓存）。

### 本审查 task_id（诚实登记）

- 本审查为 GN-004 子会话；按 `rules-7-a §二/§四`，**`task_id` 由拉起方从 `task` 工具结果逐字捕获，本叶不自报/自填** → 标注 **当前不可判定（由拉起方捕获）**。
- 被审 strict 叶 `task_id`（从 `ledger.json` 原文抄录）：L1 `ses_e1d826980ffejgIKCCRHvcdVMD`；L3 `ses_e1d7a0320ffeo0wlnQY40DZCjs`。基线/EXT 叶：`ses_e2080d840ffeV3qVl8oqA3muYM` / `ses_e2069485cffeuWA06GAHM3Lisf` / `ses_e20072a9bffeC2Tm7y52r3tg6J` / `ses_e1ffc57eaffe4YI5ZUiXnaZazT` / `ses_e1ff5530effejAAq711zyzws1o`。
