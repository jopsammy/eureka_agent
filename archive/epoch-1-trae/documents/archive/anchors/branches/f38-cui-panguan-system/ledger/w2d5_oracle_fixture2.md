# W2-D5 · f38 external oracle 可执行 fixture 扩展叶（O-1/O-2 第二批）

> **叶身份**：W2-D5（F38-FIXTURE2 扩展叶；W2-D4 的下一跳）。
> **性质**：**执行级 fixture 构建 + 真实求值**（纯静态，不启 dev、不跑 live）。全部正式执行经 F40 唯一入口；不改 `public/**` / `current-note.md` / `DECISION_SHEET.md` / rules / 根 `AGENTS.md`；不重启共享核 4096 / 桥 8770；不碰 23333；不按名杀。
> **权威输入**：`ledger/w2d_full_scope_brief.md`、`ledger/w2d2_oracle_brief.md`、`ledger/w2d3_oracle_wiring.md`、`ledger/w2d4_oracle_fixture.md`；`s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2,volume_04_alignment}.md`。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 原文 + 同族 `note.md`（2026-11-08 本叶作业前逐份原文，非摘要）；另读 W2-D / W2-D2 / W2-D3 / W2-D4 / S-D1 / DECISION_ALIGNMENT / S5_REPLAN_v2 / volume_04。
> **三值**：**f38 / V1.1 / CP5 仍未闭合**。本文件只登记 fixture 执行结果，**不宣称任何 FC/CP5/V1.1 闭合**，不代 GN-004、不代人类 `[V]`。

---

## 〇、结论速览

| 项 | 上一叶（W2-D4） | 本叶（W2-D5） |
|---|---|---|
| 结构接线（registry） | 84 / 84 | **84 / 84**（不变） |
| 可执行 oracle callable | 8 | **20**（+12） |
| fixture-ready（registry 可读证据） | 7 | **19**（+12） |
| registry 全 84 verdict | PASS 6 / FAIL 1 / UNDECIDABLE 77 | **PASS 18 / FAIL 1 / UNDECIDABLE 65 / BLOCKED 0** |
| O-1 fixture-ready | 4 / 19 | **13 / 19** |
| O-2 fixture-ready | 3 / 29 | **6 / 29** |
| F40 case 状态 | 11/11 PASS（执行完成） | **15/15 PASS（执行完成）** |
| 设计分叉 | 未触发 | **未触发** |

> **口径**：F40 `PASS` = 执行完成（verdict 已记录），不是产品 PASS；产品 verdict 见 `evidence/oracle/**` 与 `verify_report.json`。

---

## 一、本叶做了什么

### 1.1 代码扩展（写面 = `modules/模块14_崔判官系统/**`）

在 `oracles/executable.py` 新增 **12 个真实 oracle callable**，全部直接 import 真实实现（`cui.api` / `cui_contract` / `cui_host` / `cui_sigma` / `cui_validation` / `cui.core.retention` / `cui.hash` / `scenarios/runner.py`），不做任何 `passed:true` 硬编码；`red` 为故意反事实（必须 False），`green` 为真实正向断言。

未修改 `scenarios/oracles/registry.py` / `runner.py` / YAML（不在本叶写面；现有 dispatcher 已足以消费证据）。

### 1.2 真实性纪律

- **真实数据 / 真实断言**：临时 FS 真写读、真实 `WorkspaceRuntime` ingest/checkpoint/rollback、真实 `WriteLock` 跨实例、真实 junction（`mklink /J`）、真实 `LocalFs.normalize`、真实 `cui_sigma` 数值、真实 `cui_host.safety_verdict`。
- **四值纪律**：可测 clause 全真 → PASS；任一可测 clause 假 → FAIL；必需 clause 不可测 → UNDECIDABLE（写入 `_probes/`，伪装成 fixture 一律禁止）。
- **无可见窗**：唯一子进程 `mklink` 使用 `creationflags=0x08000000`；其余为纯进程内。
- **清理**：所有临时目录 `finally` 清理；`junction` 先 `rmdir` 再删父目录。

---

## 二、逐案 fixture（12 新增，全部 PASS）

> 证据路径 = `modules/模块14_崔判官系统/evidence/oracle/<case>/<assertion>.json`。所有 `red.passed=false`、`green.passed=true`。

