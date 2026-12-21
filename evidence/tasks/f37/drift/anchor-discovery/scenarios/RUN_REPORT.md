# f37-anchor-discovery · 场景 P0 压测执行报告（headless · 当前码全量重跑）

- 日期：2026-11-16
- 角色：场景 P0 压测 runner（中层）
- 入口：`test_reports/_harness/test_entry_adapter.py`（唯一入口）
- 写面：`scenarios/scripts/**`、`scenarios/A/scripts/**`、`scenarios/B/scripts/**`、`scenarios/evidence/**`、本文件
- 约束：不改产品/契约/锚点；**1e4**；**不跑 1e6 / dev / live**；无窗；>30s 重活持 `heavy_case_lock.py`
- 四值口径：以每案 `scenario_result.json` 的 `verdict` 为准；适配器只执行墙/资源/九件套，**不是 oracle**（适配器把 exit 2/4 统一记为 FAIL，属其内部映射，不改变案卷终态）。

## 0. 当前快照（消除复合快照）

LAND-GN004 指出上一版 `RUNNER_ROLLUP` 是复合快照（`generated_at=16:45:49`，而 `runtime.py` 于 16:58:52 变更后只有 B-HOM 4 案重跑）。本版已纠正：

- **21 案全部在当前码重新执行**，全部记录来自同一 full-run 根：
  `scenarios/evidence/current_rerun_20261116T1128/`
- `RUNNER_ROLLUP.generated_at = 2026-11-16T11:29:43+00:00`
- `current_fingerprint.overall = 8e4b070518c370ebe58b1c9ad5a0b6ef6471115d422cf48b67c22ee530e1f6e7`
- `runtime.py`：`sha256=3cc29712bce38df9efdaa7c4e20ec967e8e04bca5498bcdd6972deecf7a8af07`，`mtime=2026-11-16T08:58:52+00:00`，`bytes=109910`
- 指纹覆盖 82 个文件（`cui/**/*.py` + 模块0 anchor 三文件 + `public/schema/anchor/**/*.json`），**跑前/跑后一致**（`fingerprint_stable=true`）。
- `current_cases_count=21`，`current_cases_from_full_run=21`，`all_current_cases_from_full_run=true`。
- 运行清单：`scenarios/evidence/current_rerun_20261116T1128/RUN_MANIFEST.json`。

## 1. 21 案四值（当前码）

