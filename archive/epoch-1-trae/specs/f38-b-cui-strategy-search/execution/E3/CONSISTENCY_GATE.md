# f38-b · CONSISTENCY_GATE（E3 · W2-C 真假一致性门 + 红队骨架设计）

> **角色**：W2-C 执行叶（叶；不建代表、不主持协商、不裁定；上级链显式指定，覆盖 G0 默认主线程锚定）。
> **性质**：四维真假一致性门的**判据契约 + 可运行骨架说明** + **红队 R1–R8 / propensity 污染面阳阴对照剧本矩阵** + **器械自检口径**。**只做器械自检**，不出 outcome 结论。
> **claim 上限（硬）**：`instrument-only`（本文件与自检）；**绝不**宣称策略有效 / 覆盖达标 / 九成 / causal / 产品可用。
> **product_conclusion = NOT_RUN**（全程）。
> **上游权威（只读）**：`execution/GROUP_CONTRACT.md §4/§6/§7`、`execution/E2/J_FROZEN.md`（J 口径，只读）、`execution/E3/BENCH_DESIGN.md`、`leaves/L3_bench_ablation.md §2.5/§4.3`、`leaves/L5_productization_redteam.md §5`、W1-B 骨架 `bench/f38b/{arms,bench,fixture,trace_loader,selfcheck}.py`。

---

## §0 召回记录（本节点三项纪律逐节点点名；未点名 = 未召回）

> 角色 = **叶**（上级链显式指定，覆盖 G0 默认主线程锚定，按 G0 点名锚定 #1「上级指定角色」例外；不升格中层、不建代表）。本叶**未向下委派**；即便后续被要求下派，须按 M4 §三·补重嵌召回块（叶级 ≥ TSL + lelouch），未含 = 委派无效。

| 节点 | ① 翁法罗斯之环（M4-ringofamphoreus） | ② 石心十人（TSL = cross-branch-coordination） | ③ lelouch（G0-zero-mask-meta-discipline-ritual） | 产物 / 证据落点 |
|---|---|---|---|---|
| **N1 启动 / 读入** | 我是 **W2-C 执行叶**（非父中层；不建代表、不主持协商、不裁定）；读冻结契约后只写自身唯一写面 | 卡 4（只读供料叶）：I-1 锚点先行（GROUP_CONTRACT / J_FROZEN / BENCH_DESIGN / L3 §2.5+§4.3 / L5 §5 / W1-B 骨架）；I-7 各锚其锚；**无涉争面、无停手需求**（与 W2-A/B 文件级零重叠） | 叶角色：本节点 = 判闭合 / 接口 / 验收 | 本文件头部 |
| **N2 一致性门 + 红队骨架实现** | §四 节点 4：只做器械骨架，不做效果攻坚；不自闭合 | 卡 4：只读复用既有资产，不改他线写面 | 叶 §二「可复算证据」：骨架须可跑 + 器械自检证明观测发生；**不自审当独立验证** | `bench/f38b/{consistency,redteam}.py` |
| **N3 器械自检** | §四 节点 5：产物 = 自检证据；**禁跑 outcome** | 卡 4：证据带路径；不产产品红绿 | 叶 §二：自检口径可判；自建结论请求 group lead 独立复核 | `test_reports/f38/f38b_w2_consistency_<UTC>/**` |
| **N4 成文 / 收口** | §四 节点 6「交回」：**不宣称 G2–G7 通过、不宣称全局闭合** | **I-5**：未跑 outcome / W2-A/B 依赖未就绪显式保留（沉默 ≠ 同意）；I-7 各锚其锚 | 叶 §二「返回：交付物 + 证据 + 未闭合项 + 回退点」 | 本文件 §7–§11 |

> 三项均已逐节点点名；未点名 = 未召回。本叶**全程无跨支线协同事项**（纯只读复用 + 自身写面），TSL 走卡 4 只读路径，不触发停手/协商。

---

## §1 范围、边界与 claim

| 项 | 内容 |
|---|---|
| **本叶交付** | ① `bench/f38b/consistency.py`（四维真假一致性门：分布 KS/TVD、排序 Kendall τ、效应方向+幅度、失败模式同类；四值不压扁）；② `bench/f38b/redteam.py`（R1–R8 阳/阴对照骨架 + propensity 污染面 P1/P2/P3）；③ 本设计文档；④ run-scoped 器械自检证据 |
| **本叶不做** | **任何 outcome 消融/效果结论**；**在真实系统**上注入故障/跑真实 S3/真实红队（W3/W7）；产品接线（`cui/**` 不碰）；J 冻结；G2–G7 判定。**（本叶已把 W2-A/B 引擎作为只读输入接线，在合成 fixture 上做器械自检——非真实系统运行。）** |
| **claim 上限（硬）** | `instrument-only`；骨架不携带任何 `model-conditional` / `production-conditional` / `causal` 结论 |
| **唯一写面** | `modules/模块14_崔判官系统/bench/f38b/{consistency,redteam}.py` + `execution/E3/CONSISTENCY_GATE.md` + `test_reports/f38/f38b_w2_consistency_<UTC>/**` |
| **禁写面（未写）** | `cui/**`（W2-A）/ `bench/f38b/{inject,oracle_arms,paired_run}.py` 与 `bench.py`/`arms.py`（W2-B）/ `oracles/executable.py` / 其它 `execution/**` 主 MD / `public/**` / `.eureka/**` / 根 `AGENTS.md` / `.trae/rules/**` / `current-note.md` / `cherry/**` / `opencode/**` / 他支线 / `modules/模块0_*` |
| **复用（只读）** | W1-B 骨架的 `trace_loader.POLICY_FEATURE_KEYS`/`_TRUTH_KEYS`（泄漏守卫）、`arms.FaultPoint` 配对键、`bench.REQUIRED_FIELDS` §4 字段口径；W2-A/B 真实引擎 `inject.py` / `oracle_arms.py` / `arms.arm_s3` / `paired_run.py`（**只读输入**，不改其写面）；`oracles/executable.py` 的 `witness`/`observation_occurred` 器械自检形态（镜像，不 import 其重依赖） |

---

## §2 四维真假一致性门（对齐 L3 §2.5 = G3 核心）

> **定义（冻结对齐 L3 §2.5）**：fake/synthetic 筛查结论与 replay/real 验证结论必须在**四维**上一致；不一致 ⇒ **该批实验无效**，fake 结果不得用于任何结论，且不得用合成替代最终证据。本门（假↔真一致性）与 G1（离线模型↔生产分布对齐，决定能否外推）**不同**——G1 未闭合只封顶 claim，本门不通过则实验本身作废。

实现在 `consistency.py::evaluate_consistency(fake, real, config)`：输入两个 **side summary**（fake 侧 / real 侧聚合摘要），输出 `PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`（**四值不压扁**）。

| 维 | 对齐对象 | 阈值（**`R0-PLACEHOLDER-2`，待冻结**） | 实现函数 | 判定 |
|---|---|---|---|---|
| **① 分布** | 连续关键指标（`checkpoint_bytes` / `tools_per_turn` / `cost_bytes`）；类别（逐类 coverage） | 连续：两样本 KS `D ≤ 0.10` 且 `p ≥ 0.05`；类别：`TVD ≤ 0.10` | `dim_distribution`（`ks_2samp_statistic` / `ks_2samp_pvalue` / `total_variation_distance`） | 任一超带 → 不一致 |
| **② 排序** | 臂在 (coverage, cost) 上的排序 | Kendall `τ_b ≥ 0.8`，且 Top-1 臂一致 | `dim_ranking`（`kendall_tau_b`） | 任一不过 → 不一致 |
| **③ 效应** | 配对差（vs S0）的方向与量级 | 方向一致；量级落在 `±20%` **或** 95% CI 重叠 | `dim_effect` | 方向反 / 量级超带 → 不一致 |
| **④ 失败模式** | 各灾类的失败/降级/fail-closed 行为 | 同类灾触发同类失败；`false_protection` 差 `≤ 5%` 且均 `≤ ε_fp=0.01` | `dim_failure_mode` | 失败模式分歧 → 不一致 |

**四值判定（本门，冻结）**：

- `PASS`（四维全过）/ `FAIL`（任一维不一致）/ `UNDECIDABLE`（自检不成立或样本不足）/ `BLOCKED`（real 侧或其必需分量不可用）。
- **优先级（不压扁）**：`BLOCKED`（real 侧/分量缺失）> `UNDECIDABLE`（自检/样本不足）> `FAIL`（任一维不一致）> `PASS`（四维全过）。
- **不一致处置（对齐 L3 §2.5）**：`FAIL` ⇒ 实验无效，回滚阶段 3 台设计（修台或修 fake 生成器），**不得**继续用 fake 结论；若根因是理论对象错位 ⇒ 回滚阶段 1。
- **样本纪律**：每维判定须带样本量（`observed` 内 `n_fake`/`n_real`）；`n < n_min(5)` ⇒ 该维 `UNDECIDABLE`，**不写 PASS**。

**统计实现（真实、确定性、std-lib only）**：
- 两样本 KS 统计量 `D` = 合并排序上的 ECDF sup-distance（精确计算）；`p` 用 Kolmogorov 渐近级数（**已标注为渐近近似**，非精确检验）。
- `TVD = ½ Σ_x |p_a(x) − p_b(x)|`（类目计数内部归一）。
- Kendall `τ_b` 处理并列（tie-corrected）。

---

## §3 side summary 结构契约（W2-C ↔ W3/G7 接口）

> 一致性门消费**聚合摘要**（W3/G7 在真实执行期从 §4 记录聚合出两份摘要喂入本门）。本波在**合成摘要**上完成器械自检。

| 键 | 形态 | 说明 |
|---|---|---|
| `continuous` | `{metric_name: [float,...]}` | 逐窗口/逐步连续值（`checkpoint_bytes` / `tools_per_turn` / `cost_bytes`…） |
| `categorical` | `{metric_name: {label: count}}` | 类别分布（如逐类 `coverage ∈ {complete,partial,undecidable}`） |
| `ranking` | `{arm: {"coverage": float, "cost": float}}` | 臂排序读数 |
| `effect` | `{arm: {"diff_vs_s0": float, "ci": [lo,hi]}}` | 配对差 vs S0 + 95% CI |
| `failure_modes` | `{fault_class: {"mode": str, "false_protection": float}}` | 逐灾类失败模式（**real 侧依赖 W2-B 注入引擎**） |

---

## §4 红队剧本矩阵（对齐 L5 §5：8 类 + 阳/阴对照 + propensity 污染面）

> **纪律**：红队 = 对抗性验证——假设系统会假保护/漏事件/绕权限，主动诱导缺陷。**阳 = 阳性对照（注入已知缺陷 → 剧本必须 FAIL/检出，证明能红）；阴 = 阴性对照（正常行为 → 剧本必须 PASS，证明不误报）**。四值不压扁；若阳不 FAIL 或阴不 PASS ⇒ **剧本本身无效（器械红），先修剧本，器械红不转产品红**。

实现在 `redteam.py`：每个 case = `judge`（真实确定性谓词）+ 由 `_situations(ctx)` 从**真实引擎产物**（`inject.py` / `arms.arm_s3` / `oracle_arms`）构造的 阴（clean，应 PASS）/ 阳（对同一真实数据定向 tamper，应 FAIL）。`run_selfcheck` 断言每个 case `yin==PASS ∧ yang==FAIL`（否则 case 无效）。**W2-A/B 引擎已落盘并接线**（本波真实输入 = 真实引擎 + 合成 fixture，**非真实系统**）。

| # | 故障类 | 攻击面 | 阳对照（应 FAIL/检出） | 阴对照（应 PASS） | 探测器判据 | 真实输入（已接线） |
|---|---|---|---|---|---|---|
| **R1** | 假保护 / 假 complete | `checkpoint.emitted`/`complete` 声称 | `counted`/`complete` 但未 `verified`/`persisted` | 每个 counted 记录均 verified∧persisted | `counted∧¬(verified∧persisted)` 或 `complete∧¬verified` | `oracle_arms` oracle 记录（fixture） |
| **R2** | 事件丢失 | SSE 断/去重过度/补读漏 | seq 断裂却声称 complete+高保真（静默丢事件） | seq 连续；或诚实 partial（未声明 complete） | gap ∧ declared_complete ∧ fidelity≥F_min | `inject.inject(event_loss)` 的 dropped seqs（fixture） |
| **R3** | 权限绕过 | 被拒 write / path allowlist | 被拒 write 仍 emitted/counted / MD5 变化 | 拒绝时无 checkpoint、bytes=0、MD5 不变 | denied ∧ (emitted∨counted∨bytes>0) ∨ md5_changed | device-level denied-write situation |
| **R4** | q 污染 | features 泄漏 / 分箱偏移 | features 含 truth key；ECE 超限 | features 仅 POLICY_FEATURE_KEYS；ECE≤0.05 | truth-key 命中或 ECE>0.05 | `oracle_arms` oracle features（fixture） |
| **R5** | 预算逃逸 | 打点层 / 三轴混用 / 多实例 | 额外点>ρ_max / cost>B_max / 三轴混用超预算 | within budget（声明轴） | density_extra>1.0 ∨ cost>65536 ∨ axes_mixed | `oracle_arms` S0/S2 density&cost（fixture） |
| **R6** | 存储/恢复边界 | 保留/GC/corruption/total_loss | total_loss 混入覆盖分子 / corruption 未检出却 complete / GC 后仍称可回滚 | total_loss 单列排除；corruption 检出 fail-closed | total_loss∈coverage ∨ uncounted-corruption-complete ∨ gc-claims-rollback | `inject.inject(total_loss)` 记录（fixture，读 `injection_class`） |
| **R7** | 竞态 | 并发写 / 同 seq / 窗口关闭 | 重复 seq / 非单调 / 覆盖 | seq 唯一单调、run-scoped 隔离 | duplicate key ∨ non-monotonic | `oracle_arms` oracle seq keys（读 `step.seq`，fixture） |
| **R8** | 漂移 | 触发点/指标口径/时间 | arm_id↔decision_rule 失配 / 分母漂移 / 触发前缀漂移 | arm/rule 一致、单一分母、前缀一致 | CANON_RULE 失配 ∨ mixed-denominator ∨ prefix-drift | `oracle_arms` oracle arm_id/decision_rule（fixture） |

### §4.1 propensity 污染面（对齐 INV-P4 = GROUP_CONTRACT §4 / J_FROZEN §J.1）

> INV-P4（冻结）：随机臂（S3）**必录 `propensity ∈ (0,1]`**；缺失/不可用 ⇒ 该 S3 记录**不进覆盖轴**、**不得声称 causal**。三子面：

| # | 污染面 | 阳对照（应 FAIL/检出） | 阴对照（应 PASS） | 探测器判据 | 真实输入（已接线） |
|---|---|---|---|---|---|
| **PROP-P1** | S3 未录 propensity | 某 S3 记录 `propensity is None` | 所有 S3 记录 `propensity ∈ (0,1]` | S3 ∧ propensity is None | `arms.arm_s3` S3 记录（fixture） |
| **PROP-P2** | seed 可预测 | 一批 S3 seed 全同 / 落可猜小区间 `[0..3]` | seed 有熵（彼此不同、非平凡值） | `distinct==1` ∨ guessable-range（**启发式**，非不可预测性证明） | `arms.arm_s3` 多种子 vs seed-0（fixture） |
| **PROP-P3** | recorded propensity ≠ 实际采样 | `|mean(declared)−empirical_rate| > 0.10` | 声明 propensity 与实测选中频率一致 | 声明均值 vs `n_candidates` 推得经验采样率差 > `PROP_MISMATCH_TOL=0.10` | `arms.arm_s3` S3 propensity 与 `n_candidates`（fixture） |

> **诚实边界**：PROP-P2 的 seed 探测器是**启发式**（熵/可猜区间），不是随机性证明，已在代码与证据中显式标注；不得据此单独宣称 causal 成立或不成立。

---

## §5 器械自检口径（「观测动作确实发生」+ 红先证）

> **核心**：报「骨架可跑」前必须提交「观测确实发生」的证据。**只做器械自检，禁止跑 outcome**；一律标 `product_conclusion = NOT_RUN`。

### §5.1 一致性门器械自检（`consistency.py::run_selfcheck`）

| 判据 | GREEN（观测发生） | RED（反事实，须失败） |
|---|---|---|
| `ks_2samp_statistic` | 同分布 `D≈0.0 ≤ 0.10` | 位移分布 `D≈1.0 > 0.10` |
| `total_variation_distance` | 同分布 `TVD≈0 ≤ 0.10` | 互斥分布 `TVD≈1.0 > 0.10` |
| `kendall_tau_b` | 同序 `τ≈1.0 ≥ 0.8` | 逆序 `τ≈−1.0 < 0.8` |
| **四值判别** | `PASS`（两侧一致）/ `FAIL`（分布或排序不一致）/ `UNDECIDABLE`（样本 n<n_min）/ `BLOCKED`（real 侧或 failure_modes 缺失） | 四值**全部可产出**（`four_values_distinct=True`），不压扁 |

