# f38 fixtures 静态扩张 · W5 组账（group lead 合并，2026-11-12）

> **性质**：执行级 fixture/probe 扩张 + 独立复算；**不是产品闭合**，不代 GN-004、不代人类 `[V]`。
> **基线**：`w2d7_fixture4_20261108_a`（registry 84 / fixture-ready 26 / PASS 25 / FAIL 1 / UNDECIDABLE 58 / BLOCKED 0）。
> **本组约束**：不跑 live、不启 dev、不改产品核 / `registry.py` / YAML / `public/**` / f34；不碰共享核/桥；不跑 550k；不改判 `RT-H0-04`。

---

## 〇、结论速览

| 项 | W2-D7（基线） | W5（本组） |
|---|---|---|
| registry 结构接线 | 84 | **84**（不变） |
| **fixture-ready** | 26 | **28（+2）** |
| O-1 ready | 14 / 19 | **15 / 19**（+A-PERF-01） |
| O-2 ready | 11 / 29 | **11 / 29**（不变） |
| O-2b ready | 1 / 6 | **2 / 6**（+RT-U-15） |
| O-3 ready | 0 / 30 | **0 / 30**（live 未接，按令不跑） |
| 产品 verdict（registry 求值） | 25P / 1F / 58U / 0B | **27P / 1F / 56U / 0B** |
| 真实 probe（`_probes/`） | 7 | **26** |
| F40 执行 | 10/10（执行完成） | **4 叶 34/34 + 合并复跑 2/2（均执行完成）** |
| 设计分叉 | 未触发 | **未触发**（未改 V1.1 入口 / 公共契约 / 架构） |

> **口径**：F40 `PASS` = 执行完成（自然退出 + 证据落盘）≠ 产品 PASS。产品 verdict 见 `merge/verify_report.json`（84 行逐条）。
> **唯一 FAIL = RT-H0-04**（`corr(q,p_true)` 未报告），本组未触碰。

---

## 一、task_id 链（拉起方捕获，逐字）

| 叶 | subagent_type | task_id（逐字） | 用途 | 状态 |
|---|---|---|---|---|
| L1 (W5-D1) | general | `ses_e306e9775ffe4qkr1Gl04Io74n` | O-1 残余（A-PERF-01 fixture + 4 probe） | 已完成（执行级） |
| L2 (W5-D2) | general | `ses_e306e4caaffe1kloq1fEwsDH1H` | O-2b（RT-U-15 fixture + 4 probe） | 已完成（执行级） |
| L3 (W5-D3) | general | `ses_e306e0e58ffe1UziCFqvoPXha5` | O-2 H1/H3/NEW（11 probe） | 已完成（执行级） |
| L4 (W5-D4) | general | `ses_e306dda2affepodmUeSILBdknL` | O-2 H2（7 probe） | 已完成（执行级） |

> 四叶均未建下级（无链式 task_id）。所有叶 prompt 均逐字带 lelouch 强制召回块；叶首动作均已显式加载 lelouch。
> 合并复跑由 group lead 经 F40 独立执行（`merge/f40_recheck_20261112T195855Z`），不采信叶自述数值。

---

## 二、新增真实 fixture（2，均 PASS）

### 2.1 A-PERF-01 / A-PERF-01-a2（O-1，DJCT O(Δ)）

- 证据：`modules/模块14_崔判官系统/evidence/oracle/A-PERF-01/A-PERF-01-a2.json`
- 判据：`DJCT-D0<=10 and DJCT-D10<=50 and DJCT-D100<=300 and DJCT-FLAT<=5`（ms）
- 真实实现：`track_b.cas.MemoryCAS` / `track_b.tree.TreeStore.apply` / `track_b.manifest.make_manifest` / `Registry.publish`；2k 与 70k 两棵树；reps=7；p50=median；**未调用 `bench.run()`**（不写产品 data/evidence）。
- 合并复跑（authoritative，2026-11-12T11:59:04Z）：
  - 70k：D0=**4.734ms** / D10=**8.359ms** / D100=**28.712ms**
  - 2k：D10=**7.935ms**；**FLAT=|8.359−7.935|=0.424ms**
  - build 2k=0.247s / build 70k=7.339s；child RSS=324.5MB
