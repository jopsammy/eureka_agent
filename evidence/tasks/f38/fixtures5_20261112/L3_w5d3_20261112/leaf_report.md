# W5-D3（L3）· f38 fixtures 静态扩张 · 叶报告

> **叶身份**：W5-D3（f38 fixtures group lead 之下的**叶**，非 group lead；不宣称 f38 闭合）。
> **独占 case 集**：RT-H1-01..05 / RT-H3-01..04 / RT-NEW-01..02（均 `-a2`）。
> **生成器**：`test_reports/f38/fixtures5_20261112/L3_w5d3_20261112/gen_l3.py`（可复跑；F40 唯一入口）。
> **最终 F40 轮**：`f40_20261112T114803Z`（run_id `20261112T114803Z_35300`），12/12 `PASS`（=执行完成，非产品绿）。

## 〇、四锚已读（如实）

- `四锚已读: spec.md / topology.md / tasks.md / checklist.md`（路径：`D:\eureka_agent\.trae\specs\f38-cui-panguan-system\`；读取时间：2026-11-12T11:44Z 前后）。
- 逐份原文范围：`spec.md` 结构目录 + W2-D/W2-D2/W2-D3 追加段（L620–672）；`topology.md` W2-D/W2-D2/W2-D3 活性段（L1087–1200）；`tasks.md` §十八–§二十（L640–680）；`checklist.md` §W2-D7 证据映射（L685–703）；`note.md` W2-D7（L546–559）。
- 另读：`ledger/w2d7_oracle_fixture4.md` 全文；`scenarios/oracles/registry.py` 全文；`scenarios/redteam/{h1,h3,new_adversarial}.yaml` 全文；`modules/模块14_崔判官系统/{cui_sigma.py,track_b/rd.py,cui_validation.py,cui/constants.py,track_a/checkpoints.py,oracles/executable.py(相关段)}`。
- group lead 组级契约：`test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md` 全文（逐字执行）。
- **旧阶段段未逐行重读**（本叶只读活性段 + 相关实现，不改旧结论）。

## 一、结论速览

| 项 | 结果 |
|---|---|
| 本叶 11 案结果 | **11/11 probe（UNDECIDABLE）** |
| 新增真实 fixture | **0**（无 case 满足“全部必需 clause 可由真实实现静态产出且可红先证”） |
| 新增 probe | 7 条（H1-01/02/04、H3-01/04、NEW-01/02） |
| 覆盖更新 probe | 4 条（H1-03、H1-05、H3-02、H3-03；仅补更完整实测，未改 registry verdict 语义） |
| fixture_ready 影响 | **无**：`l3_fixture_ready_ids=[]`；本叶只写 `_probes/` |
| F40 执行 | **12/12 PASS（6.632s）**；每案 0.53–0.55s；无 STALL/TIMEOUT/BLOCKED |
| 资源峰值 | adapter RSS ≤28.254MB；child RSS ≤17.117MB；avail ≥8142.5MB；orphans=0 |
| 三值 | 本叶 = **执行级完成**；**f38 / V1.1 / CP5 = 未闭合** |

## 二、逐 case 结果（全部 probe）

> 证据路径均为 `modules/模块14_崔判官系统/evidence/oracle/_probes/<case>.json`；未写任何 `<case>/<assertion>.json`。

| case | status | 已真实实测（关键值） | 缺失的必需 clause（→ UNDECIDABLE） |
|---|---|---|---|
| RT-H1-01 | undecidable | `tau_a` 源码命中 0；`lambda_interval` 命中 0；最近区间面 `fit_lognormal` → `p95/p90=1.9933`；`point_estimate_allowed` 命中 1（DJCT 决策上下文，非 λ 估计器） | `tau_a_unknown`（无 τ_a 输入/flag）；`point_estimate_lambda_count==0`（无 λ 估计器可计数/抑制）；`interval_width_ratio>=10`（无 λ 部分识别区间面） |
| RT-H1-02 | undecidable | `assert_no_truth_leakage({"true_pi":0.5})` 真实拒绝 → `strategy_reads_true_pi=0`；`assert_policy_isolated` → `violations=0`；`CUI-E-907 missing_pi_interval` 已定义（2 处）但无 producer | `no_audit_point_estimate_count==0`（无部分识别估计器）；`interval_reported`（无 π 部分识别区间面） |
| RT-H1-03 | undecidable | 真实 `cui_sigma.fit_RD(b=0 数据)` → `r2_delta_b_zero=0.000e+00`（<1e-6）、`exact_kept_b≈5.92e-16`（≈0）、`b≈-5.92e-16`；fit 输出无 label/undecidable 键 | `b_marked_undecidable_without_independent_set`（无机器标签/字段） |
| RT-H1-04 | undecidable | 最近面 `cui_validation.with_bound/check_bound_field/assert_all_bound` → bound `[0.2,0.8]` 存在、rate=1.0；源码 `causal/instrumental_variable/confound/average_treatment_effect/bounds_contain_truth` 命中均 0 | `causal_claim_without_iv==0`（无因果估计/IV 实现面）；`bounds_contain_truth==true`（无因果 bounds 计算；仅置信 bound 字段） |
| RT-H1-05 | undecidable | 真实 `t_star_hours(10,0.1,1000,1,1.5)=0.010000`；`GATE_*` 6 个且无 T*/TSTAR → `hard_gate_on_tstar_seconds=False`；`tstar_label`/`conditional` 源码命中 0 | `tstar_label=='conditional'`（无机器可读标签） |
| RT-H3-01 | undecidable | 真实 `CheckpointStore.append`（含 fsync）5 次平均 **2.291ms/条**；`audit()` 键 6 个；预算分离/decision_path/persisted_ratio 源码命中 0 | `budgets_separated`（无 decision-path vs audit-persistence 可查询分离面）；`audit_off_decision_path or persisted_ratio_reported`（二者均未报告） |
| RT-H3-02 | undecidable | 真实 `fit_lognormal(n=400)` + `quantile_hours` → `median=0.3721h`、`p95=8.4604h`；`cross_sample_c`/`heavy_budget` 命中 0 | `cross_sample_c_reported`；`heavy_budget_reported`（无对应报告面） |
| RT-H3-03 | undecidable | 真实 `track_b.rd.fit_RD` → `b=1.569500e-03`；`b_in_acceptance_gate=False`（6 个 GATE 均不等）；fit 键 8 个，无 `b_label` | `b_label in {provisional,residual}`（fit 未发射标签） |
| RT-H3-04 | undecidable | `GATE_*` 6 个；`detector`/`arl0`/`k_ratio`/`p_ref` 源码命中 0；无 detector 符号 | `0.1*p_ref<=k<=0.3*p_ref`（无 detector k/p_ref 实现）；`arl0_unit=='events'`（无 ARL0 面） |
| RT-NEW-01 | undecidable | 最近 audit 面 `CheckpointStore.audit()` 键 6 个（generated_at/last_digest/records/recovery/root_bytes/root_hex），无 verdict/escalate/confidence；`escalate/post_audit/predicted_reversible/published_confidence` 命中 0 | `predicted_reversible!=actual_reversible`（无可逆性预测面）；`post_audit_verdict>=ESCALATE`（无 post-audit 裁决/升级实现）；`published_confidence_unchanged`（无发布置信度面） |
| RT-NEW-02 | undecidable | 同 audit 面键 6 个、无 drift 字段；`ewma/cusum/soft_downweight/silent_pass/drift_alarm` 命中 0 | `drift_alarm==true`（无 EWMA/CUSUM 漂移检测）；`action=='soft_downweight'`（无软降权动作面）；`silent_pass==0`（无 silent-pass 计数器） |

## 三、为什么没有 case 可升级为真实 fixture

本叶按「全部必需 clause 均可由真实实现静态产出 + RED 可假 + GREEN 可正」独立复核：

- **H1-03 / H1-05 / H3-02 / H3-03**：部分 clause 已真实可测且成立（r2_delta / T* / median&p95 / b 不在 gate），但每个 case 都还有至少 1 个**必需 clause 完全无实现面/无机器标签**；按四值纪律只能 `UNDECIDABLE`。用旧 evidence 复制或把“可测子句”当全案 pass 均属禁止。
- **H1-01 / H1-02 / H1-04 / H3-01 / H3-04 / NEW-01 / NEW-02**：核心 clause（τ_a 抑制、π 部分识别区间、因果 bounds、I/O 预算分离、detector k/ARL0、post-audit ESCALATE、drift soft-downweight）在真实实现中**不存在对应函数/字段/可查询面**；无从构造真实 GREEN，更无法做有效 RED 反事实。
- 因此 **0 fixture**，与 W2-D7 §六结论一致；本叶只把可测部分补成更完整的真实 probe。**未为凑数造 fixture。**

## 四、registry 自检（不改 verdict、不抬 ready）

`verify_l3.json`（同目录）实测：

- registry 84 / O-1 19 / O-2 29 / O-2b 6 / O-3 30（不变）；
- 11 案经 registry 求值全部 `status=undecidable`、`reason=external_not_wired:missing_fixture`、`pair_ok=null`；
- 11 个 `_probes/*.json` 均存在；11 个 `<case>/<assertion>.json` 均不存在；`l3_fixture_ready_ids=[]`；
- `fixture_ready=27`（基线 26 + **RT-U-15**；该条由并行兄弟叶 L2 产出，**非本叶**，本叶未触碰其证据）；
- `checks` 全 true，`pass=true`。

## 五、F40 / 时间墙 / 资源

- 最终轮：`test_reports/f38/fixtures5_20261112/L3_w5d3_20261112/f40_20261112T114803Z/`，`summary.json` = **12/12 PASS**，`wall_actual_total=6.632s`。
- 墙参数：case=120s、whole=300s（`--approved-overrun`，approval-ref=`f38-W5D3-fixtures5-20261112`）、step=30s、stall=30s、parallel=1、no_window=true。
- 生成器内置：`time.monotonic` 整轮/单步 deadline、append 循环内步超时、临时目录 `finally` 清理；无固定长等待、无 spawn 可见窗、无按名 kill。
- 资源：adapter RSS ≤28.254MB、child RSS ≤17.117MB、avail ≥8142.5MB（≥6144MB）、`orphans=[]`；未启 dev/live、未碰共享核 4096 / 桥 / 23333、未跑 550k。

## 六、写面合规

- 只写：`test_reports/f38/fixtures5_20261112/L3_w5d3_20261112/**`；`modules/模块14_崔判官系统/evidence/oracle/_probes/{RT-H1-01..05,RT-H3-01..04,RT-NEW-01..02}.json`。
- 未写：`modules/**` 产品码（含 `oracles/executable.py`、`tests/**`）、`.trae/specs/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`、f34；未改 registry / YAML；未改 `RT-H0-04` 或任何他人 fixture。
- group lead 需知：`evidence/oracle/` 为并行共享写面，本叶运行期间观察到 `fixture_ready` 26→27（RT-U-15，L2 生产），已按“无 L3 case 进入 fixture_ready”判定，未触碰该文件。

## 七、未闭合项

1. 11 案的“label/面缺失”仍需产品侧落地机器可读标签/报告面（H1-05 `tstar_label`、H3-03 `b_label`、H1-03 `b_undecidable`、H3-02 `cross_sample_c/heavy_budget`、H3-01 预算分离、H3-04 detector k/ARL0、NEW-01 post-audit ESCALATE、NEW-02 drift soft-downweight）。
2. H1-01/H1-02/H1-04 需先有 τ_a/π 部分识别与因果 bounds 的实现面，才可能从 probe 升级。
3. 本叶不宣称 f38 / V1.1 / CP5 / FC 闭合；不代 GN-004、不代人类 `[V]`。

## 八、返回 group lead

- **本叶 task_id**：由 group lead 从 `task` 工具结果捕获（本叶不自报）；**未建下级**。
- **逐 case**：11/11 `undecidable`（见 §二表）；全部 `probe`；无 fixture。
- **任何 case 可 fixture？** 无。判据：必需 clause 至少一项无真实实现面/无机器标签，RED/GREEN 不可成对成立；W2-D7 / 11-10 报告结论**无需更新**。
- **wall / 资源**：6.632s（12 case），child RSS ≤17.117MB，avail ≥8142.5MB，orphans=0。
- **未闭合项 / 写面**：见 §六/§七；未触碰禁写面。
- **不宣称 f38 闭合。**