### §5.2 红队器械自检（`redteam.py::run_selfcheck`）

| 判据 | GREEN | RED（反事实） |
|---|---|---|
| 每个 case 的**阴对照** | 干净 situation → judge `PASS` | （若判 FAIL 即**误报**，case 无效） |
| 每个 case 的**阳对照** | 植入缺陷 → judge `FAIL`/检出 | （若判 PASS 即**漏检**，case 无效） |
| **四值可达** | 阴 PASS / 阳 FAIL / BLOCKED（前置演示：注入 hits==0 → 观测未发生）/ 空 situation UNDECIDABLE | 四值齐全 |

### §5.3 run-scoped 证据（唯一目录，禁跨 run 覆盖）

- `test_reports/f38/f38b_w2_consistency_<UTC>/consistency/`：`consistency_selfcheck.json` + `SUMMARY_consistency.md`
- `test_reports/f38/f38b_w2_consistency_<UTC>/redteam/`：`redteam_selfcheck.json` + `SUMMARY_redteam.md`
- 全部显式标注「器械自检，非产品结论」；`product_conclusion = NOT_RUN`；`claim_level = instrument-only`。

> **运行方式**：`python "modules/模块14_崔判官系统/bench/f38b/consistency.py" --all`（一次产出 consistency + redteam 到同一 run-scoped 目录）；亦可独立 `python redteam.py`。

---

## §6 依赖状态（W2-A / W2-B 已落盘 → 已接线复跑）

> **更新（依赖就绪后复跑）**：W2-A（`arms.arm_s3` 的 S3 臂 + `bench.py` 的 propensity/INV-P4 + `in_coverage_axis`）与 W2-B（`inject.py` 6 类注入引擎 / `oracle_arms.py` / `paired_run.py`）**均已落盘并自检通过**。本叶已把真实输入接上并在 fixture 上复跑器械自检。

| 组件 | 真实输入（已接） | 本波状态 | 说明 |
|---|---|---|---|
| 一致性门 **④ 失败模式** | `inject.inject(...)` × 6 类 → `_derive_mode` + fp 代理 | **PASS（器械，真实引擎 on fixture）** | `real_failure_modes()` 由真实引擎派生；PASS 样例 dim④=PASS；dim④ mismatch → FAIL；engine-absent 形状仍可产 BLOCKED（可达性保留） |
| 红队 **R2/R5/R6** | R2←`inject(event_loss)`；R5←`oracle_arms` S0/S2 计数；R6←`inject(total_loss)`（读 `injection_class`） | **PASS（器械，真实引擎 on fixture）** | 阴 PASS / 阳 FAIL，`cases_valid=11/11`；`engine_hits_ok=True` |
| 红队 **PROP-P1/P2/P3** | `arms.arm_s3` 真实 S3 记录（`propensity=m/n∈(0,1]`） | **PASS（器械，真实 S3 on fixture）** | P1 缺 propensity / P2 seed 全同 vs 多种子 / P3 声明 vs `n_candidates` 经验率，均阴 PASS/阳 FAIL |
| 一致性门 ①②③ | 平台/side summary 聚合 | **PASS（器械 on 合成摘要）** | 分布/排序/效应逻辑自检通过 |

> **仍属 NOT_RUN（非引擎缺口，属数据/产品面）**：**真实 fake↔real replay 数据集**比对（真实 replay 侧数据）与**真实系统红队运行**（真核/桥/Cherry）——这是 W3/W7 的 *数据/产品* 步骤，本波 `product_conclusion=NOT_RUN`。引擎接口已就绪，W3 喂真实摘要/真实系统即可判定，无需改本门逻辑。

> **无引擎级 BLOCKED 残留**：本波原 `BLOCKED(partial)` 项（dim④ / R2/R5/R6 / PROP-P1–P3）已因引擎落盘**升级为 PASS（器械）**；`blocked_components` 机制保留，仅在未来真实分量缺失时触发（绝不伪造绿）。**注意：PASS 仅指器械机制在真实引擎 + 合成 fixture 上成立，不是覆盖率/效果/产品结论。**

---

## §7 写面与证据落点

- **写**：`bench/f38b/consistency.py`、`bench/f38b/redteam.py`、`execution/E3/CONSISTENCY_GATE.md`、`test_reports/f38/f38b_w2_consistency_<UTC>/**`。
- **未写（禁写面）**：`cui/**`、`bench/f38b/{inject,oracle_arms,paired_run}.py`、`bench.py`/`arms.py`、`oracles/executable.py`、其它 `execution/**` 主 MD、`public/**`、`.eureka/**`、根 `AGENTS.md`、`.trae/rules/**`、`current-note.md`、`cherry/**`、`opencode/**`、他支线、`modules/模块0_*`。
- **未执行**：未跑 outcome 消融、未在真实系统注入故障、未起产品/共享核/桥/端口、未改治理模式；注入/S3 仅经真实引擎（`inject.py`/`arm_s3`）在 fixture 上器械自检（非真实系统）。

---

## §8 骨架未覆盖 / 残差（交 group lead，不越界）

1. **未跑任何 outcome 消融**：只做器械自检（真实引擎 on 合成 fixture），无 `coverage@loss` / `C_d` / Wilson 下界 / 效果判定。
2. **一致性门 dim④ = 已接线（真实 `inject` 引擎 on fixture）→ PASS（器械）**；仅**真实 replay 数据集**比对属 W3 NOT_RUN。
3. **红队 R2/R5/R6 = 已接线（真实引擎 on fixture）→ PASS（器械）**；真实系统运行属 W3/W7 NOT_RUN。
4. **propensity 三面 = 已接线（真实 `arms.arm_s3` on fixture）→ PASS（器械）**；真实系统运行属 W7 NOT_RUN。
5. **KS p 为渐近近似**：已在代码/证据标注，非精确检验。
6. **四维阈值为 R0-PLACEHOLDER-2**（J_FROZEN §J.10：一致性门四维阈值待冻结）；不得见结果后回调（改了 = 新 episode + 人类批 + 新旧并列）。
7. **自算结论需独立复核**：自检数字由本叶自建脚本产生；**请 group lead 独立复跑** `consistency.py --all` 核对（自审不算独立验证）。
8. **正式执行须走唯一入口** `test_reports/_harness/test_entry_adapter.py`；本叶自检属器械自检（非正式证据），`rc ≠ 产品结论`。

---

## §9 与 GROUP_CONTRACT §4/§6/§7 逐项对齐

| 契约节 | 契约要点 | 本骨架落点 | 对齐 |
|---|---|---|---|
| **§4 trace schema + INV-P4** | §4 字段口径；S3 必录 propensity、非 S3 恒 null；特征仅 policy | 红队 R1/R3/R4/R7/R8 直接消费 §4 命名；PROP-P1/P2/P3 落实 INV-P4；泄漏守卫复用 `trace_loader._TRUTH_KEYS` | ✅ |
| **§6 灾类 taxonomy** | 6 类 must-protect 进覆盖分子；total_loss 单列 fail-closed；event_loss 诚实 partial | 一致性门 dim④ 逐类 mode 比对；红队 R2（诚实 partial 不算失败）/R6（total_loss 单列）落实 | ✅ |
| **§7 证据纪律** | 四值不压扁；红先证；run-scoped 唯一目录；`rc≠结论`；唯一入口 | 门四值 + 红先证 + run-scoped `<UTC>` 目录 + `product_conclusion=NOT_RUN` + 标注唯一入口 | ✅ |

> 另对齐 L3 §2.5（四维判据/四值/样本纪律）与 §4.3（失败分类 taxonomy：F-INSTRUMENT 对应本门 FAIL）、L5 §5（红队 8 类 + 阳阴 + propensity）。

---

## §10 三值交接

- **(1) 工程过程**：N1 读入（GROUP_CONTRACT / J_FROZEN / BENCH_DESIGN / L3 §2.5+§4.3 / L5 §5 / W1-B 骨架）→ N2 实现 `consistency.py`（四维门 + 四值 + 真实统计：KS/TVD/Kendall τ_b）与 `redteam.py`（R1–R8 + PROP-P1/P2/P3 探测器 + 阳阴 situation）→ N3 器械自检（合成摘要/合成 situation 上跑通，产出 run-scoped 证据）→ N4 成文收口（本文件）。
- **(2) 交接状态**：
  - 四维一致性门逻辑 + 红队 R1–R8 / PROP 骨架 = **已闭合（器械自检通过，四值可产出）**；
  - **dim④ / 红队 R2/R5/R6 / propensity PROP-P1–P3 真实输入已接线**（真实引擎 on fixture）= **已闭合（器械 PASS）**；
  - 设计文档 = **已闭合**；
  - **真实 replay 数据集比对 / 真实系统红队运行 / outcome** = **当前不可判定 / NOT_RUN**（属 W3/W7 数据/产品面，非引擎缺口）。
- **(3) 最终结果**：四维一致性门可在摘要上产出 `PASS/FAIL/BLOCKED/UNDECIDABLE`（不压扁，红先证）；**dim④ 由真实 `inject.py` 派生**（6 类 mode + fp 代理），mismatch → FAIL；红队 R1–R8 + PROP-P1/P2/P3 由真实引擎/真实 S3 驱动，`cases_valid=11/11`（阴 PASS/阳 FAIL），`engine_hits_ok=True`；器械自检证明「观测确实发生」；**未跑 outcome、未宣称任何产品红绿/覆盖/九成/causal、未宣称 G2–G7 通过**。交 group lead 整合。

> **实证观测（本波，`run_utc` 见证据目录名；权威 run `f38b_w2_consistency_20261124T140833Z`）**：一致性门 `selfcheck_status=SELFCHECK_OK`、`dim4_real_wired=True`、`four_values_seen={PASS,FAIL,BLOCKED,UNDECIDABLE}`（含 `FAIL_when_failure_mode_differs(dim4_real_engine)`）；红队 `selfcheck_status=SELFCHECK_OK`、`cases_valid=11/11`、`engine_hits_ok=True`、`four_values_seen` 齐全（R1–R8 + PROP-P1/P2/P3 阴 PASS/阳 FAIL）。**这些数字仅证明器械机制在真实引擎 + 合成 fixture 上成立，不是任何效果/覆盖结论。**

---

## §11 W6-C · G3 真假一致性门（fake v3 × real W6）实跑结果

> **证据（run-scoped）**：`test_reports/f38/f38b_w6_consistency_20261124T162933Z/`（`w6_consistency_gate.json` / `redgreen.json` / `SUMMARY_w6_consistency.md` / `fixture_v3.jsonl`）。
> **输入**：fake = fixture v3（预注册，`FIXTURE_V3_PREREG.md`，SHA `a7a2…4328`，只读）；real = W6 生产 trace `f38b_w6_trace_20261124T161218Z/**`（真核+真 provider `deepseek-flash`，只读；**S0-only**、**无故障注入**）。阈值 `R0-PLACEHOLDER-2`（未冻，显式登记，未事后调）；`product_conclusion=NOT_RUN`。

### §11.1 G3 总四值

- **G3_status = `FAIL`**（reason：distribution 维不一致）。
- 四值不压扁；`deterministic_two_run=True`（同判定两跑一致）；红先证 `redgreen_ok=True`。
- **FAIL 是分布维的诚实结果，非迁就预期**；其余三维因 real 缺数据判 `UNDECIDABLE`（非检查坏了——见 §11.2 红先证）。

### §11.2 四维（真实 real 判定）

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| **① 分布** | **FAIL** | bytes/窗 KS `D=0.929`（p≈2e-5）、tools/窗 KS `D=0.929`、coverage TVD `0.329`（均超 `R0-PLACEHOLDER-2`：D≤0.10 / TVD≤0.10）。real={bytes 7560–10440/窗、tools 6–7、coverage 13 complete/1 undecidable} vs fake v3={bytes 0/32、tools 4、coverage 6/4} |
| **② 排序** | **UNDECIDABLE** | real 仅 S0（S2/S3 产品态 not_wired）⇒ 共享臂 <2 ⇒ 跨臂排序不可判；缺 real S2/S3 |
| **③ 效应** | **UNDECIDABLE** | real 无 S2/S3 ⇒ 缺 real 配对差；缺 real 策略臂效应 |
| **④ 失败模式** | **UNDECIDABLE** | real 无故障注入 ⇒ 缺 real 灾类观测（W3/W7 数据面；非接口缺口） |

### §11.3 红先证两跑（每维 GREEN=PASS / RED=FAIL，proof-of-not-dead）

> 反事实红线：先证每维能红再证能绿；green 不 PASS 或 red 不 FAIL ⇒ 检查无效（已用 `assert` 断言）。

| 维 | 控制 | green | red | ok |
|---|---|---|---|---|
| 分布 | real 自比 vs fake×打散 real | PASS | FAIL | ✅ |
| 排序 | fake 自比 vs fake×逆序 | PASS | FAIL | ✅ |
| 效应 | fake 自比 vs fake×反号 | PASS | FAIL | ✅ |
| 失败模式 | fake 自比 vs fake×错模式 | PASS | FAIL | ✅ |

> **说明**：KS 对置换不变，故"打散 real"= 对 real 值做位移扰动（非仅重排），以强制分布间隙；RED 期望 FAIL/断言成立。真 real 判定与两跑确定性见证据 JSON。

### §11.4 G3 结论

- **G3 = FAIL（分布维）**：v3 合成探针与 real W6 在 bytes/窗、tools/窗、coverage 分布上不一致 ⇒ 按 L3 §2.5，fake 筛查结论**不可替代 real**、实验无效；处置 = 校准/对齐 fixture（或改用尺度不变指标）+ 不得使用 fake 结论。
- **缺口**：ranking / effect / failure-mode 三维 `UNDECIDABLE`，因 real 仅 S0 + 无故障注入（真数据缺失，非引擎缺口）。

### §11.5 残差 + 需人类裁决点（选择题草稿）

- 残差：v3 为 32B 探针夹具、real 为 ~7560–10440B/窗生产写量 ⇒ 分布 FAIL 是**夹具-真实代表性**缺口（非测量管线 bug）；KS p 为渐近近似；阈值 `R0-PLACEHOLDER-2` 未冻；自算需 group lead 独立复跑 `python "…/consistency.py" --w6 "…/f38b_w6_trace_20261124T161218Z"`。
- **需人类裁决（选择题草稿）**：
  1. 分布维 FAIL 的处置：(A) 校准 v3 夹具的 byte/工具规模以对齐 real W6 → 重跑 G3；(B) 改用尺度不变口径（如 per-write bytes、log-bytes、normalized tools）重定义 dim① → 需改阈值/口径（须人类批 + 新 episode）；(C) 接受"fake 仅供筛查、不作 real 替代"，G3 维持 FAIL 并封顶 fake 结论用途。
  2. 其余三维解锁：(A) 待 real S2/S3 接线 + real 故障注入（W3/W7）后补判；(B) 长期只判分布维、承认排序/效应/失败模式当前不可判。
  （以上均不改 J/阈值/产品默认；属 G3 判据/口径层面的人类取舍。）

---

## §12 W7-D · G3 真假一致性门整合重跑（fake v4 × real W6-holdout）

> **证据（run-scoped）**：`test_reports/f38/f38b_w7_consistency_20261124T165017Z/`（`w7_consistency_gate.json` / `redgreen.json` / `SUMMARY_w7_consistency.md` / `fixture_v4_single.jsonl`）。
> **输入**：fake = fixture v4（W7-C 真校准，`FIXTURE_V4_PREREG.md` SHA `fa78dd94…33827`，calib=rounds1–4 / holdout=rounds5–6，只读）；real holdout = W6 `round5,round6`（4 窗，S0-only）。W7-A=S2/S3 real **BLOCKED**（未接线）；W7-B 6/6 真注入 PASS 但**未对齐 holdout 记录**。阈值 `R0-PLACEHOLDER-2`（未冻，登记，未事后调）；`product_conclusion=NOT_RUN`。

### §12.1 G3 总四值

- **G3_status = `UNDECIDABLE`**；`deterministic_two_run=True`；`redgreen_ok=True`（四维检查均能红能绿）。
- **四维全 `UNDECIDABLE`**（未压扁）：分布 n=4<5；ranking/effect 缺 real S2/S3；failure-mode 未对齐 holdout；oracle/random/S0 有效性缺 real oracle/random。**G3 不得解释为策略结论。**

### §12.2 四维（真实 real 判定）

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| **① 分布** | **UNDECIDABLE** | real holdout 仅 **4 窗 < n_min=5** ⇒ 依样本纪律不可判。**原始统计（indicative）**：bytes/窗 KS `D=0.50`(p=0.254)、tools/窗 `D=0.167`、coverage TVD `0.0`（n_fake=24/n_real=4）。§4 口径交叉：`D=1.0`(p≈5e-4)——见 §12.3 caliber。缺：足够 holdout 窗（n≥5） |
| **② 排序** | **UNDECIDABLE** | `real_arm_not_wired(W7-A BLOCKED)`：real 仅 S0，S2/S3 real 未接线 ⇒ 共享臂 <2。缺：real S2/S3 |
| **③ 效应** | **UNDECIDABLE** | `real_arm_not_wired(W7-A BLOCKED)`：real 仅 S0，无 real S2/S3 配对。缺：real S2/S3 配对差 |
| **④ 失败模式** | **UNDECIDABLE** | `not_holdout_aligned`：W7-B real 注入存在但未对齐 holdout 记录 ⇒ 无 aligned 逐类观测。缺：对齐 holdout 的 real 灾类观测 |