| # | case / assertion | 真实实现 | GREEN（真实断言） | RED（反事实，必 False） | 实测 |
|---:|---|---|---|---|---|
| 1 | A-PROP-01 / a2 | `cui_host.safety_verdict` + `normalize_cap` | 36 对 risk 单调对 + abstain/normalize 失败全落 `PROTECT` | 单调逆 / abstain 非 PROTECT / 高风险 ALLOW | `pairs=36, monotone=0, abstain=0` |
| 2 | A-PROP-03 / a2 | `p_lower/p_upper` + `RetentionScheduler.compute_keep_set` + `sa_percent` | 三值序 0 违例；时间推进 keep-set 真收缩且子集；SA 单调 | 三值逆 / keep 不子集 / SA 逆 | `keep 30→23, subset=True, shrunk=True` |
| 3 | A-INT-01 / a3 | `create_runtime(fs)` ingest/checkpoint/rollback | 只回滚 target；target MD5 复原；neighbor MD5 不变；`applied==[target]` | neighbor 被改 / applied 多路径 | `applied=['target.txt'], coverage=complete` |
| 4 | A-INT-02 / a3 | `ControlServer.checkpoint_ref` + `RootTree.get` + `HashService.content_oid` | control_ref == runtime_ref；coverage∈三值；CAS content oid == tree entry oid | ref 不一致 / oid 不一致 | `ref_equal=True, oid_equal=True` |
| 5 | A-CONC-01 / a2 | `WriteLock`（fs 双实例） | 后来者 read-only；`ingest` 被拒 `CUI-E-216`；无静默覆写；无丢更新 | 后来者可写 / 静默覆写 | `joiner_write_locked=True, silent_overwrite=0` |
| 6 | A-CONC-02 / a2 | 6 线程并发 ingest+checkpoint + `retention_plan` + rollback | 无错误；seq 严格递增；无 root 回归；GC 保留 live root；回滚一致 | root 回归 / 早删 / 未报冲突 | `threads=6, errors=[], root_regression=0` |
| 7 | A-FI-03 / a2 | `runtime.report_health` / `advance_event` / protected rollback | 权限错误 `CUI-E-404`；seq 倒退 `CUI-E-307` 拒；service down 后 `revert_enabled=False` | 任一 fail-open | `perm=CUI-E-404, skew=True, revert=False` |
| 8 | A-SEC-01 / a7 | `LocalFs.normalize` + junction | traversal/drive/UNC/ADS 全拒；junction 逃逸拒 | 任一放行 / junction 逃逸接受 | `CUI-E-102/101/101/105 + junction CUI-E-101` |
| 9 | A-SEC-03 / a5 | `LocalFs.normalize` + `runner.parse_yaml_text` | `../escape.txt` 拒；恶意文本 inert（未执行）；无 sentinel 文件 | 逃逸放行 / 文本被执行 | `escape=CUI-E-102, executed=False` |
| 10 | RT-H0-02 / a2 | `cui_sigma.t_star_hours` + 文档扫描 | `dT*/dλ<0`；`λ_c=0.5` 有限且解回 `T*=4h`；权威文档无正向「高 λ RPO 主导」声明 | 方向反转 / λ_c 非有限 / 有错误声明 | `decreasing=True, solved=True, doc_wrong=0` |
| 11 | RT-H1-06 / a2 | `cui_host.safety_verdict` | weak cap 回退 `PROTECT`；高风险 + full cap 仍 `PROTECT` | 回退非 PROTECT / 高风险 ALLOW | `fallback=PROTECT, high_risk=4×PROTECT` |
| 12 | RT-H2-06 / a2 | `cui_validation.a_cal_01_oracle` | `BOUND-FIELD==1.0`（bound 字段 100%） | bound 缺失 | `BOUND-FIELD=1.000000` |

### 2.1 RED / GREEN 汇总

- **12/12** 案：`red.passed=false` 且 `green.passed=true` → `pair_ok=true`（PASS）。
- 未使用「已红先证」四字代替证据；每案 `red/green/detail` 原样落盘。

---

## 三、registry 全 84 求值（`verify_fixture_report.py`）

```
registry_validate: ok=true, total=84, O-1=19/O-2=29/O-2b=6/O-3=30
structural_wired: 84
fixture_ready: 19
product_verdicts: { pass: 18, fail: 1, undecidable: 65 }
probes: { A-CON-02: undecidable / oracle_spec_drift:healthz.version_absent_from_frozen_06_B7 }
```

- **PASS 18** = O-1 13（A-CON-01 / A-PROP-01/02/03 / A-INT-01/02 / A-FI-03 / A-CONC-01/02 / A-SEC-01/02/03 / A-CAL-01）+ O-2 5（RT-H0-01/02/03 / RT-H1-06 / RT-H2-06）。
- **FAIL 1** = RT-H0-04（`corr(q,p_true)` 未报告，真实缺口，本叶未改）。
- **UNDECIDABLE 65** = O-1 6（A-CON-02 probe + A-PERF-01/02 + A-FI-01/02 + A-CAL-02）+ O-2 23 + O-2b 6 + O-3 30。
- **BLOCKED 0**（本批无资源/审批阻断）。

