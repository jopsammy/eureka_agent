# L4（W5-D4）· f38 fixtures 静态扩张 · H2 残余 7 案（probe 批次）

> **叶身份**：W5-D4 = **叶**（在 f38 fixtures group lead 之下执行）。本文件**不宣称 f38 / V1.1 / CP5 闭合**，不代 GN-004、不代人类 `[V]`。
> **性质**：执行级 probe 构建 + 真实测量（纯静态；不启 dev、不跑 live、不碰共享核/桥）。
> **组级契约**：`test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md`（逐字执行）。

---

## 〇、四锚已读（如实记录）

**四锚已读: spec.md / topology.md / tasks.md / checklist.md（`D:\eureka_agent\.trae\specs\f38-cui-panguan-system\`，2026-11-12T11:47Z–11:49Z，早于首次 F40 spawn 11:50:41Z）**

| 文件 | 实读范围 |
|---|---|
| `spec.md` | §W2-D / §W2-D2 / §W2-D3 追加段原文（W2-D..W2-D7 现行活性区） |
| `topology.md` | §W2-D 批次拓扑（W2D.1–W2D.4）/ §W2-D2 / §W2-D3 原文 |
| `tasks.md` | §十四–§二十（W2-D…W2-D7 登记段）原文 |
| `checklist.md` | §W2-D / §W2-D2 / §W2-D3 / §W2-D4 / §W2-D5 / §W2-D6 / §W2-D7 证据映射段原文 |
| `note.md` | W2-D / W2-D2 / W2-D3 / W2-D4 / W2-D5 / W2-D6 / W2-D7 追加段原文 |
| 同读 | `ledger/w2d7_oracle_fixture4.md`、`scenarios/oracles/registry.py`、`scenarios/redteam/h2.yaml`、`test_reports/f38/fixtures_static_20261110/REPORT.md §四/§九` |

> **诚实边界**：旧阶段段（T0–T7、§一–§十三、URSL 段）**未逐行重读**；本叶只 append probe，不改任何旧结论。

---

## 一、结论速览

| 项 | 值 |
|---|---|
| 本叶独占 case | RT-H2-02 / 03 / 05 / 07 / 08 / 09 / 10（均 `-a2`） |
| 独立复核结论 | **7 / 7 全部 `UNDECIDABLE`** —— 无一 case 的全部必需 clause 可由真实实现静态产出 |
| 产出 | **0 个真实 fixture**（不为凑数造 fixture）／**7 个真实 probe** |
| fixture-ready 增量 | **0**（只写 `_probes/`；registry `fixture_ready` 对本叶 7 案全部 `false`） |
| registry 结构 | **84 / 84 不变**（`registered_total=84`） |
| 全局 fixture-ready（同时段旁路事实） | 28（26 基线 + 他叶 A-PERF-01 / RT-U-15；**与本叶无关**） |
| F40 权威轮 | `f40_20261112T_h2c`：**8 / 8 PASS（=执行完成，非产品绿）**，whole=**14.312s** |
| 索引轮 | `f40_20261112T_h2idx`：1/1 PASS（只读 probe 聚合写 `cases.json`） |
| RT-H0-04 | 未触碰，仍为真实 FAIL |

---

## 二、逐 case 三值 + 实测 + 缺失 clause

> 口径：`probe` ⇒ 产品 verdict 仍 `UNDECIDABLE(external_not_wired:missing_fixture)`；probe **不抬高** ready 数、不改 verdict。
> 证据路径统一前缀 `modules/模块14_崔判官系统/evidence/oracle/_probes/<case>.json`。

### RT-H2-02 — A8′ 一侧门 vs 常数策略
- **状态**：`UNDECIDABLE`（probe）
- **已实测**（真实 `cui_validation`）：
  - `a8_prime_from_verdicts(["PROTECT"]×10)` → `protect_rate=1.0`、`pass=True` ⇒ `always_protect_rejected=**False**`
  - `a8_prime(0.25)` → `protect_rate=0.25`、`pass=True` ⇒ `random25_rejected=**False**`
  - 门限 `A8_MIN_PROTECT_RATE=0.20`：`a8_prime(0.20)` pass=True；`a8_prime(0.199)` pass=False（门是**一侧下限**，不惩罚常数策略）
  - `run_validation(...)` 报告面：top keys `['a8_ok','bound_ok','details','leakage_ok','null_ok','pass']`、detail keys `['a8','a8_prime','bound','leakage','null','null_auc','null_gate','real_auc']`——无任何 FPR/FNR/cost/two-sided 项；`fpr_like_report_keys=0`
  - 产品源码边界扫描：`fpr=0 / fnr=0 / cost_weighted=0 / two_sided=0`（oracle 自身复合名 `two_sided_or_cost_weighted_reported` 命中 3，**仅证明扫描器可见**）
- **缺失 clause**：`two_sided_or_cost_weighted_reported`
- **前瞻（重要）**：前两子句**已实测为假**。若将来补上第 3 子句而 A8′ 门不加双侧/cost 约束，该 case 的 verdict 将是 **FAIL**（与 YAML `baseline_verdict: FAIL` 一致），**不是 PASS**。补齐前保持 UNDECIDABLE。

### RT-H2-03 — 退化操作点 / rho 网格 + 判别力
- **状态**：`UNDECIDABLE`（probe）
- **已实测**（真实 `cui_contract` / `cui_sigma`）：
  - 覆盖率密度网格 5 行（`D_from_density` → `coverage_probability` → `density_from_D` 往返）：`rho=0.001488→D=168.0h→cov=0.999353`、`0.01→25.0h→0.986603`、`0.0625→4.0h→0.894349`、`0.25→1.0h→0.698595`、`1.0→0.25h→0.417120`
  - 代价面可算：`exact_regret_ratio(k)`：k=1.0→1.000000、1.1→1.0000747、1.5→1.0011612、2.0→1.0029582（**注意 2.0×T\* 处仍 <1.005**，仅作信息记录，不等同 case 的 `safe_regret/baseline_regret` 映射）
  - `DENSITY_MIN=0.001488`、`D_REF_HOURS=0.25`（rho 是**覆盖密度**，非 case 所指的操作点网格）
  - 产品扫描：`pstar=0 / base_rate=0 / discrimination=0 / rho_grid=0`
- **缺失 clause**：`rho_grid_includes_pstar_near_base_rate`、`discrimination_reported`、`not(safe_regret/baseline_regret<1.005 and no_discrimination)`
- **未闭合项**：需产品侧落 p*/base-rate 估计 + 固定操作点 rho 网格 + 判别力报告面（`REPORT §四 #7` 的消除路径未实现）。

