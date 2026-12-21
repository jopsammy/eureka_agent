# WP-05 · Leaf-1 扩展报告（8 态 / 40 合法 / 16 非法）

- 角色：WP-05 扩展 Leaf-1（general 执行叶）；非中层、非独立核验。
- 日期：2026-11-16（v3：blocked 分支补显式 reason；v2：blocked 时 reasons 归位 + `DEGRADED→FRESH` 证据门）
- 上游契约（只读，逐字遵守）：`landing/GL_A/WP05/GROUP_CONTRACT_EXT_8STATE.md`
- 性质：**实现报告，不宣称闭合**；闭合归 Leaf-2 证据 / Leaf-3 独立复跑 / GN-004 / 人类。
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（leaf ref）；本叶为单文件闭合单元（产品 `freshness.py`），不建中层、不嵌套委派；自建结论交由 Leaf-3 独立复算。

## 1. 改动清单（file:line）

产品改动**仅 1 个文件**：`modules/模块14_崔判官系统/cui/core/freshness.py`。`runtime.py` **未改动**（`freshness_signal` 本就是 `self._freshness.signal(kind, payload)` 透传，新 kind 自动转发，无需接线）。

| 位置 | 内容 |
|---|---|
| `freshness.py:1` | 模块文档：四值 → 8 态语义、唯一写入口/恢复须经 REBUILDING、旧常量与旧 signal 名保留 |
| `freshness.py:36-59` | 新增 `INITIALIZING/REBUILDING/QUARANTINED/DRAINING`；`FRESHNESS_VALUES` 保留四值；`STATES`（8） |
| `freshness.py:62` | `STATES = (INITIALIZING, FRESH, STALE, DEGRADED, UNKNOWN, REBUILDING, QUARANTINED, DRAINING)` |
| `freshness.py:64` | `TRANSITION_TABLE_VERSION = "lifecycle-8state-1.0.0"` |
| `freshness.py:66-75` | `LEGAL_TRANSITIONS`（dict，40 条，逐条按契约 §1） |
| `freshness.py:77-83` | `ALL_TRANSITIONS`（56 有序对，8×7） |
| `freshness.py:85-88` | `ILLEGAL_TRANSITIONS`（frozenset，16 条 = 56 − 40，非硬编码规避漂移） |
| `freshness.py:90-96` | `transition_table()` → 56 行 `{from,to,allowed}` |
| `freshness.py:225-233` | `normalize_op_in_progress()` → `cold_init|rebaseline|drain|none` |
| `freshness.py:236-302` | 模块级 `classify(snapshot)`：只读字段算候选，不读 `state`、不赋值；优先级按契约 §3.4 |
| `freshness.py:496-543` | `FreshnessTracker.transition(target, evidence)`：唯一写入口（同态 no-op / 合法写 / 非法与表外 blocked+审计） |
| `freshness.py:519-523` | **v2 新增** `(DEGRADED, FRESH)` 证据门：带 Mapping evidence 但不满足证据 ⇒ `blocked(reason="degraded_fresh_guard")`；不带 evidence ⇒ 仍按 40 条白名单（表驱动 40/40） |
| `freshness.py:570-595` | **v2 新增** `_degraded_fresh_evidence_ok()`：`persistent=True` ∧ `shards_complete=True` ∧ `reconcile_covered=True` ∧ `lag==0` ∧ `source_kind≠watcher` ∧ `read_only` 非真 ∧ `blind_spots` 空；支持 `evidence["fields"]` 或平铺字段 |
| `freshness.py:525-540` | 合法迁移写 `state/state_since/state_reason/evidence_ref` + 追加 `transitions`（保留 1024） |
| `freshness.py:546-578` | `_record_blocked()`：`state_reason="transition_blocked"` + `blocked_transitions`（保留 1024），不写状态 |
| `freshness.py:597-600` | 实例 `classify(snapshot=None)`（默认取当前字段） |
| `freshness.py:602-621` | `_state_fields()`：分类只读字段集（不含 `state`） |
| `freshness.py:708-715` | `on_close()`：额外清 `op_in_progress`，使 DRAINING→UNKNOWN 走合法路径（契约 §3.10） |
| `freshness.py:777-785` | `on_rebaseline()`：置 `op_in_progress=rebaseline` + `rebaseline_required`，清 overflow/stop → 候选 REBUILDING |
| `freshness.py:787-815` | `on_reconcile()`：全片覆盖 + lag0 清 `op_in_progress`（drain 除外）/`rebaseline_required`/`stop_missed`；不再直接洗白 STALE |
| `freshness.py:889-917` | `on_shards()`：维护 `shards_incomplete`（旧 `complete` 语义不变） |
| `freshness.py:920-947` | `on_integrity()`：`corrupt→QUARANTINED` / `torn_tail→DEGRADED` / `ok` 只清 torn_tail（不自动解除隔离，I-10）；未知结论落 issue |
| `freshness.py:949-980` | `on_index()`：`cold_init→INITIALIZING`；ratio≥1.0 清 op；partial 记 `shards_incomplete`/`shard_complete_ratio` |
| `freshness.py:982-988` | `on_quarantine()`：显式隔离标记 |
| `freshness.py:989-995` | `on_draining()`：`op_in_progress=drain` → 候选 DRAINING |
| `freshness.py:996-1006` | `on_repair()`：清隔离 + `op_in_progress=rebaseline` → 候选 REBUILDING（合法修复入口） |
| `freshness.py:1008-1015` | `on_homura_stop(missed, coverage)`：`homura_down` → 候选 DEGRADED（C-AD-8） |
| `freshness.py:1017-1025` | `on_homura_resume()`：清 homura 标记 → 其余满足时 DEGRADED→FRESH 合法（含证据门字段） |
| `freshness.py:1106-1164` | `signal()` 新增 `homura_stop/homura_resume/integrity/index/quarantine/draining/repair/lifecycle`；旧名称全部保留 |
| `freshness.py:1166-1213` | `_build_reasons()`：新增 integrity/quarantine/draining/cold_init/rebuilding/homura_down/no_index/torn_tail 等原因标签 |
| `freshness.py:1215-1242` | **v2/v3** `_recompute()`：候选 reasons 单独保存；仅 `transition` 成功才提交 `_reasons`；blocked 时用 `_build_reasons(self._state)` 归位，**为空则追加 `transition_blocked:<candidate>`**（v3）；`evidence["fields"]=_state_fields()` 使自动路径受证据门 |
| `freshness.py:1244-1250` | `_evidence_mapping()`：caller 证据归一 |
| `freshness.py:1252-1303` | `snapshot()`：新增契约 §3.11 全部字段（另含 `quarantine_flag/shards_incomplete/shard_complete_ratio/homura_missed/homura_coverage`） |
| `freshness.py:1305-1336` | `__all__` 导出新增常量/函数 |

