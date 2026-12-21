# GL-C / P0 独立探针叶 Leaf-3 报告（A-C02 / B-REC-01 / B-HOM-01 · 通道 A）

- 角色：GL-C / P0 通道 A 探针叶（Leaf-3，叶）
- 日期：2026-11-16
- 变更档：`D:\eureka_agent\.trae\documents\20261116_模块14_P0三红修复.md`
- 只读输入：`scenarios/RUN_REPORT.md §3.1/§3.2/§4.2`、`scenarios/B/SCENARIOS.md §3.2/§3.4`、`impl/wp08/p0/leaf1/**`、`impl/wp08/p0/leaf2/**`、`cui/lock.py`、`cui/compat.py`、`cui/core/runtime.py`、`u0_anchor_d2.PendingStore`、`test_reports/_harness/README.md`
- 性质：**独立探针测量**；不改产品、不运行 `scenarios/**` 探针、不判产品 PASS/FAIL、不宣称闭合。
- 探针：`impl/wp08/p0/probe/probe_p0.py`（1e4；两跑制 RED/GREEN；器械自检；代码级墙 ≤120s/案 + 30s stall + RSS<1GB + avail≥6144MB + finally 清理 + `CREATE_NO_WINDOW`）。

## 1. 结论摘要（测量）

| 案 | RED 先证 | GREEN | 器械自检 | F40 |
|---|---|---|---|---|
| A-C02（1e4） | `result is None` 反事实 → `AssertionError` | 第二写者拒绝 + reason/holder 可读 + `CUI-E-216` + 释放后可写 | 6/6 | PASS |
| B-REC-01（1e4） | 「耗尽后 coverage==complete」「无 budget_exhausted」→ 均 `AssertionError` | BUDGET_EXHAUSTED/partial/paused/undecided/cursor_fsynced/resume/complete/preempt | 7/7 | PASS |
| B-HOM-01 | pending 时 `allowed=True` 反事实 → `AssertionError` | REJECTED / PENDING_ARBITRATION / ALLOWED 三态 + P0 正则命中 | 5/5 | PASS |

> 说明：以上是探针对产品表面的观测结果，非产品闭合结论；「PASS」指本探针案在 F40 六值语义下自然结束且 exit 0。

## 2. A-C02（1e4 规模）

产物：`PROBE_RESULT.json → cases.a_c02`（run3）。

- holder = sqlite runtime（持 `WriteLock`，`data/lock.json`），先写 **10000** 条 blob；`corpus=10000`。
- 第二写者 `WriteLock(lock_path).acquire()`：`acquired=False / read_only=True / reason=lock_held_in_process`，`holder_pid=23488`，`holder_instance=pid-23488-084b3d9b00df`。
- `status()["result"]` 非空（第二写者对象与第二 runtime 的 `lock_status()["result"]` 一致同为上述结果）；`reason ∈ {lock_held_in_process, lock_held}`、`holder_pid / holder_instance` 均非空。
- 第二 runtime：`write_locked=True / read_only=True`；`ingest({})` 拒绝码 **`CUI-E-216`**。
- 释放后：新建 runtime `write_locked=False`，写入后 blob 计数 `10000 → 10001`。
- **RED**：反事实 `assert status()["result"] is None` → 实际抛 `AssertionError`（`red.ok=True`，非恒真）。
- **GREEN**：17 项检查全成立（`red_result_is_none`、`second_result_present`、`second_result_reason_expected`、`second_result_holder_pid/instance`、`cui_e_216_reject`、`post_release_writable` 等）。
- **器械自检**：`corpus_written_1e4`、`lock_file_on_disk`、`second_writer_acquire_observed`、`holder_pid_is_live_self`（=当前 pid）、`holder_instance_matches_holder`（=holder `instance_id`）、`rt2_report_is_independent_observer` 全 true。

> 说明：本叶覆盖的是 **in-process holder** 分支（`lock_held_in_process`）；**file-held** 分支（`lock_held`）由 Leaf-1 smoke 覆盖，见残留 3。

## 3. B-REC-01（1e4 语料 / 预算 / 游标 / 续跑 / PAUSED）

产物：`PROBE_RESULT.json → cases.b_rec_01`（run3）。

| 项 | 实测（run3） |
|---|---|
| 语料 | `corpus=10000`；基线全走查 `files=10000 / wall_ms=22.082 / coverage=complete` |
| 预算耗尽 | `budget_s=0.0066246`、`files=2561`、`budget_exhausted=True`、`stop_reason=BUDGET_EXHAUSTED` |
| 覆盖/暂停 | `coverage=partial`、`paused=True` |
| `undecided_ranges` | 1 条：`from=<last_key>`、`reason=BUDGET_EXHAUSTED`（`from == cursor.last_key`） |
| 游标 | 文件存在；`schema=cui.reconcile.cursor/1`、`state=PAUSED`、`coverage=partial`、`last_key` 非空；`cursor_fsynced=True` |
| 续跑 | `resume_from == last_key`；`remaining=7439`、`resumed.files=7439`；`2561+7439=10000`；不重头；续跑 `completed/complete` |
| 大预算 | `round_wall_s=300` → `stop_reason=completed`、`coverage=complete`、`paused=False`、`undecided_ranges=[]`、`files=10000` |
| cancel | `preempted=True`、`coverage=partial`、`paused=True`、`files=448` |
| RED | ①`assert coverage == "complete"`（耗尽后）→ `AssertionError`；②`assert "budget_exhausted" not in result` → `AssertionError` |
| 器械自检 | `corpus_written_1e4`、`partial_observation_occurred`（0<2561<10000）、`cursor_file_written`、`cursor_last_key_non_null`、`cursor_schema_on_disk`、`resume_read_persisted_cursor`、`remaining_observation_nonzero` 全 true |