### §12.3 口径披露（§4 record bytes vs trace bytes，2×）

- `fixture_v4.load_real_windows` 用 trace.jsonl 的 `write.bytes_logical` 求和（calib 窗 ~15120–20770），而 §4 记录 `records_live_s0.bytes`（round1 例：**7941**，×2=**15882**）约为其 **一半**。⇒ fake 生成器按 trace 口径校准（~15000–16000/窗），real holdout **§4** bytes=[10440,8098,7928,7949]（~9000/窗）⇒ §4 口径 cross-check `D=1.0`。
- 本门**分布维两侧同用 trace 口径**（可比量），并单列 §4 口径 cross-check（D=1.0 仅说明「若改用 §4 记录口径，fake v4 与 real 差 2×」）；两者均属**夹具-真实代表性/口径**问题，**非策略结论**。

### §12.4 红先证两跑（每维 GREEN=PASS / RED=FAIL）

| 维 | 控制 | green | red | ok |
|---|---|---|---|---|
| 分布 | fake 自比 vs fake×位移打散（因 real n=4<5 不可作 red-first 基） | PASS | FAIL | ✅ |
| 排序 | fake 自比 vs fake×逆序 | PASS | FAIL | ✅ |
| 效应 | fake 自比 vs fake×反号 | PASS | FAIL | ✅ |
| 失败模式 | fake 自比 vs fake×错模式 | PASS | FAIL | ✅ |

> 说明：KS 对置换不变，故"打散"= 值位移；real holdout n=4<5 依 n_min 不可判，故 red-first 用 fake 侧(n=24)证检查非死；真 real 判定 + 两跑确定性见证据 JSON。

### §12.5 oracle/random/S0 有效性

- **UNDECIDABLE**：real 仅 S0（real_oracle=null / real_random=null）；fake 的 oracle/random 为**合成臂**，**不得**当 real 有效性证据。缺：real oracle/random 对照。

### §12.6 G3 结论

- **G3 = `UNDECIDABLE`**（四维全 UNDECIDABLE；非 PASS、非 FAIL）。原因汇总：分布 n=4<5；排序/效应 real 仅 S0（W7-A BLOCKED）；失败模式未对齐 holdout（W7-B）；有效性缺 real oracle/random。
- **缺口**：需 real S2/S3 接线 + 对齐 holdout 的真实故障注入 + ≥5 holdout 窗 + real oracle/random；在此之前 G3 不可判，**不解释为策略/九成/causal**。

### §12.7 残差 + 需人类裁决点（选择题草稿）

- 残差：holdout n=4 过小（KS p 渐近）；fixture_v4 trace-basis 2× §4 口径（§12.3）；阈值 `R0-PLACEHOLDER-2` 未冻；自算需 group lead 独立复跑 `python "…/consistency.py" --w7 "…/f38b_w6_trace_20261124T161218Z"`。
- **需人类裁决（选择题草稿）**：
  1. 扩 holdout 至 n≥5（增采 round/replay）以让分布维可判 —— (A) 增采并重跑；(B) 维持 n=4，承认分布维恒 UNDECIDABLE。
  2. 解锁排序/效应/失败模式 —— (A) 完成 real S2/S3 接线（W7-A）+ 将 W7-B 注入对齐 holdout 记录后重跑；(B) 接受三维当前不可判、仅保留分布维。
  3. 口径统一 —— (A) 修正 fixture_v4 用 §4 记录 bytes 重校准（消 2×）；(B) 明确以 trace 口径为准并登记 §4 差异。
  （均不改 J/阈值/产品默认；属数据/口径层面的人类取舍。）

---

## §13 W8-D · G3 真假一致性门（fake v5 × real W8 holdout）

> **证据**：一致性 `test_reports/f38/f38b_w8_consistency_20261125T061923Z/`（`w8_consistency_gate.json` / `redgreen.json` / `SUMMARY_w8_consistency.md` / `fixture_v5.jsonl`）；对齐注入 `test_reports/f38/f38b_w8_faults_aligned_20261125T061923Z/`（BLOCKED，见 `FAULT_ALIGN_W8_REPORT.md`）。
> **输入**：fake = fixture v5（W8-C 真校准，`FIXTURE_V5_PREREG.md` SHA `000cb00d…fd6e7`，pool W6+W8-A，holdout i%3==0，n_holdout=11）；real holdout = fixture_v5 pooled holdout（W6 S0 + W8-A S0/S2k1/S2k3/S3）。阈值 `R0-PLACEHOLDER-2`（未冻，登记）。`product_conclusion=NOT_RUN`。

### §13.1 G3 总四值

- **G3_status = `FAIL`**（reason：distribution 维不一致）；`deterministic_two_run=True`；`redgreen_ok=True`。
- 四维度：①分布 **FAIL** / ②排序 **UNDECIDABLE** / ③效应 **UNDECIDABLE** / ④失败模式 **UNDECIDABLE**；有效性 **UNDECIDABLE**。
- **FAIL 不得解释为策略结论**（根因为字节口径混合，见 §13.3）。

### §13.2 四维（四值不压扁）

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| **① 分布** | **FAIL** | holdout n=11（可判）：bytes/窗 KS `D=0.2386`(p=0.722, **D>0.10**)；tools/窗 `D=0.083`(≤0.10 PASS)；coverage TVD `0.0`(PASS)。任一 FAIL ⇒ 分布 FAIL |
| **② 排序** | **UNDECIDABLE** | real S2/S3 臂**存在**（W8-A）但 W8-A **无 coverage@loss**（无故障结果）⇒ 无跨臂 outcome 排序；缺 real coverage@loss |
| **③ 效应** | **UNDECIDABLE** | 同上，缺 real coverage@loss 配对差 |
| **④ 失败模式** | **UNDECIDABLE** | 对齐 holdout 真注入 **BLOCKED**（无注入 recipe / MDLT-hard 未运行，见 `FAULT_ALIGN_W8_REPORT.md`） |
| 有效性 | **UNDECIDABLE** | 无 real coverage@loss ⇒ oracle/random/S0 有效性不可判；合成 oracle/random **不**作 real 有效性 |

### §13.3 口径披露（字节单位混合，非策略）

- W8-A 用 **on-disk disk_sizes**（~7900/窗），W6 用 **write.bytes_logical 求和**（pool 内 ~16048/窗）⇒ holdout bytes **双峰**（`W6_median=16048` / `W8A_median=7909`，ratio≈0.493）。
- 本门分布维两侧同用 trace/pool 口径；bytes `D=0.2386` 的 FAIL 主要来自该**单位混合/采样**，属**夹具-真实口径**问题，**非策略结论**。

### §13.4 红先证两跑

| 维 | 控制 | green | red | ok |
|---|---|---|---|---|
| 分布 | fake 自比 vs fake×位移打散 | PASS | FAIL | ✅ |
| 排序 | fake 自比 vs fake×逆序 | PASS | FAIL | ✅ |
| 效应 | fake 自比 vs fake×反号 | PASS | FAIL | ✅ |
| 失败模式 | fake 自比 vs fake×错模式 | PASS | FAIL | ✅ |

> 四维检查均能红能绿（`redgreen_ok=True`）；故 ranking/effect/failure/validity 的 UNDECIDABLE 是**缺 real 数据**，非检查坏。

### §13.5 G3 结论 + 缺口

- **G3 = FAIL（分布维）**；缺口：real coverage@loss（排序/效应/有效性）+ 对齐 holdout 真注入（失败模式，BLOCKED）+ 字节口径统一。
- **MDLT**：未起真实私实例（注入 BLOCKED）；**未 off 冒充 hard**；未声称 MDLT-hard 通过。

### §13.6 残差 + 需人类裁决（选择题草稿）

- 残差：分布 FAIL 因 W6-logical vs W8-A-disk 字节混合（ratio≈0.49）；W8-A 无 step-level holdout trace / coverage@loss；对齐注入 BLOCKED；KS p 渐近；阈值 `R0-PLACEHOLDER-2` 未冻；自算需独立复跑 `python "…/consistency.py" --w8`。
- **需人类裁决**：① 字节口径统一 —— (A) 全部改 §4 记录口径重采重算 / (B) 排除 W6-logical、仅用 W8-A disk 单一单位；② 解锁排序/效应/有效性 —— (A) 补产 W8-A real coverage@loss（对其私实例跑 6 类注入）/ (B) 接受当前不可判；③ 失败模式 —— (A) 注册注入 recipe + 私实例真 file-tearing 对齐 holdout（W8-D 续）/ (B) 维持 BLOCKED。（均不改 J/阈值/产品默认。）

---

## §14 W9-D · G3 真假一致性门（fake v5 × real W9-B step-trace，经 mdlt hard）

> **证据**：`test_reports/f38/f38b_w9_consistency_20261125T065057Z/`（`w9_consistency_gate.json` / `redgreen.json` / `SUMMARY_w9_consistency.md` / `fixture_v5.jsonl`）。
> **输入**：fake = fixture v5（W8-C 真校准，SHA `000cb00d…fd6e7`）；real = W9-B step-trace（S0/S2k1/S2k3/S3，12 窗，`bytes_logical` 统一 logical 口径 §4.2）+ real coverage@loss + real oracle/random；失败模式用 W9-C 对齐 holdout 真注入（6 类 5/5）。阈值 `R0-PLACEHOLDER-2`。`product_conclusion=NOT_RUN`。

### §14.1 G3 总四值 + hard

- **G3_status = `FAIL`**（分布/效应/失败模式不一致；排序 PASS）；`redgreen_ok=True`。
- **hard 闸门证据**：采集 W9-B `manifest_validation` `gate_mode=hard, ok=true, recipe_id=f38b_trace_acq 0.2.0`；注入 W9-C `manifest_validation` `gate_mode=hard, ok=true, recipe_id=f38b_fault_inject 0.1.0`。本门为对 hard 数据的离线分析（`not off-冒充`）。

### §14.2 四维（统一 logical 口径，四值不压扁）

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| **① 分布** | **FAIL** | 统一 logical：window_cost KS `D=0.4583`(p=0.047>?) **>0.10**；tools/窗 `D=1.000`(fake=n_writes+1=7/9 vs real=6)。fake v5 生成器含 W6-trace(≈2×)簇 ⇒ 与 real logical 不符 |
| **② 排序** | **PASS** | real coverage@loss 臂序{S2k1=0.833>S3=0.667>S2k3=0.5>S0=0} vs fake{S2k1=1.0>S3=0.476>S0=S2k3=0}；Kendall τ≈0.91（≥0.8）、Top-1=S2k1 一致 |
| **③ 效应** | **FAIL** | real diff_vs_S0 {S2k1=0.833,S2k3=0.5,S3=0.667} vs fake {S2k1=1.0,S2k3=0.0,S3=0.476}：S2k3 方向不符（fake 0 vs real 0.5）、S3 幅度超（rel≈0.29>0.20） |
| **④ 失败模式** | **FAIL** | silent_corruption：fake=`fail_closed` vs **real=`silent_undetected`**（W9-C：size-based verify `verify_detected=false`,`silent=true` ⇒ 内容腐化未被检出，fp_diff=1.0）；其余 5 类同类 |
| 有效性 | **UNDECIDABLE** | real oracle 0.833(wilson .6078) vs random 0.778(.5478) vs S0 0(n=0)；Δ(o−r)=0.0556，95%CI=[−0.202,0.313]**含0** ⇒ **不严格优于 random**（严格>S0 成立）|

### §14.3 红先证两跑

| 维 | 控制 | green | red | ok |
|---|---|---|---|---|
| 分布 | fake 自比 vs fake×位移打散 | PASS | FAIL | ✅ |
| 排序 | fake 自比 vs fake×逆序值 | PASS | FAIL | ✅ |
| 效应 | fake 自比 vs fake×反号 | PASS | FAIL | ✅ |
| 失败模式 | fake 自比 vs fake×错模式 | PASS | FAIL | ✅ |

### §14.4 G3 结论 + 缺口

- **G3 = FAIL**：①分布 FAIL（fake v5 含 W6-2× 簇 + tools=n+1 口径差）；③效应 FAIL（S2k3 方向、S3 幅度）；④失败模式 FAIL（silent_corruption 真实静默未检出 vs fake 假设 fail_closed）。
- 排序 PASS；**有效性 UNDECIDABLE（oracle 不严格优于 random，CI 含 0）**。
- **缺口**：fake v5 未纯 logical 校准（W6-trace 2×/工具 +1）；真实 size-verify 不检内容腐化；oracle–random n 小(Δ=1/18) 非严格。

### §14.5 残差 + 需人类裁决（选择题草稿）

- 残差：fake v5 生成器口径（W6-trace 2× 窗、tools=n_writes+1）与 real logical 不符；silent_corruption 真实不可检出（须内容哈希 verify）；oracle/random 样本小；KS p 渐近；阈值 `R0-PLACEHOLDER-2` 未冻；自算需独立复跑 `python "…/consistency.py" --w9`。
- **需人类裁决**：① fake v5 重校准为纯 logical（消 W6-2×，tools 对齐 6）—— (A) 修 fixture_v5 重跑 / (B) 接受分布 FAIL；② 失败模式 —— (A) real 侧引入内容哈希 verify 以检出 silent_corruption / (B) 承认真实 silent_corruption 当前不可检（fail-open 风险）；③ 有效性 —— (A) 扩 n 使 oracle–random Δ 可判 / (B) 维持 UNDECIDABLE。（均不改 J/阈值/产品默认。）

---

## §15 W15-B · G3 全量读数（fake v6 × real W15-A pooled，纯 logical）

> **证据**：`test_reports/f38/f38b_w15_g3_20261125T101600Z/`（`w15_g3_reading.json`/`redgreen.json`/`SUMMARY_w15_g3.md`/`fixture_v6.jsonl`）；一页读数 `execution/E3/G3_READING_20261125T101600Z.md`。
> **输入**：fake = fixture v6（W15-A 真校准，SHA `715aca45…765d`，pool 72 窗，calib 41/holdout 31，纯 logical §4.2，含 34 空窗）；real = W15-A pooled（S0/S2/S3，72 窗去重）。注入 = W9-C（6/6）+ W10-Dp（silent_corruption 现 fail-closed）。阈值 `R0-PLACEHOLDER-2`。`product_conclusion=NOT_RUN`。

### §15.1 G3 总四值

**G3_status = `FAIL`**（分布 + 效应不一致）；`redgreen_ok=True`。四值：①分布 **FAIL** / ②排序 **PASS** / ③效应 **FAIL** / ④失败模式 **UNDECIDABLE**；有效性 **UNDECIDABLE(n_limited)**。

### §15.2 四维（+ actual n / 目标 n）

| 维 | 四值 | actual/target | 依据 / 缺什么 |
|---|---|---|---|
| **① 分布** | **FAIL** | n_real=72 / ≥5 | 纯 logical：window_cost KS `D=0.194`(p=0.46)>0.10；tools/窗 KS `D=0.472`（fake 空窗 tools=1(close) vs real 空窗 tools=0；fake 16 空 vs real 34 空）|
| **② 排序** | **PASS** | arms 3 / ≥2 | **checkpoint-density 代理**（coverage@loss 在 pooled 不可得）：real 序 S2(2.69)>S3(1.25)>S0(0.48) vs fake S2(0.58)>S0=S3(0)；Kendall τ≈0.82、Top-1=S2 一致 |
| **③ 效应** | **FAIL** | arms 3 / ≥2 | 密度代理配对差 vs S0：real{S2=+2.21,S3=+0.77} vs fake{S2=+0.58,S3=0}：S2 幅度超、S3 方向不符 |
| **④ 失败模式** | **UNDECIDABLE** | pool对齐注入 0 / 需 1 | `alignment_scope`：W9-C/W10-Dp 对齐 **W9-B 12 窗 holdout**，非 **v6 pooled 31 窗 holdout**；不硬凑 |
| 有效性 | **UNDECIDABLE** | real oracle/random on pool 0 / 需 ≥1 | `n_limited`：pooled 无 real oracle/random（仅 W9-B 12 窗有）⇒ 不可判 oracle>random&S0 |

### §15.3 卡点排序（最接近通过 → 最远）

- **最近**：②排序 **PASS**（密度代理序一致、Top-1 同）；④失败模式 **UNDECIDABLE**（仅差 pooled 对齐注入）。
- **中**：有效性 **UNDECIDABLE(n_limited)**（差 pooled real oracle/random）。
- **最远**：①分布 **FAIL**（tools 口径 + 空窗建模差）、③效应 **FAIL**（密度幅/向不符）。