### 1.1 关键设计口径

- **唯一写入口**：`_state` 只在 `transition()` 内被写；`_recompute` 只产出候选。全文件无其它 `self._state = ...`（`__init__` 初值 `UNKNOWN` 除外）。
- **candidate 与字段同源**：实例 `_compute_state()` = `classify(self._state_fields())`，模块级与实例级分类不会漂移；`_state_fields()` 不含 `state` 键，`classify` 亦不读 `state`。
- **阻塞审计**：16 非法（`reason="illegal"`）与表外（`reason="table_out"`，含非字符串目标）都保持当前态并 append `blocked_transitions`；同态为 no-op（不记迁移、不写 `state_since`）。
- **目标名归一**：`transition` 对字符串目标做 `strip().upper()`（容忍 `"fresh "`），非 8 态值仍判 `table_out`。此宽容度为本叶选择，已在 §5 登记供 Leaf-3 复核。
- **I-10（隔离不自动解除）实现方式**：`classify` 在 `integrity=="corrupt"` 或 `quarantine_flag` 为真时恒返回 `QUARANTINED`；`on_integrity("ok")` 不清 corrupt 标记，`on_close` 从 QUARANTINED 只能得到 `QUARANTINED→UNKNOWN` 的**非法**候选（blocked）。唯一出口是显式 `on_repair()`（或显式 `transition` 到 REBUILDING/INITIALIZING/DRAINING）。**未**在 `transition()` 内强制 `authorized_by` 字段——否则「40 条合法全过」表驱动判据（C-AD-9）无法成立；见 §5 残差 R-3。
- **`DEGRADED→FRESH` 证据门（v2）**：契约 §3.8/§13.3.4-3「仅源升级 + 全覆盖对账」。实现为 `transition()` 的定向门：
  - **不带 evidence**（`None`）⇒ 纯白名单（保 C-AD-9 表驱动 40/40 可复算）；
  - **带 Mapping evidence** ⇒ 必须满足 7 项（persistent / shards_complete / reconcile_covered / lag==0 / 非 watcher / 非 read_only / 无 blind_spots），否则 `blocked(reason="degraded_fresh_guard")` 且状态不变；
  - **自动路径受门禁**：`_recompute()` 每次把 `_state_fields()` 放进 `evidence["fields"]`，因此 `on_attach/on_reconcile/on_homura_resume/on_integrity("ok")` 等真实恢复路径都过门。因 `classify()` 的 FRESH 条件本就等价于这 7 项，正常自动路径恒满足；门的作用是拦截「外部调用方用不完整/伪造 evidence 直接要求 FRESH」。
