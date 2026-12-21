# f38 fixtures W6 · L1 叶报告（O-1 残余 4：A-CON-02 / A-PERF-02 / A-FI-02 / A-CAL-02）

> **角色**：W6 L1 叶（独立闭合；**未建下级**，无子代理 task_id 链）。
> **范围**：仅静态重评 + 证据推进；**不跑 live / 不启 dev / 不连 CDP / 不碰共享核 4096 / 桥 8770 / 23333 / 不跑 550k**。
> **写面**：`test_reports/s5_global_20261113/f38_w6/L1/**` + `modules/模块14_崔判官系统/evidence/oracle/_probes/{A-CON-02,A-PERF-02,A-FI-02,A-CAL-02}.json`；产品码 / registry / YAML / tests / `.trae/specs/**` / `public/**` / `.eureka/**` / `current-note.md` / rules / 根 AGENTS / f34 / `_freeze` / `r12_equiv3` **均未改**。
> **三值**：本叶 = **执行级完成**；**f38 / V1.1 / CP5 未闭合**；不代 GN-004、不代人类 `[V]`。

---

## 〇、四锚与输入已读（如实）

- **四锚已读（原文）**：`spec.md`（1–672 行）/ `topology.md`（1–1200 行）/ `tasks.md`（1–700 行）/ `checklist.md`（1–703 行），路径 `D:\eureka_agent\.trae\specs\f38-cui-panguan-system\`；时间 2026-11-12T19:45Z–19:56Z。
- **W5 组契约与组账**：`test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md`（fixture/probe 证据契约、F40 墙参数）+ `GROUP_LEDGER.md §三/§四`（残余 56，O-1 4 条归属）。
- **本批组契约**：`test_reports/s5_global_20261113/f38_w6/GROUP_CONTRACT.md`（写面/判定/硬约束）。
- **历史核对输入（只读）**：`test_reports/f38/fixtures_static_20261110/REPORT.md`（§三 O-1 缺口表；A-CON-02=human、A-PERF-02=human、A-FI-02=impl、A-CAL-02=live/human）；`ledger/w2d3_oracle_wiring.md` 相关段；W5 L1 `leaf_report.md`/`gen_l1.py`（仅作方法对照，**未复制其数值**）。
- **实现只读核对**：`cui/{api,constants,errors}.py`、`cui/core/{runtime,journal,coverage}.py`、`cui/adapters/fs/storage.py`、`cui_validation.py`、`cui_sigma.py`、`scenarios/{a_contract,a_performance,a_fault,a_calibration_crossdomain}.yaml`、`scenarios/oracles/registry.py`、`tests/test_cui_anti_disaster.py`。

---

## 一、结论速览

| case / assertion | 结果 | 三值 | 必需 clause（YAML oracle） | 实测关键值 | 缺失（不可测）clause |
|---|---|---|---|---|---|
| **A-CON-02 / A-CON-02-a3** | **probe** | `undecidable` | `ref(seq)==ref(seq)` ∧ `capability.use2.error_class=='CUI-E-4xx'` ∧ `healthz.version=='1.0.0'` | ref 3 次逐字相等；second use=`CUI-E-401`；healthz 3 面均无 `version`/`v`；`status['v']=cui.core/1.0.0` | `healthz.version=='1.0.0'` |
| **A-PERF-02 / A-PERF-02-a2** | **probe** | `undecidable` | `RTO-SINGLE<=10` ∧ `RTO-FULL<=500` ∧ `K550-TIME<=600` ∧ `K550-MEM<=150` ∧ `max(rss)<=1024MB` | RTO-SINGLE p95=**1.077ms**（n=24，bytes verified）；RTO-FULL p50=**254.616ms**（n=20，Δ=100） | `K550-TIME<=600` / `K550-MEM<=150` / `max(rss)<=1024MB`（550k 未授权） |
| **A-FI-02 / A-FI-02-a2** | **probe** | `undecidable` | `tear_marked_undecidable` ∧ `watcher_coverage!=complete` ∧ `disk_full_code=='CUI-E-208'` | tear=`CUI-E-306`、`truncated_bytes=4`、journal 2314→2318→2314；watcher_loss=`partial`（complete 正控=`complete`）；`CUI-E-208` 仅定义、raise sites=**0**、ENOSPC 提及=**0** | `tear_marked_undecidable`（无可读标记面）/ `disk_full_code=='CUI-E-208'`（真实 ENOSPC 未授权且无抛掷路径） |
| **A-CAL-02 / A-CAL-02-a2** | **probe** | `undecidable` | `cells==35` ∧ `metrics_per_cell==13` ∧ `n_total==21000` ∧ `XD-ECE<=0.06` ∧ `XD-ECE-TRANS<=0.035` ∧ `de_corrected_false_escalation<=0.05` | `cui_validation` 34 个公共名、grid/cross/held 类=0；`xd_ece` 证据目录不存在、跨域产物=0；DE 校正实测 corrected=**0.0126**（uncorrected=0.1306，DE=5，n=1000，n_sim=20000） | `cells==35` / `metrics_per_cell==13` / `n_total==21000` / `XD-ECE<=0.06` / `XD-ECE-TRANS<=0.035`（无 35×13 raw runs） |

> **新增 fixture 数 = 0**。四条均存在**至少一个必需 clause 在本批约束下不可真实测量**，按组契约只更新真实 probe；**未把 probe 写成 fixture**、未用合成数据、未读旧 evidence 抄值。
> 注册表复算：`fixture-ready` 仍 **28/84**（4 条 probe 不抬高 ready）；4 条 runtime verdict 均 `UNDECIDABLE(external_not_wired:missing_fixture)`。

---

## 二、逐 case 证据与判据

### 2.1 A-CON-02（probe）

- 证据：`modules/模块14_崔判官系统/evidence/oracle/_probes/A-CON-02.json`（`generated_at=2026-11-12T19:58:50Z`）。
- 真实调用：`cui.api.create_runtime(backend="memory")` → `CuiRuntime.checkpoint` → `checkpoint_ref()`×3 → `issue_capability` → `verify_capability`×2 → `healthz()` / `status()` / `ControlServer.healthz()` / `NullTelemetry.healthz()`。
- 判据拆分（`evidence.clause_status`）：
  - `ref(seq)==ref(seq)` = **measured_true**（3 次 `root`/`seq`/`manifest_oid`/`coverage` 逐字一致；`seq=1`）。
  - `capability.use2.error_class=='CUI-E-4xx'` = **measured_true**（first `valid=True`；second `code=CUI-E-401`、`reason=already_used`）。
  - `healthz.version=='1.0.0'` = **unmeasurable**：runtime / control / NullTelemetry 三个 healthz 面均无 `version`/`v`（`runtime.healthz` 键 = `last_root/last_seq/read_only/reason/revert_enabled/state`）；生产代码 `def healthz` = 4 处（api/ports/telemetry/runtime）；`status['v']=cui.core/1.0.0`、`ControlServer.control_version()=cui.control/1.1.0`。
- **未闭合**：`healthz.version` 是 scenario oracle 对实现的字段要求，实现未暴露该字段（spec/impl 漂移，W5 已判 human/impl），本叶不改产品码、不臆造字段。

### 2.2 A-PERF-02（probe）

- 证据：`.../evidence/oracle/_probes/A-PERF-02.json`。
- 真实调用：`tests/test_cui_anti_disaster.py::AntiDisasterTests.test_a_rto`（`EVIDENCE_DIR` 重定向到系统 temp，`finally` 删临时目录；真实 `cui.api.create_runtime` / `RootTree.get` / `WorkspaceRuntime.rollback`）。
- 判据拆分：
  - `RTO-SINGLE<=10` = **measured_true**：p95=**1.0766ms**（n=24；`md5_or_bytes_verified=True`；阈值 10ms）。
  - `RTO-FULL<=500` = **measured_true**：p50=**254.6155ms**（n=20；Δ=100；阈值 500ms）。
  - `K550-TIME<=600` / `K550-MEM<=150` / `max(rss)<=1024MB` = **unmeasurable**：本批硬约束禁跑 550k；门限常量存在（`GATE_550K_SECONDS=600` / `GATE_550K_MERGE_MB=150` / `GATE_550K_RSS_MB=1024`），但无 550k 采样（`k550_runs=0`）；`cui/api.py` 保持 `rto_ms=null`（FC27 诚实口径）。
- 器械自检：本进程 RSS（psapi）before/after = 30.816/36.238 MB；F40 `child_rss_mb_max=44.754MB`（<1024MB）。
- **未闭合**：550k 三子句仍 `[未实测]`，需人类逐轮授权（>5min 规则）+ 分片。

### 2.3 A-FI-02（probe）

- 证据：`.../evidence/oracle/_probes/A-FI-02.json`。
- 真实调用：`create_runtime(backend="fs")` → `ingest(fs.changed)` → `checkpoint` → close → 向 `journal.log` 追加 4 个坏字节 → 重新 `create_runtime` → 读 `journal.recovery` / `healthz()` / `status()`；`classify_coverage` 三组（watcher loss / missing_settle / complete 正控）。
- 判据拆分：
  - `tear_marked_undecidable` = **unmeasurable**：事故真实发生且被检出（`torn=True`，`code=CUI-E-306`，`valid_offset=2314`，`truncated_bytes=4`，journal 2314→2318→截回 2314，records=4，last_seq=4），但实现**没有**“标记 undecidable”的可读字段：`status.last_coverage=complete`、`healthz.state=ready`、`healthz.reason=[]`；无标记面可判 true/false（不是产品红）。
  - `watcher_coverage!=complete` = **measured_true**：watcher-loss 窗口 `partial`，`missing_settle=True` 亦 `partial`；complete 正控 = `complete`（证明不是恒为 partial）。
  - `disk_full_code=='CUI-E-208'` = **unmeasurable**：`CUI-E-208` 仅在 `cui/errors.py` / `cui_contract.py` 定义；全模块 `raise_sites=0`、`ENOSPC` 提及=0。真实盘满不可在本批制造（禁破坏性/无授权），**不以注入式伪造 ENOSPC 冒充产品红**。
- **未闭合**：需模块14 实现面接真实 ENOSPC→`CUI-E-208` 并补“tear 标记”字段；本叶不改产品码。

### 2.4 A-CAL-02（probe）

- 证据：`.../evidence/oracle/_probes/A-CAL-02.json`。
- 真实调用：`import cui_validation`（34 公共名清点 + `calibration_error` 签名）、`import cui_sigma`（DE 函数清点）、`cui_sigma.de_false_escalation_rate(DE=5.0)`（真实模拟，seed=20261103，n_sim=20000）；文件系统只读核对 `evidence/cui/verify/xd_ece` 与跨域产物；全模块 token 扫描（`XD-ECE`/`xd_ece`/`metrics_per_cell`/`held_out`/`cross_domain` 均 0）。
- 判据拆分：
  - `cells==35` / `metrics_per_cell==13` / `n_total==21000` / `XD-ECE<=0.06` / `XD-ECE-TRANS<=0.035` = **unmeasurable**：无 35×13 grid harness、无 raw runs、无 `xd_ece` 证据目录；`cui_validation` 只有单样本 `calibration_error(probabilities, labels, n_bins=10)`。
  - `de_corrected_false_escalation<=0.05` = **measured_true**：`corrected=0.0126`（`uncorrected=0.1306`，DE=5，n=1000，n_sim=20000，seed=20261103）——**注意**：这是 `cui_sigma` 默认参数下的方法级实测，不是 35×13 跨域上下文；已在 `clause_status.value.note` 标明。
- **未闭合**：35 格 × 13 指标 × 21000 raw runs 属校准数据源 owner（live/human）；不得用合成网格冒充。

---

## 三、F40 执行 / 墙 / 资源（实测）

- **唯一入口**：`python test_reports/_harness/test_entry_adapter.py`；脚本 = 本叶 `gen_l1.py`，逐 case 单发（`--parallel 1`）。
- **run**：`test_reports/s5_global_20261113/f38_w6/L1/f40_20261112T195850Z/`（`run_id=20261112T195850Z_23592`）。
- **结果**：**4/4 PASS（=执行完成，非产品 PASS）**；`counts = {PASS:4, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`；`exit_code=0`。
- **wall**：case=120s / whole=300s（`--approved-overrun --approval-ref s5g-f38-W6-L1-20261113`）/ step=30s / stall=30s；实测 case wall：A-CON-02 **0.535s** / A-PERF-02 **7.364s** / A-FI-02 **1.068s** / A-CAL-02 **0.543s**；`wall_actual_total=9.551s`。
- **资源**：preflight `avail=9471.6MB`（≥6144MB）；各 case `avail_mb_min` 9420.6–9469.7MB；adapter RSS max 27.21MB；child RSS max 44.75MB（≤1024MB）；`orphans=[]`；`no_window=true`。
- **代码级墙**：`gen_l1.py` 内建 `time.monotonic` deadline（110s）+ 单步 `_check_deadline` + `finally` 清理全部 temp；无固定等待/无界循环。

---

## 四、器械自检与红先证

- **器械自检**：四条 probe `selfcheck.observation_occurred=true`，witness 含真实函数名与实测计数（A-CON-02 `ref_calls=3` / `capability_verifies=2` / healthz 面=3；A-PERF-02 `rto_single_n=24` / `rto_full_n=20`；A-FI-02 `tear_observed=1` / `watcher_partial_observed=1`；A-CAL-02 `de_runs=1`、`grid_like=0`）。
- **红先证**：本叶**未产出 fixture**，故无 fixture `red_first` 两跑；probe 不适用 `red_first`（`red/green.passed=null`，不改 registry verdict）。正向观测已由上述真实调用与计数证明；**未把 probe 写成 PASS**。
- **D-T 类自查**：无按名 kill、无 PIPE、无共享核/桥、无 dev/CDP；首次运行 RSS 采集器返回 `-1.0`（器械缺陷 D-T2），已修复（psapi `argtypes/restype`）后**正式轮复跑**，旧轮目录保留可回溯（`f40_20261112T195625Z`）。

---

## 五、未闭合项 / BLOCKED

| # | 项 | 归属 | 说明 |
|---|---|---|---|
| 1 | A-CON-02 `healthz.version=='1.0.0'` | f38 owner（口径）+ 模块14 实现 | 三个 healthz 面均无 version；需口径裁决（补字段 or 改 oracle） |
| 2 | A-PERF-02 550k 三子句 | human（逐轮授权） | 不跑 550k 即 `UNDECIDABLE`；门限常量已在，缺采样 |
| 3 | A-FI-02 真实 ENOSPC→`CUI-E-208` + tear 标记 | 模块14 实现 | 0 raise sites；无 undecidable 标记面；不得伪造产品红 |
| 4 | A-CAL-02 35×13 / 21000 raw runs | live/校准数据 owner + human | 无 harness/raw runs；DE 方法级已实测但不等于跨域格 |
| 5 | `RT-H0-04` | 不属本叶 | 未触碰、未改判 |
| 6 | 550k / RTO-SA 全量 | 人类授权 | 本批未跑 |

- **BLOCKED**：本叶**无**（4/4 执行完成）；产品侧 4/4 = `UNDECIDABLE`（必需 clause 不可测），**不是 BLOCKED**。
- **不宣称**：不宣称 O-1/O-2/O-3 全 PASS；不宣称 f38 / V1.1 / FC / CP5 闭合；不代 GN-004、不代人类 `[V]`；不改 `RT-H0-04`。

---

## 六、复跑方式

```powershell
python D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
  --script D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L1\gen_l1.py --script-arg --case --script-arg A-CON-02 `
  --script D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L1\gen_l1.py --script-arg --case --script-arg A-PERF-02 `
  --script D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L1\gen_l1.py --script-arg --case --script-arg A-FI-02 `
  --script D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L1\gen_l1.py --script-arg --case --script-arg A-CAL-02 `
  --case-id A-CON-02 --case-id A-PERF-02 --case-id A-FI-02 --case-id A-CAL-02 `
  --cwd D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L1 `
  --evidence-dir <new-run-dir> `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref s5g-f38-W6-L1-20261113 `
  --rss-limit-mb 1024 --avail-floor-mb 6144 --no-window --parallel 1
```

> 复跑会覆盖 `_probes/*.json`（同一证据契约），不新增 fixture、不改变 registry verdict。