- RED（反事实）：`not(all gates)` → `AssertionError`；`red_first.ok=true`；registry 求值 `status=pass`。
- 叶首轮数值（5.190/7.895/32.291/0.415）与复跑同量级，**run-to-run 方差已登记**；两者均满足门限。

### 2.2 RT-U-15 / RT-U-15-a2（O-2b，恶意 git hooks/filters/aliases/fsmonitor）

- 证据：`modules/模块14_崔判官系统/evidence/oracle/RT-U-15/RT-U-15-a2.json`
- 判据：`hooks_exec==0 and filter_exec==0 and alias_exec==0 and fsmonitor_exec==0 and outbound==0`
- 真实实现：真实 `git 2.52.0.windows.1` + `create_git_adapter` / `GitExportAdapter.export` / `GitPlumbing._spawn/_validate_extra_env`；真实 `MemoryCas` + `RootTree`。
- 合并复跑实测：`hooks_exec=0 / filter_exec=0 / alias_exec=0 / fsmonitor_exec=0 / outbound=0`；
  - **正控全部命中**（hook pre-commit/post-checkout/pre-push、filter、alias、fsmonitor、loopback outbound 各自可被触发），证明「零」不是恒真（非空测）；
  - `env_injection_rejected=true`（`CUI-E-916`，拒绝 `GIT_CONFIG_COUNT/KEY_0/VALUE_0`）；
  - `core.hooksPath` 覆盖 / `core.fsmonitor=false` / `--no-filters` / `protocol.*=never` 均在 argv；
  - 非允许 verb（commit/push/fetch/pwn）全部 `CUI-E-916`；8 次 git 子进程；export `coverage=complete`；无窗。
- RED：任计数 >0 的反事实断言 → `AssertionError`；registry 求值 `status=pass`。

---

## 三、真实 probe（26，全部 UNDECIDABLE，不冒充 fixture）

路径：`modules/模块14_崔判官系统/evidence/oracle/_probes/<case>.json`；已机检 **无** `<case>/<assertion>.json` 碰撞（probe 未抬高 ready）。