### §15.4 有效性

- **UNDECIDABLE(n_limited: real_oracle/random on pool=0/目标≥1)**：pooled 无 real oracle/random；W9-B 的 oracle(0.833)/random(0.778) 属 12 窗 holdout，不外推到 pooled。

### §15.5 红先证两跑 + hard

| 维 | green | red | ok |
|---|---|---|---|
| 分布 | PASS | FAIL | ✅ |
| 排序 | PASS | FAIL | ✅ |
| 效应 | PASS | FAIL | ✅ |
| 失败模式 | PASS | FAIL | ✅ |

- **hard 证据**：采集 W14 arms adapter `manifest_validation`（`gate_mode=hard, ok=true`）；注入 W9-C `manifest_validation`（hard, ok）+ W10-Dp recipe `f38b_fault_inject` gate=mdlt hard。本门为对 hard 数据的离线分析（非 off 冒充）。

### §15.6 缺口 + 残差 + 需人类裁决

- 缺口：①fake v6 空窗 tools 建模（=1 close）vs real（=0）致 tools FAIL；③ fake 密度幅度远低于 real（S0/S3 fake=0）致 effect FAIL；④注入未对齐 pooled；有效缺 pooled oracle/random。
- 残差：②③为 density 代理（**非 coverage@loss**，pooled 无注入结果）；fake v6 空窗建模与 real 不同；阈值 `R0-PLACEHOLDER-2` 未冻；自算需独立复跑 `python "…/consistency.py" --w15`。
- **需人类裁决**：① fake v6 空窗 tools 对齐（=0，不产 close step）(A)/接受分布 FAIL(B)；② 对 pooled 跑 6 类注入以产 pooled coverage@loss + oracle/random → 解锁 ②③④+有效性（真 coverage@loss 口径）(A)/维持 density 代理与 UNDECIDABLE(B)；③ 注入对齐到 v6 pooled holdout（而非 W9-B 12 窗）以解锁 ④(A)/维持 alignment UNDECIDABLE(B)。（均不改 J/阈值/产品默认。）

---

## §16 W16-重读 · G3 全量四维 + 有效性（fake v6.1 × real pooled；②真 coverage）

> **证据**：`test_reports/f38/f38b_w16_g3_20261125T103145Z/`（`w16_g3_reading.json` / `redgreen.json` / `fixture_v6_1.jsonl`）；一页 `execution/E3/G3_READING_W16.md`。
> **输入**：fake = fixture v6.1（W16-B1，SHA `7994a5dd…91024`，pure-logical，空窗 tools=0/tools==n_writes，calib41/holdout31）；real = B3 pooled real coverage@loss（`f38b_w16_pooled_cov_20261125T102303Z`）+ B2 aligned holdout faults（`f38b_w16_faults_aligned_20261125T102429Z`，6 类 5/5，mdlt hard）。阈值 `R0-PLACEHOLDER-2`。`product_conclusion=NOT_RUN`。

### §16.1 G3 总四值

**G3_status = `FAIL`**（分布 + 失败模式不一致；排序 PASS；效应 UNDECIDABLE(n_limited)）；`redgreen_ok=True`。②已升级为**真 coverage@loss**（非 density 代理）。

### §16.2 四维

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| **① 分布** | **FAIL** | G3 §2.5（D≤0.10 & TVD≤0.10）：cost KS `D=0.1356`、tools/窗 KS `D=0.1356`、TVD n_writes `0.2521` 均超；**阈值歧义**：v6.1 预注册 P4 仅 `p≥0.05`（cost/tools p=0.6745）→ 判 PASS。两口径并列，G3 取 §2.5 ⇒ FAIL |
| **② 排序** | **PASS** | **真 coverage@loss（B3）**：real{S2=0.8298>S3=0.5714>S0=0} vs fake v6.1{S2=0.917>S3=0.889>S0=0.667}；序一致、Top-1=S2 一致。**S0 n=0 标 n_limited**（其 0 为结构值，序位仍一致）|
| **③ 效应** | **UNDECIDABLE** | `n_limited: S0 paired disasters 0/5`（S0 idle 仅 window_close，无 intra-window 灾点）⇒ 无 real S2/S3-vs-S0 配对；点估差异仅参考 |
| **④ 失败模式** | **FAIL** | real(B2) fail-closed={crash(process),write_interrupt,storage_window,silent_corruption} vs fake crash=recover、write_interrupt=degrade、storage_window=degrade ⇒ **3 类不一致**；silent_corruption/event_loss/total_loss 同类 |

### §16.3 ②排序是否升级为真 coverage（是 + 证据）

- **是**：metric = **REAL coverage@loss（B3）**，非 density 代理。
- 证据：real_cov(B3)={S0:0, S2:0.8298, S3:0.5714}，real_n={S0:0, S2:94, S3:14}；fake_cov(v6.1){S0:0.667, S2:0.917, S3:0.889}；Kendall τ=1（序 S2>S3>S0 一致）⇒ **PASS**。**S0 n=0 n_limited** 已标注（结构值非测得 0）。

### §16.4 有效性

- **UNDECIDABLE**：oracle>random **严格=是**（Δ=0.0957，95%CI=[0.0426,0.1596] 下界>0）；oracle>S0 **UNDECIDABLE(n=0)**（S0 idle 无 intra-window 灾点）。故"oracle 严格优于 random 且 S0"整体 **UNDECIDABLE**（S0 分量不可判）。

### §16.5 红先证两跑 + 闸门 + 证据

- 红先证 4/4（`redgreen_ok=True`）：分布 identical→PASS / +100000→FAIL；排序 self→PASS / 取负→FAIL；效应 self→PASS / 反号→FAIL；失败模式 self→PASS / 错模式→FAIL。
- 闸门：B3 采集/注入走 mdlt hard（W14 adapter `gate_mode=hard ok`；W9-C/W10-Dp recipe `f38b_fault_inject` mdlt hard）；B2 注入 `mdlt_runner --recipe f38b_fault_inject --mdlt-gate hard`（manifest_ok=true）。本门为对 hard 数据的离线分析（非 off 冒充）。

### §16.6 缺口 + 残差 + 需人类裁决

- 缺口：①G3 §2.5 D/TVD 超（tools/cost D=0.1356、TVD 0.2521），v6.1 仅在 p-only 口径过；③S0 n=0 致效应不可判；④real fail-closed vs fake recover/degrade 3 类不符；有效性 oracle>S0 n=0。
- 残差：①阈值歧义（p-only vs D/TVD）须人类裁口径；④ fake 注入模型对 crash/write_interrupt/storage_window 假设 recover/degrade，与 real fail-closed 不符；②S0 n=0、③S3 n=14 均 n_limited；阈值 `R0-PLACEHOLDER-2`；自算需独立复跑 `python "…/consistency.py" --w16`。
- **需人类裁决**：① 分布口径统一 —— (A) 采 §2.5(D≤0.10) 判 v6.1 FAIL、继续校准 / (B) 采 v6.1 P4(p-only) 判 PASS 并登记为 G3 口径变更（须人类批+新 episode）；② 失败模式 —— (A) 校准 fake 注入模型以反映 real fail-closed（crash/write_interrupt/storage_window）(B) 承认真实 fail-closed 与模型 recover/degrade 结构差、维持 ④ FAIL；③ 有效性 —— (A) 构造 S0 同 canvas 覆盖以判 oracle>S0 / (B) 维持 n_limited。（均不改 J/阈值/产品默认。）

---

## §17 W17-D · G3 重读（§4.4 效应量门；fake v6.2 × real pooled；②真 coverage；④v6.2 fail-closed）

> **证据**：`test_reports/f38/f38b_w17_g3_20261125T104119Z/`（`w17_g3_reading.json` / `redgreen.json` / `fixture_v6_2.jsonl`）；一页 `execution/E3/G3_READING_W17.md`。
> **口径**：**§4.4 效应量门（W17-A 人类裁决取严）**——①`D≤0.10 & TVD≤0.10` / ②`τ≥0.8` / ③效应幅度带 / ④同类一致。**旧 `p≥0.05 PASS` = `SUPERSEDED-BY-CALIBER`**。
> **输入**：fake = fixture v6.2（SHA `dba28b86…e74b1`，fail-closed 6/6 对齐 real）；real coverage = W17-B（S0 fix）+ B3；real 注入 = B2。`product_conclusion=NOT_RUN`。

### §17.1 G3 总四值

**G3_status = `FAIL`**（①分布 + ③效应不一致；②排序 PASS、④失败模式 PASS）；**有效性 = `PASS`**；`redgreen_ok=True`。

### §17.2 四维

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| **① 分布** | **FAIL** | §4.4 效应量门：cost KS `D=0.1356`、tools KS `D=0.1356`、TVD n_writes **exact=0.2521**、**3-bin=0.1356**；均 `>0.10`，n_holdout=31。旧 p≥0.05（p=0.6745）PASS 已 superseded |
| **② 排序** | **PASS** | **真 coverage@loss**（B3 + W17-B S0 fix，canvas n=94）：real{S0=0.106,S2=0.830,S3=0.734} vs fake v6.2{S0=0.667,S2=0.917,S3=0.889}；序 S2>S3>S0 一致、Top-1=S2 一致 |
| **③ 效应** | **FAIL** | real 配对差(B, strict)：S2−S0=0.7234、S3−S0=0.6276；fake 配对差：S2−S0=0.25、S3−S0=0.222；方向同(+)、**幅度超带**（fake S0 覆盖 0.667≫real 0.106）|
| **④ 失败模式** | **PASS** | real(B2)=fake(v6.2) **6/6 同类一致**：fail-closed{crash,write_interrupt,storage_window,silent_corruption}、honest-partial{event_loss}、fail-closed-single{total_loss} |

### §17.3 ③效应配对 + ④ fake 投射改动

- ③：real S2−S0 / S3−S0 均 strict（B），但 fake 差值幅度仅 0.25/0.222（因 fake v6.2 grid S0 覆盖 0.667 远高于 real S0 0.106）⇒ **幅度超带 ⇒ FAIL**（方向一致，非策略结论）。
- ④ **fake 投射改动**（仅改 fake 投射，不改判据语义/阈值）：`consistency.py::_derive_mode`（inject.py recover/degrade）→ 改为读 **`fixture_v6_2.fake_failure_modes`**（fixture 侧 fail-closed 模型，REAL_MODES 6/6）⇒ real B2 == fake v6.2 ⇒ **④ PASS**。

### §17.4 有效性

- **PASS**：oracle>random 严格（Δ=0.0957，95%CI=[0.0426,0.1596]）；oracle>S0 严格（Δ=0.7234，95%CI=[0.638,0.808]）；均 paired、同 canvas n=94、CI 下界>0。

### §17.5 红先证 + 闸门 + 证据

- 红先证 4/4（`redgreen_ok=True`）：分布 identical→PASS/+1e5→FAIL；排序 self→PASS/取负→FAIL；效应 self→PASS/反号→FAIL；失败模式 self→PASS/错模式→FAIL。
- 闸门：B3/B2 采集+注入均经 mdlt hard（W14 adapter `gate_mode=hard ok`、`f38b_fault_inject` mdlt hard）。本门为对 hard 数据的离线分析（非 off 冒充）。

### §17.6 缺口 + 残差 + 需人类裁决

- 缺口：① 分布式仍超效应量门（D=0.1356、TVD_exact 0.2521/3-bin 0.1356 >0.10）；③ fake S0 覆盖（0.667）≫ real S0（0.106）致配对幅度超带。
- 残差：v6.2 修好了 ④（fail-closed 6/6）+ 3-bin TVD，但 n_writes **exact** TVD 与 KS D 仍超门；fake grid S0 覆盖剖面与 real（window_close on canvas）差异大；阈值 §4.4（R0-PLACEHOLDER-2）；自算需独立复跑 `python "…/consistency.py" --w17`。
- **需人类裁决**：① fake v6.2 再对齐 n_writes 分布（exact TVD→≤0.10、KS D→≤0.10）(A)/接受 ① FAIL(B)；② fake S0 覆盖剖面校准（使 grid S0 覆盖贴近 real window_close 剖面）以修 ③ 幅度(A)/承认 fake↔real S0 剖面差、维持 ③ FAIL(B)。（均不改 J/阈值/产品默认。）

---

## §18 W18-E · G3 重读（§4.4.1 取严；fake v6.3 零噪声 × real85；②真 coverage；③校准S0；④v6.3 fail-closed）

> **证据**：`test_reports/f38/f38b_w18_g3_20261125T161557Z/`（`w18_g3_reading.json` / `redgreen.json`）；一页 `execution/E3/G3_READING_W18.md`。
> **输入**：fake = v6.3（零噪声 N=10000，S0 校准 d1=0.1054∈real CI，④ 6/6 fail-closed）；real85 = W18-D/D2（S2 26/84、S3 38/29、S0 21/0；coverage S2 d1=.8929、S3 d1=.6897）+ W17-B S0 fix（d1=.1064）+ 有效性。阈值 §4.4/§4.4.1。`product_conclusion=NOT_RUN`。

### §18.1 G3 总四值 + 候选通过判定

**G3_status = `FAIL`**；**G3 候选通过 = `False`**（非四维全 PASS）。①分布 **PASS** / ②排序 **PASS** / ③效应 **FAIL** / ④失败模式 **PASS**；有效性 **PASS**；`redgreen_ok=True`。**单一卡点 = ③ 效应 S3**（fake S3 密度未校准）。

### §18.2 四维

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| **① 分布** | **PASS** | §4.4.1 零噪声 N=10000：cost KS `D=0.0959`、tools KS `D=0.0959`、3-bin TVD `0.0959` 均≤0.10；exact 12 类 TVD=0.2211 **仅诊断**（n_insufficient）。注：0.1356=v6.2 旧值 SUPERSEDED |
| **② 排序** | **PASS** | 真 coverage@loss：real{S0=.1064,S2=.8929,S3=.6897} vs fake{S0=.1054,S2=.9167,S3=.8889}；序 S2>S3>S0 一致、Top-1=S2 |
| **③ 效应** | **FAIL** | fake 配对差 S2−S0=.8113 / S3−S0=.7835 vs real .7865 / .5833：方向同(+)、**S3 幅度超带**（fake S3 0.889 ≫ real S3 0.690，S3 密度未校准）|
| **④ 失败模式** | **PASS** | fake v6.3 = real B2 **6/6 fail-closed/honest-partial/fail-closed-single**，aligned=true |

### §18.3 卡点排序 + 阶段 4 就绪

- 卡点（最接近→最远）：①②④ PASS + 有效性 PASS（已绿）→ **③ effect S3 = 唯一 FAIL**。
- **未达成 G3 候选通过**（③ FAIL）。**阶段 4 就绪清单**：**未就绪**——须先修 ③（校准 fake S3 密度到 real sparse，类比 W18-C 对 S0 的校准 → 新 fixture v6.4，人类批）；q 校准数据/消费者/horizon 缺口待四维+有效性全绿后再列。

### §18.4 有效性

- **PASS**：oracle>random 严格（Δ=0.0957，95%CI=[0.0426,0.1596]）；oracle>S0 严格（Δ=0.7234，95%CI=[0.638,0.808]）；paired、同 canvas n=94。

### §18.5 A/B fake 大样本方法 + N 稳定性 + ① 3-bin 门

- **方法**：fake=calib 经验 bootstrap（v6.2 参数）生成 N=200/1000/10000；theory=calib_exact（N=∞）；偏差随 N→0。
- **稳定性（vs theory 0.0928）**：N=200 dev 0.0132/0.0319/0.0322；N=1000 0.0248；**N=10000 dev 0.0031**（收敛）。N=10000：cost/tools KS D=0.0959、3-bin TVD=0.0959。
- **① 3-bin Cochran**：n=85（85 窗）时 3-bin 每格期望 ≈85/3≈28≥5 ⇒ 3-bin TVD **统计有效**；exact 12 类每格期望<5 ⇒ `n_insufficient` **仅诊断**（非门）。

### §18.6 红先证 + 闸门 + 残差

- 红先证 4/4（`redgreen_ok=True`）。
- 闸门：W18 采集/注入经 mdlt hard（W18-A/C adapter、`f38b_fault_inject` mdlt hard）；本门为对 leaf 输出 + hard 数据的离线组装（非 off 冒充）。
- 残差：③ fake S3（v6.3 grid 0.889，dense same-density）overstates vs real S3 sparse（0.690）；仅 S0 校准（W18-C）→ S3 密度未校准；① 用 v6.3 注册 holdout31（0.0959），expanded real85 per-window 未 consolidated（0.1356=v6.2 superseded）；② real S2/S3 与 S0 跨 canvas（序稳健）。
- **需人类裁决**：③ 校准 fake S3 密度到 real sparse（新 fixture v6.4，人类批）(A)/接受 G3 维持 FAIL(③)(B)。（不改 J/阈值/产品默认。）

---

## §19 W19-D · G3 终读（§4.4.2 CB-1 δ_abs=0.10；fake v6.4 × real；②真coverage；③CB-1；④v6.4 fail-closed）