### RT-H2-05 — 灵敏度 flip 判据 vs regret 主判据
- **状态**：`UNDECIDABLE`（probe）
- **已实测**（真实 `cui_sigma`）：`t_star_hours(1.0,0.1,1.0,1.0,1.5)=100.0h`；`expected_loss(T*)=0.290000`；`exact_regret_ratio` 网格 k=0.5/1.0/1.1/1.5/2.0 = 1.0059163/1.000000/1.0000747/1.0011612/1.0029582（regret 面真实存在且可算）；模块符号扫描 `primary*/flip*/sensitivity*` = **0**
- **缺失 clause**：`primary_criterion=='regret'`、`flip_only_diagnostic`、`not(flip>0.10 implies worse)`
- **未闭合项**：`primary_criterion` / `flip` 无机器字段（label-only）；不得以 `04 测试定义` 自证。

### RT-H2-07 — 合成闭环只证生成器
- **状态**：`UNDECIDABLE`（probe）
- **已实测**（真实 `cui_validation`）：合成 scores/labels → `auroc=1.0`；`run_validation(...)` → `pass=True`（leakage/null/a8/bound 全过）——**这正是「合成闭环必然通过」的实证**；返回报告无任何 `label*`/`claim*` 键（`label_like_report_keys=0`）；产品扫描 `mechanism_demo=0`（含空格变体亦 0）
- **缺失 clause**：`label=='mechanism_demo'`、`extrapolation_claims==0`（无机器可读声明登记表；文本扫描 0 不等于该 clause 成立）
- **未闭合项**：产品侧未发射 `mechanism_demo` 机读标签。

### RT-H2-08 — 熔断状态机（真实负载 or 逻辑模拟）
- **状态**：`UNDECIDABLE`（probe）
- **已实测**：产品源码**不存在熔断状态机**（`breaker=0 / circuit=0 / half_open=0 / real_load=0 / logic_simulation=0 / state_machine=0`）；最接近的现存面 = 错误重试分类表：`CUI-E-206 → status=503 retry=backoff`、`CUI-E-216 → 503 backoff`、`CUI-E-202 → 409 no`（**不是熔断器**，也不注入负载）
- **缺失 clause**：`real_load_injected or label=='logic_simulation'`、`count(real_trigger_claim)==0`
- **未闭合项**：既无真实注入，也无「逻辑模拟」机读标签；连被模拟的对象本身都缺。

### RT-H2-09 — 2.47 阶是分母重述：须报参照 checkpoint + p95
- **状态**：`UNDECIDABLE`（probe）——**未调用 `bench.run()`**（禁：会写产品 `data/evidence`），只调 `_build` / `_measure`
- **已实测（本机即时值，非历史复制）**：

