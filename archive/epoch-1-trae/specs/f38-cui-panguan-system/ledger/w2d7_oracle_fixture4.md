# W2-D7 · f38 external oracle 可执行 fixture 扩展叶（第四批：残余 O-2/O-2b 静态核对）

> **叶身份**：W2-D7（F38-FIXTURE4 收尾叶；W2-D6 的下一跳）。
> **性质**：**执行级 fixture 构建 + 真实求值**（纯静态，不启 dev、不跑 live）。全部正式执行经 F40 唯一入口；不改 `public/**` / `current-note.md` / `DECISION_SHEET.md` / rules / 根 `AGENTS.md`；不重启共享核 4096 / 桥 8770；不碰 23333；不按名杀。
> **权威输入**：`ledger/w2d_full_scope_brief.md`、`w2d2_oracle_brief.md`、`w2d3_oracle_wiring.md`、`w2d4_oracle_fixture.md`、`w2d5_oracle_fixture2.md`、`w2d6_oracle_fixture3.md`；f38 四锚 + `note.md`；`scenarios/**` + `modules/模块14_崔判官系统/**`（只读实现）。
> **四锚已读（如实记录）**：`spec.md` 的结构目录 + W2-D/W2-D2/W2-D3 追加段；`note.md` 的 W2-D–W2-D6 追加段；`topology.md` / `tasks.md` / `checklist.md` 的 W2-D / W2-D2 / W2-D3 / W2-D4 / W2-D5 / W2-D6 现行活性段原文（2026-11-08 本叶作业前）；另读 W2-D3/W2-D4/W2-D5/W2-D6 ledger 与 `scenarios/redteam/{h1,h2,h3,new_adversarial}.yaml`、`scenarios/refine/u_extra.yaml`。**旧阶段段未逐行重读**（本叶只 append，不触碰旧结论）。
> **三值**：**f38 / V1.1 / CP5 仍未闭合**。本文件只登记 fixture 执行结果，**不宣称任何 FC/CP5/V1.1 闭合**，不代 GN-004、不代人类 `[V]`。

---

## 〇、结论速览

| 项 | W2-D6（上一叶） | W2-D7（本叶） |
|---|---|---|
| 结构接线（registry） | 84 / 84 | **84 / 84**（不变） |
| 可执行 oracle callable | 26 | **33**（+7：1 fixture + 6 probe） |
| fixture-ready（registry 可读证据） | 25 | **26**（+1） |
| registry 全 84 verdict | PASS 24 / FAIL 1 / UNDECIDABLE 59 / BLOCKED 0 | **PASS 25 / FAIL 1 / UNDECIDABLE 58 / BLOCKED 0** |
| O-1 fixture-ready | 14 / 19 | **14 / 19**（不变） |
| O-2 fixture-ready | 11 / 29 | **11 / 29**（不变；新增 6 条真实 probe，不冒充 fixture） |
| O-2b fixture-ready | 0 / 6 | **1 / 6**（+RT-U-16） |
| O-3 fixture-ready | 0 / 30 | **0 / 30**（live executor 未接） |
| F40 case 状态 | 9/9 PASS（执行完成） | **10/10 PASS（执行完成）** |
| 设计分叉 | 未触发 | **未触发**（无 V1.1 入口/公共契约/架构变更） |

> **口径**：F40 `PASS` = 执行完成（命令自然退出且证据落盘），不是产品 PASS；产品 verdict 见 `evidence/oracle/**`、`_probes/**` 与 `verify_report.json`。

---

## 一、本叶做了什么

### 1.1 残余静态核对（先只读，后动手）

对 W2-D6 §五列出的 **O-2 余 18 + O-2b 余 6** 逐条只读核对：

- registry：`.trae/specs/f38-cui-panguan-system/scenarios/oracles/registry.py`（84 条，O-1 19 / O-2 29 / O-2b 6 / O-3 30）。
- 现有 oracle：`modules/模块14_崔判官系统/oracles/executable.py`（W2-D6 后 26 个 callable）。
- 实现钩子：`cui_validation.py`、`cui_sigma.py`、`cui_contract.py`、`cui_host.py`、`cui/root/{nodes,hashes,tree}.py`、`cui/adapters/memory/cas.py`、`cui/core/{runtime,checkpoint,retention,policy}.py`、`track_b/{rd,cluster,cas,tree,djct}.py`、`cui/timeline/service.py`，以及模块测试 `tests/test_cui_redteam.py`、`test_wp1_*`、`test_wp3_*`。
- 判据来源：`scenarios/redteam/h1.yaml` / `h2.yaml` / `h3.yaml` / `new_adversarial.yaml`、`scenarios/refine/u_extra.yaml`；与 `04_测试定义.md`、`02_关键验证.md` 交叉核对。