| 组 | case | reason（缺必需 clause） | 已实测关键值 |
|---|---|---|---|
| O-1 | A-CON-02 | `healthz.version` | ref 幂等=true；capability 二次 `CUI-E-401 already_used`；healthz 无 version（`status()["v"]=cui.core/1.0.0`） |
| O-1 | A-PERF-02 | 550k 未授权 | RTO-SINGLE p95=1.047ms(n=24)、RTO-FULL p50=228.618ms(n=20) 真实 harness；K550-TIME/MEM/RSS 未测 |
| O-1 | A-FI-02 | `disk_full_code=='CUI-E-208'` | tear 检出（`CUI-E-306`, truncated=4）；watcher_loss coverage=partial；`CUI-E-208` 0 raise 站点；无 undecidable 标记 |
| O-1 | A-CAL-02 | 35×13 raw runs | 无网格/跨域 harness、无 xd_ece raw runs；未合成 |
| O-2 | RT-H1-01 | τ_a / λ 区间 | `tau_a`/`lambda_interval` 0 命中 |
| O-2 | RT-H1-02 | 无审计点估计 + π 区间 | `true_pi` 被拒（violations=0）；`CUI-E-907` 定义无 producer |
| O-2 | RT-H1-03 | b 不可判定标签 | `r2_delta=0.000e+00`、`exact_kept_b≈5.92e-16`；fit 无 label |
| O-2 | RT-H1-04 | causal claim/IV + bounds | 仅置信 bound；causal/IV/confound 0 命中 |
| O-2 | RT-H1-05 | `tstar_label` | `t★=0.010000`；6 GATE 无 T*；conditional 0 |
| O-2 | RT-H2-02 | two-sided/cost-weighted | always-PROTECT rate=1.0 pass=True；random-25% pass=True；无 FPR/FNR/cost 键 |
| O-2 | RT-H2-03 | rho 网格 + discrimination | 覆盖密度/regret 可测；pstar/base_rate/discrimination/rho_grid 0 命中 |
| O-2 | RT-H2-05 | primary=regret / flip-only | `T*=100h`、`expected_loss=0.29`、regret 比可测；primary/flip 0 命中 |
| O-2 | RT-H2-07 | `mechanism_demo` | 合成闭环 auroc=1.0、`run_validation pass=True`；无 label/claim 键 |
| O-2 | RT-H2-08 | `logic_simulation` / real load | 无熔断器本体（breaker/circuit/half_open=0） |
| O-2 | RT-H2-09 | order/reference/non-independent | 2k/70k p50 可测（D10=7.260/9.886ms, FLAT=2.626ms）；产品不报 order/reference/p95 |
| O-2 | RT-H2-10 | `bench_not_verifiable` / a6 | truth-isolation violations=0、泄漏探针正控成立；产品 `a6`=0；口径待 owner |
| O-2 | RT-H3-01 | budgets_separated | append+fsync=2.291ms/条；audit 键=6；预算分离 0 命中 |
| O-2 | RT-H3-02 | cross_sample_c / heavy_budget | median=0.3721h、p95=8.4604h(n=400)；两报告面缺 |
| O-2 | RT-H3-03 | `b_label` | b=1.5695e-3、不在 gate；fit 8 键无 b_label |
| O-2 | RT-H3-04 | detector k / ARL0 | 6 GATE；detector/arl0/k_ratio/p_ref 0 命中 |
| O-2 | RT-NEW-01 | post-audit ESCALATE | checkpoints.audit 6 键（无 verdict/escalate/confidence） |
| O-2 | RT-NEW-02 | drift soft_downweight | ewma/cusum/soft_downweight/silent_pass 0 命中 |
| O-2b | RT-U-17 | max_pairwise_p50 / serialize_count | `SHARD_COUNT_FIXED=256` 与运行时 RootRef=256 实测；两符号 0 命中；550k 未授权 |
| O-2b | RT-U-18 | 550k 内存窗 | 门限常量与 `CUI-E-225` 路径静态在；RSS/merge/time/lost 全未测 |
| O-2b | RT-U-19 | 2xx vs 9xx | restore `status=failed / CUI-E-202 / false_recovery=0 / 邻居不变`；**保持 UNDECIDABLE，未改判** |
| O-2b | RT-U-20 | measured_rto / sa_recomputed | 回执 `rto_ms=null / sa=null`；四符号 0 命中 |

> 四值纪律：必需 clause 不可测 → `UNDECIDABLE`；不得降为 PASS/FAIL。**无任何 PASS 伪造**。
> RT-H2-02 前瞻：前两子句实测为假（常数策略未被拒），若仅补报告面将得 **FAIL**（≠ PASS）——须 owner 明确「补报告面 ≠ 修门」。

---

## 四、残余（56 条未 ready，不得写 PASS）

| 组 | 数量 | 明细 / 阻塞归属 |
|---|---:|---|
| O-1 | 4 | A-CON-02（healthz.version 口径，human）、A-PERF-02（550k 授权，human）、A-FI-02（`CUI-E-208` 实现，impl）、A-CAL-02（35×13 raw runs，live/human） |
| O-2 | 18 | H1-01..05、H2-02/03/05/07/08/09/10、H3-01..04、NEW-01/02：均缺机器标签/报告面/实现钩子（impl），H2-10 口径（human） |
| O-2b | 4 | U-17/U-18（550k 授权，human）、U-19（2xx vs 9xx 裁决，human）、U-20（RTO/SA 实现面，live） |
| O-3 | 30 | `live_injection_executor_not_wired`：按令本批**不跑 live**，全部保持 `UNDECIDABLE` |
| FAIL | 1 | **RT-H0-04**（真实 FAIL，`corr(q,p_true)` 未报告）；本组未改判 |