- **reasons 与 state 同源自洽（v2）**：`_recompute()` 不再先污染 `_reasons`。候选 reasons 存局部变量；`transition` 成功才提交；blocked 时 `_reasons = _build_reasons(self._state)` 并保留 `blocked_transitions` 审计与 `state_reason="transition_blocked"`。
- **兼容**：四值常量、旧 signal 名（`overflow/reconcile/stop/rebaseline/source/shards/close`）与旧 `on_*` API 全部保留；`signal("drain")` 仍走 `on_close`（旧语义），新增 `signal("draining")` 走 `on_draining`。overflow 判据、`ReconcileBudget`、`canonical_source_kind`、`normalize_op`、`observe_event` 逻辑未改。

### 1.2 v2 整改（产品复验两修点）

**修点 1：blocked 时 `reasons` 不再被候选污染**

- 改前：`_recompute()` 先 `self._reasons = _build_reasons(candidate)`，再 `transition(candidate, ...)`；当候选非法被 blocked，`state` 仍是旧态但 `reasons` 已是候选态的原因（如 FRESH 的 `[]`），审计/证据会误导。
- 改后（`freshness.py:1215-1242`）：候选 reasons 存局部 `candidate_reasons` → 仅当 `transition()` 返回值 == 候选（即成功落地）才提交 `self._reasons`；blocked 时 `self._reasons = self._build_reasons(self._state)`，且 `blocked_transitions` 审计与 `state_reason="transition_blocked"` 照旧保留。
- **v3 补丁**：blocked 分支若 `_build_reasons(current)` 为空（典型：lag 已归零但 STALE→FRESH 被 blocked），追加显式 `"transition_blocked:<candidate>"`，保证 blocked 的当前态至少有一条原因，`reasons` 不再出现「state=STALE 且 reasons=[]」。
- 复验（smoke `check_blocked_reasons`）：
  - 真实路径：FRESH → lag 7 → STALE → reconcile(lag0) ⇒ 状态 STALE、`blocked[-1].to=FRESH`、`state_reason="transition_blocked"`、`reasons == ["transition_blocked:FRESH"]`；
  - 强制候选子类（`_compute_state()` 恒返 FRESH，状态先驱动到 STALE）⇒ blocked 后 `reasons == ["no_source","unarmed"]`（**STALE 自身原因，非空，不追加 marker**），而改前会是 FRESH 的 `[]` —— 证明归位与「非空兜底」都生效。

**修点 2：`DEGRADED→FRESH` 证据门**

- 位置：`freshness.py:519-523`（门）+ `freshness.py:570-595`（判据）；自动路径 `freshness.py:1215-1239` 固定注入 `evidence["fields"]=_state_fields()`。
- 判据（全真才放行）：`persistent is True`、`shards_complete is True`、`reconcile_covered is True`、`lag` 非 None 且 `==0`、`canonical_source_kind(source_kind) != watcher`、`read_only` 非真、`blind_spots` 空。
- 不满足 ⇒ `blocked(reason="degraded_fresh_guard")`，状态不变。
- **表驱动豁免**：`evidence=None` 时仍按 40 条白名单放行，保 C-AD-9 的 40/40 可复算。
- 复验（smoke `check_degraded_fresh_guard`）：`{"reason":"fake"}` ⇒ blocked；watcher-only 证据 ⇒ blocked（累计 2 次 blocked、状态 DEGRADED）；7 项齐备 ⇒ FRESH；DEGRADED（shards 不全）+ `on_reconcile(True,0,1)` ⇒ 仍 DEGRADED；watcher-only + `on_reconcile` ⇒ 仍 DEGRADED。

## 2. 56 对表驱动冒烟（非正式证据）

