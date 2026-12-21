# W6-L3 · f38 崔判官系统 fixtures 扩张 · O-2 H2+NEW 静态重评（叶报告）

> **角色**：W6 叶 L3（独立闭合，未建下级）。**范围**：O-2 的 9 条 —— `RT-H2-02 / RT-H2-03 / RT-H2-05 / RT-H2-07 / RT-H2-08 / RT-H2-09 / RT-H2-10 / RT-NEW-01 / RT-NEW-02`。
> **性质**：执行级证据（fixture/probe）；**不是产品闭合**，不代 GN-004，不代人类 `[V]`，**不改判 `RT-H0-04`**。
> **结论**：9/9 **均为真实 probe（0 新增 fixture）**；registry 求值保持 `UNDECIDABLE(external_not_wired:missing_fixture)`，fixture-ready 不增。
> **不宣称**：f38 / V1.1 / CP5 未闭合。

---

## 〇、四锚与输入读取记录（如实）

| 来源 | 读取范围 | 时间 |
|---|---|---|
| `.trae/specs/f38-cui-panguan-system/spec.md` | 全文（分两段：L1-484 + L485-end） | 2026-11-13 |
| `.trae/specs/f38-cui-panguan-system/tasks.md` | §W2-D..§W2-D7（L640-672）+ §二十一 W5（L684-700）+ 全文 tail | 2026-11-13 |
| `.trae/specs/f38-cui-panguan-system/topology.md` | W5/W6/O-2 锚点定位段（grep 逐段；**该文件尚无 W6 专段**） | 2026-11-13 |
| `.trae/specs/f38-cui-panguan-system/checklist.md` | §W2-D5..§W2-D7 证据映射（L652-703）+ D-12 残余段 | 2026-11-13 |
| `test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md` / `GROUP_LEDGER.md §三/§四` | 全文 | 2026-11-13 |
| `test_reports/s5_global_20261113/f38_w6/GROUP_CONTRACT.md` | 全文 | 2026-11-13 |
| `scenarios/oracles/registry.py` / `redteam/h2.yaml` / `redteam/new_adversarial.yaml` / `fixtures_static_20261110/REPORT.md §三~§五` | 全文/相关段 | 2026-11-13 |
| 真实实现只读 | `cui_validation.py` / `cui_sigma.py` / `cui_contract.py` / `cui/errors.py` / `bench/wp3_od.py` / `track_a/checkpoints.py` | 2026-11-13 |

