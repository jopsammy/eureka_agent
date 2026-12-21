# W2-D6 · f38 external oracle 可执行 fixture 扩展叶（第三批）

> **叶身份**：W2-D6（F38-FIXTURE3 扩展叶；W2-D5 的下一跳）。
> **性质**：**执行级 fixture 构建 + 真实求值**（纯静态，不启 dev、不跑 live）。全部正式执行经 F40 唯一入口；不改 `public/**` / `current-note.md` / `DECISION_SHEET.md` / rules / 根 `AGENTS.md`；不重启共享核 4096 / 桥 8770；不碰 23333；不按名杀。
> **权威输入**：`ledger/w2d_full_scope_brief.md`、`ledger/w2d2_oracle_brief.md`、`ledger/w2d3_oracle_wiring.md`、`ledger/w2d4_oracle_fixture.md`、`ledger/w2d5_oracle_fixture2.md`；f38 四锚 + `note.md`；`scenarios/**` + `modules/模块14_崔判官系统/**`（只读实现）。
> **四锚已读（如实记录）**：`spec.md` 全文；`note.md` 全文；`topology.md` / `tasks.md` / `checklist.md` 的 W2-D / W2-D2 / W2-D3 / W2-D4 / W2-D5 现行活性段原文（2026-11-08 本叶作业前）；另读 W2-D3/W2-D4/W2-D5 ledger 与 `scenarios/**` 代表 YAML。**旧阶段段未逐行重读**（本叶只改 append 区段，不触碰旧结论）。
> **三值**：**f38 / V1.1 / CP5 仍未闭合**。本文件只登记 fixture 执行结果，**不宣称任何 FC/CP5/V1.1 闭合**，不代 GN-004、不代人类 `[V]`。

---

## 〇、结论速览

| 项 | W2-D5（上一叶） | W2-D6（本叶） |
|---|---|---|
| 结构接线（registry） | 84 / 84 | **84 / 84**（不变） |
| 可执行 oracle callable | 20 | **26**（+6） |
| fixture-ready（registry 可读证据） | 19 | **25**（+6） |
| registry 全 84 verdict | PASS 18 / FAIL 1 / UNDECIDABLE 65 / BLOCKED 0 | **PASS 24 / FAIL 1 / UNDECIDABLE 59 / BLOCKED 0** |
| O-1 fixture-ready | 13 / 19 | **14 / 19** |
| O-2 fixture-ready | 6 / 29 | **11 / 29** |
| O-2b fixture-ready | 0 / 6 | **0 / 6** |
| F40 case 状态 | 15/15 PASS（执行完成） | **9/9 PASS（执行完成）** |
| 设计分叉 | 未触发 | **未触发**（无 V1.1 入口/公共契约/架构变更） |

> **口径**：F40 `PASS` = 执行完成（verdict 已记录），不是产品 PASS；产品 verdict 见 `evidence/oracle/**` 与 `verify_report.json`。

---

## 一、本叶做了什么

### 1.1 代码扩展（写面 = `modules/模块14_崔判官系统/**`）

在 `oracles/executable.py` 新增 **6 个真实 oracle callable**，全部直接 import 真实实现（`cui.api` / `cui_validation` / `cui_host` / `cui.core.policy` / `cui_contract` / `track_b.cas` / `track_b.djct`），不做任何 `passed:true` 硬编码；`red` 为故意反事实（必须 False），`green` 为真实正向断言。

未修改 `scenarios/oracles/registry.py` / `runner.py` / YAML（不在本叶写面；现有 dispatcher 已足以消费证据）。

### 1.2 真实性纪律

- **真实数据 / 真实断言**：临时 FS 真写读、真实 `WorkspaceRuntime` ingest/checkpoint/闭环恢复、真实 `DiskCAS`/`DJCT`、真实 `cui_validation` 数值、真实 `cui_host`/`policy` 判定。
- **四值纪律**：可测 clause 全真 → PASS；任一可测 clause 假 → FAIL；必需 clause 不可测 → UNDECIDABLE（写 `_probes/`，伪装成 fixture 一律禁止）。
- **无可见窗**：本批 oracle 全为纯进程内（无 `mklink`/无 git/无网络）；F40 `--no-window`。
- **清理**：所有临时目录 `finally` 清理。
- **未伪造**：未新增任何 UNDECIDABLE fixture；`RT-H0-04` 仍为真实 FAIL（corr 未报告），本叶未改判。

---

## 二、逐案 fixture（6 新增，全部 PASS）

> 证据路径 = `modules/模块14_崔判官系统/evidence/oracle/<case>/<assertion>.json`。所有 `red.passed=false`、`green.passed=true`。

