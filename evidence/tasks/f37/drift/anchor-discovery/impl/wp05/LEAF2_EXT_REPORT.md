# WP-05 · Leaf-2 扩展探针报告（8 态 / 40 合法 / 16 非法 / C-AD-8/12 / 1e4 / f38）

- 角色：WP-05 扩展 **Leaf-2（general 探针叶）**；非中层、非产品实现、非独立核验。
- 日期：2026-11-16
- 上游契约（只读逐字遵守）：`landing/GL_A/WP05/GROUP_CONTRACT_EXT_8STATE.md`
- 只读输入：`spec.md §13.3.1-13.3.4 / §13.4 D1-D8`、`lifecycle-plan.md §2.1-2.3`、`topology.md §10.3`、`checklist.md C-AD-8/9/12`、产品 `cui/core/freshness.py`、F40 `test_entry_adapter.py` / `README.md` / `heavy_case_lock.py`
- 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（leaf ref）；本叶为单闭合单元（单个探针 + 证据），依赖链串行，未建空壳中层；自建探针结论已按纪律交由 **Leaf-3 独立复跑/复算**，不在本报告自称闭合。
- 性质：**探针执行报告，不宣称 WP-05 闭合、不宣称整体 PASS**；闭合归 Leaf-3 独立复跑 + GN-004 + 人类。

## 1. 探针与写面

- 探针：`impl/wp05/probe_wp05_8state.py`（只读产品模块；只写 `impl/wp05/**`）。
- 正式执行：全部经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；两次独立 case：
  - `--phase all`（transition_56 / cad8 / cad12 / capture_1e4 / contracts + aggregate）
  - `--phase f38`（pytest 4 个 CUI 测试文件）
- 未改产品、`public/**`、`.trae/**`、`.eureka/**`、`.anchors/**`、HTM1、storage/tree/nodes/cbor、cherry、根 `AGENTS.md`、`current-note.md`、其它 WP 证据。未跑 dev/live、未重启核/桥、未 pip、无弹窗。

## 2. Phase 六值（F40 case 状态，非整体闭合）

| Phase | F40 case 六值 | 证据 |
|---|---|---|
| `transition_56` | **PASS** | `artifacts/transition_56.json` |
| `cad8` | **PASS** | `artifacts/cad8.json` |
| `cad12` | **PASS** | `artifacts/cad12.json` |
| `capture_1e4` | **PASS** | `artifacts/capture_1e4.json` |
| `contracts` | **PASS** | `artifacts/contracts.json` |
| `aggregate` | **PASS** | `artifacts/summary.json` / `redfirst.json` / `selfcheck.json` |
| `f38` | **PASS** | `artifacts/f38.json` + `f38_stdout.log` |

- 探针内 `summary.json`：`overall_status=PASS`、`counts={PASS:5}`、`fingerprint_ok=true`、`selfcheck_ok=true`、`redfirst_ok=true`（对应 `--phase all`）。
- **口径说明**：上表是「探针 case 在 F40 墙内自然结束且判据全绿」的六值，不等于 WP-05 任务闭合，也不等于 C-AD-8/9/12 已被独立核验接受。

## 3. C-AD-9：8 态 / 40 合法 / 16 非法（`transition_56.json`）

| 项 | 实测 |
|---|---|
| `len(STATES)` | 8 |
| `transition_table()` 行数 / `ALL_TRANSITIONS` | 56 / 56 |
| 合法对 / 非法对 | **40 / 16**（`LEGAL_TRANSITIONS` 展开 40；`ILLEGAL_TRANSITIONS` 16） |
| 并集核对 | legal ∪ illegal == 56 全表，无遗漏/无重复（`union_ok=true`） |
| 逐对驱动（不带 evidence，表驱动） | 40 合法全落地目标态；**16 非法全 blocked 且状态不变**，`reason="illegal"`、`state_reason="transition_blocked"` |
| 表外目标 `SERVING_PARTIAL` | blocked、状态不变、`reason="table_out"` |
| `DEGRADED→FRESH` 证据门 | 不完整 evidence ⇒ blocked（`reason="degraded_fresh_guard"`）；完整 evidence ⇒ FRESH；**不传 evidence 的表驱动仍按白名单放行**（C-AD-9 所需豁免，见 §8 R-2） |
| 实际 transition 次数 | 60（>0） |
| 实际 blocked 次数 | 18（>0） |
| `table_version` | `lifecycle-8state-1.0.0` |

状态构造（全走合法路径）：`UNKNOWN` 默认；`INITIALIZING=transition("INITIALIZING")`；`FRESH=persistent attach+shards+reconcile`；`STALE=FRESH+overflow(TRUE+0)`；`DEGRADED=watcher attach`；`REBUILDING=STALE+on_rebaseline`；`QUARANTINED=FRESH+on_quarantine`；`DRAINING=FRESH+on_draining`。