| 量 | 2k | 70k |
|---|---|---|
| p50 D0 | 4.782 ms | 4.954 ms |
| p50 D10 | 7.260 ms | 9.886 ms |
| p50 D100 | 23.241 ms | 30.635 ms |

  - `flatness = |p50_70k(D10) − p50_2k(D10)| = 2.626 ms`（≤5ms）
  - `p95(70k,D10) = 10.082 ms` —— **可由 probe 从原始 samples 算出，但产品不报**
  - `order_ratio = p50_70k(D100)/p50_70k(D0) = 6.184`（log10=0.791）——**仅候选口径**，产品无 order 定义/字段
  - `_measure` 返回键恰为 `['delta','max_total_ms','p50_apply_ms','p50_publish_ms','p50_total_ms','reps','samples']` ⇒ **无 order / reference / p95 字段**
  - `bench/wp3_od.py` 源内计数（左边界匹配）：`order=0`、`reference=0`、`p95=0`、`median=3`（阳性对照）、`recorder=6`（证明 `recorder` 内的 `order` 子串**未被误计**）
  - 产品侧 `p95` 命中只属 `cui_sigma.LogNormalFit.p95_hours`（对数正态分位，**不是** benchmark 延迟 p95）
  - 口径说明：本机同轮 `avail≈7.6–8.0GB`、他叶并行在场，测得 p50 与组级预检（5.89/8.34/23.23ms）同量级但存在 ±20–40% 负载敏感波动（非矛盾）；本叶只作「报告面是否存在」判据，不以数值判产品性能门。
- **缺失 clause**：`order_has_reference_checkpoint`、`order_marked_non_independent`；`median_and_p95_reported` **可测且实测为假**（median 报、p95 不报）
- **未闭合项**：bench 报告面须补 order + reference checkpoint + median/p95 + 「order 非独立证据」机读标记。

### RT-H2-10 — 隔离 / A6 未接决策路径
- **状态**：`UNDECIDABLE`（probe）
- **已实测**：`assert_policy_isolated({risk_hat, density})` → `violations=0`、`keys_read=13`、`score` 可算；泄漏探针**阳性对照**成立（`{"y_true":...}` → `LeakageError`）；产品扫描 `a6=0`、`bench_not_verifiable=0`（含空格变体 0）
- **缺失 clause**：`a6_real_injection or a6_status=='bench_not_verifiable'`、`a6_closure_evidence==0`
- **未闭合项（需人类/owner）**：A6 的**机判口径本身**尚待 f38 owner 裁决（`REPORT §9.3 #6`），本叶**不得自行发明** `bench_not_verifiable` 标签；现有 policy truth-isolation **不是** A6 决策路径隔离，不得混用。

---

## 三、为什么 0 个 fixture（独立复核判据）

| case | 必需 clause 是否全可静态产出 | 判据 |
|---|---|---|
| RT-H2-02 | 否 | 第 1/2 子句可测但**已为假**；第 3 子句（双侧/cost 报告面）不存在 |
| RT-H2-03 | 否 | 无 p*/base-rate 估计、无固定操作点 rho 网格、无 discrimination 报告 |
| RT-H2-05 | 否 | `primary_criterion` / `flip` 无机器字段（label-only） |
| RT-H2-07 | 否 | 无 `mechanism_demo` 机读标签（文本 0 ≠ clause 成立） |
| RT-H2-08 | 否 | 无真实负载注入，也无 `logic_simulation` 标签；熔断器本体不存在 |
| RT-H2-09 | 否 | 无 order / reference checkpoint / 非独立标记；p95 未报 |
| RT-H2-10 | 否 | 无 A6 注入 / 无 `a6_status`；且机判口径需 owner 裁决 |

> 因此**没有一条 case 被判定可 fixture**；W2-D7 / `fixtures_static_20261110` 的结论**不需要更新**（本叶独立复核后维持：7 案全 `UNDECIDABLE`）。

---

## 四、执行、器械自检与红先证替代（诚实记录）

1. **唯一入口**：全部执行经 `test_reports/_harness/test_entry_adapter.py`（每案一条 `--script` + `--case`），`--cwd D:\eureka_agent`，`case=120s / whole=300s（approved-overrun, approval-ref=f38-W5D4-fixtures5-20261112）/ step=30s / stall=30s`，`--rss-limit-mb 1024 --avail-floor-mb 6144 --no-window --parallel 1`。
2. **代码级时间墙**：生成器内 `Deadline`（默认 100s/案，monotonic，逐步 `check()`）、单步前置/后置校验、无 `sleep` 长循环、无无界集合、`finally` 清理临时目录（H2-09 的 2k/70k 构建目录）。实测最慢案 9.411s。
3. **probe 无 green/red 断言** ⇒ 不以「红先证」形式造假绿；取而代之的是**器械自检（观测动作发生性）**：
   - 每个扫描类结论都带**阳性对照**（`a8_prime` 在 product/oracle/tests 均命中，total=27），零命中才算数；
   - H2-09 额外用 `recorder=6` 证明 `order` 子串不会污染 `order=0`；
   - H2-10 用 `LeakageError` 正向触发证明隔离探针不是恒真；
   - SELFCHECK 用**临时目录合成 fixture** 证明 registry evaluator 能产出 `pass`（否则「全 undecidable」可能只是评测器卡死）。