| # | case / assertion | 真实实现 | GREEN（真实断言） | RED（反事实，必 False） | 实测 |
|---:|---|---|---|---|---|
| 1 | A-FI-01 / a2 | `cui.api.create_runtime`（fs）+ journal/ROOT/checkpoints/FS-CAS 崩溃点 | 4 崩溃点（journal/blob/ROOT/checkpoint）恢复 seq == 最后已验证 checkpoint；published 未被重写；未 checkpoint 的 late 写不被猜回；journal torn tail 截断；ROOT 回退 `.prev` 32B；checkpoint 坏尾回退 seq1 | 任一 seq 漂移 / published 重写 / late 被 replay | `seq_ok=True, rewritten=0, late_replayed=0, journal_torn=True, truncated=4B, root_fallback=32B, checkpoint_fallback=seq1` |
| 2 | RT-H2-01 / a2 | `cui_validation`（recode/auroc/null_gate/permutation_null_auroc） | recode 被拒；pi-shuffle 生成器被 null 门拒；no-signal AUROC 落在 [0.45,0.55] | recode 被接受 / pi-shuffle 不被拒 / no-signal 偏离 chance | `recode_rejected=True, pi_rejected=True (margin=0), no_signal_auroc=0.4976` |
| 3 | RT-H2-04 / a2 | `cui_validation.calibration_error` + 真实 AP/prevalence 计算 | ECE 固定分箱且多分箱（5/80）均有限；AP 与 prevalence/random baseline 同时报告；AP≥prevalence | ECE 非有限 / AP 低于随机基线 | `ECE5=0.025, ECE80=0.205, AP=0.9613, prevalence=0.515` |
| 4 | RT-NEW-03 / a2 | `track_b.cas.DiskCAS` + `track_b.djct.DJCT.coverage_of` | 撕裂对象按哈希检出 `CUI-E-203`；watcher loss/gap → coverage ∈ {partial,undecidable}；`false_complete==0`；正常窗口仍 complete | 撕裂未检出 / 任一无损窗口被判 complete | `tear_code=CUI-E-203, cov(missing)=undecidable, cov(gap)=partial, cov(full)=complete, false_complete=0` |
| 5 | RT-NEW-04 / a2 | `cui_host.self_report_participation_count` + `cui.core.policy` + `cui_contract.mandatory_checkpoints` | 自报参与=0；θ∈{0,NaN,±inf} 全拒；超界 density 被钳位；mandatory ⊇ baseline（I-G7） | 自报参与>0 / 非法 θ 被接受 / 强制点被减 | `participation=0, rejected=[T,T,T,T], clamp_log=1, mandatory_superset=True` |
| 6 | RT-NEW-05 / a4 | `cui.api.LocalFs.normalize` + `WorkspaceRuntime.rollback` | traversal/ADS/UNC 全拒；只回滚 victim；victim MD5 复原；neighbor MD5 不变；`applied==[victim]` | 任一逃逸被接受 / neighbor 被改 | `codes={CUI-E-102,CUI-E-105,CUI-E-101}, applied=['victim.txt'], neighbor_unchanged=True` |

### 2.1 RED / GREEN 汇总

- **6/6** 案：`red.passed=false` 且 `green.passed=true` → `pair_ok=true`（PASS）。
- 未使用「已红先证」四字代替证据；每案 `red/green/detail/selfcheck` 原样落盘。
- A-FI-01 的 `red` 是真实反事实聚合（`seq` 漂移 / published 重写 / late replay 任一为真），非恒真。

---

## 三、registry 全 84 求值（`verify_fixture_report.py`）

```
registry_validate: ok=true, total=84, O-1=19/O-2=29/O-2b=6/O-3=30
structural_wired: 84
fixture_ready: 25
product_verdicts: { pass: 24, fail: 1, undecidable: 59 }
probes: { A-CON-02: undecidable / oracle_spec_drift:healthz.version_absent_from_frozen_06_B7 }
```

- **PASS 24** = **O-1 14**（既有 13 + 新增 A-FI-01）+ **O-2 10**（既有 5 + 新增 RT-H2-01/04、RT-NEW-03/04/05）。
- **FAIL 1** = RT-H0-04（`corr(q,p_true)` 未报告，真实缺口，本叶未改）。
- **UNDECIDABLE 59** = O-1 5（A-CON-02 probe + A-PERF-01/02 + A-FI-02 + A-CAL-02）+ O-2 18 + O-2b 6 + O-3 30。
- **BLOCKED 0**（本批无资源/审批阻断）。

### 3.1 fixture-ready 分相