## 4. C-AD-8：Homura 停摆（`cad8.json`）

| 项 | 实测 |
|---|---|
| 注入 | `on_homura_stop(missed=5, coverage={"candidates":3,"discovered":3})` |
| 停摆后状态 | **DEGRADED**（非 FRESH） |
| `homura_down` | true |
| `coverage.candidates` | 3（>0） |
| `homura_missed` | 5 |
| `on_homura_resume()` | **FRESH**（其余条件仍满足） |

## 5. C-AD-12：D1–D8（`cad12.json`，8 案）

| # | 任务口径 | 检测后状态 | 恢复/隔离路径 | 终态 |
|---|---|---|---|---|
| D1 | overflow → STALE | STALE | `on_rebaseline`→REBUILDING→`on_reconcile`→FRESH | FRESH |
| D2 | stop(50) → STALE | STALE | `on_rebaseline`→REBUILDING→`on_reconcile`→FRESH | FRESH |
| D3 | integrity corrupt → QUARANTINED | QUARANTINED | `on_integrity("ok")` 不解除；`on_repair`→REBUILDING→`on_index`+`on_reconcile`→FRESH | FRESH |
| D4 | no checkpoint/source → UNKNOWN | UNKNOWN | 无自动恢复（上一有效 checkpoint / re-attach 归 WP-08） | UNKNOWN |
| D5 | index corrupt → QUARANTINED | QUARANTINED | `on_repair`→REBUILDING 归 WP-08（本案仅验状态层） | QUARANTINED |
| D6 | shard ratio=0.5 → DEGRADED | DEGRADED | `on_index(ratio=1.0)`+`on_reconcile`→FRESH | FRESH |
| D7 | RDCW TRUE+zero → STALE | STALE | `on_rebaseline`→REBUILDING→`on_reconcile`→FRESH | FRESH |
| D8 | torn_tail → DEGRADED | DEGRADED | `on_integrity("ok")`+`on_reconcile`→FRESH | FRESH |

- `count=8`；每案 `wp08_residual` 标注：**真实隔离/重建/恢复实现归 WP-08**，本案只验状态层闭环与显式 blocked。
- D4/D5 按任务口径只验「检测→状态」，不虚构自动恢复；D5 的 QUARANTINED 不自动解除（I-10）已由 D3 的 `on_integrity("ok")` 不解除一并证明。

## 6. 1e4 捕获（`capture_1e4.json`）

| 项 | 实测 |
|---|---|
| `expect(10000)` + 10000 `observe_event` | `expected=10000`、`observed=10000` |
| `capture_ratio` | **1.0** |
| `op_counts.add` | 10000 |
| `issue_count` | 0 |

## 7. 旧语义不回归（`contracts.json`）

| 检查 | 结果 |
|---|---|
| 四值常量 `FRESHNESS_VALUES==(FRESH,STALE,DEGRADED,UNKNOWN)` | true |
| **`STALE→FRESH` 必须 blocked**（恢复走 REBUILDING） | true（state 保持 STALE，blocked reason=`illegal`；`on_rebaseline`→REBUILDING→reconcile→FRESH） |
| TRUE+zero overflow → STALE | true |
| 普通空轮询不计 overflow（`overflow_ignored`） | true（保持 FRESH） |
| stop(50) → STALE | true |
| watcher-only 永不 FRESH | true（DEGRADED） |
| 目录事件计数 | true（`dir_events==1`） |
| 对账预算 20k/64MiB/15–20s/300s + 全覆盖 | true（4 片，covers_files/bytes、within_slice_budget） |

## 8. 红先证 / 器械自检 / 代码指纹

### 8.1 红先证（`redfirst.json`）

- 判据数：**18**；`all_red_ok=true`、`all_green_ok=true`、`non_tautological=true`。
- 覆盖：56 表、40 合法、16 非法、并集无重复、非法全 blocked、表外 blocked、`DEGRADED→FRESH` guard、C-AD-8、D1–D8、1e4、`STALE→FRESH` blocked。
- 每条含 RED 反事实断言（必 `AssertionError`）与 GREEN 正向断言；无恒真判据。

### 8.2 器械自检（`selfcheck.json`，全 true）

- `table_len_56`、`transitions_executed_gt0`、`blocked_observed_gt0`、`observed_events_eq_10000`、`d_cases_eq_8`、`homura_injection_invoked`。
- 未成立时探针会将该案降为 `UNDECIDABLE`（不写 PASS/FAIL）；本次无一触发。