脚本：`impl/wp05/LEAF1_SMOKE.py`（可复算：`python test_reports/f37/drift/anchor-discovery/impl/wp05/LEAF1_SMOKE.py`）。**只 import 产品模块，不写 F40 证据、不跑 1e6/dev/live。**

| 项 | 实测 |
|---|---|
| STATES | 8 |
| `transition_table()` 行数 / `ALL_TRANSITIONS` | 56 / 56 |
| 合法对 / 非法对 | 40 / 16（`ILLEGAL_TRANSITIONS` 冻结集同为 16，与表互补） |
| 逐对驱动：40 合法全过 | 40/40（状态落地为目标态、`transitions` +1、`blocked_count==0`） |
| 逐对驱动：16 非法全 blocked | 16/16（状态不变、`transitions` 不变、`blocked_count==1`、`reason=="illegal"`、`state_reason=="transition_blocked"`） |
| 表外目标 | `SERVING_PARTIAL` / `""` / `INITIALIZNG` / `__bogus__` / 非字符串 `12345` 全部 `table_out` blocked 且状态不变；`"FRESH "` 归一后落 FRESH（见 §5） |
| 同态 no-op | `transition(FRESH)` 于 FRESH 不新增迁移、不新增 blocked |
| Homura 停摆（C-AD-8 状态层） | FRESH → `on_homura_stop(missed=4, coverage={"candidates":12})` → **DEGRADED**（`homura_down=True`、`homura_missed=4`、reasons 含 `homura_down`）；`on_homura_resume()` → FRESH |
| QUARANTINED 路径 | FRESH → `on_integrity({"result":"corrupt"})` → QUARANTINED；`on_integrity("ok")` 仍 QUARANTINED；`transition(FRESH)` blocked；`on_repair` → REBUILDING；`on_index(complete)+on_reconcile(lag0)` → FRESH |
| DRAINING 路径 | FRESH → `on_draining()` → DRAINING；`transition(FRESH)` blocked；`on_close()` → UNKNOWN |
| 恢复路径 | overflow → STALE →（reconcile 不清 overflow，仍 STALE）→ `on_rebaseline()` REBUILDING → reconcile(lag0) → FRESH；lag → STALE → reconcile(lag0) → **仍 STALE 且 blocked≥1**（STALE→FRESH 必拒）；torn_tail → DEGRADED → `on_integrity("ok")` → FRESH |
| **DEGRADED→FRESH 证据门（v2）** | 不完整证据 `{"reason":"fake"}` / watcher-only 证据 ⇒ 2 次 `blocked(reason="degraded_fresh_guard")` 且状态保持 DEGRADED；补齐 7 项证据 ⇒ FRESH |
| **假 `on_reconcile` 不得 FRESH（v2）** | DEGRADED（`shards_complete=False`）+ `on_reconcile(True, 0, 1)` ⇒ 仍 DEGRADED；watcher-only（`persistent=False`）+ `on_reconcile(True,0,1)` ⇒ 仍 DEGRADED |
| **blocked 后 reasons 归位（v2/v3）** | FRESH → lag 7 → STALE → reconcile(lag0) ⇒ 状态 STALE、`blocked[-1].to=FRESH`、`state_reason="transition_blocked"`、`reasons == ["transition_blocked:FRESH"]`（非空兜底）；另用「强制候选 FRESH」子类复现 blocked：`reasons == ["no_source","unarmed"]`（STALE 自身原因，非空，不追加 marker） |
| `classify` 纯函数 | 10 条：FRESH/DRAINING/REBUILDING/INITIALIZING/corrupt/DEGRADED/unarmed/index_present=False/watcher-only；`snapshot.state` 被注入异值仍返回字段推导结果（证明不读 current） |

> 56 对表驱动**不带 evidence** 调用 `transition(target)`（保 C-AD-9 40/40）；证据门与另外两组冒烟单独触发。

以上为**自测**，用于证明表与执行器行为一致；不作 C-AD-9 证据（证据归 Leaf-2 经 F40 入口产出 `transition_56.json`）。

## 3. f38 定向回归（实际记录）

命令：`python -m pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider`（工作目录 `modules/模块14_崔判官系统`）。