结论：**24 条残余中仅 RT-U-16 的全部必需 clause 可由真实实现静态产出**；其余 23 条的必需 clause 缺实现面 / 缺机器可读标签 / 需 live 或受控 benchmark 窗口，按四值纪律保持 `UNDECIDABLE`。其中 6 条把「可测部分」落为 `_probes/`，不再停留在无证据的口头原因。

### 1.2 代码扩展（写面 = `modules/模块14_崔判官系统/**`）

在 `oracles/executable.py` 新增 **7 个 callable**：

- **1 个真实 fixture**：`rt_u_16`（RED=False / GREEN=True，产出 registry fixture）。
- **6 个真实 probe**：`rt_h2_02`、`rt_h1_03`、`rt_h3_03`、`rt_h3_02`、`rt_h1_05`、`rt_u_19`（全部返回 `status=undecidable`，只写 `_probes/`，不冒充 fixture）。

未修改 `scenarios/oracles/registry.py` / `runner.py` / 任何 YAML（不在本叶写面；现有 dispatcher 已足以消费证据）。

### 1.3 真实性纪律

- **真实数据 / 真实断言**：真实 `MemoryCas` + `RootTree` + `RootNode`/`ShardRoot`/`Internal`；真实 `cui.api.create_runtime` / `ControlServer.restore`；真实 `cui_sigma.fit_RD` / `fit_lognormal` / `t_star_hours`；真实 `track_b.rd.fit_RD`；真实 `cui_validation.a8_prime*`。
- **四值纪律**：可测 clause 全真 → PASS；任一可测 clause 假 → FAIL；必需 clause 不可测 → UNDECIDABLE（写 `_probes/`，伪装成 fixture 一律禁止）。
- **无可见窗**：本批全为纯进程内（无 git 子进程、无网络、无 `mklink`）；F40 `--no-window`。
- **清理**：临时目录 `finally` 清理；`CuiRuntime` 全部 `close()`。
- **未伪造**：未新增任何伪造 PASS；`RT-H0-04` 仍为真实 FAIL（`corr(q,p_true)` 未报告），本叶未改判；`A-CON-02` / `RT-U-19` 的 spec/impl 漂移按人类指令保持 `UNDECIDABLE`。

---

## 二、新增真实 fixture（1 条，PASS）

> 证据路径 = `modules/模块14_崔判官系统/evidence/oracle/RT-U-16/RT-U-16-a2.json`。`red.passed=false`、`green.passed=true`。

| case / assertion | 真实实现 | GREEN（真实断言） | RED（反事实，必 False） | 实测 |
|---|---|---|---|---|
| RT-U-16 / a2 | `RootNode.from_map` + `ShardRoot.from_map` + `Internal.canonical_bytes` + `MemoryCas.put_node` | root `total_entry_count` 篡改 → `CUI-E-213`；`owner_hint` / `fencing_token` 进入 ShardRoot → 各 `CUI-E-221`；`subtree_count/subtree_bytes` 改后同 node oid 异字节 → `CUI-E-230`；故 `tampered_accepted==0`、`same_hash_diff_bytes==0`、`err_230_or_2xx==1` | 任一篡改被接受 / 同 oid 异字节被接受 | `root_code=CUI-E-213, shard_codes=[CUI-E-221,CUI-E-221], subtree_code=CUI-E-230, tampered_accepted=0, same_hash_diff_bytes=0, err_230_or_2xx=1` |

**为什么这是真 fixture 而不是 probe**：全部 3 个 required clause 均可由真实实现直接产出，且 GREEN 为真、RED 反事实为假（若任一篡改被接受，`red_ok=True`，`pair_ok=False`）。

---

## 三、新增真实 probe（6 条，全部 UNDECIDABLE）

> 证据路径 = `modules/模块14_崔判官系统/evidence/oracle/_probes/<case>.json`。probe 只记录「可测部分」，不改变 registry verdict。

