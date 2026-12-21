# F38 A 确定性闭环 · GN-004 R4 审查记录

> 审查类型：T3 交付前审查（A 口径，非 FC19–FC29/CP5 全量闭合）。
> 审查代理：GN-004（独立子会话）。
> 审查时间：2026-11-04。
> 注意：本记录只抄录独立审查结论；**执行者不自行宣称闭合**，本结论不代人类 [V]。

## 0. 提交路径与降级记录

| 路径 | submission / session | 结果 |
|---|---|---|
| governance_submit GN-004（免裁决） | `f38-a-closure-r4-20261104` / `ses_e5ab8a0deffe4F1be7Ee8DA0Ac` | **当前不可判定**（只读了 4 个文件，输出仅开场白，无六字段；属审查未完成） |
| governance_submit GN-004（紧凑审查包重试） | `f38-a-closure-r4b-20261104` / `ses_e5ab75403ffe065nnhrdP2dlZe` | **当前不可判定**（只读了 2 个文件，输出仅开场白；属审查未完成） |
| 直接拉起 GN-004 子代理（独立审查） | `ses_e5ab6a9d3ffe6laUHnfiuJTpR7` | **CAUTION-PASS / 警示放行**：HARD=0 / SOFT_BLOCK=0 / SOFT=1 / NIT=5 |

> 降级说明：治理路径的 GN-004 两次均在读取少量文件后提前终止，未产出六字段结论；为避免把「审查未完成」伪装成「通过」，改由直接拉起的 GN-004 子代理完成独立审查。该子代理不是执行者自扮，结论仍独立；但治理路径的提前终止已如实登记，供后续修复治理调度/模型步数预算。

## 1. 审查对象

F38「A 确定性闭环」T3 交付前审查（不是 FC19–FC29 / CP5 全量闭合）。
口径 = 人类 2026-11-04 选择 A：`.trae/documents/20261104_模块14_F38闭合口径裁决说明.md` §四/§五。
审查范围 = A-1..A-9 的「声称 PASS 项」及其证据链；550k 冷建、三平台 native CI/wheel、F38 专有 live sidecar 环、FC22 三平台闭合属于口径外 `[未实测]`/`UNDECIDABLE`，只核对「是否被误写成 PASS」。

## 2. 读取实体（独立读取原文；非执行者摘要）

指定 8 项：

1. `test_reports/f38/r4_review_pack.md`（全文 44 行）
2. `test_reports/f38/a_closure_summary.json`（全文 152 行）
3. `modules/模块14_崔判官系统/evidence/cui/migration/mapping.json`（全文 493 行）
4. `modules/模块14_崔判官系统/evidence/cui/verify/redteam.json`（前 400 行 + 程序化解析全部 53 案）
5. `modules/模块14_崔判官系统/evidence/cui/verify/selfcheck.json`（全文 538 行）
6. `modules/模块14_崔判官系统/evidence/cui_anti_disaster/summary.json`（全文 140 行）
7. `modules/模块14_崔判官系统/evidence/cui_perf/summary.json`（全文 437 行）
8. `test_reports/f38/after_fix_pytest.txt`（UTF-16 解码；`208 passed, 113 subtests passed in 67.56s`）

补充核对：

- `evidence/cui/migration/legacy_tests.json`
- `test_reports/f38/legacy_tests_pytest.txt`
- `evidence/cui/opensource/import_boundary.json`
- `test_reports/f38/import_boundary_cli.json`（UTF-16）
- `evidence/cui_perf/proof.json`
- `evidence/cui/native/{build,equivalence,fuzz,packaging}.json`
- `test_reports/f38/native_pytest_CUI_NATIVE_default.txt`、`native_pytest_CUI_NATIVE_1.txt`
- `evidence/cui/live/summary.json`
- `.trae/documents/20261104_模块14_F38闭合口径裁决说明.md`（§二–§六）
- `.trae/specs/f38-cui-panguan-system/checklist.md`（§十一 11.1–11.4）
- `.trae/specs/f38-cui-panguan-system/note.md`（§十）
- `tests/test_cui_perf_migration.py`（native/optional_deps 相关片段）
- `cui/native/__init__.py`（native 选择逻辑）
- 复算 SHA256：`redteam.json`、`test_cui_redteam.py`、`coverage_matrix.json`（三者均与 `selfcheck.json` 声明一致）

