# GN-004 R5 窄复审 · WP-05 · O-1（on_repair clear-order + armed=false）

- 日期：2026-11-16
- 审查对象：`landing/GL_A/WP05/**` 的 **O-1 修复与证据**（clear-order + `armed=false` 构造）；对照 `GROUP_CONTRACT_STRICT.md` §1.2 / §2 原文；产品 `cui/core/freshness.py`（只读）、测试 `tests/test_cui_freshness_lifecycle.py`（只读）
- 审查边界：**不修改产品/契约/测试**；本轮只写 `gn004/WP05_R5/**`
- **O1 加载判定**：审查对象 = 实现叶产物 + 其证据（O-1 行为面）；f37 四锚（tasks/checklist 的 C-AD-8/9/12）仅作**基线判据**读取，非审查对象本体 ⇒ 未加载 `G3-gn004-eurekaspec-review`（按 `AGENTS §6.1 O1`：按对象判定，不按 T1/T2/T3 标签）

## 强制召回块 · 逐字保留并向下传递

> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

- 执行记录：本节点已加载 `G0-zero-mask-meta-discipline-ritual`；本审查角色 = 独立核验叶（GN-004），结论由**自建探针 + 独立 F40 复跑**外置核对，不复用实现叶/独立叶断言。

---

## 1. 审查对象

R5 窄复审：WP-05 **O-1** 两件事——(a) `on_repair` 的 **clear-order**（先落态后清标记 / blocked 时不清）；(b) `armed=false` 构造下的状态与 `classify()` 契约前提。维护边界：`can_close_wp05` 仍为 `false`（WP-05 整体闭合归 GN-004 + 人类 `[V]`）。

## 2. 读取实体（独立读取原文，非摘要）

| 类别 | 路径 |
|---|---|
| 组包 | `landing/GL_A/WP05/{GROUP_CONTRACT_STRICT.md, GROUP_CONTRACT_EXT_8STATE.md, STRICT_RESULTS.md, CLOSEOUT.md, RESULTS.md, GROUP_CONTRACT.md, ledger.json}` |
| O-1 GL-A 证据 | `landing/GL_A/WP05/strict_evidence_20261116_o1_final/{summary.json, o1_capture_1e4/stdout.log, o1_f38/stdout.log}` |
| O-1 独立证据 | `landing/GL_A/WP05/strict_evidence_20261116_o1_independent_final/{INDEPENDENT_O1_REPORT_FINAL.md, summary.json, o1_unit46_facts.json, o1_f38_facts.json, o1_capture_1e4_facts.json, o1_probe/stdout.log, o1_probe/result.json}` |
| B-1/P2 历史 | `landing/GL_A/WP05/verify_strict/VERIFY_STRICT.md`（历史 sha `3b483347…`，P2 阶段；非 O-1 最终指纹） |
| 探针 | `landing/GL_A/WP05/probes/o1_independent/o1_probe.py`（只读核对其构造） |
| 变更档 | `.trae/documents/20261115_模块14_WP05_八态迁移扩展.md` §6.4（L91–99）/ §6.5（L101–105） |
| 四锚（基线） | `.trae/specs/f37-anchor-discovery/tasks.md`（§2 WP-05 行 L60、§2.6/§2.7）、`checklist.md` §1（C-AD-8 L39 / C-AD-9 L40 / C-AD-12 L43） |
| 产品（只读） | `modules/模块14_崔判官系统/cui/core/freshness.py`：`classify` 260-331、`LEGAL_TRANSITIONS` 70-96、`transition` 520-601、`_degraded_fresh_evidence_ok` 626-667、`on_integrity` 992-1019、`on_draining` 1061-1077、`on_repair` 1079-1131、`signal` 1231-1288、`_recompute` 1346-1376、`snapshot` 1387-1437 |
| 测试（只读） | `modules/模块14_崔判官系统/tests/test_cui_freshness_lifecycle.py`：`QuarantinedRebuildingAuthTest` 197-275、`QuarantinedAllExitsAuthTest` 278-385、`UnarmedQuarantineTest` 388-492、`RedFirstCounterfactualTest` 665-710 |
| 运行态信号 | 本轮自建 F40 run：`gn004/WP05_R5/evidence/**`（probe `20261116T055253Z_11552`）、`evidence_unit/**`（`20261116T055306Z_23144`）、`evidence_f38/**`（`20261116T055315Z_25560`）、`evidence_capture/**`（`20261116T055342Z_18996`） |

## 3. 核心证据（实体证据，逐项标注条件编号）

### 3.1 器械自检 / 指纹（先于任何红绿判定，`EC-3` `HC-1`）