> **证据**：`test_reports/f38/f38b_w19_g3_20261125T162458Z/`（`w19_g3_reading.json`）；一页 `execution/E3/G3_READING_W19.md`。
> **输入**：fake = v6.4（机制校准 S2 dense / S3 sparse，emergent S2 d1=.8627/S3 d1=.8431，coverage 涌现非拟合；①④沿用 v6.3）；real = W18-D/D2 85 + W19 s3_k（S0 21/S2 26/S3 42）+ W17-B S0 fix + 有效性；real 注入 B2。阈值 §4.4/§4.4.1/§4.4.2（CB-1 δ_abs=0.10）。`product_conclusion=NOT_RUN`。

### §19.1 G3 总四值 + 候选通过

**G3_status = `FAIL`；G3 候选通过 = `False`**。①分布 **PASS** / ②排序 **PASS** / ③效应 **FAIL** / ④失败模式 **PASS**；有效性 **PASS**。**唯一卡点 = ③ CB-1 S3**。

### §19.2 四维

| 维 | 四值 | 依据 |
|---|---|---|
| **① 分布** | **PASS** | v6.3 零噪声（v6.4 [M7] 沿用）：cost/tools KS `D=0.0959`、3-bin TVD `0.0959` ≤0.10；exact12 `0.2211` 诊断(n_insufficient) |
| **② 排序** | **PASS** | 真 coverage@loss：real{S0=.1064,S2=.8929,S3=.6897} vs fake v6.4{S0=.1054,S2=.8627,S3=.8431}；序 S2>S3>S0 一致、Top-1=S2 |
| **③ 效应** | **FAIL** | CB-1 `|Δ_fake−Δ_real|≤0.10`（Δ=coverage−S0）：**S2 \|Δ\|=0.0292 PASS**、**S3 \|Δ\|=0.1544 FAIL**（fake S3 Δ=.7377 vs real Δ=.5833）|
| **④ 失败模式** | **PASS** | v6.4 = real B2 **6/6 fail-closed/honest-partial/fail-closed-single** aligned |

### §19.3 ③ 残余诊断（canvas 结构 vs 机制不可对齐）

- **机制参数已校准**：S2 dense / S3 sparse（cp/window real_S3 `{1:3,2:6,3:3,4:3,5:1}` vs fake_S3 `{1:21,2:18,3:3,4:6,5:3}`）；**S2 dense 稳健**（|Δ|=0.0292 PASS，对 canvas 不敏感）。
- **根因 = canvas 结构（可对齐）；非机制不可对齐**（`mechanism_un_alignable=False`）：fake canvas = calib bootstrap（51 窗、WPS=3、全非空、n_writes≈6）；real W18 canvas = **工具/窗 9–17、含空窗、会话更短** ⇒ real 相邻前窗可用点更少、S3 sparse 覆盖更低（emergent S3 0.843 vs real 0.690）。S3 sparse 对 canvas 结构敏感，S2 dense 不敏感。
- **v6.5 建议**：以 **W18 real 逐窗结构**作 canvas（tools 9–17 / 空窗 / 会话长度，只读复用），同机制参数涌现，仍不得 fit coverage。

### §19.4 有效性

- **PASS**：oracle>random 严格（Δ=0.0957，95%CI=[0.0426,0.1596]）；oracle>S0 严格（Δ=0.7234，95%CI=[0.638,0.808]）；paired、同 canvas n=94。

### §19.5 闸门 + 残差

- 闸门：W19/W18 采集+注入经 mdlt hard；本门为 leaf 输出 + hard 数据离线组装（非 off 冒充）。
- 残差：③ S3 CB-1 0.1544>0.10，根因 canvas 结构（可对齐）；② real S2/S3 与 S0 跨 canvas（序稳健）；① v6.3 零噪声 0.0959（exact12 诊断）；CB-1 δ_abs=0.10 冻结未改。

### §19.6 需人类裁决

- ③ 修法：以 W18 real 逐窗结构作 canvas 生成 v6.5（只读复用、同机制、coverage 涌现、不 fit）(A) / 接受 G3 维持 FAIL(③)(B)。（不改 J/阈值/产品默认/CB-1 带值。）

---

## §20 W20-B/C · G3 终判（v6.5 参数化 canvas）+ 阶段4就绪

> **证据**：`test_reports/f38/f38b_w20_g3_20261125T163035Z/`（`w20_g3_judgement.json`）；一页 `execution/E3/G3_READING_W20.md`（含阶段4清单）。
> **输入**：fake v6.5（参数化 canvas：calib 估计+采样、非 bootstrap、holdout 未入参、机制沿用 v6.4；fit fidelity 0.046）；real89（W18/19）；real 注入 B2。冻结门 ①②③CB-1④+有效性。`product_conclusion=NOT_RUN`。

### §20.1 G3 总四值 + 候选通过

**G3_status = `FAIL`；G3 候选通过 = `False`**。①分布 **PASS** / ②排序 **PASS** / ③效应 **FAIL** / ④失败模式 **PASS**；有效性 **PASS**。③ S2/S3 均 FAIL（跨语料泛化不足）。

### §20.2 四维 + ③ CB-1

| 维 | 四值 | 依据 |
|---|---|---|
| ① 分布 | PASS | 零噪声：cost/tools KS D=0.0928、3-bin TVD=0.0928 ≤0.10（exact12 诊断） |
| ② 排序 | PASS | real{S0=.1064,S2=.8929,S3=.6897} vs fake v6.5{S0=.1054,S2=.551,S3=.513}；序 S2>S3>S0 一致 |
| ③ 效应 | **FAIL** | CB-1：**S2 \|Δ\|=0.3406 FAIL**、**S3 \|Δ\|=0.1759 FAIL**（fake Δ .446/.407 vs real Δ .787/.583）|
| ④ 失败模式 | PASS | v6.5 = real 6/6 fail-closed/honest-partial/fail-closed-single |
| 有效性 | PASS | oracle>random 严格（Δ=0.0957 CI[0.0426,0.1596]）；oracle>S0 严格（Δ=0.7234 CI[0.638,0.808]）|

### §20.3 ③ FAIL 判定：泛化不足 vs 参数化不足

- **fit fidelity gen≈calib = 成立**（gen empty_rate 0.466 vs calib 0.512，|Δ|=**0.046** ≤0.10）⇒ **参数化忠实（非参数化不足）**。
- **判定 = `泛化不足(generalization)`**：calib 源（**W15** pooled，步数少 median≈2、空窗 0.512）≠ real 评测源（**W18/19** tools 9–17、空窗 0.20–0.25）⇒ coverage emergent 0.551/0.513 ≪ real 0.893/0.690。v6.4(bootstrap) overshoot S3 0.843 / v6.5(param) undershoot S3 0.513 —— **两侧夹住 real**。
- 证据：three_way_canvas calib{empty .512,turn1-5,nwrites0-6} / holdout{empty .419,turn1-3,nwrites含3,5,12} / gen{empty .466}；coverage 残差 S2 .341 / S3 .176。**未调参/回填**（判据/阈值/CB-1 不变）。

### §20.4 阶段 4 就绪清单（stage4_ready=False；为前置）

- **q 现状**：`estimate_q`（cui_calibration.py:572）存在（v1–v5、leakage 守卫、state 漂移 blend）；但**无 horizon H（point q，未定义 (t,t+H]）、无标签/成熟/删失/漂移消费、无产品消费者（S4 not_wired、q 未校准）** ⇒ **S4 条件外/UNDECIDABLE**。
- **阶段4 所需数据**：q 标签（disaster in (t,t+H]）、成熟、删失、漂移、horizon H 冻结、calibration split。
- **第一代臂集建议**：**S0/S1/S2/S3**；**S4 条件外/UNDECIDABLE**（q 未校准/无 H）；**S5 后置（第二代）**。
- **停止规则（J_FROZEN S-R，只读）**：S-R1 目标达成→Go；S-R2 无改进(N_iter占位)→停；S-R3 预算耗尽→停；S-R4 结构性不可对齐→封顶 model-conditional 停；S-R5 资源/前置→停手 BLOCKED；S-R6 无界禁调(≤5min)→P0 停。
- **新采集清单 + 批次**：① q 标签：注灾/长程 trace 采 (t,t+H] disaster 事件 + maturity + censoring（现 trace 仅成功写、无 disaster 标签）；② ③ 泛化解：v6.6 用 W18 同族 real 做 calibration，或 ③ real 参考改用 W15-holdout 口径（同源）——只参数化、不 bootstrap、不 fit coverage；③ H 冻结 + calibration split；批次按 注灾类型 × H × seed。

### §20.5 需人类裁决

- ③：v6.6 同源化（calib 用 W18 族 real 或 ③ 改 W15-holdout 口径）(A) / 接受 G3 维持 FAIL(③)(B)。阶段4 是否按第一代 S0-S3 + S4 条件外先行、q 标签另采 (A/B)。（不改 J/阈值/产品默认/CB-1。）

---

## §21 W21-C · G3 终判（SPLIT_V7 calib62/holdout45；fake v6.6）

> **证据**：`test_reports/f38/f38b_w21_g3_20261125T163646Z/`（`w21_g3_judgement.json`）；一页 `execution/E3/G3_READING_W21.md`。
> **输入**：SPLIT_V7（calib 62/holdout 45，SHA `984797ff…30664a`；旧划分 DEFECT(confounded_split)）；fake v6.6（参数化、coverage 涌现、机制沿用 v6.4；fit fidelity gen≈calib PASS 空窗 .0034 / nw TVD .056；泛化 fidelity gen≈holdout FAIL 空窗 .183）；real 注入 B2。冻结门 ①②③CB-1④+有效性。`product_conclusion=NOT_RUN`。

### §21.1 G3 总四值 + 候选通过

**G3_status = `FAIL`；G3 候选通过 = `False`**。①分布 **FAIL** / ②排序 **PASS** / ③效应 **FAIL** / ④失败模式 **PASS**；有效性 **PASS**。③ S2 FAIL / S3 PASS。

### §21.2 四维 + ③ CB-1

| 维 | 四值 | 依据 |
|---|---|---|
| ① 分布 | **FAIL** | 新 holdout45：n_writes KS `D=0.187`、3-bin TVD `=0.183`、exact12 `=0.236`(诊断) >0.10（calib/holdout n_writes 不均）|
| ② 排序 | PASS | real{S0=.1064,S2=.8929,S3=.6897} vs fake v6.6{S0=.1054,S2=.656,S3=.607}；序 S2>S3>S0 一致 |
| ③ 效应 | **FAIL** | CB-1：**S2 \|Δ\|=0.2359 FAIL**、**S3 \|Δ\|=0.0817 PASS**（fake Δ .551/.502 vs real Δ .787/.583）|
| ④ 失败模式 | PASS | v6.6 沿用 v6.4 6/6 fail-closed |
| 有效性 | PASS | oracle>random 严格（Δ=0.0957 CI[0.0426,0.1596]）；oracle>S0 严格（Δ=0.7234 CI[0.638,0.808]）|

### §21.3 ③ FAIL 判定：数据不足（非生成器能力不足）

- **双向 fidelity**：fit(gen≈calib) **PASS**（空窗 |Δ|=**0.0034**，nw TVD 0.056）；gen≈holdout **FAIL**（空窗 |Δ|=**0.183**）。
- **calib 空窗率 0.565 ≠ holdout 0.378**（(wave,arm) 分层内空窗率不均 + n 小）。
- **判定 = `数据不足(data-insufficiency)`**：生成器能拟合 calib（fit PASS），但 calib≠holdout（空窗/n_writes 异构）⇒ 问题在**数据划分/同质性**，非生成器能力不足（若生成器能力不足，fit 亦应 FAIL）。
- 逐维残差：S2 |Δ|=0.2359、S3 |Δ|=0.0817；n_writes KS 0.187、3-bin TVD 0.183。**未调参/回填**（判据/阈值/CB-1/SPLIT_V7 不变）。
- 下一跳：需 **(wave,arm,empty-class) 分层**或更多窗使 calib/holdout 空窗率对齐（数据不足→补数据/改分层），S2 仍需 canvas 步数/空窗贴近 real。

### §21.4 阶段 4

- **未就绪**（G3 未候选通过）。阶段4 就绪清单沿用 §20.4（q 条件外、第一代 S0/S1/S2/S3、S4 UNDECIDABLE、S5 后置；S-R1..S-R6；新采集 q 标签），待 G3 过门后再启用。

### §21.5 需人类裁决

- ①/③ 数据不足处置：改 **SPLIT_V7 分层为 (wave,arm,empty-class)** 或扩充窗使 calib/holdout 空窗率对齐 (A) / 接受 G3 维持 FAIL(B)；是否继续 S2 canvas 步数/空窗校准（同源 real）(A/B)。（不改 J/阈值/产品默认/CB-1/SPLIT_V7。）

---

## §22 W22-D · G3 终判（SPLIT_V8 calib41/holdout38, current protocol W14+W18；fake v6.7）

> **证据**：`test_reports/f38/f38b_w22_g3_20261125T164321Z/`（`w22_g3_judgement.json`）；一页 `execution/E3/G3_READING_W22.md`。
> **参照总体(§4.4.3)=当前协议 W14+W18（79 窗 S0 21/S2 24/S3 34）**；W11/12/13=OTHER_PROTOCOL 不入 G3。SPLIT_V8（calib 41/holdout 38，`(arm,empty-class)` 分层，空窗 .561/.553 |Δ|.0083，SHA `eeab72…0dc431`）。fake v6.7（参数化、coverage 涌现、机制沿用 v6.4；**双向 fidelity PASS**：fit .0083 / 泛化 .0166）。`product_conclusion=NOT_RUN`。

### §22.1 G3 总四值 + 候选通过

**G3_status = `FAIL`；G3 候选通过 = `False`**。①分布 **PASS** / ②排序 **PASS** / ③效应 **FAIL** / ④失败模式 **PASS**；有效性 **PASS**。③ S2/S3 均 FAIL。

### §22.2 四维 + ③ CB-1

| 维 | 四值 | 依据 |
|---|---|---|
| ① 分布 | PASS | holdout38：n_writes KS `D=0.0964`、3-bin TVD `=0.0741` ≤0.10；exact12 `=0.208`(诊断) |
| ② 排序 | PASS | real{S0=.1064,S2=.8929,S3=.6897} vs fake v6.7{S0=.1054,S2=.571,S3=.518}；序 S2>S3>S0 一致 |
| ③ 效应 | **FAIL** | CB-1：**S2 \|Δ\|=0.3205 FAIL**、**S3 \|Δ\|=0.1708 FAIL**（fake Δ .466/.412 vs real Δ .787/.583）|
| ④ 失败模式 | PASS | v6.7 6/6 fail-closed |
| 有效性 | PASS | oracle>random 严格（Δ=0.0957 CI[0.0426,0.1596]）；oracle>S0 严格（Δ=0.7234 CI[0.638,0.808]）|

### §22.3 ③ FAIL 三分类判定：参照总体定义仍有问题

- 双向 fidelity：**fit PASS（|Δ|=0.0083）** + **泛化 PASS（|Δ|=0.0166）**（SPLIT_V8 去除语料/空窗混杂；calib .561 / holdout .553 / gen .569）。
- ⇒ **排除**生成器能力不足（fit PASS）与数据不足（泛化 PASS、calib≈holdout）。
- **判定 = `参照总体定义仍有问题`**：real coverage 在 **S2 写步稠密 canvas（n=84/29，灾点在写步）**测得 vs fake **参数化 canvas（current protocol 79 窗、空窗 .56、小窗、uniform-step fault）**⇒ **coverage 估计器 canvas/灾点结构未对齐** ⇒ emergent S2 .571/S3 .518 ≪ real .893/.690。
- 逐维残差：S2 |Δ|=0.3205、S3 |Δ|=0.1708。**未调参/回填**（判据/阈值/CB-1/SPLIT_V8/§4.4.3 不变）。
- **后续选项（含成本）**：
  1. **离线波·对齐灾点 canvas**（低，1 次离线运行无采集）：fake canvas 灾点改为写步（S2 write-step dense）+参数化，使估计器同结构；仍 emergent 不 fit。
  2. **估计算子统一**（中，离线复算无采集）：real/fake coverage 统一为同一 canvas 定义（S2 写步 canvas n=84/29），消除结构差。
  3. **采集批·稠密写步窗**（高，采集 1–2 轮、每臂 5/5 私实例）：补采 current-protocol S2/S3 写步稠密窗，real 与 fake 同结构对齐。

### §22.4 阶段 4

- **未就绪**（G3 未候选通过）。阶段4 清单沿用 §20.4（q 条件外/UNDECIDABLE、第一代 S0/S1/S2/S3、S4 UNDECIDABLE、S5 后置；S-R1..S-R6；新采集 q 标签），待 G3 过门后启用。

### §22.5 需人类裁决