## 3. 核心证据（逐项 A-1..A-9 + 条件编号）

| 项 | 实体证据 | 判定 | 条件 |
|---|---|---|---|
| **A-1 迁移映射** | `mapping.json`：`counts.total=52`（KEEP 21 / REFACTOR 27 / RETIRE 4）；`checks.map_complete=true`；`unmapped_artifacts=[]`；`unexpected_unmapped_artifacts=[]`；`result=pass`；`map` 长度 52；存在 `source="track_b/journal.py"` → `target="cui/core/journal.py"`（REFACTOR） | **成立** | HC-1, HC-2, SC-3, EC-3 |
| **A-2 legacy 测试** | `legacy_tests.json`：`legacy_test_count=14`、`expected_legacy_tests=14`、`fc26_reference.count_mismatch=false`、`legacy_test_failures=[]`；`legacy_tests_pytest.txt`：`176 passed in 3.89s` | **成立** | HC-1, SC-3, EC-3 |
| **A-3 CUI 全量** | `after_fix_pytest.txt` 末行：`208 passed, 113 subtests passed in 67.56s`；`a_closure_summary` 拆分为 194 core + 14 native；native 两份日志各 `14 passed, 3 subtests passed`，算术自洽 | **成立** | HC-1, EC-3 |
| **A-4 抗灾 FC27-A..E** | `cui_anti_disaster/summary.json`：`overall=PASS`；FC27-A/B/C/D/E 五项 `verdict=PASS`；`missing_items=[]`；分项指标均在阈值内（如 A：full p50 236.5ms≤500、single p95 1.278ms≤10；B：R²=0.9999995≥0.99、reconcile=1.0、residual=0.0714≤0.1） | **成立（B 项带 fixture-conditional 限定，见 NIT-4）** | HC-2, EC-3 |
| **A-5 红队** | `redteam.json`：`summary.total=53, pass=45, fail=0, undecidable=8`；程序化核验：45 个 PASS 全部 `red_first.status="verified"` 且 `selfcheck.ok=true`（bad PASS 列表为空）；8 个 UNDECIDABLE 全部 `evidence="not_executed"`、`red_first.status="not_run"`、`selfcheck.ok=false` | **成立** | EC-3, SC-3 |
| **A-6 import 四零** | `import_boundary.json`：`adapter_to_core=0, core_io=0, cycle=0, host_leak=0`；`core_host_token_scan.hits=[]`；`import_boundary_cli.json`：`ok=true`、`modules=60`、`details` 四个列表均空 | **成立** | EC-2, EC-3 |
| **A-7 性能门** | `cui_perf/summary.json`：p50 Δ0=`0.0926ms`≤10、Δ10=`20.2075ms`≤50、Δ100=`177.1333ms`≤300；三项 `gate_ok=true`；p95 分别 0.1051/21.4611/229.9861ms；`red_first.pairs_ok=14, pairs_total=14` | **成立** | HC-1, EC-3 |
| **A-8 proof** | `proof.json` / `summary.results.proof`：`median_size_bytes=1211.5`≤16384；`max_size_bytes=1326`≤65536；`all_verified=true`；n=24 | **成立** | HC-1, EC-3 |
| **A-9 native 单平台** | `build.json status=MEASURED`（win_amd64 cp313、rustc 1.99.1、wheel sha 记录）；`equivalence.json status=PASS`（10 函数逐字节对拍，各 1200 样本全等）；`fuzz.json status=PASS`（1200 次）；`packaging.json status=PASS`（selectors auto/1/off/require 三态）；两份 native pytest 日志均 `14 passed, 3 subtests passed` | **成立（仅单平台）** | EC-3, EC-5 |

### 3.2 U 项（只核对「是否被误写为 PASS」）