## 4. B-HOM-01（closure preflight 三态 + P0 扫描）

产物：`PROBE_RESULT.json → cases.b_hom_01`（run3）。

- 用 `u0_anchor_d2.PendingStore(validate=False)` + `pending_row(...)` 造成 1 条记录；落盘 JSONL 行 `closure_relevant=null`（`pending_line_written`、`pending_record_is_null` 均 true）。
- `compat.TrackARuntime.closure_preflight`（memory runtime 门面）：
  - `pending_candidates=[该记录], homura_state="degraded"` → `allowed=False / state=REJECTED / reason=pending_candidates / closure_relevant=True / pending_count=1`；
  - `pending_candidates=[], homura_state="degraded"` → `allowed=False / state=PENDING_ARBITRATION / reason=homura_not_fresh / closure_relevant=True / homura_state=degraded`；
  - `pending_candidates=[], homura_state="fresh"` → `allowed=True / state=ALLOWED / reason=ok / closure_relevant=False`。
- P0 扫描：对 `cui/compat.py` 原文 `re.search(r'closure_relevant["\'\s]*[:=]["\'\s]*(True|False|true|false)')` → **True**。
- **RED**：pending 时反事实 `assert allowed is True` → `AssertionError`（`red.ok=True`）。
- **器械自检**：`pending_line_written`、`pending_record_is_null`、`pending_record_injected`、`compat_text_loaded`、`scan_regex_has_boolean_literal` 全 true。
- 三态互异：`REJECTED != PENDING_ARBITRATION != ALLOWED`。

## 5. F40 唯一入口与六值

正式执行均经 `heavy_case_lock.py run --owner GL-C-P0-PROBE --timeout 300 -- python test_reports/_harness/test_entry_adapter.py ...`，适配器为唯一入口（`case=120s / whole=120s`，无需特批）。

- **run3（最终）**：`status=PASS`、`exit_code=0`、`wall_actual=1.051s`、`wall_violation=false`、`orphans=[]`；九件套齐备（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）。
- **六值计数**：`PASS=1 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`。
- 重活锁：`heavy_case_last_run.json` → `status=PASS / owner=GL-C-P0-PROBE / elapsed_s=1.727 / exit_code=0`，锁已释放。
- 子案耗时（run3）：`a_c02=0.418s`、`b_rec_01=0.411s`、`b_hom_01=0.008s`；整轮 1.059s，远低于 120s 单案墙。
- 迭代记录（诚实登记，测试缺陷非产品红）：`evidence_f40/run1` 因探针缺 `create_runtime` 导入（`NameError`）FAIL；修复后 `run2` PASS；追加三态检查后 `run3` PASS。按测试缺陷分类属 `D-T2`（器械缺陷），未转写为产品红/绿。

## 6. P0 状态说明（不运行 scenarios/** 探针）

- 本叶**未运行** `scenarios/**` 探针（其证据写入 `scenarios/evidence/**`，属只读面）。
- **A-C02 / B-HOM-01**：产品面已由本探针独立观测到拒绝原因/holder 与 closure preflight 三态；**可由场景 owner 重跑 P0 预期翻绿**（A-C02 的 `lock_status_exposes_holder`；B-HOM-01 的 `closure_preflight_gate_present` + 动态拒绝）。
- **B-REC-01**：产品面已由本探针观测到 `BUDGET_EXHAUSTED / partial / undecided_ranges / cursor_fsynced / resume_from / PAUSED`；但 P0 探针子项**硬编码 `False`**（`scenarios/B/scripts/probe_b_hom_rec_ret_scn.py`），**需场景 owner 更新探针**后才能反映产品面，否则 P0 重跑仍显示该子项红。

## 7. 实际写过路径

- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\probe\probe_p0.py`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\probe\PROBE_RESULT.json`
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\probe\evidence_f40\**`（run1，FAIL/迭代证据）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\probe\evidence_f40_run2\**`（PASS）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\probe\evidence_f40_run3\**`（最终 PASS）
- `D:\eureka_agent\test_reports\f37\drift\anchor-discovery\impl\wp08\p0\probe\LEAF3_REPORT.md`（本文件）
- `D:\eureka_agent\test_reports\_harness\heavy_case_last_run.json`（重活锁 run 自动写入）

未写：产品代码、`scenarios/**`、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根锚点/current-note。

## 8. 残留 / 未闭合

1. **B-REC-01 P0 子项**仍硬编码 `False`，需场景 owner 更新 P0 探针（本叶不改 `scenarios/**`）。
2. **A-C02 file-held 分支**（`lock_held`）本叶未单独触发；本叶覆盖 in-process 分支（`lock_held_in_process`），file-held 由 Leaf-1 smoke 覆盖；`reason` 判据两者均满足任务集合。
3. **B-REC-01 起止键比较**依赖源按 key 有序（sqlite/memory 满足；`tree.entries` 回退不保证），本叶仅测 sqlite。
4. **未跑** 1e6 / dev / live / MDLT；未 pip；未弹窗；未改契约。
5. 本报告不改变任何产品契约、锚点或闭合结论；产品红/绿由主张者与人类裁决。