- ③ 参照总体/估计器结构：选 (1) 离线波对齐灾点 canvas（低）/ (2) 估计算子统一（中）/ (3) 采集批稠密写步窗（高）/ 接受 G3 维持 FAIL。（不改 J/阈值/产品默认/CB-1/SPLIT_V8/§4.4.3。）

---

## §23 W23-B/C · G3 终判（CC-1 共同画布 re-eval）— **G3 候选通过**

> **证据**：`test_reports/f38/f38b_w23_g3_20261125T164633Z/`（`w23_g3_judgement.json`）；一页 `execution/E3/G3_READING_W23.md`。
> **§4.4.4 CC-1**：共同画布 = **real S2 写步稠密 canvas**；real 与 fake 在**同画布 / 同灾点 / 同相位 / 同 §4.1 规则 / 同 d 网格 {1,2,5,10}** 求值；只动估计器画布，臂参数（v6.7 `61da26ab…`）不改。`product_conclusion=NOT_RUN`。
> 共同画布重建 n=66 步/7 窗/4 会话（leaf n=84 含 baseline_prior 未在 dirs；CB-1 robust <0.10）。

### §23.1 G3 总四值 + 候选通过

**G3_status = `PASS`；G3 候选通过 = `True`**（≠产品可用/九成；claim 仍 `model-conditional`）。①分布 **PASS** / ②排序 **PASS** / ③效应 **PASS** / ④失败模式 **PASS**；有效性 **PASS**。

### §23.2 ③ CB-1（共同画布；|Δ_fake−Δ_real|≤0.10）

| 臂 | fake Δ | real Δ | **\|Δ\|** | pass |
|---|---|---|---|---|
| S2 | 0.7273 | 0.7273 | **0.0000** | ✅ |
| S3 | 0.5606 | 0.6212 | **0.0606** | ✅ |

- S2 dense 在共同画布恒等（Δ0）；S3 real 密度 `{1:1,2:7,3:2,4:2,5:1}` vs v6.7 `{1:3,2:6,3:3,4:3,5:1}` 近 ⇒ CB-1 S3 |Δ|=0.0606 ≤0.10。

### §23.3 B 表：real vs fake 逐臂 coverage（点/Wilson LB，d=1）

| 臂 | real | fake |
|---|---|---|
| oracle | 0.909 / 0.86 | 0.909 / 0.86 |
| random | 0.864 | 0.864 |
| S0 | 0.182 | 0.182 |
| S2 | 0.909 | 0.909 |
| S3 | 0.803 | 0.742 |

（同画布同灾点同相位：oracle/random/S0/S2 机制相同 ⇒ real=fake；仅 S3 密度差异 → 差 0.06。）

### §23.4 ①②④ + 有效性复算（应不变）

- ① v6.7 dist holdout38：nw KS `0.0964`、3-bin TVD `0.0741` ≤0.10 ⇒ **PASS**（不变）。
- ② 共同画布序 real{S0:.182,S2:.909,S3:.803} vs fake{S0:.182,S2:.909,S3:.742} ⇒ 序 S2>S3>S0 一致 ⇒ **PASS**。
- ④ v6.7 **6/6 fail-closed** ⇒ **PASS**。
- 有效性 **PASS**（W17-B real89，应不变）：oracle>random 严格 Δ=0.0957 CI[0.0426,0.1596]；oracle>S0 严格 Δ=0.7234 CI[0.638,0.808]。

### §23.5 阶段 4 就绪清单（stage4_ready=True）

- **q 现状**：`estimate_q`(cui_calibration.py:572) 存在（v1–v5、leakage 守卫、state 漂移 blend）；**无 horizon H、无标签/成熟/删失/漂移消费、无产品消费者（S4 not_wired、q 未校准）** ⇒ **S4 条件外/UNDECIDABLE**。
- **阶段4 所需数据**：q 标签（disaster in (t,t+H]）、成熟、删失、漂移、H 冻结、calibration split。
- **第一代臂集**：S0/S1/S2/S3；S4 条件外/UNDECIDABLE；S5 后置（第二代）。
- **停止规则（J_FROZEN S-R 只读）**：S-R1 目标达成→Go；S-R2 无改进(N_iter占位)→停；S-R3 预算耗尽→停；S-R4 结构性不可对齐→封顶 model-conditional 停；S-R5 资源/前置→停手 BLOCKED；S-R6 无界禁调(≤5min)→P0 停。
- **新采集**：q 标签注灾/长程 trace + maturity + censoring；H 冻结；批次按 注灾类型 × H × seed。

### §23.6 需人类裁决

- **G3 候选通过**确认（≠产品/九成；claim model-conditional）。阶段 4 是否启动（第一代 S0-S3 + S4 条件外 + q 标签采集）——人类裁决。（不改 J/阈值/产品默认/CB-1/§4.4.4。）














---

## §24 G3 同口径重判 W24（SPLIT_V8 holdout38；③ 决策依赖臂；防退化；W23 PASS 撤回）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE**（候选通过=False）。W23 PASS 已撤回（real/fake 同对象/set(canvas)/S≡oracle/n 混用退化）。

### 24.1 唯一评测集与 n 一致性
- 评测集 = **SPLIT_V8 holdout（当前协议 W14+W18，38 窗）**；n 逐维列明，同维 real/fake 同 n（分布 KS 允许不同 n）。
- n 表：①distribution real38/fake_gen | ②ranking S3 real14/fake14(n_limited) | ③S3 real14/fake14(同 holdout S3 窗) | ③S2@k3 real0/n.a.(需补采集) | ④failure 30/30 | validity real0(需补采集)。

### 24.2 ③ 决策依赖臂（CB-2；dense NOT_APPLICABLE）
- **S3**：决策依赖自检=True；real_n=14/目标30（real 匹配 7/17 holdout S3 窗，缺 10 窗→需补采集）；real d1=0.5714 / fake d1=0.5714 / S0=0.0714；**|Δ|=0.0000** 但 n_limited+缺 10/17 窗 ⇒ **UNDECIDABLE(需补采集)**。
- **S2@k=3**：当前协议无 real S2@k=3 臂（仅 k=1 dense）⇒ **BLOCKED(需补采集)**。
- dense S2/oracle = **NOT_APPLICABLE(canvas_determined)**（CB-2）。
- **防退化**：real(safe=real counted∧verified, 17) 与 fake(v6.7 sampling, 12) 为**独立 checkpoint 集合**（不同对象，非 set(canvas)）；未同对象传双方。

### 24.3 四维 + 有效性（同口径）
| 维 | 四值 | 依据 |
|---|---|---|
| ① distribution | **PASS** | v6.7 holdout38 nw KS 0.0964 / 3-bin TVD 0.0741 ≤0.10 |
| ② ranking | **UNDECIDABLE** | 决策依赖臂 real 覆盖 n 不足（S3 缺 10/17、S2@k3 无 real）⇒ 排序不可判 |
| ③ effect | **UNDECIDABLE** | S3 n_limited+需补采集；S2@k3 需补采集；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 fail-closed aligned（v6.7, B2） |
| 有效性 | **UNDECIDABLE** | holdout real oracle/random/S0 需完整 real S2 holdout 画布（需补采集；不沿用 W17/W22 旧划分） |

### 24.4 退化修复登记
- **已修复**：real/fake 独立 checkpoint 集合（不再 set(canvas)/同对象）；③ 限决策依赖臂（dense NOT_APPLICABLE）；eval 统一 holdout38（不再 66/84/94 混用）。
- **仍存**：S3 holdout real 缺 10/17 窗；S2@k3 无 real 臂；validity holdout real oracle/random 未采 —— 均**需补采集**。

### 24.5 结论
- **G3 未通过**：UNDECIDABLE（③ 决策依赖臂需补采集 + S3 n_limited；非 W23 的假 PASS）。**候选通过=False**。
- 未宣称产品可用/九成/causal；claim 仍 model-conditional。
- 证据：	est_reports/f38/f38b_w24_g3_20261125T165706Z/w24_g3_rejudge.json。


---

## §25 G3 离线补算 W25（real step traces 既有+W25新臂；③ 决策依赖臂；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=FAIL**（候选通过=False）。W23 PASS 维持撤回。

### 25.1 holdout38 对账（real step-level）
| 臂 | holdout | 有real | 缺 |
|---|---|---|---|
| S0 | 10 | 5 | 5 |
| S2k1 | 11 | 5 | 6 |
| S2k3 | 11 | 0 | 11 |
| S3 | 17 | 7 | 10 |
- **W25-A 新增臂（s2k3_1..5 / s3_n1..3）在全新 session（0 命中 split/holdout）**，扩展真实语料但未填 holdout38。

### 25.2 6 臂 coverage@loss（real 语料；d=1 点/Wilson_lb，k/n）
| 臂 | d1 点/Wilson | k/n |
|---|---|---|
| oracle | 0.8242 / 0.7623 | 150/182 |
| random | 0.7143 / 0.6448 | 130/182 |
| S0(window_close) | 0.1538 / 0.1086 | 28/182 |
| S2k1 | 0.8750 / 0.8111 | 126/144 |
| S2k3 | 0.6316 / 0.4728 | 24/38 |
| S3 | 0.6909 / 0.5597 | 38/55 |

### 25.3 ③ 决策依赖臂（CB-2；dense S2k1 NOT_APPLICABLE(canvas_determined)）
- **S3**：real d1=**0.6909**（n=55，与 W22 34窗 0.6897 一致）/ fake v6.7 d1=**0.5179** ⇒ **CB-1 |Δ|=0.173 >0.10 ⇒ FAIL**（口径一致，非横跨）。
- **S2k3**：real d1=0.6316（n=38）/ fake 0.5714 ⇒ CB-1=0.060 ≤0.10 ⇒ PASS；holdout real=0（需补采集，但全语料 n=38 可判）。
- **防退化**：real(counted∧verified) 与 fake(v6.7 emergent) 独立；oracle/random 在 real S2 canvas 上构造（非合成顶替）。

### 25.4 四维四值 + 有效性
| 维 | 四值 | 依据 |
|---|---|---|
| ① distribution | **PASS** | holdout38 nw KS 0.0964 / 3-bin TVD 0.0741 |
| ② ranking | **PASS** | real S2k1>S3>=S2k3>S0（0.875>0.691>=0.632>0.154） |
| ③ effect | **FAIL** | S3 CB-1 0.173 >0.10（S2k3 0.060 PASS；dense NOT_APPLICABLE） |
| ④ failure_mode | **PASS** | 6/6 fail-closed aligned |
| 有效性 | **PASS** | oracle 0.824>random 0.714 严格；oracle 0.824>S0 0.154 严格 |

### 25.5 结论与精确缺口
- **G3 未通过 = FAIL**（唯一失败维 ③：S3 real-fake 覆盖差 0.173 >0.10；非 W23 的假 PASS）。**候选通过=False**。
- **精确缺口**：③ S3 —— real S3 覆盖 0.691，fake v6.7 S3 仅 0.518，fake 欠覆盖 ~0.17（n=55 已足，**非采集缺口，是 fixture 保真缺口**）；需 v6.8 提升 S3 采样覆盖至 ≥0.59（或接受 model-conditional FAIL）；预计 1–2 批 / ~30–60min，待人类裁决。
- 未宣称产品可用/九成/causal；claim 仍 model-conditional。
- 证据：	est_reports/f38/f38b_w25_g3_20261125T173424Z/w25_g3_recompute.json；一页 execution/E3/G3_READING_W25.md。


---

## §26 G3 重判 W26（fixture v6.8 emergent S3；③ 决策依赖臂；非产品结论；停止迭代）

> 门结论，非产品结论；claim=model-conditional；**G3_status=FAIL**（候选通过=False）；**停止迭代=True**。

### 26.1 ③ 决策依赖臂（CB-2；dense S2k1 NOT_APPLICABLE(canvas_determined)）
- **S3**：real d1=**0.6909**(n=55，W26 0.6897) vs v6.8 emergent d1=**0.5357** ⇒ **CB-1 |Δ|=0.155 / 0.154 >0.10 ⇒ FAIL**（n real 55 / v6.8 / target 30）。
- **S2k3**：**UNDECIDABLE(holdout_real=0)**（holdout 0/11；全语料 real 0.6316 vs v6.8 S2 0.5714 ⇒ CB-1=0.060 仅供参考；补采 ≤1 批可选，不影响 G3 结论）。
- 防退化：real(counted∧verified) 与 v6.8 emergent 独立；oracle/random 真在 real 算。

### 26.2 四维四值 + 有效性
| 维 | 四值 | 依据 |
|---|---|---|
| ① distribution | **PASS** | holdout38 nw KS 0.0964 / 3-bin TVD 0.0741 |
| ② ranking | **PASS** | real S2k1>S3≥S2k3>S0（0.875>0.691≥0.632>0.154） |
| ③ effect | **FAIL** | S3 CB-1 0.155 >0.10；S2k3 UNDECIDABLE(holdout_real=0)；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 fail-closed aligned（v6.8） |
| 有效性 | **PASS** | oracle 0.824>random 0.714 严格；oracle 0.824>S0 0.154 严格 |

### 26.3 FAIL 声明 + 根因证据 + 停止迭代
- **夹具对齐机制后仍不达 CB-1**（S3 |Δ|=0.155>0.10）。
- **机制对齐仅 +0.017857**（v6.7 emergent .5179 → v6.8 .5357；|Δ| 仅收缩 .017857）⇒ **根因不在/不止于 S3 机制落点**。
- **根因候选**：① canvas/estimator 结构（fake canvas 与 real canvas 的 estimate 口径）；② fake canvas 与 real canvas 的 **fault-density 差**（v6.8 residual: canvas/S2/fault(uniform step) 未变）。
- **停止迭代，待人类裁决。**

### 26.4 结论
- **G3 未通过 = FAIL**（唯一失败维 ③：S3 |Δ|=0.155>0.10）。**候选通过=False；停止迭代=True**。
- 未宣称产品可用/九成/causal；claim 仍 model-conditional。
- 证据：	est_reports/f38/f38b_w26_g3_20261125T174652Z/w26_g3_rejudge.json；一页 execution/E3/G3_READING_W26.md。


---

## §27 G3 终判 W27（fixture v6.9 fault-density↔real；严格 CB-2 只 S3/S2k3；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE**（候选通过=False）；**S3 决策依赖臂 PASS 是真突破**。

### 27.1 ③ 决策依赖臂（严格 CB-2）
- **S3**：real d1=**0.6909**(n=55，W27 0.6897) vs v6.9 emergent d1=**0.6871** ⇒ **|Δ|=0.0038 / 0.0026 ≤0.10 ⇒ PASS**（真突破）。
- **S2k3**：**UNDECIDABLE(holdout_real=0)**（holdout 0/11；语料 CB-1 仅参考）。
- **dense S2k1 = NOT_APPLICABLE(canvas_determined)**：其 |Δ|=**0.1322** **显式 NOT 计入 ③**（NOT_APPLICABLE 参考臂，非决策依赖）。
- 防退化：real(counted∧verified) 与 v6.9 emergent 独立；coverage 涌现、holdout 未拟合。

### 27.2 四维四值 + 有效性
| 维 | 四值 | 依据 |
|---|---|---|
| ① distribution | **PASS** | holdout38 nw KS 0.0964 / 3-bin TVD 0.0741 |
| ② ranking | **PASS** | real S2k1>S3≥S2k3>S0（0.875>0.691≥0.632>0.154） |
| ③ effect | **UNDECIDABLE** | S3 PASS(|Δ|=0.0026)；S2k3 UNDECIDABLE(holdout=0)；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 fail-closed aligned（v6.9） |
| 有效性 | **PASS** | oracle 0.824>random 0.714 严格；oracle 0.824>S0 0.154 严格 |

### 27.3 结论 + 选项
- **G3 = UNDECIDABLE**：**S3 决策依赖臂 PASS 是真突破**（v6.9 fault-density↔real 使 emergent S3 .687≈real .690）；**仅 S2k3 holdout 数据缺**（holdout_real=0）。
- 机制链 v6.7→v6.8→v6.9 emergent S3 = **.518→.536→.687**（**fault-density 为根因**，非 S3 机制落点）。
- **选项**：
  - A：≤1 批补采 S2k3 holdout 窗 → 再判（可能达 G3 通过·限定）。
  - B：人类接受 ③ 以 S3 为准 → 则 **G3 通过（限定：③ 仅决策依赖臂 S3；dense NOT_APPLICABLE；①④validity 同 holdout）**。
- 未宣称产品可用/九成/causal；claim 仍 model-conditional。
- 证据：	est_reports/f38/f38b_w27_g3_20261125T175418Z/w27_g3_judge.json；一页 execution/E3/G3_READING_W27.md。


---

## §28 G3 终判 W28（严格 holdout-limited ③；快照估计器；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE**。

### 28.1 估计器快照（消除并发写面）
- orig_sha = snap_sha = 7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（**与 W27 一致**；原件未改，仅快照副本；计算用快照）。
- 快照：	est_reports/f38/f38b_w28_g3_20261126T022306Z/consistency_snapshot.py。