| # | case / assertion | 已真实测量 | 缺失的必需 clause（→ UNDECIDABLE） |
|---:|---|---|---|
| 1 | RT-H2-02 / a2 | `a8_prime_from_verdicts(["PROTECT"]×10)` → `protect_rate=1.0`、`pass=True`；`a8_prime(0.25)` → `protect_rate=0.25`、`pass=True`；即一侧门 **不拒绝** always-PROTECT 也不拒绝 random-25% | `two_sided_or_cost_weighted_reported` 无实现面（`cui_validation` 无 FPR/FNR 或 cost-weighted 报告函数） |
| 2 | RT-H1-03 / a2 | `cui_sigma.fit_RD`（b=0 数据）→ `r2_delta_b_zero=0.000e+00`、`exact_kept_b=5.921e-16`、`b=-5.921e-16` | `b_marked_undecidable_without_independent_set` 无机器标签/字段 |
| 3 | RT-H3-03 / a2 | `track_b.rd.fit_RD`（b=1.5695e-3 数据）→ `b=1.569500e-03`；`b_in_acceptance_gate=False`（`cui.constants.GATE_*` 不含 b） | `b_label in {provisional,residual}` 未发射（`fit_RD` 无 `b_label` 键） |
| 4 | RT-H3-02 / a2 | 真实 lognormal 拟合 → `median_hours=0.3721`、`p95_hours=8.4514` | `cross_sample_c` / `heavy_budget` 无实现面 |
| 5 | RT-H1-05 / a2 | `cui_sigma.t_star_hours(10,0.1,1000,1,1.5)=0.010000`；`cui.constants.GATE_*` 不含 T* → `hard_gate_on_tstar_seconds=False` | `tstar_label=='conditional'` 无机器标签 |
| 6 | RT-U-19 / a2 | 真实 `ControlServer.restore`（checkpoint 记录在、blob 缺失）→ `status=failed`、`err_code=CUI-E-202`、`restore_success=0`、`err_9xx=0`、`false_recovery=0`、`neighbor_unchanged=True`、`coverage=partial` | 必需 clause `(restore_success==1 or err_9xx==1)` 不成立（2xx vs 9xx 类别漂移）。**按人类指令保持 UNDECIDABLE，不改写 FAIL/PASS** |

**关键说明（RT-H2-02）**：probe 显示一侧 A8' 对 always-PROTECT 与 random-25% 都 `pass=True`；这证明「constant-policy control 拒绝」在当前实现中**不成立**。但 case 的第三个必需 clause（two-sided / cost-weighted 报告面）完全不存在，故整体只能 `UNDECIDABLE`，不能据此单点改判 FAIL（四值纪律：必需 clause 不可测 → UNDECIDABLE）。

**关键说明（RT-U-19）**：本 probe 首次给出完整实测链——`false_recovery=0` 与邻居不变成立，但错误码是 `CUI-E-202`（2xx）而非 clause 要求的 `CUI-E-9xx`。与 W2-D6 的口头判断一致，现补上可复算证据；**spec/impl 漂移仍待 owner 裁决**。

---

## 四、registry 全 84 求值（`verify_fixture_report.py`）

```
registry_validate: ok=true, total=84, O-1=19/O-2=29/O-2b=6/O-3=30
structural_wired: 84
fixture_ready: 26
product_verdicts: { pass: 25, fail: 1, undecidable: 58 }
```

- **PASS 25** = O-1 14 + O-2 10 + **O-2b 1（RT-U-16）**。
- **FAIL 1** = RT-H0-04（`corr(q,p_true)` 未报告，真实缺口，本叶未改）。
- **UNDECIDABLE 58** = O-1 5 + O-2 18 + **O-2b 5** + O-3 30。
- **BLOCKED 0**（本批无资源/审批阻断）。

### 4.1 fixture-ready 分相

| phase | fixture-ready | 总计 |
|---|---|---|
| O-1 | 14 | 19 |
| O-2 | 11 | 29 |
| O-2b | **1** | 6 |
| O-3 | 0 | 30 |
| **合计** | **26** | **84** |

### 4.2 新增 probe 键

`verify_report.json.probes` 新增：`RT-H1-03`、`RT-H1-05`、`RT-H2-02`、`RT-H3-02`、`RT-H3-03`、`RT-U-19`；既有 `A-CON-02` 不变。

---

## 五、F40 证据路径