| 案 | verdict | reason / 关键观测 |
|---|---|---|
| A-F01 | **PASS** | ROOT 1B 篡改 → attach 显式 `CUI-E-213`；写回自愈 |
| A-F02 | **PASS** | ROOT↔checkpoint digest 不一致 / registry 缺失组合均 fail-closed；写回自愈 |
| A-F03 | **PASS** | 删除 content blob → `verify.ok=false` + `missing_content`；`cas.get` `CUI-E-202`；compat 消费；写回自愈 |
| A-F06 | **PASS** | ghost root → 非 ready / 显式错误；registry 写回自愈 |
| A-F07 | **PASS** | 删除 registry → 从 journal 恢复 head（seq/root 一致）；写回自愈 |
| A-F09 | **PASS** | registry+journal 双丢（ROOT 保留）→ 显式 / 非静默 seq=0；写回自愈 |
| A-P01 | **PASS** | partial → `not_ready` + `CUI-E-900`；无 checkpoint → `CUI-E-901`；complete 放行；半片 `complete_count=3` |
| A-P04 | **PASS** | 五值互不同形；`items==0 ∧ partial` 不确认空；`ok(rows=0)` 才确认空 |
| A-C01 | **PASS** | GREEN_EMPTY 40/40；GREEN_SEED 41/41；RED_OLD 21/rows41；CONTROL_RELOAD 41/41 |
| A-C02 | **PASS** | 第二写者只读 + `CUI-E-216`；`lock_status().result={acquired:false, reason:"lock_held_in_process", holder_pid/instance}`；释放后 C 可写；red/green 成立 |
| A-S01 | **PASS** | `count==0` 静默丢被识别为 RED；显式 overflow+rebaseline GREEN |
| A-S04 | **PASS** | 停机 50 变更 → lag 50（miss20/extra10/stale20）非 FRESH；rebaseline 后 lag=0/FRESH；补发 0 |
| A-B01 | **PASS** | late_5kb/large 均 `oversize_blind` + `DEGRADED` + `bytes_read=4096`；blind=2 非确认空；early=claimed；small=no_header |
| A-B07 | **UNDECIDABLE** | 桥接线存在（108 文件扫描 + 进程内 D2 applied）；但无 `last_cui_seq` 水位 / replay API / 断连 freshness 面；真实断连需 dev/live → 不可判定 |
| A-R02 | **PASS** | preempt p95 **0.649ms** ≤50；slice max **26.5ms** ≤20s；ratio real_bounded **0.983** ≤2.0；RSS **102.0MB** <1GB |
| B-COL-02 | **PASS** | 1e4：半片 `cancelled` + reader `not_ready`；同代 resume `rows=unique=10000, dup=0`；异代 gen=99 拒绝 resume 并重建、保留 prev |
| B-COL-03 | **PASS** | 五值互不同形；半片/超时/确认空三对照成立 |
| B-MW-01 | **PASS** | 顺序两实例 40/41；RED 21；CONTROL 41；busy `IDX-E-BUSY`/`CUI-E-206` |
| B-HOM-01 | **PASS** | Homura 停摆 `DEGRADED` + missed=4；发现继续 + PendingStore 1 条；动态 `closure_preflight`：pending → `REJECTED`/`closure_relevant=true`，Homura down → `PENDING_ARBITRATION`，clean+FRESH → `ALLOWED` |
| B-REC-01 | **PASS** | 1e4：`round_wall_s=0.05` → `BUDGET_EXHAUSTED` + `coverage=partial` + `paused=true` + `undecided_ranges[0].from/reason`；cursor `cui.reconcile.cursor/1`/`PAUSED`/`cursor_fsynced=true`；resume 从 `last_key` 续跑 278/300，`coverage=complete`、`undecided_ranges=[]`、无重做 |
| B-RET-02 | **PASS** | RED 链深 13；GREEN max≤3；explicit compact chain_after=1；旧 reader v1–v4 可读；1e4 有界 |

**当前 21 案**：PASS **20** / FAIL **0** / UNDECIDABLE **1（A-B07）** / BLOCKED **0** / STALL **0** / TIMEOUT **0**。
**历史执行记录（保留但不作为当前快照）**：49 条 = PASS 44 / FAIL 2（历史 A-C02、B-REC-01）/ UNDECIDABLE 3（A-B07 + 历史 B-HOM-01 两轮）。当前快照只取 `current_rerun_20261116T1128` 的 21 条。

九件套：当前 21/21 齐备；`orphans=0`；`wall_violation=false`；红先证 non-tautological 全成立；器械自检全通过。

## 2. 证据与报告路径

- 当前汇总：`scenarios/evidence/RUNNER_ROLLUP.json`
  - `generated_at=2026-11-16T11:29:43+00:00`
  - `current_fingerprint` / `current_full_run` / `current_cases_from_full_run=21` / `all_current_cases_from_full_run=true`
- 当前指纹：`scenarios/evidence/CURRENT_FINGERPRINT.json`（82 文件；跑前/跑后 overall 相同）
- 当前全量运行清单：`scenarios/evidence/current_rerun_20261116T1128/RUN_MANIFEST.json`
- 当前 F40 九件套：
  - `.../current_rerun_20261116T1128/run1_f_p_c_s/`（A-F/A-P/A-C/A-S，12 案，`run_id=20261116T112817Z_35268`）
  - `.../current_rerun_20261116T1128/run2_b_r/`（A-B01/A-B07/A-R02，3 案，`run_id=20261116T112835Z_32060`）
  - `.../current_rerun_20261116T1128/run3_b/`（B 组 6 案，`run_id=20261116T112856Z_33892`）
- 逐案镜像：`scenarios/evidence/cases/<CASE>.json` 与 `<CASE>/<adapter-case>/`
- 历史证据（保留可追溯）：`scenarios/evidence/runner_f40/**`、`scenarios/evidence/rerun_20261116/**`

## 3. 产品红 / UNDECIDABLE