| 跑次 | 结果 |
|---|---|
| 第 1 次（v1 代码） | **1 failed, 102 passed, 37 subtests passed in 18.99s** |
| 单测复跑（`test_a_rto`） | **1 passed in 12.47s** |
| 第 2 次（v1 代码，整组） | **1 failed, 102 passed, 37 subtests passed in 19.32s** |
| 第 3 次（v1 代码，整组） | **103 passed, 37 subtests passed in 17.13s** |
| 第 4 次（v1 代码，整组） | **103 passed, 37 subtests passed in 16.89s** |
| **第 5 次（v2 整改后，整组）** | **103 passed, 37 subtests passed in 17.44s** |
| **第 6 次（v2 整改后，整组）** | **103 passed, 37 subtests passed in 16.12s** |
| **第 7 次（v3 整改后，整组）** | **103 passed, 37 subtests passed in 16.40s** |
| **第 8 次（v3 整改后，整组）** | **103 passed, 37 subtests passed in 14.74s** |

失败项 `AntiDisasterTests::test_a_rto`：`full-section RTO p50 within 500ms` 未达，证据文件实测 `p50=518.86ms`（阈值 500ms，超 **3.8%**），`single_path p50=0.117ms` 通过，`applied_counts` 全为 100。判定为**负载敏感抖动（D-T4 类）**，判据未变；直接依据：

1. 同一代码单测复跑通过（12.47s），整组后续两次通过；
2. 计时区间是 `runtime.rollback()` + 文件写，`rollback`/`ingest` 计时环内**无任何 freshness 调用**（本叶改动只影响 `attach/close/status/snapshot/observe_event` 的非计时路径；`observe_event` 不触发 `_recompute`，与改前一致）；
3. 证据文件自身留下 `p50=518.86ms`，超阈值幅度与「单跑 12.5s vs 整组 19s」的进程负载差一致。

**本叶不据此改判据、不改阈值**；Leaf-2 正式 F40 跑若复现应作为独立失败类别上报（D-T4），不得写成产品红/绿。

## 4. 旧四值行为变化（必读）

| 旧行为（四值实现） | 新行为（8 态） |
|---|---|
| `STALE --on_reconcile(covered, lag=0)--> FRESH` 直接洗白 | **STALE→FRESH 非法 → blocked，状态保持 STALE**；须 `on_rebaseline()`→REBUILDING→reconcile→FRESH |
| `STALE --on_reconcile--> DEGRADED`（lag 清除后非 persistent 等） | **STALE→DEGRADED 非法 → blocked**；须经 REBUILDING 再分类 |
| `on_overflow` 后 reconcile 清 `rebaseline_required` 即可 FRESH | overflow_count 只有 `on_rebaseline/on_repair` 清；reconcile 只清 `rebaseline_required`，故 overflow 后必走 REBUILDING |
| `on_close` 从 DRAINING 语义不存在 | `on_close` 会清 `op_in_progress`，因此 DRAINING→UNKNOWN 合法可达；否则 DRAINING 会因 drain 优先级挡住 UNKNOWN |
| `QUARANTINED` 不存在 | `on_integrity("corrupt")`/`on_quarantine()` 进入；只能经 `on_repair()` 或表中三条合法目标离开 |
| `DEGRADED --on_reconcile--> FRESH` 无条件放行 | **v2 起带证据门**：自动路径注入 `_state_fields()`，7 项齐备才 FRESH；外部调用传不完整 Mapping evidence ⇒ `blocked(degraded_fresh_guard)`；不传 evidence 仍按白名单（表驱动） |
| 四值名称/返回值 | **不变**；`state` 现在可能取 8 值之一，旧调用方若做 `state == FRESH` 的二分判断仍安全（非 FRESH 即不可作闭合证据） |

**旧 L4 四值证据不作为新判据**（契约 §3.12）；旧探针 `landing/GL_A/WP05/probes/freshness_contract.py` 的 B5/reconcile 恢复分支预期会由绿转红（属**契约声明的语义变更**，不是回归），归 Leaf-2 更新探针口径。

## 5. 风险 / 残差（供 Leaf-2 / Leaf-3 / GN-004）