- 产品实测 `sha256 505a1e8ac441e1ed471cde4a198d87b9b05fa53f683371bb2c1e4605c5116525 / size 55647` = ledger `code_fingerprint` = `strict.product_sha256` = 独立叶报告所记指纹（**四方一致**）。
- 测试实测 `sha256 23029191b95aa06c6548aab88e70fe65287cd7bb2a30dbf275a8461f1f7b144c / size 29630` = ledger `tests_sha256` / `strict.tests_sha256`（**一致**，未见证据—代码漂移）。
- 测试定义计数 `^def test_` = **46**，与本轮独立复跑 `46 passed` 一一对应。
- 被测模块解析路径 = 该产品文件（探针 `instrument:module_path` 真）；初始 `state=UNKNOWN`、`classify=UNKNOWN`、`transitions=0`。

### 3.2 O-1(a) clear-order：先落态、blocked 不清（`SC-2` `SC-3` `EC-1` `HC-1`）

产品静态（`freshness.py:1103-1131`）：`on_repair` 先做 `state==QUARANTINED` 前置与 `authorized_by` 校验，**再** `transition(REBUILDING, merged)`；仅 `result==REBUILDING` 才清 `_rebaseline_required/_overflow_count/_stop_missed`；隔离标记 `_quarantine_flag/_integrity` 与 `op_in_progress` 由 `transition` 的授权出口（`:573-580`，位于**全部 gate 之后、状态写入之前、无可失败语句**）负责。**无任何先清标记、无 `_recompute` 选候选**。

本轮独立实测（自建探针 `gn004/WP05_R5/probe_gn004_wp05_r5.py`，86 checks / 0 fail，4 红先证）：

| 观测 | 实测 | 判据 |
|---|---|---|
| blocked-transition 顺序见证（替身 `transition` 返回 `QUARANTINED`） | 调用时刻标记 `[True,"corrupt","none",True,5,7]`、返回后标记 `[True,"corrupt","none",True,5,7]`、`state=QUARANTINED` | 先落态后清 / blocked 全不变 |
| 未授权 `on_repair`（`None/""/"   "/123/{}`） | 5/5 返回 `QUARANTINED`、`state/classify=QUARANTINED`、隔离三标记 + stale 三标记**全不变**、reason `authorized_by_required` | blocked 三标记不变 |
| 授权 `on_repair`（unarmed） | 返回 `REBUILDING`、`quarantine_flag=False`、`integrity=None`、`op=rebaseline`、`rebaseline_required=False`、`overflow=0`、`stop=0` | 落态后清标记 |
| 非 `QUARANTINED` 调 `on_repair` | `repair_requires_quarantined`，状态不变 | 前置成立 |

> 精确性说明（非阻断）：隔离三标记的释放位于 `transition` 内部「gate 全过 → `_state` 赋值」之间，而非字面「`_state` 写入之后」；但该区间无任何可失败语句，**可观测不变量**（blocked → 全不变；landed → 全清）成立。属实现位置描述差异，不构成缺陷。

### 3.3 O-1(b) armed=false 构造（`HC-1` `SC-3` `EC-3`）

| 观测 | 实测（本轮独立） |
|---|---|
| 未 attach `signal("integrity","corrupt")` | `state=QUARANTINED`、`classify=QUARANTINED`、`quarantine_flag=False`、`integrity=corrupt`、`op=none`；迁移 `UNKNOWN→QUARANTINED` 1 条 |
| 授权 `on_repair` | 返回 `REBUILDING`；`state=REBUILDING`、`classify=UNKNOWN`、三标记清、`op=rebaseline` |
| 授权 direct 三出口 | `INITIALIZING→classify UNKNOWN/op cold_init`；`REBUILDING→classify UNKNOWN/op rebaseline`；`DRAINING→classify DRAINING/op drain`；三者标记均清 |
| 未授权/空/非字符串 | 5 形态全 blocked `authorized_by_required`，标记全不变 |

**契约前提合法性**：`GROUP_CONTRACT_STRICT.md:9` 明写「`state == classify() == target` 适用于 armed / 正常 attach；未 attach 时 `classify()` 返回 `UNKNOWN`（`closed/无源/未 armed` 早于 `cold_init/rebaseline`；`drain` 例外仍 `DRAINING`）」。该优先级**并非为本次修复新造**——`GROUP_CONTRACT_EXT_8STATE.md §3.4`（2026-11-15 冻结）已规定 `corrupt→QUARANTINED；drain→DRAINING；closed/无源/未 armed→UNKNOWN；cold_init→INITIALIZING；rebaseline→REBUILDING`，产品 `classify()`（`:272-288`）逐行一致。故 R4 所报「`state==classify==target` 全称越界」以**契约前提显式化 + clear-order 实修**双重收口，而非掩盖。
- 附加：`REBUILDING→UNKNOWN` 属合法迁移（`freshness.py:76`），未 armed 的 `REBUILDING` 后续 `_recompute` 可合法回落 `UNKNOWN`，不存在「卡死双源」；R4 所述「`QUARANTINED+op=rebaseline` 残态」已因 clear-order 不可能出现。