---

## 四、F40 证据路径

- **适配器 run**：`test_reports/f38/w2d5_fixture2_20261108_a/`
  - `summary.json`：**15/15 PASS**，`wall_actual_total≈11.44s`，`avail≈13089.8MB`，`parallel=1`，`case=120s / whole=300s（approved-overrun, approval-ref=f38-W2D5-fixture2-20261108）/ step=30s / stall=30s`，`no_window=true`，`rss_limit=1024MB`。
  - `<case>/`：每案 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`。
  - `verify_report.json`：84 行逐条 verdict + 产品计数。
- **registry 证据（fixture）**：`modules/模块14_崔判官系统/evidence/oracle/<case>/<assertion>.json`（19 个）。
- **非 fixture probe**：`evidence/oracle/_probes/A-CON-02.json`。

---

## 五、残余（未闭合 / 不可判定，不得写 PASS）

| 项 | 状态 |
|---|---|
| O-1 余 6 | `UNDECIDABLE`：A-CON-02（scenario/冻结规格漂移）、A-PERF-01（2k vs 70k FLAT 未测）、A-PERF-02（RTO/550k 未测）、A-FI-01（4 崩溃点注入 harness 未接）、A-FI-02（盘满/半写 harness 未接）、A-CAL-02（35 格 raw runs 未接） |
| O-2 余 23 | `UNDECIDABLE`：H0-04 FAIL（corr 缺口）之外，H1/H2/H3/NEW 多数缺可执行实现钩子或 raw runs |
| O-2b 6 / O-3 30 | `UNDECIDABLE`（live 注入执行器未接；O-3 一律 `live_injection_executor_not_wired`） |
| RT-H0-04 | **FAIL**（真实缺口；`02 §V4.10` 要求 `corr(q,p_true)` 报告） |
| A-CON-02 | `UNDECIDABLE`（`healthz.version` 不在冻结 `06 §B.7` 字段集；未改 scenario/契约） |
| FC27 / RTO / SA / 550k | **未实测 / 未授权**（本叶未触碰） |

### 5.1 设计分叉判定

**未触发。** 本叶未改 V1.1 入口判据、未动 `public/**`、未改任何契约/规则/根 AGENTS、未改 scenario/registry。残余项均按四值纪律登记为 `UNDECIDABLE`/`FAIL`，未自行裁决。

---

## 六、下一步

1. A-FI-01/A-FI-02：接真实崩溃/半写注入 harness（需设计受控窗口，且不得把模拟写成实测）。
2. A-PERF-01/02：2k/70k FLAT 与 550k 需受控资源窗口 + 逐轮授权；未测前保持 `UNDECIDABLE`。
3. A-CAL-02：需真实 35 格 × 13 指标 raw runs；不得用合成数据冒充产品校准。
4. O-2 其余：优先把有实现钩子的 H1/H2/H3 条款（如 H1-05 T* 条件值、H2-01 生成器、H2-02 常数策略）逐条接到真实函数；接不上的保持 `UNDECIDABLE`。
5. O-3 live 必须接真实提示词注入执行器（MDLT v2 前置门 + 八环机判）；禁 UI 点选/端口可达代替。
6. 所有正式执行继续经 F40（`test_reports/_harness/test_entry_adapter.py`）。

---

## 七、三值

| 项 | 三值 |
|---|---|
| 本叶（W2-D5 fixture 扩展与执行） | **已完成（执行级）**；≠ 产品闭合 |
| **f38** | **未闭合** |
| **V1.1** | **未闭合 / 待人类裁决** |
| **CP5** | **未闭合** |
| FC19–FC29 | 未闭合 |
| RTO/SA/550k | 未实测 / 未授权 |

> **不宣称**：不宣称 O-1/O-2/O-3 全通过、不宣称 f38/V1.1/FC/CP5 闭合、不代 GN-004、不代人类 `[V]`。F40 的 15/15 PASS 是**执行完成**，不是产品 PASS。

---

## 八、wall / 资源

- 正式 F40 轮：`summary.json` 实测 `wall_actual_total≈11.44s`（≤5min）；`case=120s`、`whole=300s`（approved-overrun）、`step=30s`、`stall=30s`、`parallel=1`、`avail≈13089.8MB`（≥6144MB）、`rss_limit=1024MB`、`no_window=true`。
- 未起 dev/live；未启动 550k；未触碰共享核/桥；`orphans` 无残留（见各案 `orphans.json`）。
- 落款：W2-D5 · 开工 `2026-11-08T02:14Z` 前后；正式执行 `2026-11-08T02:16:04Z–02:16:15Z`；wall ≈11.44s。