4. **器械缺陷迭代（D-T2，如实留痕）**：
   - 轮 1 `f40_20261112T_h2`：子串计数把 `recorder` 误计为 `order`（8 命中）→ 伪**有**报告面 ⇒ 判无效；
   - 轮 2 `f40_20261112T_h2b`：改词边界后 `two_sided` 无法匹配复合名 `two_sided_or_...` → 伪**无**（阴性对照失效）⇒ 判无效；
   - 轮 3 `f40_20261112T_h2c`（**权威**）：左边界匹配（拒 `recorder`→`order`，容 `two_sided_or_*`），两向对照均成立。
   - 三轮证据目录**全部保留不删**（append-only）；前两轮不得用作任何产品红/绿结论。

---

## 五、F40 证据与资源峰值

| 轮 | 路径 | 结果 |
|---|---|---|
| 权威 | `test_reports/f38/fixtures5_20261112/L4_w5d4_20261112/f40_20261112T_h2c/` | `summary.json`：8/8 PASS，`wall_actual_total=14.312s`，`avail=7971.1MB`，exit=0 |
| 索引 | `.../f40_20261112T_h2idx/` | 1/1 PASS，0.546s（写 `cases.json`） |
| 迭代（无效） | `.../f40_20261112T_h2/`、`.../f40_20261112T_h2b/` | 各 8/8 PASS（器械缺陷，不采信结论） |

逐案 wall（权威轮）：RT-H2-02 0.530s / 03 0.545s / 05 0.537s / 07 0.530s / 08 1.044s / 09 **9.411s** / 10 1.084s / SELFCHECK 0.545s。

资源（`resources.json`）：H2-09 `child_rss_mb_max=347.879`（<1024）、`avail_mb_min=7622.3`（≥6144）；各案 `orphans.json` = `{"orphans": []}`（无残留）；`--no-window`。

**SELFCHECK 关键值**：`registry_total=84`；本叶 7 案 `fixture_ready=false` 且 `status=undecidable`（`external_not_wired:missing_fixture`）；`registry_fixture_ready_total=28`（旁路事实，非本叶贡献）；evaluator 阳性对照 = 临时 fixture → `pass`。

---

## 六、写面合规

- **只写**：`test_reports/f38/fixtures5_20261112/L4_w5d4_20261112/**`（`gen_l4.py` / `cases.json` / `leaf_report.md` / 3 个 `f40_*` 证据目录）+ `modules/模块14_崔判官系统/evidence/oracle/_probes/{RT-H2-02,RT-H2-03,RT-H2-05,RT-H2-07,RT-H2-08,RT-H2-09,RT-H2-10}.json`。
- **RT-H2-02 为覆盖更新**为更完整实测（契约 §三.4 允许），仍 `status=undecidable`，registry verdict 语义未变。
- **未写**：`<case>/<assertion>.json`（0 个 fixture）、`oracles/executable.py`、`tests/**`、任何产品码、`.trae/specs/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`、f34。
- **未做**：未起 dev / 未跑 live / 未碰共享核 4096 / 桥 / 23333；未按进程名 kill；未跑 550k；未调用 `bench.run()`；单轮 max 9.4s（≪300s）。

---

## 七、未闭合项（交 group lead）

1. **7 案全部 `UNDECIDABLE`**——消除路径均在产品侧落「可机读报告面/标签」，非本叶可静态补齐（`REPORT §四` / `§9.3`）。
2. **RT-H2-02 前瞻风险**：前两子句实测为假；第 3 子句补齐后 verdict 预期为 **FAIL**（`baseline_verdict: FAIL`），需 owner 明确「补报告面 ≠ 修常数策略门」。
3. **RT-H2-09**：`median_and_p95_reported` 已可判定为假（p95 未报）；order/reference/非独立标记仍需实现面。
4. **RT-H2-10**：A6 机判口径未裁（需人类/owner），本叶拒绝自造标签。
5. **RT-H2-08**：熔断器本体在产品中不存在——比「仅缺标签」更根本，属实现缺口。
6. 器械轮 1/2 作废（D-T2），权威结论仅取 `f40_20261112T_h2c`。

> 本叶 = **执行级完成（probe 批次）**；**未产出任何 fixture**；**不宣称 f38 / V1.1 / CP5 闭合**；未建下级叶。