### 3.4 armed / 正常 attach 路径（`HC-1` `SC-2`）

本轮独立实测：`on_attach{persistent,armed:true,shards_complete:true}` + `on_reconcile(covered,lag0)` → `state=classify=FRESH`；`on_integrity("corrupt")` → `state=classify=QUARANTINED`；授权 `on_repair` → **`state==classify==REBUILDING`**、标记清、`op=rebaseline`。红先证：armed 下反事实断言 `classify==UNKNOWN` 必红（实测 `REBUILDING`），证明 armed/unarmed 区分真实且判据非恒真。

### 3.5 定量判据（`EC-3` `HC-1`）

| 判据 | 声明 | 本轮独立实测 | 结论 |
|---|---|---|---|
| 单测 | 46 | adapter `20261116T055306Z_23144`：**46 passed in 0.16s** | 一致 |
| f38 回归 | 103 passed + 37 subtests | adapter `20261116T055315Z_25560`：**103 passed, 37 subtests in 9.88s** | 一致 |
| 1e4 捕获 | 10000/10000、ratio 1.0 | adapter `20261116T055342Z_18996`：expected=observed=**10000**、ratio=**1.0**、add=10000 | 一致 |
| 独立 67 checks | 67 | 独立叶 facts `o1_probe/stdout.log`：`checks=67, fails=[]`；本轮自建 86 checks | 一致（且更强） |
| 红先证 | 6 类 | 单测 `RedFirstCounterfactualTest` 6 条 `assertRaises(AssertionError)`；本轮探针 4 条 RED+GREEN 成立 | 成立 |

本轮四个 F40 运行六值均 `PASS`/0 FAIL、`orphans=[]`、`avail≈11.3GB`、单进程 RSS <1GB（adapter `resources.json`）。探针内 `rss_mb()` 返回 `-1.0`（psapi 取值失败，与 R4 同），**探针内 RSS 断言未生效**，资源门以 adapter 为准（不构成误绿，因 adapter 独立执行资源门）。

### 3.6 假闭合判定（`EC-3` `SC-3` `HC-3`）

- **SB-B（假闭合证据）不成立**：声称的 46 / 1e4 100% / f38 103-37 / 67 checks 均被本轮独立复跑复得；产品与测试指纹与 ledger 逐字一致；无「文件缺失/为空/测试输出与声明矛盾」。
- **SB-A（方向漂移）不成立**：O-1 修复范围限于 `on_repair` 清序 + 契约前提显式化，未改 8 态/40 合法/16 非法/56 表、`DEGRADED→FRESH` 五项、`drain` 拒绝、target 精确匹配。
- **SB-C（批量模板化）不成立**：本轮读取范围内无人类 `[V]` 的 `[V]` 确认记录（O-1 仍待人类裁决），无「同分钟批量打勾」形态。
- **闭合声明边界诚实**：`ledger.can_close_wp05=false`、`STRICT_RESULTS §9/§10`、变更档 §6.5 均显式「不宣称 WP-05 闭合；1e6/dev/live 未跑」；与证据一致。

### 3.7 观察项（非阻断，非 O-1 缺陷）

| # | 项 | 证据 | 定性 |
|---|---|---|---|
| O-R5-1（`HC-3` `EC-3`） | `INDEPENDENT_O1_REPORT_FINAL.md` §5/§8 相对 ledger 已陈旧：报告仍将「顶层 status 含 `pending_gl_a_f40`」「`case_id` 重复 `wp05_o1_final`」列为残余，但现 ledger 顶层 `status=o1_fixed_f40_verified_pending_gn004_human`，且 case_id 已为 `wp05_o1_final_gl_a` / `wp05_o1_independent_final`（无重复）。 | ledger 实测（本轮 `json.loads`） | 报告侧过度报残余（不隐瞒、不假绿），非产品缺陷；建议报告 §5/§8 同步 |
| O-R5-2（`HC-3`） | R4 O-2 未清：`checklist.md:39/40/43` 的 C-AD-8/9/12 仍标「未测」，而 `tasks.md:60` 与组包已声明覆盖（状态层）。 | checklist 原文 vs tasks 原文 | 沿袭项，影响 LAND 阶段证据表一致性；非 O-1 |
| O-R5-3（`EC-3`） | R4 O-3 未清：GL-A `strict_evidence_20261116_o1_final/o1_capture_1e4/stdout.log` 仍只打印 `phase_mode/overall_status`，未含 `expected/observed/ratio`。 | 该 stdout 原文 | 计数器事实由独立叶 facts + 本轮独立 1e4 复跑支撑；非阻断 |
| O-R5-4（`SC-3`） | 探针内 RSS 断言未生效（`rss_mb()=-1.0`）。 | 本轮 `probe_observations.json` | 资源门由 adapter 独立承担；非误绿 |