| # | 项 | 说明 |
|---|---|---|
| R-1 | `STALE→DEGRADED` 也被 blocked | 契约 §1/§13.3.3-5 明确；若调用方原依赖「lag 清零后降级」，需改走 REBUILDING。已在 §4 登记 |
| R-2 | ~~`DEGRADED→FRESH` 未加证据门~~ **v2 已整改** | 现有定向证据门（`degraded_fresh_guard`）：无 evidence ⇒ 白名单（表驱动 40/40）；有 Mapping evidence ⇒ 7 项齐备才放行。Leaf-3 请复核「无 evidence 放行」这一豁免是否为期望口径（C-AD-9 需要它） |
| R-3 | `transition()` 未强制 `authorized_by` | I-10 的「不自动解除」由 `classify` 恒返 QUARANTINED + `on_repair` 单独出口保证；若在 `transition()` 内加字段门会破坏 40/40 表驱动。**需 GN-004 判是否要加「排除表驱动用例」的字段门** |
| R-4 | `transition` 目标名 `strip().upper()` 宽容 | `transition("fresh")` / `"FRESH "` 会落 FRESH；纯表外值仍 blocked。若要求严格大小写，删该归一即可（会改变 smoke 中 `"FRESH "` 一行） |
| R-5 | `index_present is False` → INITIALIZING | 若 current 为 FRESH/STALE（有索引态），该候选会被表拦为 blocked（FRESH/STALE→INITIALIZING 均非法），状态不自锁但需要调用方改发 `on_quarantine`/`on_repair`。旧路径默认 `index_present=None` 不受影响 |
| R-6 | `torn_tail` 位置 | 契约 §3.4 未显式列出；本叶置于「结构性 DEGRADED」段（§3.8 语义），因此 overflow/lag 同时存在时 STALE 优先 |
| R-7 | `signal("drain")` vs `signal("draining")` | 「旧 signal 名不变」→ `drain` 仍为 close（UNKNOWN）；新语义请用 `draining`。文档已注明，避免调用方误用 |
| R-8 | 真实 source/shards/index 声明方 | 本层只提供状态机与信号；真实运行期 `source_kind/shards/op_in_progress/integrity` 仍由调用方（WP-02/03/08）提供（契约 §6 残差） |
| R-9 | `f38` 的 `test_a_rto` 抖动 | 见 §3；本叶未改判据/阈值，正式证据须由 Leaf-2 经 F40 入口复跑 |
| R-10 | blocked 场景下 `reasons` 的构成 | v3 起保证非空：`_build_reasons(current)` 非空则照用（如强制候选子类的 `["no_source","unarmed"]`）；为空则写 `["transition_blocked:<candidate>"]`（如 lag 归零后的 STALE）。审计真相仍以 `state_reason="transition_blocked"` + `blocked_transitions[-1]` 为准 |
| R-11 | 证据门只对 `transition()` 生效 | 若调用方绕过 `transition` 直接改 `_state`（本文件内已无此路径，但外部子类可以），门不生效；Leaf-3 可加静态扫描「`self._state =` 只出现在 `__init__`/`transition`」 |

## 6. 未做 / 不做

- 未改 `runtime.py`、`cui/adapters/sqlite/storage.py`、`cui/root/*`、`public/**`、HTM1、`.trae/**`、`.eureka/**`、`.anchors/**`、根 `AGENTS.md`、`current-note.md`。
- 未写 F40 正式证据、未跑 1e6、未跑 dev/live、未重启核/桥、未 pip、无弹窗。
- 未沿用/未采信既有组包结论；本报告数字均来自本叶可复算命令。

## 7. 交给下游

- **Leaf-2**：以 `transition_56.json` 复算 56 对（40/16 + 表外）——**表驱动请不带 evidence**（否则 `DEGRADED→FRESH` 会被证据门拦，属预期）；另需单列 `degraded_fresh_guard` 两例（不完整证据 blocked / 齐备证据放行）；C-AD-8 用 `on_homura_stop` 注入（状态 DEGRADED、非 FRESH）；D1–D8 用 `on_integrity/on_quarantine/on_repair/on_index/on_draining` 串「检测→隔离/重建→四值」；旧探针 B5 分支需按 §4 更新为 REBUILDING 路径。
- **Leaf-3**：请独立复算 §2 的 8/56/40/16 计数、`transition_table()` 与 `ILLEGAL_TRANSITIONS` 互补性、`classify` 纯度（不读 `state`）、blocked 后 reasons 归位、`degraded_fresh_guard` 的 7 项判据，以及 §5 的 R-2/R-3/R-4/R-10/R-11。
- **Leaf-2/Leaf-3 注意**：证据门以 `evidence["fields"]`（自动路径）或平铺字段（外部调用）为输入；`_recompute` 已固定写入 `fields`。
- 关键复算命令：
  - `python test_reports/f37/drift/anchor-discovery/impl/wp05/LEAF1_SMOKE.py`
  - `cd modules/模块14_崔判官系统 && python -m pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider`