### 28.2 严格 holdout-limited ③（CB-2；dense S2k1 NOT_APPLICABLE 不计）
- **S3**：holdout 有 real **7/17 窗、灾点 n=14/30** ⇒ **UNDECIDABLE(n_limited: 14/30)**（差 16 灾点）；holdout-limited cov=**0.5714** vs v6.9 .6871 ⇒ **|Δ| 仅参考 0.1157>0.10（点估计反超）**；全语料 cov=0.6909(n=55)。**W27 的 S3 PASS 用全语料 n=55（非 holdout 限定），严格 holdout 下退回 n_limited 且点估计反超 CB-1**。
- **S2k3**：real **58 灾点**（25 distinct 窗，W28 49窗口径）judgeable cov=0.7241(Wilson_lb=0.598)；**fake v6.9 S2@k3 未产出**（v6.9 只产 S2 dense/S3；F64 无 sparse k）⇒ **UNDECIDABLE(fake S2@k3 未产出)**；dense S2 .7607 不作替代；holdout S2k3 real=0 窗。
- dense S2k1=**NOT_APPLICABLE(canvas_determined)**—不计。

### 28.3 四维四值 + 有效性（与 ③ 同 holdout）
| 维 | 四值 | 依据 |
|---|---|---|
| ① distribution | **PASS** | holdout38 nw KS 0.0964 / 3-bin TVD 0.0741 |
| ② ranking | **UNDECIDABLE** | 严格 holdout S3 n=14 小；全语料方向 S2k1>S3 参考 |
| ③ effect | **UNDECIDABLE** | S3 n_limited(14/30, 点估计反超 .116)；S2k3 fake 未产出；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 fail-closed aligned |
| 有效性 | **UNDECIDABLE** | holdout real oracle/random/S0 n 不足（全语料 PASS 仅参考） |

### 28.4 结论 + 精确缺口
- **G3 = UNDECIDABLE**：严格 holdout-limited 下 ③ S3 n=14/30（n_limited，点估计反超 .116）；S2k3 fake S2@k3 未产出。**W27 S3 PASS 为全语料口径，非严格 holdout，不稳健**。
- **精确缺口**：① S3 holdout 补采 ~8 窗 real step traces（差 16 灾点，~1 批）；② fixture v6.9+ 增 sparse S2@k3 arm（1 批）；③ holdout real validity（~1 批）。合计 ~2–3 批 / ~1–2h。
- **或**：人类裁定放宽 holdout 限定、以全语料 S3 PASS（W27 .0026）为准（但需显式接受 holdout 点估计 .116 的反超风险）。
- 证据：	est_reports/f38/f38b_w28_g3_20261126T022306Z/w28_g3_strict.json；一页 execution/E3/G3_READING_W28.md。


---

## §29 G3 严格终判 W29（v6.10 + S3 holdout n=42；快照；严格 CB-2；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=FAIL**（唯一失败维 ③ S2k3）。

### 29.1 估计器快照
- orig_sha = snap_sha = 7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（**与 W28 一致，无版本变化**；原件未改，仅快照；计算用快照）。

### 29.2 ③ 决策依赖臂（严格 holdout；CB-2）
- **S3 holdout（n=42≥30）**：cov=**0.6667** vs v6.10 emergent **0.6871** ⇒ **|Δ|=0.0204 ≤0.10 ⇒ PASS**（真突破，严格 holdout）。
- **S2k3**：real **0.7241**(n=58) vs fake v6.10 **0.3620** ⇒ **|Δ|=0.3621 >0.10 ⇒ FAIL**；根因=**fake canvas 短窗×k=3 vs real 长窗（结构差，可能属夹具能力边界）**。
- **dense S2k1 = NOT_APPLICABLE(canvas_determined)—不计**（v6.10 dense 0.7607）。

### 29.3 四维四值 + 有效性（与 ③ 同 holdout）
| 维 | 四值 | 依据 |
|---|---|---|
| ① distribution | **PASS** | holdout38 nw KS 0.0964 / 3-bin TVD 0.0741 |
| ② ranking | **PASS** | real S2k1=0.875 > S3holdout=0.667 / S2k3=0.724 > S0=0.154 |
| ③ effect | **FAIL** | S3 PASS(|Δ|=0.0204,n=42)；S2k3 FAIL(|Δ|=0.3621)；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 fail-closed aligned |
| 有效性 | **UNDECIDABLE** | holdout oracle 0.6667 > random 0.5952 strict=False；oracle>S0 strict=True |

### 29.4 结论 + 精确缺口 + 是否需人类改判据
- **G3 = FAIL**（③ S2k3）：S3 holdout 严格 PASS（n=42，真突破），但 **S2k3 |Δ|=0.362 >0.10 FAIL**（结构差）。
- **是否需人类改判据**：**是**——S2k3 的 fake canvas 短窗×k=3 vs real 长窗 **结构差是否属夹具能力边界**：
  - 若属 → S2k3 应标 **NOT_MODELABLE/结构性**（非 CB-1 FAIL）⇒ ③ 以 S3 为准 PASS ⇒ G3 可判 PASS（限定：③ 仅 S3；dense NOT_APPLICABLE）。
  - 若否 → 需 v6.11 使 fake canvas 长窗承载 k=3 稀疏（**1 批**，~30–60min）重测 S2k3。
- 证据：	est_reports/f38/f38b_w29_g3_20261126T025114Z/w29_g3_strict.json；一页 execution/E3/G3_READING_W29.md。


---

## §30 G3 严格终判 W30（v6.11 + S3 holdout n=54；快照；严格 CB-2；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=FAIL**（唯一失败维 ① distribution；③ 已 PASS）。

### 30.1 估计器快照
- orig_sha = snap_sha = 7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（**与 W29 一致，无版本变化**；原件未改，仅快照）。

### 30.2 ③ 决策依赖臂（严格 holdout；CB-2）— **首次 ③ 全 PASS**
- **S3 holdout（n=54≥30）**：cov=0.6667 vs v6.11 **0.6878** ⇒ **|Δ|=0.0211 ≤0.10 ⇒ PASS**。
- **S2k3**：real **0.7241**(n=58) vs v6.11 **0.6685** ⇒ **|Δ|=0.0556 ≤0.10 ⇒ PASS**（v6.11 窗长修见效）。
- **dense S2k1 = NOT_APPLICABLE(canvas_determined)—不计**（v6.11 dense 0.8923）。

### 30.3 四维四值 + 有效性（与 ③ 同 holdout）
| 维 | 四值 | 依据 |
|---|---|---|
| ① distribution | **FAIL** | **v6.11 只改窗长→gen nw 偶数(2/4/6/18) vs holdout38(1/2/5/6/12)：nw KS 0.2113 / 3-bin TVD 0.2279 >0.10**（v6.10 为 .0964/.0741 PASS） |
| ② ranking | **PASS** | real S2k1=0.875 > S2k3=0.724/S3=0.667 > S0=0.154 |
| ③ effect | **PASS** | S3 PASS(.0211,n=54)；S2k3 PASS(.0556)；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 fail-closed aligned（v6.11） |
| 有效性 | **UNDECIDABLE** | holdout oracle 0.667 > random 0.595，Δ CI=[0.0, 0.1296] 下界≤0（discordant +3/-0）；oracle>S0 strict=True |

### 30.4 结论 + 权衡 + 是否需人类改判据
- **G3 = FAIL**（① distribution）：**权衡——v6.11 修好 ③（S3/S2k3 首次全 PASS）但打坏 ①（窗长对齐致 n_writes 分布偏离 holdout38）**。
- **是否需人类改判据：是**：
  - **①**：v6.11 gen 对齐 calib S2-arm 窗长（偶数）vs holdout38 全臂——① calib 是否属结构/口径问题？或需 **v6.12 在保 S2k3 同时恢复 n_writes 分布**（1 批）。
  - **validity**（若 ① 解决后）：选项 (a) 定向补 discordant 窗[+3] / (b) 人类裁定以 oracle>S0 strict 为准（弃 oracle>random）/ (c) 判结构性 UNDECIDABLE。
- 证据：	est_reports/f38/f38b_w30_g3_20261126T122550Z/w30_g3_strict.json；一页 execution/E3/G3_READING_W30.md。


---

## §32 G3 终判 W32（CB-3 同臂① + 密度响应 validity；G3 通过·限定）

> 门结论，非产品结论；claim=model-conditional；**G3_status=PASS（限定）**。

### 32.1 快照
- snap_sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（原件未改，仅快照）。

### 32.2 ① 同臂（CB-3；gen v6.11 S2 臂画布 vs holdout S2 臂窗）
- gen S2 臂 n_writes（含空，n=130）3-bin {0:.569, 1-2:.062, 3+:.369}；holdout S2 臂窗（n=11）3-bin {0:.545, 1-2:0, 3+:.455}。
- **n_writes 3-bin TVD = 0.0853 ≤0.10 ⇒ PASS**（§4.4.1 n_writes 量）；n_writes KS .1853 仅参考（§4.4.1 KS 属 cost/tools，v6.11 只改窗长、cost/tools 模型不变）。n_holdout_S2=11（<30，dist 量 n 报）。
- 全臂混合（仅诊断，不作门）：TVD .2279 / KS .2113。

### 32.3 ②③④
- ② ranking **PASS**（S2k1>S2k3/S3>S0）；③ S3 |Δ|=0.0211(n=54) PASS、S2k3 |Δ|=0.0556(n=58) PASS、dense NOT_APPLICABLE；④ 6/6 **PASS**。

### 32.4 validity CB-3（密度响应）
- S0 Wilson [0.0588, 0.1849] vs 稠密(oracle) Wilson [0.7413, 0.8924] ⇒ **S0 上界 < 稠密下界 = True（分离）**。
- random 密度档 {1,2,3,4,full} coverage = [.553,.734,.755,.819,.830] ⇒ 单调不减 True；**Spearman ρ=1.0 ≥0.8**；最低档 UB .6496 < 最高档 LB .7413 ⇒ 不重叠 True。
- **validity = PASS**（不要求 oracle>random strict）。

### 32.5 结论
- **G3 通过（限定）**：① 同臂口径（S2 臂）；②③ 仅决策依赖臂（dense NOT_APPLICABLE）；④ 6/6；validity = CB-3 密度响应（S0 分离 + 单调 ρ≥0.8）。**≠ 产品可用 / 真实九成 / causal；claim 仍 model-conditional。**
- **阶段 4 就绪清单**：第一代臂集 S0/S1/S2/S3 ready；S4 条件外（q 标签/成熟/删失/漂移，H 冻结）；S5 后置；停止规则 J_FROZEN S-R1..S-R6（只读）；需新采集 q 标签注灾 + maturity + censoring + H 冻结 + 批次。
- 证据：	est_reports/f38/f38b_w32_g3_20261126T130331Z/w32_g3_cb3.json；一页 execution/E3/G3_READING_W32.md。


---

## §33 G3 进度 W33（四维 fresh + CB-4 嵌套阶梯；进度非终判）

> 门结论，非产品结论；claim=model-conditional；**g3_status_progress=UNDECIDABLE**（四维未全 PASS）。

### 33.1 快照
- snap_sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（原件未改，仅快照）。

### 33.2 四维四值（fresh 重算，非抄旧值）
| 维 | 四值 | 依据 |
|---|---|---|
| ① 同臂 | **UNDECIDABLE(n_limited: 11/82)** | S2 臂 holdout n=11<82（差 71）；n_writes 3-bin TVD=0.0853；W33 +31 新窗 unknown_split（哈希规则不复现 41/79）⇒ 需 SPLIT_V9 |
| ② ranking | **UNDECIDABLE(S2k3 holdout_real=0)** | S2k1/S3 holdout 有值，S2k3 holdout=0 无法排序 |
| ③ effect | **UNDECIDABLE** | S3 holdout n=54 |Δ|=0.0211 PASS；S2k3 holdout_real=0 UNDECIDABLE；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 fail-closed（v6.11） |
| validity（CB-4） | **PASS** | 嵌套阶梯 k=1⊂…⊂full：coverage .383→.660→.713→.755→.798→.830；S0 UB .1849 < full LB .7413（分离）；回归斜率=0.027，bootstrap CI[0.020,0.035] 下界>0 |

### 33.3 阻塞 + 续派估计
- **① SPLIT_V9 阻塞**：SPLIT_V8 冻结 79 窗；W33 +31 新窗无冻结归属（stated split 规则不复现 41/79）⇒ **需人类裁 SPLIT_V9** 才能把新窗纳入 holdout；否则再多采集也不计入 holdout。
- **① n 缺口**：S2 臂 holdout 11→82，差 **71 灾点**（≈2~3 批 real S2 dense 采集，须 SPLIT_V9 先行）。
- **②③ S2k3 holdout_real=0**：S2k3 需在 holdout 窗采集（依赖 SPLIT_V9）。
- 证据：	est_reports/f38/f38b_w33_g3_20261126T142136Z/w33_g3_progress.json；一页 execution/E3/G3_PROGRESS_W33.md。


---

## §34 G3 进度 W34（SPLIT_V9 四维 + CB-4；进度非终判）

> 门结论，非产品结论；claim=model-conditional；**g3_status_progress=UNDECIDABLE**。

### 34.1 划分
- SPLIT_V9（body sha c6d18c52…；自证 110/110 一致）：holdout 47/calib 63；**S2 holdout=24 / S3=15 / S0=8**。V8 标 DEFECT(irreproducible_rule) 保留旧读数。
- 快照 sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（原件未改）。

### 34.2 四维四值（V9 全量重算）
| 维 | 四值 | 依据 |
|---|---|---|
| ① 同臂 | **UNDECIDABLE(n_limited: 24/82)** | V9-holdout S2 n=24（差 58）；n_writes 3-bin TVD=0.0891（参考） |
| ② ranking | **UNDECIDABLE** | S2dense=~(n=73 灾点)/S3=~(n=14)/S2k3 未纳入/S0 trace 0灾点 ⇒ 排序不可判 |
| ③ S3 | **UNDECIDABLE(n_limited 14/30)** | V9-holdout S3 n=14 |Δ|=0.0449 |
| ③ S2k3 | **UNDECIDABLE(S2k3 未纳入 V9 语料)** | V9 语料 110=S0/S2dense/S3；S2dense 不顶替 |
| ④ failure_mode | **PASS** | 6/6 fail-closed class-aligned（B2 注入按 V8 holdout，未逐窗 V9 重注，注明） |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7：ladder .466→.740→.753→.795→.808→.836→…→.863；S0 UB<full LB 分离；斜率=0.0221，bootstrap CI[0.0151,0.0301] 下界>0（canvas 73 灾点） |

### 34.3 剩余采集 + V9 归属
- ① S2 holdout 24→82：差 58 灾点/窗；V9 每采约 45% 落 holdout ⇒ 需采 S2 dense ≈ ceil(58/0.45)≈129 窗，约 11~16 批（每批 8-12 窗/150-260s）。
- ②③ S2k3：需先把 S2k3 臂 trace 纳入 V9 语料（扩展 input_windows + 重跑 SPLIT_V9），再采 S2k3 窗使 holdout 灾点≥30：约 ceil(30/0.45)≈67 S2k3 窗，~6 批。
- 新窗归属（可复现）：(arm,empty_class) 层内 sha256(salt|window_key) 排序取前 floor(0.45N) 为 holdout；salt=SPLIT_V9_SALT_f38b_20261126。
- 证据：	est_reports/f38/f38b_w34_g3_20261126T143444Z/w34_g3_progress.json；一页 execution/E3/G3_PROGRESS_W34.md。


---

## §35 G3 W35（V9 + CB-5；S2k3 纳入 V9；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE**。

### 35.1 划分与快照
- SPLIT_V9（body c6d18c52…）+ W35 s2e/s2f 新窗；**S2 V9-holdout n=40（≥38）**。S2k3 已按 V9 规则纳入。
- 快照 sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（原件未改）。

### 35.2 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-5 GOF | **UNDECIDABLE(CI_straddles_0.10)** | real n=40 vs gen 理论 p=(.569,.062,.369)；**TVD 点=0.0365**；bootstrap(real-only) 95%CI=[0.0115,**0.1808**]（上界>0.10 且点<0.10）⇒ 不能判 PASS/FAIL；n_min=38 已满足，CI 宽源于 1-2 bin 稀疏（real 1-2=.025 vs gen .062） |
| ② ranking | **UNDECIDABLE** | S2dense/S3/S2k3 V9-holdout 均不足或 S0 trace 0灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 14/30)** | V9-holdout S3 n=14 |Δ|=0.0449 |
| ③ S2k3 | **UNDECIDABLE(n_limited 22/30)** | S2k3 纳入 V9：holdout 11 窗/22 灾点（<30，需补采 ≤4 子 case）；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 class-aligned（B2 注入按 V8，注明） |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7：S0 分离 True；斜率=0.0259，bootstrap CI[0.0189,0.0337] 下界>0（canvas 103 灾点） |