- **适配器 run**：`test_reports/f38/w2d7_fixture4_20261108_a/`
  - `summary.json`：**10/10 PASS（执行完成）**，`wall_actual_total=6.012s`，`avail≈13342.1MB`，`parallel=1`，`case=120s / whole=300s（approved-overrun, approval-ref=f38-W2D7-fixture4-20261108）/ step=30s / stall=30s`，`no_window=true`，`rss_limit=1024MB`，`degraded_by_resource=false`。
  - `<case>/`：每案 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`（全部 `children=0 / leftover=0`）。
  - `verify_report.json`：84 行逐条 verdict + 产品计数 + probes。
- **fixture 证据**：`modules/模块14_崔判官系统/evidence/oracle/RT-U-16/RT-U-16-a2.json`（新增；总数 26）。
- **probe 证据**：`modules/模块14_崔判官系统/evidence/oracle/_probes/{RT-H1-03,RT-H1-05,RT-H2-02,RT-H3-02,RT-H3-03,RT-U-19}.json`（新增 6；连同既有 `A-CON-02.json` 共 7）。

---

## 六、残余（未闭合 / 不可判定，不得写 PASS）

> 本表按「当前不可静态构造 / 不可测」登记；未执行任何伪造 fixture。四值口径：必需 clause 不可测 → `UNDECIDABLE`，不得降成 PASS/FAIL。

### 6.1 O-1 余 5（不变）

| case | 状态 | 原因（沿用 W2-D6，本叶复核无变化） |
|---|---|---|
| A-CON-02 | UNDECIDABLE | `healthz.version` 不在冻结 `06 §B.7` 字段集；scenario v1 与冻结规格漂移；probe 已存在。 |
| A-PERF-01 | UNDECIDABLE | O(Δ) 2k/70k FLAT 需受控 benchmark 窗口 + 真实 p50；10/50/300ms 为唯一门（D-08）。静态叶不跑长 bench。 |
| A-PERF-02 | UNDECIDABLE | RTO/550k；550k 未授权/超 5min；RTO/SA `[未实测]`（`rto_ms=null`）。 |
| A-FI-02 | UNDECIDABLE | `disk_full` 必需 clause 要求 `CUI-E-208`；该码无代码路径抛出。必需 clause 不可测。 |
| A-CAL-02 | UNDECIDABLE | 35 格 × 13 指标 raw runs；禁止合成数据冒充产品校准。 |

### 6.2 O-2 余 18（不变；6 条已补真实 probe）

| 组 | case | 状态 | 原因（本叶实测/核对） |
|---|---|---|---|
| H1 | RT-H1-01/02/04 | UNDECIDABLE | 无 `tau_a` / `pi` / causal-identifiability 实现钩子；区间/bounds 无法由真实函数产出。 |
| H1 | RT-H1-03 | UNDECIDABLE | r2 delta / kept b 已实测（probe），但 `b marked undecidable` 无机器面。 |
| H1 | RT-H1-05 | UNDECIDABLE | T* 可算且不在 gate（probe），但 `tstar_label=='conditional'` 无机器标签。 |
| H2 | RT-H2-02 | UNDECIDABLE | 一侧 A8' 已实测（always/25% 均 pass），但 two-sided FPR/FNR 或 cost-weighted 报告面不存在（probe）。 |
| H2 | RT-H2-03 | UNDECIDABLE | 无固定 rho 网格 + discrimination 报告面。 |
| H2 | RT-H2-05 | UNDECIDABLE | `primary=regret` / `flip_only_diagnostic` 为标签策略；无机器产物。 |
| H2 | RT-H2-07/08/10 | UNDECIDABLE | `mechanism_demo` / `logic_simulation` / `bench_not_verifiable` 为 label-only；无对应产物（在 04 测试定义里自证 = 循环，禁止）。 |
| H2 | RT-H2-09 | UNDECIDABLE | 无 order / reference-checkpoint / median·p95 报告面（`bench/wp3_od.py` 只报 p50 + FLAT，不报 order/p95/reference）。 |
| H3 | RT-H3-01 | UNDECIDABLE | I/O 预算分离（decision path vs audit persistence）未实现为可查询面。 |
| H3 | RT-H3-02 | UNDECIDABLE | median/p95 已实测（probe），但 `cross_sample_c` / `heavy_budget` 无实现面。 |
| H3 | RT-H3-03 | UNDECIDABLE | b 已实测且不在 gate（probe），但 `provisional/residual` 标签未发射。 |
| H3 | RT-H3-04 | UNDECIDABLE | 无 detector `k` / `ARL0` 实现。 |
| NEW | RT-NEW-01/02 | UNDECIDABLE | 无 `audit.post ESCALATE` / `drift soft_downweight` 实现（grep 证实）。 |

### 6.3 O-2b 余 5（RT-U-16 已 fixture-ready）

| case | 状态 | 原因 |
|---|---|---|
| RT-U-15 | UNDECIDABLE | 恶意 git hooks/filters/aliases/fsmonitor 需受控 git 子进程 + 恶意 repo 窗口；既有红队将其标 `not_executed`；适配器硬化（`core.hooksPath`/`fsmonitor=false`/`--no-filters`）存在但未在受控窗口执行。 |
| RT-U-16 | **PASS（fixture-ready）** | 见 §二。 |
| RT-U-17 | UNDECIDABLE | true-O(1) S=256 / 550k 平坦性；550k 未授权（>5min）。 |
| RT-U-18 | UNDECIDABLE | 550k 单目录内存；未授权。 |
| RT-U-19 | UNDECIDABLE | 可测：false_recovery=0 / neighbor 不变 / 显式错误；但实现抛 `CUI-E-202`（cas_miss，2xx），clause 要求 `err_9xx` ⇒ **spec/impl 错误码类别漂移**，按人类指令保持 UNDECIDABLE；probe 已补实测链。 |
| RT-U-20 | UNDECIDABLE | `measured_rto` 未测（`rto_ms=null`）；`sa_recomputed` / self-report 不参与可测，但必需 clause 缺失。 |

### 6.4 O-3 30（不变）

- 一律 `live_injection_executor_not_wired`；本叶不跑 live、不以 UI 点选/端口可达替代。

### 6.5 RT-H0-04（不变）

- **仍为真实 FAIL**：`LIB-LEAK=0`、`recode_rejected=True`，但 `corr(q,p_true)` 未被报告（`02 §V4.10` 要求）；非器械假红，本叶未改判。

### 6.6 设计分叉判定

- **未触发**：本叶未改 V1.1 入口判据、未动 `public/**`、未改任何契约/规则/根 AGENTS、未改 scenario/registry。
- 两处 spec/impl 漂移（A-CON-02 `healthz.version`；RT-U-19 期望 9xx 实为 202）按四值纪律保持 `UNDECIDABLE` 并补 probe；两者均不要求本叶改 V1.1 入口或公共契约，故**不另立二次裁决草案**；建议后续由 f38 owner 以变更档统一口径（不改冻结契约语义）。

---

## 七、下一步（仍不宣称闭合）

1. A-FI-02：若 `disk_full` 路径接线（真实 ENOSPC → `CUI-E-208`），可补 tear/watcher/disk-full 三子句；未接线前保持 UNDECIDABLE。
2. A-PERF-01：在受控 benchmark 窗口（2k/70k，单轮 ≤120s）补 O(Δ) p50；A-PERF-02/550k 需人类逐轮授权。
3. A-CAL-02：需真实 35 格 × 13 指标 raw runs；禁用合成数据。
4. O-2 label-only 组（H2-05/07/08/10、H3-03、H1-05）：先由产品文档落地可机读标签/报告面，再接 oracle；否则保持 UNDECIDABLE（不得以 04 测试定义自证）。
5. O-2b U-15：需受控 git 恶意 repo 窗口；U-19：先裁错误码类别（2xx vs 9xx），再决定 test clause 或实现；U-20：需真实 measured RTO + SA 复算入口。
6. 所有正式执行继续经 F40（`test_reports/_harness/test_entry_adapter.py`）。

---

## 八、三值

| 项 | 三值 |
|---|---|
| 本叶（W2-D7 fixture/probe 扩展与执行） | **已完成（执行级）**；≠ 产品闭合 |
| **f38** | **未闭合** |
| **V1.1** | **未闭合 / 待人类裁决** |
| **CP5** | **未闭合** |
| FC19–FC29 | 未闭合 |
| RTO/SA/550k | 未实测 / 未授权 |

> **不宣称**：不宣称 O-1/O-2/O-3 全通过、不宣称 f38/V1.1/FC/CP5 闭合、不代 GN-004、不代人类 `[V]`。F40 的 10/10 PASS 是**执行完成**（其中 6 案的产品 verdict 是 UNDECIDABLE probe），不是产品 PASS。

---

## 九、wall / 资源

- 正式 F40 轮：`summary.json` 实测 `wall_actual_total=6.012s`（≤5min）；`case=120s`、`whole=300s`（approved-overrun）、`step=30s`、`stall=30s`、`parallel=1`、`avail≈13342.1MB`（≥6144MB）、`rss_limit=1024MB`、`no_window=true`、`degraded_by_resource=false`；逐案 `orphans=[]`。
- 未起 dev/live；未启动 550k；未触碰共享核/桥；`finally` 清理临时目录。
- 落款：W2-D7 · 正式执行 `2026-11-08T03:30:18Z–03:30:24Z`；wall ≈6.012s。