| 项 | 证据中的标签 | 判定 |
|---|---|---|
| **U-1 550k 冷建** | `cui_perf/summary.json`：`full_550k.status="[未实测]"`；`scaled_550k.status="[缩规模]"`（50k，25.8648s / 811.1MB）；`notes` 明说 20k/50k 不是 550k 门证据；抗灾 summary 亦列 `not_measured` | **未被写成 PASS；标注正确** |
| **U-2 三平台 native CI/wheel** | `a_closure_summary.three_gaps`：`UNMEASURED (win_amd64 cp313 measured only)`；`packaging.json` 仅本机 selector；A-9 仅单平台 | **未被写成 PASS；标注正确** |
| **U-3 F38 live sidecar 环** | `a_closure_summary.three_gaps`：`UNDECIDABLE (MDLT v2 method PASS on dev-31; CUI sidecar ring not wired)`；`checklist §11.2 U-3` 同；红队 `RT-U-05-live-injection` / `RT-U-14-live-out-of-band` = UNDECIDABLE；`live/summary.json` 的 `verdict=PASS` 明确 `verdict_scope="primary strict run"`，指 MDLT 方法主运行，不是 CUI sidecar 环 | **未被写成 F38 sidecar PASS；标注正确** |
| **U-4 FC22 三平台闭合** | `a_closure_summary.still_open` 列 `FC22 three-platform CI not done`；`checklist §11.2 U-4` = 未闭合 | **未被写成 PASS；标注正确** |
| U-5 Git 执行面 / U-6 550k 红队与冷 RTO 等 | `checklist §11.2` 列 UNDECIDABLE/`[未实测]`；红队 8 项 UNDECIDABLE 对应 | **标注正确** |

### 3.3 价值方向（P0/SC-1）

人类裁决文档明确 A =「确定性闭环 + 明确未实测项」，并明确「不宣称 FC22/550k/live-B 完全闭合」。实际证据包、`checklist §11.1–11.3`、`note §10.2` 与该方向一致：没有把口径外项升级为 PASS，也没有宣称全量闭合。方向一致，**不触发 SB-A**。

### 3.4 三值状态

- A-1..A-9：**已闭合**（证据确认）。
- U-1..U-6：**未闭合 / 当前不可判定**（按项标注，未沉默转为已闭合）。
- 单元、CP4/CP5、WP7–WP14、人类 V1.1：**未闭合**（`checklist §11.3`、`note §10.2`）。

## 4. 结论等级

**警示放行 / CAUTION-PASS**

| 计数 | 值 | 说明 |
|---|---:|---|
| **HARD** | **0** | 未发现「声称 PASS 但证据不成立」的假闭合；A-1..A-9 均可由实体证据复算 |
| **SOFT_BLOCK** | **0** | 未触发 SB-A（方向漂移）/ SB-B（假闭合证据）/ SB-C（批量模板化） |
| **SOFT** | **1** | live MDLT 主运行 PASS，但 `live/summary.json` 记录 attempt2 严格 `FAIL`：`turnConvergenceSentinel D_end`，产品可见、FLAKY；属 A 口径外风险，已披露，非假闭合 |
| **NIT** | **5** | 证据/文档一致性问题，见下 |

### NIT 清单

1. **`selfcheck.json` 聚合元数据不自洽**：`cases` 实际 45 条；`summary.observations=46`；`observation_types` 各 count 求和 = 48（9+30+2+4+3）。逐案 `ok=true` 与 `redteam.json` 的 45/45 自检结论不受影响，但聚合字段应修正。`[EC-3]`
2. **文档数字与证据不一致**：裁决说明 §2.2 写 Δ≤10 p50 `19.36ms`、Δ=100 `207.87ms`、迁移「51 个映射/缺 1 行」，而本次证据为 `20.2075ms`、`177.1333ms`、`52/52`；`checklist §11.2 U-1` 写 50k `26.3s / 782.3MB`，`cui_perf/summary.json` 为 `25.8648s / 811.1MB`。属历史快照与本次重跑差异，建议在最终交付文档统一到证据值。`[HC-3, SC-3]`
3. **「Rust absent」注记与 native 实测并存**：`cui_perf/summary.json` 环境探测 `rust_available=false`，测试注释写 “pure-Python fallback is the default on this host (Rust absent)”；但 `native/build.json` 记录 rustc 1.99.1 且 wheel 已构建。合理解释是 PATH 探测与构建环境不同，但注记措辞会误导，建议改为「默认 CUI_NATIVE 未启用/环境 PATH 未含 rustc」。`[EC-3]`
4. **A-7/A-8 未标注 native 模式**：perf 证据中 `optional_deps.native_is_native=false`，说明该轮走纯 Python fallback（`cui/native/__init__.py` 默认 unset/off 即 fallback）。A-7/A-8 的「性能门/proof」应显式注明测量模式为 fallback，避免被误读为 native 路径性能。`[EC-3]`
5. **A-4 headline 省略 FC27-B 限定**：`cui_anti_disaster/summary.json` 对 FC27-B 标 `[条件值] a/b are fixture-conditional, not the 9.91 engineering sample`，且明说「no extrapolation is claimed」；`checklist §11.1 A-4` 仅写「5/5 PASS」。建议在交付口径中保留「FC27-B = fixture-conditional」限定。`[EC-3, SC-3]`