### 8.3 代码指纹 / 证据-代码偏移（`code_fingerprint.json`）

| 项 | before | after |
|---|---|---|
| `freshness.py` sha256 | `8d4419117dad1fb8d3f95883fbf98e5e9887585f7e1f490a8c3f372c7e39d61e` | 同 |
| `mtime_ns` | `1794759612422210000` | 同 |
| `size` | `49363` | 同 |

- `unchanged=true`：正式跑前/后产品代码未变动，证据与代码无偏移；若变动，探针会标 `UNDECIDABLE` 并不写 PASS。

## 9. f38 定向回归（`f38.json`）

- 命令（经 F40，`creationflags=0x08000000`）：`python -m pytest tests/test_cui_core.py tests/test_cui_root.py tests/test_cui_adapters.py tests/test_cui_anti_disaster.py -q --no-header -p no:cacheprovider`（cwd=`modules/模块14_崔判官系统`）。
- 结果：**103 passed, 37 subtests passed**，`returncode=0`，`duration_s≈16.65`；未改测试。
- F40 case `wall_actual=17.092s`（<30s，故未触发 heavy_case_lock；case/whole 墙 120s）。

## 10. F40 证据路径（九件套）

- `--phase all`：`impl/wp05/evidence/run_all_20261116_002815/`
  - `summary.json`、`adapter.log`、`01_probe_wp05_8state.py/{result.json,time_wall.json,preflight.json,cmd.json,stdout.log,stderr.log,progress.txt,resources.json,orphans.json}`
  - case `PASS`、`wall_actual=0.532s`、`orphans=[]`、child RSS max≈9.6MB、avail≥11293MB。
- `--phase f38`：`impl/wp05/evidence/run_f38_20261116_002745/`
  - 同上九件套；case `PASS`、`wall_actual=17.092s`、`orphans=[]`、child RSS max≈133.1MB（<1024MB）、avail min≈10808MB。
- 聚合/中间产物：`impl/wp05/artifacts/{summary,transition_56,cad8,cad12,capture_1e4,contracts,redfirst,selfcheck,code_fingerprint,f38}.json`。
- **诚实登记**：另一目录 `evidence/run_all_20261116_002738/` 为首次调用时 `whole=300s` 未带审批被 F40 **preflight BLOCKED** 的记录（审批门生效的演示，非产品红/绿，不采信为结果）。

## 11. 残差 / 风险（供 Leaf-3 / GN-004 / 人类）

| # | 项 | 说明 |
|---|---|---|
| R-1 | D1/D7 均为 overflow 路径 | 按本任务明确口径（D1 overflow→STALE、D7 TRUE+zero→STALE）执行；spec §13.4 中 D1 原为 root hash 不一致，本探针只覆盖**状态层**映射，root/journal 真实检测不在此案。真实隔离/重建/恢复归 WP-08 |
| R-2 | `DEGRADED→FRESH` 无 evidence 放行 | 表驱动 40/40（C-AD-9）依赖该豁免；证据门另测（不完整 blocked / 完整放行）。Leaf-3 请独立复核该豁免是否持续为期望口径（承 Leaf-1 R-2） |
| R-3 | D4/D5 无自动恢复 | 按任务口径只验「检测→状态」；D5 的修复出口与 D4 的 checkpoint 回退均归 WP-08，本报告不宣称恢复闭环 |
| R-4 | 真实 source/shards/index 声明 | 探针用 `on_attach/on_index/on_reconcile` 构造字段；运行期真实声明仍属 WP-02/03/08 |
| R-5 | f38 历史抖动 | Leaf-1 记录过 `test_a_rto` 负载敏感抖动；本次 16.65s 稳定通过，但若复跑接近/超过 30s 须按纪律持 `heavy_case_lock`，超墙即第一等工程事故（不得放行） |
| R-6 | 探针 60 次 transition / 18 次 blocked 计数 | 为表驱动 + 表外 + guard 的合计；Leaf-3 可按 `transition_56.json` 逐行复算 |
| R-7 | 证据仅本机 Windows | F40 依赖 `taskkill`/`GlobalMemoryStatusEx`；跨平台不适用 |

## 12. 交给下游

- **Leaf-3（独立）**：复跑 `probe_wp05_8state.py`（经 F40），独立复算 8/56/40/16、16 非法全 blocked、`DEGRADED→FRESH` guard、D1–D8、1e4、f38、红先证与指纹；只写 `impl/wp05/verify/**`；不得采信本报告数字，以自跑为准。
- **GN-004 / 人类**：本报告为 Leaf-2 证据，不构成 WP-05 闭合；闭合判定归独立核验与人类 [V]。