### 3.1 当前产品红：无
历史 A-C02（`lock_status().result` 无 reason）与 B-REC-01（缺 budget/cursor 契约）已由产品修复，当前码 21 案全量重跑均 PASS；历史红证据保留在 `runner_f40/` 供追溯。

### 3.2 当前 UNDECIDABLE：A-B07
- 证据：`scenarios/evidence/current_rerun_20261116T1128/run2_b_r/02_probe_a_boundary_res_scn.py/scenario_result.json`
- 事实：108 个生产 py 文件扫描；桥接线存在（`observe_kernel_event`×6、`_get_anchor_d2`×4、`set_wired`×3、`/api/event`×8 等）；进程内 D2 消费 `file.written → claimed`（`events_seen=1/ingested=1/rows=1`）。
- 缺口：无 `last_cui_seq` 水位、无 replay API、无断连 freshness/degraded 面。
- 结论：`UNDECIDABLE(bridge_disconnect_not_runnable_headless)`；真实断连需 dev/live，按禁令未跑。

## 4. 未执行 / 需 dev / 下一批

1. **1e6**：按任务禁令未跑。
2. **dev/live/MDLT**：A-B07 真实断连、B-UI-01..05、UI 观感/会话注入类均需 dev offset 实例，本批未跑。
3. **1e5**：本批按要求只跑 1e4；此前 B-COL-02 的 1e5 PASS 保留为历史证据，不在当前快照内。
4. **A-R02/B-RET-02 1e5**：复用探针 `N_ROWS=10k` 硬编码，未做 1e5 变体。
5. **A-F02 消融**：产品未暴露关闭交叉校验的测试钩子，`ablation.performed=false`；当前以组合注入 fail-closed + 写回自愈 + 红先证为判据。
6. **B-COL-02 字段缺口**：产品 `build()` 无 `resume_from` 字段，以 manifest 反推；已登记。
7. **B-RET-02 冷启耗时**：复用探针未采样 cold_open 时间，仅以 v4 reader + 1e4 build/verify 作有界证据。
8. **历史 L5 探针 red-first 已重基线**：A-F01/A-S01 只复用观测与器械，按当前行为重新合成 RED/GREEN。

## 5. 执行纪律自检

- 全部 21 案经 F40 唯一入口；三组分别为 12/3/6 案。
- 代码级墙由适配器 watchdog 执行；总 wall：run1 10.82s、run2 15.21s、run3 8.98s；单案最大 A-R02（<30s）。
- 1e4；未跑 1e6/dev/live；无弹窗；`orphans=0`；本轮无 >30s 重活，未触发 heavy lock。
- 未写产品/契约/`.anchors`/`.eureka`/cherry/根 AGENTS/current-note。
- 指纹跑前/跑后一致，21 案全部来自同一当前码快照。
- 适配器与案卷差异：run2 的 A-B07 为 rc=4，适配器记 FAIL；案卷 verdict 为 UNDECIDABLE，以 `scenario_result.json` 为准。

## 6. 子代理 task_id 台账

本批全量重跑由 runner 直接执行（无新叶委派）；沿用首轮三叶：
`ses_e1cbbc95bffeVmli1bc1ZPJ3fs`、`ses_e1cbb85efffe4qU2ZBz6atr6js`、`ses_e1cbb2c8affeXyo2i5Wm1gR73Z`。

## 7. 实际写过路径

- `scenarios/scripts/source_fingerprint.py`（新增：当前码指纹）
- `scenarios/scripts/aggregate_runner.py`（新增当前全量 run 根、fingerprint 与 full-run 覆盖率）
- `scenarios/RUN_REPORT.md`
- `scenarios/evidence/CURRENT_FINGERPRINT.json`
- `scenarios/evidence/RUNNER_ROLLUP.json`
- `scenarios/evidence/current_rerun_20261116T1128/**`（RUN_MANIFEST + 三个 F40 run + 九件套）
- `scenarios/evidence/cases/**`（逐案镜像更新）

> 本报告不改变任何产品契约、锚点或闭合结论；当前唯一 UNDECIDABLE 为 A-B07，已保留证据并等待人类裁决。