### 4.1 后续建议（不属本批写面）
1. 把 `gen_l1.py::A-PERF-01` / `gen_l2.py::RT-U-15` 的 oracle 上游化进 `modules/模块14_崔判官系统/oracles/executable.py`（需模块14 owner 适配；本批写面不含产品码）。
2. `A-FI-02` 接真实 ENOSPC → `CUI-E-208`；`A-CAL-02` 需真实 raw runs；`A-PERF-02`/`U-17`/`U-18` 需人类逐轮授权 550k。
3. label-only 组（H1-03/05、H2-02/03/05/07/08/10、H3-02/03）先由产品文档落地可机读标签/报告面，再接 oracle。

---

## 五、执行 / wall / 资源（实测）

| 轮 | 目录 | 结果 | wall | 资源 |
|---|---|---|---:|---|
| L1 | `L1_w5d1_20261112/f40_final_20261112T1153Z` | 6/6 PASS（执行完成） | 17.323s | child RSS 348.09MB；avail_min 7620.1MB；orphans=[] |
| L2 | `L2_w5d2_20261112_a/f40_20261112T114845Z` | 8/8 PASS | 7.508s | child RSS 80.3MB；avail_min 7519.7MB；orphans=[] |
| L3 | `L3_w5d3_20261112/f40_20261112T114803Z` | 12/12 PASS | 6.632s | adapter 28.254MB / child 17.117MB；avail ≥8142.5MB；orphans=0 |
| L4 | `L4_w5d4_20261112/f40_20261112T_h2c` | 8/8 PASS | 14.312s | child RSS 347.9MB；avail_min 7622MB；orphans=[] |
| **合并复跑** | `merge/f40_recheck_20261112T195855Z` | **2/2 PASS** | **11.476s** | avail≈7021.6MB；no_window；parallel=1 |

- 墙参数：`case=120s / whole=300s（approved-overrun, approval-ref=f38-W5*-fixtures5-20261112 / f38-W5-merge-recheck-20261112）/ step=30s / stall=30s`；`rss_limit=1024MB`；`avail_floor=6144MB`；全部 `no_window=true`。
- 无 dev/live、无 550k、无共享核/桥、无按名 kill；临时目录 `finally` 清理。

## 六、器械缺陷登记（D-T2/D-T3，未转写为产品红）

- L1：A-CON-02 中间三轮回退——空 runtime 取 ref / Capability 不可迭代 / CheckpointRef 不可序列化（器械缺陷），修复后复跑；未改门限、未转写产品红。
- L4：H2 前两轮 `recorder`→`order` 伪命中（D-T2）与词边界致 `two_sided_or_*` 伪阴性（D-T2），作废并保留目录；权威轮 `_h2c` 重做。
- 两叶均保留失败轮目录（可回溯），未静默删除。

## 七、禁写核查

- `modules/模块14_崔判官系统` 近 2 小时**除 `evidence/` 外无文件修改**（`oracles/executable.py`、`tests/**`、产品码均未动）。
- `public/**`、`.trae/specs/f38-cui-panguan-system/*.md`、`.eureka/**`、`current-note.md`、rules、根 AGENTS、f34 **均未改**（本合并仅 append `note.md` / `tasks.md`，经人类任务显式授权）。
- 未启 dev、未连 CDP、未碰共享核 4096 / 桥 8770 / 23333、未跑 550k。

---

## 八、三值

| 项 | 三值 |
|---|---|
| 本组（W5 fixtures 静态扩张） | **已完成（执行级）**；≠ 产品闭合 |
| registry external oracle | 结构 84 / fixture-ready **28** / runtime 27P·1F·56U·0B |
| O-1 / O-2 / O-3 | **均未通过** |
| **f38** | **未闭合** |
| **V1.1** | **未闭合** |
| **CP5** | **未闭合** |
| 550k / RTO / SA | 未实测 / 未授权 |
| RT-H0-04 | **仍 FAIL（未改判）** |

> **不宣称**：不宣称 O-1/O-2/O-3 全 PASS、不宣称 f38/V1.1/FC/CP5 闭合、不代 GN-004、不代人类 `[V]`。