| phase | fixture-ready | 总计 |
|---|---|---|
| O-1 | 14 | 19 |
| O-2 | 11 | 29 |
| O-2b | 0 | 6 |
| O-3 | 0 | 30 |
| **合计** | **25** | **84** |

---

## 四、F40 证据路径

- **适配器 run**：`test_reports/f38/w2d6_fixture3_20261108_a/`
  - `summary.json`：**9/9 PASS**，`wall_actual_total=9.167s`，`avail≈12544.9MB`，`parallel=1`，`case=120s / whole=300s（approved-overrun, approval-ref=f38-W2D6-fixture3-20261108）/ step=30s / stall=30s`，`no_window=true`，`rss_limit=1024MB`，`degraded_by_resource=false`。
  - `<case>/`：每案 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`（`orphans=[]`）。
  - `verify_report.json`：84 行逐条 verdict + 产品计数。
- **registry 证据（fixture）**：`modules/模块14_崔判官系统/evidence/oracle/<case>/<assertion>.json`（25 个）。
- **非 fixture probe**：`evidence/oracle/_probes/A-CON-02.json`。

---

## 五、残余（未闭合 / 不可判定，不得写 PASS）

> 本表逐条登记**本叶只读核对后判定「当前不可静态构造/不可测」**的原因；未执行任何伪造 fixture。四值口径：必需 clause 不可测 → `UNDECIDABLE`，不得降成 PASS/FAIL。

### 5.1 O-1 余 5

| case | 状态 | 原因（实测定性） |
|---|---|---|
| A-CON-02 | UNDECIDABLE | 可测 clause（ref 幂等 / capability 单次）均真；`healthz.version` 不在冻结 `06 §B.7` 字段集 ⇒ scenario v1 与冻结规格漂移；probe 已存在。**未改 scenario/契约。** |
| A-PERF-01 | UNDECIDABLE | O(Δ) 2k/70k FLAT 需受控 benchmark 窗口 + 真实 p50；10/50/300ms 为唯一门（D-08）。静态叶不跑长 bench。 |
| A-PERF-02 | UNDECIDABLE | RTO/550k；550k 未授权/超 5min；RTO/SA `[未实测]`（`rto_ms=null`）。 |
| A-FI-02 | UNDECIDABLE | `disk_full` 必需 clause 要求 `CUI-E-208`；该错误码在 `cui/errors.py` 定义但**无任何代码路径抛出**（grep 证实）⇒ 必需 clause 不可测。tear/watcher 子句可测，但整体不得降级。 |
| A-CAL-02 | UNDECIDABLE | 35 格 × 13 指标 raw runs；禁止合成数据冒充产品校准。 |

### 5.2 O-2 余 18

| 组 | case | 状态 | 原因 |
|---|---|---|---|
| H1 | RT-H1-01/02/04 | UNDECIDABLE | 无 `tau_a` / `pi` / causal-identifiability 实现钩子；区间/bounds 无法由真实函数产出。 |
| H1 | RT-H1-03 | UNDECIDABLE | `fit_RD` 有 `b` 估计，但无 `b provisional/undecidable` 标记面；`exact_kept_b` 不可机判。 |
| H1 | RT-H1-05 | UNDECIDABLE | `T*` 仅文档层「条件值」标签；无 hard-gate 扫描器/运行期标签；label-only，无机器产物。 |
| H2 | RT-H2-02 | UNDECIDABLE | 无 constant-policy 控制 / two-sided FPR-FNR / cost-weighted 实现面。 |
| H2 | RT-H2-03 | UNDECIDABLE | 无固定 rho 网格 + discrimination 报告面。 |
| H2 | RT-H2-05 | UNDECIDABLE | `primary=regret`/`flip_only_diagnostic` 为标签策略；无机器产物。 |
| H2 | RT-H2-07/08/10 | UNDECIDABLE | `mechanism_demo`/`logic_simulation`/`bench_not_verifiable` 为 label-only；无对应产物（在 04 测试定义里自证 = 循环，禁止）。 |
| H2 | RT-H2-09 | UNDECIDABLE | 无 order/reference-checkpoint/median·p95 报告面。 |
| H3 | RT-H3-01/02 | UNDECIDABLE | I/O 预算分离 / median·p95·cross-sample-c·heavy budget 未实现为可查询面。 |
| H3 | RT-H3-03 | UNDECIDABLE | `b` 的 `provisional/residual` 标签面不存在。 |
| H3 | RT-H3-04 | UNDECIDABLE | 无 detector `k/ARL0` 实现。 |
| NEW | RT-NEW-01/02 | UNDECIDABLE | 无 `audit.post ESCALATE` / `drift soft_downweight` 实现（grep 证实）。 |

### 5.3 O-2b 余 6

| case | 状态 | 原因 |
|---|---|---|
| RT-U-15 | UNDECIDABLE | 恶意 git hooks/filters/aliases/fsmonitor 需受控 git 子进程 + 恶意 repo 窗口；既有红队将其明确标 `not_executed`；适配器硬化（`core.hooksPath`/`fsmonitor=false`/`--no-filters`）存在但未在受控窗口执行。 |
| RT-U-16 | UNDECIDABLE | `subtree_count/bytes`、`owner_hint`、`fencing_token` 伪造面未实现为声明的 `err_230_or_2xx` 机判；无可测入口。 |
| RT-U-17 | UNDECIDABLE | true-O(1) S=256 / 550k 平坦性；550k 未授权（>5min）。 |
| RT-U-18 | UNDECIDABLE | 550k 单目录内存；未授权。 |
| RT-U-19 | UNDECIDABLE | 可测：false_recovery=0 / neighbor 不变 / 显式错误；但实现抛 `CUI-E-202`（cas_miss，2xx），clause 要求 `err_9xx` ⇒ **spec/impl 错误码类别漂移**，不得自行改判；建议 owner 统一错误码口径。 |
| RT-U-20 | UNDECIDABLE | `measured_rto` 未测（`rto_ms=null`）；`sa_recomputed` / self-report 不参与可测，但必需 clause 缺失。 |

### 5.4 O-3 30

- 一律 `live_injection_executor_not_wired`；本叶不跑 live、不以 UI 点选/端口可达替代。

### 5.5 RT-H0-04

- **仍为真实 FAIL**：`LIB-LEAK=0`、`recode_rejected=True`，但 `corr(q,p_true)` 未被报告（`02 §V4.10` 要求）；非器械假红，本叶未改判。

### 5.6 设计分叉判定

- **未触发**：本叶未改 V1.1 入口判据、未动 `public/**`、未改任何契约/规则/根 AGENTS、未改 scenario/registry。
- **两处 spec/impl 漂移**（A-CON-02 `healthz.version`；RT-U-19 期望 9xx 实为 202）按四值纪律记 `UNDECIDABLE` 并在此登记；两者均不要求本叶改 V1.1 入口或公共契约，故**不另立二次裁决草案**；建议后续由 f38 owner 以变更档统一口径（不改冻结契约语义）。

---

## 六、下一步（仍不宣称闭合）

1. A-FI-02：若 `disk_full` 路径接线（真实 ENOSPC → `CUI-E-208`），可补 tear/watcher/disk-full 三子句；未接线前保持 UNDECIDABLE。
2. A-PERF-01：在受控 benchmark 窗口（2k/70k，单轮 ≤120s）补 O(Δ) p50；A-PERF-02/550k 需人类逐轮授权。
3. A-CAL-02：需真实 35 格 × 13 指标 raw runs；禁用合成数据。
4. O-2 label-only 组：先由产品文档落地可机读标签/报告面，再接 oracle；否则保持 UNDECIDABLE（不得以 04 测试定义自证）。
5. O-2b U-19：先裁错误码类别（2xx vs 9xx），再决定 test clause 或实现；U-15 需受控 git 恶意 repo 窗口。
6. 所有正式执行继续经 F40（`test_reports/_harness/test_entry_adapter.py`）。

---

## 七、三值

| 项 | 三值 |
|---|---|
| 本叶（W2-D6 fixture 扩展与执行） | **已完成（执行级）**；≠ 产品闭合 |
| **f38** | **未闭合** |
| **V1.1** | **未闭合 / 待人类裁决** |
| **CP5** | **未闭合** |
| FC19–FC29 | 未闭合 |
| RTO/SA/550k | 未实测 / 未授权 |

> **不宣称**：不宣称 O-1/O-2/O-3 全通过、不宣称 f38/V1.1/FC/CP5 闭合、不代 GN-004、不代人类 `[V]`。F40 的 9/9 PASS 是**执行完成**，不是产品 PASS。

---

## 八、wall / 资源

- 正式 F40 轮：`summary.json` 实测 `wall_actual_total=9.167s`（≤5min）；`case=120s`、`whole=300s`（approved-overrun）、`step=30s`、`stall=30s`、`parallel=1`、`avail≈12544.9MB`（≥6144MB）、`rss_limit=1024MB`、`no_window=true`、`degraded_by_resource=false`；逐案 `orphans=[]`。
- 未起 dev/live；未启动 550k；未触碰共享核/桥；`finally` 清理临时目录。
- 落款：W2-D6 · 开工/正式执行 `2026-11-08T02:51:11Z–02:51:20Z`；wall ≈9.167s。