## 4. 结论等级

| 项 | 判定 |
|---|---|
| **O-1 实质结论** | **PASS**（clear-order 与 armed=false 两项均独立复得，无缺陷） |
| **R5 整体结论** | **警示放行（CAUTION-PASS）**——因存在 4 项非阻断观察项（O-R5-1..4，含 R4 O-2/O-3 沿袭） |
| HARD | **0** |
| SOFT_BLOCK | **0**（无 SB-A / SB-B / SB-C；不存在授权绕过，未发现假闭合） |
| 观察项 | O-R5-1 / O-R5-2 / O-R5-3 / O-R5-4 |
| `can_close_wp05` | **false**（维持；WP-05 整体闭合仍待 GN-004 全量 + 人类 `[V]`） |

## 5. 未独立验证项（仅基于声明/他方证据，未由本轮复测）

1. **runtime 级** 1e4（经 `ingest.observe_event` 端到端）未由本轮复跑；本轮只复测 tracker 级 1e4（10000/10000）。runtime 级取 GL-A/独立叶 facts。
2. 独立叶既有 run `20261116T053237Z_23748`（首轮 67 checks）与 `20261116T053729Z_20680` 的**执行**未由我复跑；仅核对其落盘 facts/summary/observations（均 PASS，且 67 checks 与本轮 86 checks 不矛盾）。
3. GL-A `20261116T053435Z_5764` 的执行未由我复跑；仅核对其 summary（PASS=2/FAIL=0）与 stdout（1e4 无计数器、f38 103/37）。1e4 计数器由独立叶 facts 与本轮独立复跑补足。
4. `impl/wp05/**` 旧 8 态探针（`probe_wp05_8state.py` / `verify_ext_wp05_8state.py`）的旧假设更新情况未逐行复核——本轮判据不依赖其输出。
5. 真实业务链路中「attach 前 / close 后 integrity 信号」是否实际发生——未跑 dev/live（按指令未跑）；`armed=false` 可达性为代码路径 + 公开 `signal` 面推断，未做实机注入。
6. 1e6 / dev / live 未跑（按指令）；D1–D8 真实隔离/重建/恢复归 WP-08，本轮不作验收。

## 6. 后续动作

1. **O-1 可通过**：clear-order 与 armed=false 契约前提均成立，无需返工；`can_close_wp05=false` 维持。
2. **O-R5-1**：同步 `INDEPENDENT_O1_REPORT_FINAL.md` §5/§8 到现 ledger（顶层 status 与 case_id 已修），避免报告与台账互相矛盾（P5 审查输出自洽性）。
3. **O-R5-2**：LAND 阶段前同步 `checklist.md` C-AD-8/9/12 状态（标注「WP-05 状态层已验 / 真实 D1–D8 归 WP-08」）；否则 LAND 证据表与 tasks 声明冲突。
4. **O-R5-3**：capture 探针统一打印 `expected/observed/ratio`（沿用 R4 建议），消除「计数器只在他处」的可复核缺口。
5. **O-R5-4**：探针 RSS 取值失败时，显式标注「RSS 断言未生效，以 adapter resources.json 为准」，避免读者误以为探针已自校验资源。
6. 上述 2–5 不改变 O-1 判定；WP-05 整体闭合仍待 GN-004 全量复审 + 人类 `[V]`。

## 7. task_id / 本轮自建证据

- **task_id**：本审查（GN-004 R5）会话由主线程拉起；`task_id` 由**拉起方从 `task` 工具结果逐字捕获**（本子代理不自填，遵守 `rules-7-a §四` 的 `AGENT_ID_PROTOCOL`；避免伪造 ID）。请主线程在拉起结果中逐字登记 `ses_...`。
- 自建证据（本轮，全部经 F40 唯一入口）：
  - `gn004/WP05_R5/probe_gn004_wp05_r5.py` + `probe_observations.json`（86 checks / 4 红先证，run `20261116T055253Z_11552`，证据 `gn004/WP05_R5/evidence/gn004_wp05_r5/**`）
  - `gn004/WP05_R5/probe_capture_1e4_r5.py` + `capture_1e4_observations.json`（run `20261116T055342Z_18996`，证据 `evidence_capture/**`）
  - 独立单测复跑：`evidence_unit/**`（run `20261116T055306Z_23144`，46 passed）
  - 独立 f38 复跑：`evidence_f38/**`（run `20261116T055315Z_25560`，103 passed + 37 subtests）
- 写面：仅 `gn004/WP05_R5/**`；**未修改**产品 / 测试 / 契约 / ledger / 变更档 / `public/**` / `.trae/**`。