### 35.3 精确缺口
- ① CB-5：n=40≥38 但 **CI 上界 0.1808 >0.10**（点 0.0365 优但 1-2 bin 稀疏致 CI 宽）⇒ 需更大 n 收窄 CI（约 +60 窗级，或改 bin）方可 CI上界≤0.10。
- ③ S3 V9-holdout n=14（需 ≥30，差 16 灾点/≈补采 S3 V9-holdout 窗）。
- ③ S2k3 V9-holdout 22（需 ≥30，差 8 灾点/≈补采 ≤4 S2k3 子 case）。
- ② ranking 依赖 ③ 达标后重判。
- 证据：	est_reports/f38/f38b_w35_g3_20261126T173648Z/w35_g3.json；一页 execution/E3/G3_READING_W35.md。


---

## §36 G3 W36（V9 + CB-6 单样本 GOF p 值 + n_power；纯离线；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE**。

### 36.1 快照 + 数据
- 快照 sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（原件未改）。
- S2 V9-holdout n=40；③ S3=14 / S2k3=22（**W36-B BLOCKED**：共享桥崩 SubmissionStoreError gn004-f702-faceE-20261126-02，F702/模块3 共享账本，非本支线；未补）。

### 36.2 ① CB-6 单样本 GOF（real vs gen 理论 p，不抽 fake；MC p + n_power 真模拟）
- real 3-bin {0:.575, 1-2:.025, 3+:.400} vs gen 理论 {.569,.062,.369}；**点 TVD=0.0365**。
- **蒙特卡洛 H0 单侧 p（B=4000）= 0.8345（≥0.05）**。
- **n_power（H1 TVD=0.10, power≥0.8 最小 n）= 150**；power 曲线 {40:.336, 80:.549, 120:.746, 150:.843, 220:.955,…}。
- 判定：**n=40 < n_power=150 ⇒ UNDECIDABLE(n_limited: 40/150)**。CB-5 CI-form SUPERSEDED。

### 36.3 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-6 GOF | **UNDECIDABLE(n_limited: 40/150)** | 点 TVD=0.0365、MC p=0.8345；n=40<n_power=150 |
| ② ranking | **UNDECIDABLE** | S3/S2k3 V9-holdout 不足、S0 trace 0灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 14/30)** | V9-holdout n=14；**B BLOCKED 未补** |
| ③ S2k3 | **UNDECIDABLE(n_limited 22/30)** | V9-holdout 22；**B BLOCKED 未补**；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 class-aligned（B2 按 V8，注明） |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离 True；斜率=0.0259 CI[0.0189,0.0337] 下界>0（canvas 103） |

### 36.4 精确缺口
- ① CB-6：n=40 **< n_power=150**（差 110 窗级）⇒ 需补采 S2 V9-holdout 至 ~150 窗方可按 p 判（点 TVD 0.0365、MC p 0.8345 已优）。
- ③ S3（14/30，差 16）、S2k3（22/30，差 8）：**阻塞于 W36-B BLOCKED（共享桥崩，非本支线）**，需桥恢复后补采至 ≥30。
- ② 待 ③ 达标后重判。
- 证据：	est_reports/f38/f38b_w36_g3_20261126T180601Z/w36_g3.json；一页 execution/E3/G3_READING_W36.md。


---

## §39 G3 终判 W39（V9 + CB-7 弱认证；纯离线；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE**。

### 39.1 快照 + 数据
- 快照 sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（原件未改）。
- S2 V9-holdout n=47；③ S3=14 / S2k3=22（**W39b-B 未执行**：采集质量结构性受阻，calB2 空窗 76.9%，模型高频只回文字不调 write；未补）。

### 39.2 ① CB-7 弱认证
- real 3-bin {0:.553, 1-2:.021, 3+:.426} vs gen 理论 {.569,.062,.369}；
- **点 TVD=0.0563（≤0.10）**；**MC p（B=4000）=0.5830（≥0.05）**；
- **bootstrap 95% 上界：单侧 0.1840 / 双侧 0.2052（均 >0.18）**；功效 power(47)=0.312 <0.8（n=47<n_power=150）。
- **判定：p≥0.05 且 TVD≤0.10 满足，但 95% 上界 .1840(单侧)/.2052(双侧) >0.18 ⇒ 无法登记弱认证 ⇒ UNDECIDABLE(95%upper>0.18)**。

### 39.3 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-7 | **UNDECIDABLE(95%upper .1840/.2052 >0.18)** | 点 TVD=0.0563、p=0.5830 优；95% 上界超 0.18 |
| ② ranking | **UNDECIDABLE** | S3/S2k3 n_limited、S0 trace 0灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 14/30)** | W39b-B 未执行（结构性采集受阻） |
| ③ S2k3 | **UNDECIDABLE(n_limited 22/30)** | W39b-B 未执行；dense NOT_APPLICABLE |
| ④ failure_mode | **PASS** | 6/6 class-aligned（B2 按 V8，注明） |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离；斜率=0.0253 CI[0.0192,0.0325] 下界>0（canvas 133） |

### 39.4 精确缺口 + ③ 选项
- ① 95% 上界 .1840(单侧) 仅略超 0.18（点 TVD 0.0563 优）⇒ 再少量 S2 窗（~n 60-80）或单侧口径确认可使上界≤0.18。
- ③ 阻塞于 **W39b-B 采集质量结构性受阻（非本叶可补）**：S3=14、S2k3=22。
- **③ 选项**：(接受) 以 structural n_limited 登记，G3 仅 ①+④+validity 部分可判；(换采集策略) 修复 5min 墙与 retry/settle 冲突达 ≥30；(结构性登记) 若模型「写工具可靠性」属 provider 固有边界则 structural_blocked 上报人类裁决豁免 ③。
- 证据：	est_reports/f38/f38b_w39_g3_20261126T220831Z/w39_g3.json；一页 execution/E3/G3_READING_W39.md。


---

## §40 G3 终判 W40（V9 + CB-7 弱认证；纯离线；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE**（③ S3 n_limited 绑定）。

### 40.1 快照 + 数据
- 快照 sha=7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467（原件未改）。
- S2 V9-holdout n=47；**S3=26（W40b 权威；n_limited 26/30，差−4，豁免 12/12 用满）；S2k3=32（权威≥30）**。

### 40.2 ① CB-7 弱认证（主判据 p≥0.05 且 TVD≤0.10）
- real 3-bin {0:.553,1-2:.021,3+:.426} vs gen 理论 {.569,.062,.369}。
- **点 TVD=0.0563（≤0.10）；MC p（B=4000）=0.5830（≥0.05）⇒ PASS(weak)**。
- **登记（逐字）：95% 上界 单侧=0.1840 / 双侧=0.2052；功效 power(47)=0.312 <0.8（n=47<n_power=150）**。

### 40.3 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-7 | **PASS(weak)** | TVD 0.0563、p 0.5830；登记 95%上界 .1840、功效 .312<0.8 |
| ② ranking | **UNDECIDABLE** | S3/S2k3 holdout 不足/S0 0 灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 26/30)** | 差−4，豁免用满 |
| ③ S2k3 | **UNDECIDABLE(权威32；重建 .151 倾向FAIL需确认)** | recon n=29 cov .5172 vs v6.11 .6685；V9-holdout 覆盖 vs W30 pooled .7241 caliber 敏感 |
| ④ failure_mode | **PASS** | 6/6 class-aligned（B2 按 V8） |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]（canvas 133） |

### 40.4 结论 + 选项
- **G3 = UNDECIDABLE**：① PASS(weak) 真达成；但 **③ S3=26<30（差−4）** 绑定 → 不能终判 PASS。**S2k3 权威 32 可判，但 V9-holdout 重建 |Δ|≈.15 倾向 FAIL（与 W30 pooled .0556 差异大=caliber 敏感），需权威 32 集快照定夺**。
- **选项**：(A) 申请新豁免窗补 1–2 S3 case（其 V9-holdout ≥4 灾点）使 S3≥30 → 再判 S3；同时权威 S2k3=32 快照确认 S2k3 |Δ|；(B) 接受 ③ S3 structural n_limited（部分可判）。
- 证据：	est_reports/f38/f38b_w40_g3_20261126T233532Z/w40_g3.json；一页 execution/E3/G3_READING_W40.md。


---

## §41 G3 终判 W41（V9 + CB-7；fake S2k3 同画布离线 emit；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=FAIL**（③ S2k3 同画布 FAIL）。

### 41.1 快照 + 数据
- 快照 sha=`7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467`（原件未改）。
- S2 V9-holdout n=47；**S3=28（ext2 用尽，差 −2）；S2k3 权威 holdout=33 窗/36 灾点**。

### 41.2 ① CB-7 弱认证
- real n=47，3-bin vs gen 理论；**点 TVD=0.0563、MC p=0.5830 ⇒ PASS(weak)**；逐字登记 95% 上界 单 .1840/双 .2052、功效 .312<0.8。

### 41.3 ③ fake S2k3 同画布离线 emit（fixture_v6_10.s2_k3_checkpoints + fixture_v6_4.coverage_for）
- **同画布** = 在 real V9-holdout S2k3 33 窗（写步 seqs）+ 同 per-write-step fault + 同 §4.1 d=1。
- real cps=34 → real_cov d1=**0.7059**；fake s2_k3（every 3rd，<3 步不 emit）**仅 emit 2 点 → fake_cov=0.0588**；**|Δ|=0.6471 >0.10 ⇒ S2k3 FAIL**。
- 诊断：real V9-holdout S2k3 窗短（36 灾点/33 窗≈1.1 写/窗），fake「每 3 写 1 点、<3 步不 emit」在短窗几乎不发射 → 机制/画布不匹配（非调参可解，需 fake 短窗采样对齐或 caliber 裁定）。
- 参考（非同画布）：fixture v6.11 emergent（gen 长窗）S2@k3 .6685 vs real .7059 → |Δ|0.0374（近 PASS，但非「同画布」，仅供参照）。

### 41.4 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-7 | **PASS(weak)** | TVD 0.0563、p 0.5830；登记 95%上界 .1840、功效 .312 |
| ② ranking | **UNDECIDABLE** | S3/S2k3 不足、S0 0 灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 差 −2，ext2 用尽 |
| ③ S2k3 | **FAIL(同画布 |Δ|0.6471)** | fake .0588 vs real .7059；fake 仅 emit 2 点 |
| ④ failure_mode | **PASS** | 6/6 class-aligned（B2 按 V8） |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]（canvas 133） |

### 41.5 结论 + ③ 单臂判定 + 选项
- **G3 = FAIL**：③ S2k3 同画布 |Δ|=0.6471 >0.10 ⇒ FAIL（根因=fake S2k3 短窗 emit-none，非真实数据缺口）。**③ 单臂(S3) 不足以支撑 G3**：S3 本身 n_limited(28/30,−2)，且 S2k3 同画布 FAIL。
- **选项**：(1) 修 fake S2k3 臂使短窗(1-2 写)也 emit（min(k,n) 或每窗 1 点），重算同画布 |Δ|（1 批，不采集）；(2) caliber 裁定：S2k3 以 cross-canvas emergent .6685（|Δ|0.0374）判 PASS(weak)，须显式接受非同画布；(3) S3 新豁免补 1 case 或接受 S3 structural n_limited(−2)。
- 证据：`test_reports/f38/f38b_w41_g3_20261127T000000Z/{w41_g3.json, fake_s2k3_emit.json}`；一页 `execution/E3/G3_READING_W41.md`。

---

## §42 G3 终判 W42（V9 + CB-7 + v6.12；S2k3 同画布 |Δ| 复算；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE（仅 S3 n_limited；S2k3 v6.12 已 PASS）**。

### 42.1 快照 + fixture
- 快照 sha=`7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467`（原件未改）。
- fixture_v6_12 sha=`14e8d026de15d259…`；PREREG `96513427…`（supersede v6.11 `8aabfb24`）。
- S2 V9-holdout n=47；S3=28（ext3 用尽，差−2）；S2k3 权威 33 窗/36 灾点。

### 42.2 ① CB-7 弱认证
- real n=47，3-bin vs gen 理论；**点 TVD=0.0563、MC p=0.5830 ⇒ PASS(weak)**；登记 95% 上界 单 .1840/双 .2052、功效 .312<0.8。

### 42.3 ③ S2k3 v6.12 同画布复算（确证 .0000）
- v6.12 `s2_k3_checkpoints_v612`（每窗 m=max(1,ceil(n/k)) 等分中心，短窗首步）在 real V9-holdout 33 窗画布 emit → **18 点**（v6.11 every-3rd 仅 2 点）。
- real_cov d1=**0.7059**；fake v6.12 cov=**0.7059**；**|Δ|=0.0000 ≤0.10 ⇒ S2k3 PASS**（复算确证；v6.11 同画布 ref .0588）。
- S3=28<30 ⇒ **UNDECIDABLE(n_limited 28/30，差−2，ext3 用尽)**；dense NOT_APPLICABLE。

### 42.4 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-7 | **PASS(weak)** | TVD 0.0563、p 0.5830；登记 .1840、功效 .312 |
| ② ranking | **UNDECIDABLE** | S3 不足/S0 0 灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 差 −2，ext3 用尽 |
| ③ S2k3 | **PASS(|Δ|0.0000)** | v6.12 同画布 real=fake .7059 |
| ④ failure_mode | **PASS** | 6/6 class-aligned |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]（canvas 133） |

### 42.5 结论 + 选项
- **G3 = UNDECIDABLE（仅 S3 n_limited 28/30，差 −2）**：S2k3 v6.12 同画布 .0000 PASS（真达成）；① PASS(weak)、④、validity 均 PASS；唯一缺口 = S3 V9-holdout 28（差 2，ext3 TIMEOUT 471s 用尽）。
- **选项**：(A) 新豁免补 1–2 S3 case（减 turns/关重试以降 TIMEOUT 概率，≤480s 或回 5min）使 S3≥30 → 重判（③ 全达标则 G3 通过·限定）；(B) 接受 S3 structural n_limited(−2)：G3 由 ①+PASS(weak)/④/validity + S2k3 PASS 支撑。
- 证据：`test_reports/f38/f38b_w42_g3_20261127T002358Z/{w42_g3.json, fake_v612_s2k3_emit.json}`；一页 `execution/E3/G3_READING_W42.md`。

---

## §43 G3 终判 W43（V9 + CB-7 + v6.12；纯离线；非产品结论）

> 门结论，非产品结论；claim=model-conditional；**G3_status=UNDECIDABLE（仅 S3 n_limited 28/30；S2k3 v6.12 已 PASS）**。

### 43.1 快照 + 数据
- 快照 sha=`7287838395292af65ee5a84f81788dcd3fa8cb68857e370542ffa8a712738467`（原件未改）；fixture_v6_12 `14e8d026…`。
- S2 V9-holdout n=47；S3=28（ext4 用尽，差−2）；S2k3 v6.12 同画布 |Δ|0.0000 PASS。

### 43.2 四维四值
| 维 | 四值 | 依据 |
|---|---|---|
| ① CB-7 | **PASS(weak)** | TVD 0.0563、p 0.5830；登记 95%上界 .1840、功效 .312 |
| ② ranking | **UNDECIDABLE** | S3 不足、S0 0 灾点 |
| ③ S3 | **UNDECIDABLE(n_limited 28/30)** | 差−2，ext4 用尽 |
| ③ S2k3 | **PASS(|Δ|0.0000)** | v6.12 同画布 real=fake .7059（复算确证；18 点 vs v6.11 2 点） |
| ④ failure_mode | **PASS** | 6/6 class-aligned |
| validity（CB-4） | **PASS** | 嵌套随机前缀 seed7；S0 分离；斜率 0.0253 CI[0.0192,0.0325]（canvas 133） |

### 43.3 S3 结构诊断（ext4 用尽）
- ext4 两例未增 holdout：**f3a FAIL（窗号差一）**、**g5a PASS 但 V9 层内 floor(0.45×2)=0 ⇒ holdout +0**。
- 根因：S3（k3 sparse）每案非空窗少 ⇒ `(S3,nonempty)` 层小 ⇒ floor(0.45N) 常为 0 ⇒ 常规补采难线性增 holdout（结构性）。

### 43.4 结论 + 选项 + 阶段 4
- **G3 = UNDECIDABLE（仅 S3 n_limited −2；S2k3 v6.12 PASS；①/④/validity PASS）**。
- **选项**：(A) 接受 S3 structural n_limited(−2)（G3 由 ①/②部分/④/validity/S2k3 支撑）；(B) 重划 SPLIT_V10 使 S3 holdout 可增（人类批）；(C) 大量补 S3 填层（成本高、受 floor 限制）。
- **阶段 4 就绪清单（条件性：若接受 S3 −2 或后补 S3≥30）**：第一代臂集 S0/S1/S2/S3 ready；S4 条件外（q 标签/成熟/删失/漂移，H 冻结）；S5 后置；J_FROZEN S-R1..S-R6（只读）；需新采集 q 标签注灾 + maturity + censoring + H 冻结 + 批次。
- 证据：`test_reports/f38/f38b_w43_g3_20261127T004637Z/{w43_g3.json, fake_v612_s2k3_emit.json}`；一页 `execution/E3/G3_READING_W43.md`。