> 另：`after_fix_pytest.txt` 只记录聚合 `208 passed / 113 subtests`，未在日志内展开 194 core + 14 native；该拆分来自 `a_closure_summary.json`，但已用两份 native 日志各 `14 passed` 做算术交叉核对，故不单列为 NIT，仅列入「未独立验证项」。

## 5. 未独立验证项

1. **未重跑 pytest**：日志为读取捕获输出；未重新执行测试。
2. **未重跑红队 45 PASS / 8 UNDECIDABLE**：仅解析 `redteam.json` 与 `selfcheck.json`；但已独立复算 `redteam.json`、`test_cui_redteam.py`、`coverage_matrix.json` 的 SHA256，三者与 `selfcheck.json` 声明一致。
3. **未重建 native wheel**：未执行 maturin/cargo，未复算 wheel sha256；`build/equivalence/fuzz/packaging` 的 PASS 为读取声明值。
4. **未读取抗灾分项原始 JSON 全文**：仅读 `cui_anti_disaster/summary.json`；未独立复算 `rto.json`/`sa.json`/`sparse_recovery.json`/`event_fidelity.json`/`five_timepoint_coverage.json` 的原始样本。
5. **未逐条评审 mapping 的业务语义正确性**：只核对 52/52、完整性、unmapped 为空、`track_b/journal.py` 条目存在；未逐条判断 52 个 KEEP/REFACTOR/RETIRE 决策是否语义最优。
6. **未执行 U 项**：550k 冷建、三平台 CI/wheel、F38 live sidecar 环、Git 执行面、冷 RTO 等均未执行；本审查不把它们判为 PASS。
7. **T3 基线覆盖限制**：本次读取了 `checklist §十一` 与 `note §十`，但未读 `spec.md`/`tasks.md` 全文，因此本结论是 **A 口径证据链审查**，不构成对 FC19–FC29 / CP4 / CP5 全量 checklist 的逐项终检。

## 6. 后续动作

1. **可继续**：A 确定性闭环（A-1..A-9）证据链成立，可作为 **CAUTION-PASS** 提交人类做 A 口径最终签收；**不得**据此宣称 FC19–FC29 / CP5 / 单元全量闭合。
2. **建议修正（非阻断，交付前或 V1.2 批次）**：
   - 修正 `selfcheck.json` 聚合计数（45/46/48 不一致）；
   - 统一裁决说明/checklist 中的历史数字到本次证据值；
   - 修正「Rust absent」注记，明确 `CUI_NATIVE` 默认 fallback；
   - A-7/A-8 标注「纯 Python fallback 测量」；
   - A-4 保留 FC27-B 的 fixture-conditional 限定。
3. **需人类裁定**：
   - 是否接受 A 口径外仍存在 1 个 **product-visible、FLAKY** 的 live `D_end` 回合收敛异常（`live/summary.json` anomalies）作为已知风险；
   - 是否启动 V1.2 专项：550k streaming 冷建、三平台 native CI/wheel、F38 live sidecar harness；
   - 人类 `[V]` V1.1 是否签收。A 口径通过 ≠ V1.1 全量签收。
4. **若要「零观察项 PASS」**：需先修复上述 NIT、对 live `D_end` 做归因/复跑，并重新生成对应证据；否则应维持 **警示放行**，不得改写为「通过」。

---

> 本记录为 GN-004 独立审查结论抄录；执行者未自行改写结论等级。HARD=0 不等于全量闭合；SOFT=1 / NIT=5 已如实登记。