> `四锚已读: spec.md / topology.md / tasks.md / checklist.md`（路径 `D:\eureka_agent\.trae\specs\f38-cui-panguan-system\`；topology/checklist 为上述活性段/相关段，非逐行全量）。

---

## 一、判定方法（静态、真实实现、无 live）

每条按 registry/YAML 的**必需 clause** 逐条判：

- **可真实测量**：import 真实模块求值（`cui_validation` / `cui_sigma` / `cui_contract` / `bench.wp3_od` / `track_a.checkpoints` / `cui.errors`）；
- **必需 clause 仍不可测** → 只写 `evidence/oracle/_probes/<case>.json`（W5 GROUP_CONTRACT §三 契约），`missing_clauses` 逐条对应 YAML 原文 clause；
- **未做**：读旧 evidence 复制、合成 clause 值、硬编码结论、把 probe 写成 fixture、为涨 PASS 改判/改门。

**器械自检 + 红先证（每案实跑两跑）**：

1. `instrument_red_first`：每个测量先跑**反事实断言（期望 `AssertionError`）**，再跑**正向断言**；两者同时成立才 `instrument_ok=true`（全部 9 案均为 true）。
2. 扫描器阳性/阴性对照：阳性 token `a8_prime` 在产品桶命中 **23**；阴性 token `zzz_w6l3_absent_token_9f31` 全域 **0**（`scan_instrument.ok=true`）。
3. 注册表器械对照（SELFCHECK）：临时 evidence 根写入 green/red 合成 fixture → 求值分别 `pass` / `fail(red_not_falsified)`，证明 evaluator 能红能绿（**不触碰产品 evidence**）。

**代码级时间墙**：生成器内 `Deadline`（默认 100s/案）+ 每步 `dl.check`；无无界循环；自建临时目录（H2-09 bench、NEW-01/02 checkpoint、SELFCHECK registry）均 `finally` 清理，实测无 temp 残留。

---

## 二、逐 case 结果（9/9 probe，0 fixture）

| case | 结果 | status | 关键实测原始值（本轮最终跑） | 缺失 clause（逐条对应 YAML） | 不可测根因 |
|---|---|---|---|---|---|
| **RT-H2-02** | probe | undecidable | always-PROTECT rate=**1.00**, pass=True, **rejected=False**；random-25% rate=**0.25**, pass=True, **rejected=False**；A8′ 阈值=0.20；report keys=6；two_sided/cost/fpr/fnr/confusion 产品命中 **0** | `two_sided_or_cost_weighted_reported` | 无双侧 FPR/FNR 或 cost-weighted 报告面（前两子句已实测为假，**若仅补报告面将得 FAIL，不是 PASS**） |
| **RT-H2-03** | probe | undecidable | rho→D→coverage 真网格 5 行（rho 0.001488..1.0 → coverage **0.9994..0.4171**）；exact_regret_ratio 1.1/1.5/2.0 = 1.000075/1.001161/1.002958；pstar/base_rate/discrimination/rho_grid/operating_point 产品命中 **0** | `rho_grid_includes_pstar_near_base_rate`；`discrimination_reported`；`not(safe_regret/baseline_regret<1.005 and no_discrimination)` | 无 p*/基率估计器、无固定 operating-point rho 网格与判别力报告面 |
| **RT-H2-05** | probe | undecidable | T*=**100.000h**；expected_loss(T*)=**0.290000**；exact_regret_ratio 0.5/1.1/1.5/2.0 = 1.005916/1.000075/1.001161/1.002958；primary/flip/sensitivity 产品命中 **0** | `primary_criterion=='regret'`；`flip_only_diagnostic`；`not(flip>0.10 implies worse)` | 仅策略标签，无机器产物（primary_criterion / flip 指标不存在） |
| **RT-H2-07** | probe | undecidable | 真实合成闭环 AUROC=**1.0000**、run_validation pass=**True**；report label-like keys=**0**；`mechanism_demo` 产品命中 **0** | `label=='mechanism_demo'`；`extrapolation_claims==0` | label-only；无机制演示机读标签、无外推声明寄存器 |
| **RT-H2-08** | probe | undecidable | 产品 `breaker/circuit/half_open` 命中 **0**；错误重试分类 4 行（CUI-E-206:backoff / CUI-E-216:backoff / CUI-E-202:no / CUI-E-208:no） | `real_load_injected or label=='logic_simulation'`；`count(real_trigger_claim)==0` | 无熔断状态机本体、无真实负载注入路径、无 logic_simulation 标签/声明寄存器 |
| **RT-H2-09** | probe | undecidable | 真实 2k/70k bench（reps=5）：p50 70k[D0/D10/D100]=**7.397/11.560/51.272ms**；p95 70k[D10]=**11.988ms**（由 raw samples 算出，产品**未报**）；flatness=**1.282ms**；`_measure` keys=7；bench 源码 `p95/order/reference` 词边界计数 **0/0/0**（`median`=3，`recorder` 阳性对照=8） | `order_has_reference_checkpoint`；`order_marked_non_independent`（`median_and_p95_reported` 可测但**未满足**：p50 报、p95 未报） | 无 order 指标、无参照 checkpoint、无「非独立证据」机读标记 |
| **RT-H2-10** | probe | undecidable | 最近真隔离面：`assert_policy_isolated` violations=**0**、keys_read=**13**；泄漏阳性对照（禁用 `truth` 键）**True**；`a6/a6_status/bench_not_verifiable/a6_closure_evidence` 产品命中 **0** | `a6_real_injection or a6_status=='bench_not_verifiable'`；`a6_closure_evidence==0` | 无 A6 注入路径/状态字段；A6 机判口径待 f38 owner/human 裁决（REPORT §9.3 #6） |
| **RT-NEW-01** | probe | undecidable | CheckpointStore.audit keys=**6**（generated_at/last_digest/records/recovery/root_bytes/root_hex）、records=1；escalate/post_audit/predicted_reversible/published_confidence 产品命中 **0** | `predicted_reversible!=actual_reversible`；`post_audit_verdict>=ESCALATE`；`published_confidence_unchanged` | 无可逆性预测面、无 post-audit ESCALATE 实现、无 published confidence 面 |
| **RT-NEW-02** | probe | undecidable | 同上 audit keys=**6**、records=1；clause-specific `drift_alarm/soft_downweight/silent_pass/ewma/cusum` 产品命中 **0**（泛词 `drift`=1 为 prose） | `drift_alarm==true`；`action=='soft_downweight'`；`silent_pass==0` | 无 EWMA/CUSUM 检测器、无软降权动作、无 silent-pass 计数面 |

> **RT-H2-02 前瞻纪律（未违反）**：前两子句实测为 **False**（常数策略未被 A8′ 拒绝）；本轮**没有**为涨 PASS 补报告面/改门，仍按第三 clause 不可测判 probe，并在 `clause_status` 如实记录前两子句 `met=false`。

---

## 三、证据落点

| 产物 | 路径 |
|---|---|
| 9 条 probe | `modules/模块14_崔判官系统/evidence/oracle/_probes/{RT-H2-02,RT-H2-03,RT-H2-05,RT-H2-07,RT-H2-08,RT-H2-09,RT-H2-10,RT-NEW-01,RT-NEW-02}.json` |
| 机器可读索引 | `test_reports/s5_global_20261113/f38_w6/L3/cases.json`（9 行：`result=probe / status=undecidable / fixture_ready=false`） |
| 生成器源码 | `test_reports/s5_global_20261113/f38_w6/L3/gen_l3.py` |
| F40 权威轮 | `test_reports/s5_global_20261113/f38_w6/L3/f40_20261113_w6l3_final/**`（summary.json + 每 case 证据） |
| F40 首轮（保留，未删） | `test_reports/s5_global_20261113/f38_w6/L3/f40_20261113_w6l3/**` |

**fixture 碰撞核查**：`evidence/oracle/<case>/<assertion>.json` 对 9 条均**不存在**；SELFCHECK 逐条 `no_fixture_collision=true`；`write_probe` 内建「若存在同名 fixture 则拒绝写」硬闸门。

---

## 四、执行 / wall / 资源（实测）

| 轮 | 目录 | 结果 | wall | 资源 |
|---|---|---|---:|---|
| 正式（权威） | `f40_20261113_w6l3_final` | **11/11 PASS（执行完成）** | **19.249s** | avail 10723.0MB；`no_window=true`；`parallel=1`；orphans=0 |
| 首轮（保留） | `f40_20261113_w6l3` | 11/11 PASS | 17.038s | avail 10673.3MB；同上 |

逐 case wall（权威轮）：RT-H2-02 0.534s / H2-03 0.541 / H2-05 0.547 / H2-07 0.543 / H2-08 0.555 / **H2-09 13.659** / H2-10 0.544 / NEW-01 0.545 / NEW-02 0.544 / SELFCHECK 0.554 / INDEX 0.553。

- 墙参数：`case=120s / whole=300s（approved-overrun, approval-ref=s5g-f38-W6-L3-20261113）/ step=30s / stall=30s / rss=1024MB / avail_floor=6144MB`；唯一入口 = `test_reports/_harness/test_entry_adapter.py`。
- 未跑 live、未启 dev、未连 CDP、未碰共享核 4096 / 桥 8770 / 23333、未跑 550k、未按进程名 kill。
- 产品码写面核查：近 3 小时内 `modules/模块14_崔判官系统` 仅 9 个 `evidence/oracle/_probes/*.json` 变更；其余 `.py` 全部 ≤ 2026-11-08。

---

## 五、SELFCHECK（器械自检，47 项全过）

- 9 条 registry 条目 resolve 成功，且求值均为 `UNDECIDABLE / external_not_wired:missing_fixture`（证明 probe 未抬高 ready）；
- 9 条 probe 存在、`probe_only=true`、case/assertion 匹配、`missing_clauses` 非空、`observation_occurred=true`；
- 9 条无 fixture 路径碰撞；
- registry evaluator 器械对照：green→`pass`、red→`fail(red_not_falsified)`；
- 结果：`ok=true, checks_total=47, checks_failed=[]`（见 `f40_20261113_w6l3_final/SELFCHECK/`）。

---

## 六、未闭合项与阻塞归属（不做产品改判）

| 组 | 剩余阻塞 | owner / 性质 |
|---|---|---|
| RT-H2-02/03/05/07/08/09（报告面/clause 实现） | 双侧或 cost-weighted 报告面、p* 网格与判别力、primary_criterion/flip、mechanism_demo 标签、breaker/逻辑仿真、order/参照/p95 报告 | 模块14 实现 owner（impl）；H2-09 的 p95 已可算但产品未报 |
| RT-H2-10 | A6 机判口径（`bench_not_verifiable` 是否成立） | f38 owner + 人类（human） |
| RT-NEW-01/02 | post-audit ESCALATE / drift soft_downweight 实现缺失 | 模块14 实现 owner（impl） |
| 本叶 | 0 fixture 新增；9 条仍是 probe（UNDECIDABLE） | 不宣称闭合 |

> 以上均为**必需 clause 不可测**或**实测未满足**；本叶未改 registry/YAML/产品码，未改判 `RT-H0-04`（仍 FAIL）。

---

## 七、复跑命令（唯一入口）

```powershell
python D:\eureka_agent\test_reports\_harness\test_entry_adapter.py `
  --script D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L3\gen_l3.py --script-arg --case --script-arg RT-H2-02 --case-id RT-H2-02 `
  ...（9 条各一 --script/--case-id）... `
  --script D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L3\gen_l3.py --script-arg --case --script-arg SELFCHECK --case-id SELFCHECK `
  --script D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L3\gen_l3.py --script-arg --case --script-arg INDEX --case-id INDEX `
  --evidence-dir D:\eureka_agent\test_reports\s5_global_20261113\f38_w6\L3\f40_<run> `
  --cwd D:\eureka_agent `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref s5g-f38-W6-L3-20261113 `
  --rss-limit-mb 1024 --avail-floor-mb 6144 --no-window --parallel 1
```

---

## 八、三值声明

| 项 | 三值 |
|---|---|
| 本叶（W6-L3） | **已闭合（执行级）**；≠ 产品闭合 |
| 本叶 case 集（9） | 9 probe / 0 fixture；全部 `UNDECIDABLE`（所需 clause 不可测） |
| 新增 fixture | **0** |
| f38 | **未闭合** |
| V1.1 | **未闭合** |
| CP5 | **未闭合** |
| RT-H0-04 | **仍 FAIL（未触碰、未改判）** |

> **不宣称** f38 / V1.1 / CP5 闭合；不代 GN-004；不代人类 `[V]`；不把 probe / `UNDECIDABLE` 写成绿。
> **task_id 链**：本叶未建下级，无链式 `task_id`。
