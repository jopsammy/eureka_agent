# GROUP_FREEZE — W50 价值加权目标与策略求解（组级契约 v1）

> **角色**：中层 / group lead（W50）。本文冻结组级基线（值函数 / 损失度量 / 策略定义 / 比较口径 / 红先证 / 预算 / d 映射 / 证据 / 三值），供叶 W50-a（理论）与 W50-b（计算）**逐字对齐**。
> **召回（本节点 = 中层）**：G0-zero-mask-meta-discipline-ritual（已读 `references/middle-layer.md`）· M4-ringofamphoreus（单支线可写面，无跨支线修复/共享面，不建权威代表）· cross-branch-coordination/TSL（共享面只读；未起实例/端口，未碰核/桥/Cherry）。
> **claim 上限**：`model-conditional`（受 v2 声明崩溃模型 `crash_model.py` 约束）；不推真实世界、不宣称产品可用 / causal / 闭合。
> **三值**：`[已证实]`=脚本直算且可复算；`[推断]`=机理归因未独立核；`[当前不可判定]`=缺数据/越界。

---

## §0 上游事实（已由主线程与 group lead 核对，叶不得重新发明）

1. **v 数据可用**：`StepFeature.bytes_logical` 与 `Point.bytes_logical` 携带真实每步逻辑字节（S3 19 点 1287–6895；S2k3 11 点 1644–4173，全非零）。
2. **q 与 v 结构相关（决定性）**：`crash_model.hazard(feat,tier)` = `base_p·(1 + w_tail·tail + w_bytes·bytes_norm·pos_ramp + w_run·big_run)`。`w_bytes`：low .20 / medium .90 / high 1.60 ⇒ **q 对 bytes 单调**。实测每会话 Pearson(h,bytes)：S3 = 1.00/0.57/0.76（med）、S2k3 = 0.18/0.30（med）。⇒ **`Cov(q,v) > 0` 由构造保证且实测为正。**
3. **W48**：v=距离（常数价值）下 q-adaptive 相对 uniform 仅 +2.0pp 可归因于 q（其余为「前一步放置结构」+「每窗保底」伪影）；d=6 反更差。
4. **W49/W49b**：放置上限 raw +24pp 主要是「自由最优间距 vs 每窗1点 uniform」结构差；等自由度（haz-info）净价值 max +11.9pp、≥15pp=0。q 排序只能拿 10–14%。
5. **画布极小**：S3 3 会话/10 窗/19 点；S2k3 2/7/11。统计分辨率有限，一律报 Wilson/bootstrap CI，禁止单点断言。

> **由此推得(W50 的核心命题，供 W50-a 形式化)**：q 的**增量**价值不能由「q vs uniform」或「q vs 纯间距」测——二者都含 v 或结构混淆。**唯一干净的 q 隔离基线是 `value-oracle`（已知 v、未知 q）**。q 的真实价值 = `q-weighted − value-oracle`；天花板 = `full-oracle − value-oracle`。**当 q 是 v 的函数（hazard∝bytes）时，value-oracle 已吃掉大部分 v 信号 ⇒ q 的增量应远小于 total。** 这正是 brief §"即使 Cov>0 也拿不到增益"的候选机制。

---

## §1 值函数 v（三档，逐字冻结）

per-session 归一，使**每会话每步平均价值 = 1**（⇒ d 在所有档位都是「平均步当量」，与 v=常数 的距离口径可比）：

| 档 | 定义 | 归一 |
|---|---|---|
| **v1 = const（阴性对照）** | v(u) = 1 ∀u | 已 mean=1；`V_lost` = 距离 L（复现 W48 口径） |
| **v2 = bytes** | v_raw(u) = `bytes_logical(u)` | `v(u) = v_raw(u) / mean_bytes(session)` |
| **v3 = graded（分级）** | 每会话按 bytes 三分位定级 `g(u) ∈ {1,2,3}`（<q33→1，[q33,q67)→2，≥q67→3；并列按 seq 升序打破） | `v(u) = g(u) / mean_g(session)` |

- 归一为 per-session 正标量缩放，**不改变会话内 `Cov(q,v)`**（W50-a 理论相关量不受损）。
- v3 分位规则必须写死在脚本并写进结果 JSON；叶不得自行更换分档口径。

## §2 价值损失度量（逐字冻结）

- 打点落在步 i **不保护 i**：崩溃于 t 从**严格早于** t 的最近打点 `s(t)=max{c∈C: c<t}` 恢复；无则从**会话起点**（`CALIBER_SESSION_START`：`seq_start−1` 虚拟点，故首步 V_lost 含首步价值）。
- `V_lost(t) = Σ_{u∈(s(t), t]} v(u)`（同会话，按 seq）。
- 目标量：`P(V_lost ≤ d) = Σ_t 1[V_lost(t) ≤ d] / N_steps`（**uniform 口径**，用于 uniform/spacing/value-oracle）；对 q-感知口径为 `Σ_t q_t·1[V_lost(t)≤d] / Σ_t q_t`（用于 full-oracle / 报 E[V_lost]）。**两口径都报，并标注**。
- `E[V_lost] = Σ_t q_t·V_lost(t) / Σ_t q_t`。
- 崩溃事件级 MC 采样与 W48 一致：每 (mode,tier,seed∈0..59) 用 `generate_crashes`，对每个 y_phys 事件算 V_lost；聚合到事件级分母。所有曲线/Pareto 用事件级。

## §3 五策略（逐字冻结；等预算 C = Σ_w min(k,|w|)，与 uniform-k 完全相同）

| 策略 | 定义（只读 observable features 或声明 oracle 量） | 自由度 |
|---|---|---|
| `uniform-k` | `crash_model.place_uniform(feats,k,seed*1000+17)`（每窗随机 k 点） | 每窗随机 |
| `spacing` | DP 最优间距，**v=1 且 q=1**（纯距离，双盲）；目标 max Σ_i 1[distance(i)≤d]，**恰 C 点**、自由位置 | 自由位置 |
| `value-oracle` | DP 最优，**已知真 v、q=1**（假设 uniform 崩溃，q 盲）；目标 max Σ_i 1[V_lost(i)≤d]，**恰 C 点**、自由位置 | 自由位置 |
| `q-weighted` | 启发式：按 **q̂_t·v_t** 全局降序，落在危险步的 pre-step `max(0,idx-1)`，去重，按同序补点至**恰 C**（=W48 qa_global 逻辑，weight 换 q̂·v）；另报 `q-weighted-floor1` 变体（每窗保底1点）作敏感度 | 全局排序+前一步 |
| `full-oracle` | DP 最优，**已知真 q(=hazard) 且真 v**；目标 max Σ_i q_i·1[V_lost(i)≤d]/Σq_i，**恰 C 点**、自由位置（上限） | 自由位置 |

- **q̂ 协议**：沿用 `v2/w48/qhat.py` + `equal_budget.py::build_step_rows/fit_calibration/predict_session_q`（tier-blind 中性先验 medium、审计 tied to h、rate 分离弱→仅排序器）。**不得**把 tier / Y_phys 喂进 q̂ 路径。
- **C 点数逐格核对**（W49b 教训）：结果 JSON 必含每 (dataset,tier,v,k) 的 `{uniform_C, spacing_C, value_oracle_C, qweighted_C, full_oracle_C}`；任一 != uniform_C（容差 0，自由位置 DP 强制恰 C）→ 该格 `UNDECIDABLE(budget_mismatch)`。**禁止「≤C 且并列取更少」**。
- **自由度告警**：uniform 每窗随机 vs DP 自由位置存在自由度差（W49b 已证实）。q 隔离比较（q-weighted vs value-oracle）须在结果中显式标注该残差；若可行，追加 `value-oracle-perwindow`（限制到每窗位置的 DP 变体）作敏感度。

## §4 网格

- 数据集：`S3`（主）/ `S2k3`（辅，稀疏）。
- 崩溃模式：`risk_conditioned`（tier ∈ low/medium/high，主）；`uniform_crash`（tier=high，阴性对照）。
- v：`const` / `bytes` / `graded`。
- d ∈ {1,3,6,12}（平均步当量；见 §1）。
- k ∈ {1,2,3,4}（预算，per-window）。
- seeds：crash 0..59；selfcheck 0..39；bootstrap 500（固定种子）。

## §5 判决量（每格 + 汇总）

报告下列**成对增量**（点估计 + Wilson 单侧 95% LB 差 + 双侧 CI 分离 + bootstrap LB 差）：

| 增量 | 含义 |
|---|---|
| `q_weighted − uniform` | brief §4 直接问（含 v+结构混淆） |
| `q_weighted − spacing` | brief §4「相对 spacing」——**仍含 v 混淆**，须标注 |
| **`q_weighted − value_oracle`** | **★ q 的真实增量（干净基线）** |
| `value_oracle − uniform` | 价值感知本身的价值 |
| `full_oracle − value_oracle` | q 的**理论天花板** |
| `q_weighted − full_oracle` | 启发式 q̂ 距天花板的损失 |

**判决语言必须写成「在什么条件下成立」**，不得写「策略 X 就是……」。Pareto 前沿按 3 目标（cost_cp↓ / cost_stored_bytes↓ / guarantee P(V_lost≤d)↑）求非支配。

## §6 Cov(q,v) 测量（W50-b 必产，喂 W50-a 数值示例）

每 (dataset, tier, v-arm) 报：`Pearson(q̂,v)`、`Spearman(q̂,v)`、`Pearson(q_true=hazard, v)`（pooled + per-session）；并报 `Var(v)`、`Cov(q̂,v)` 原始值。v=const 时相关性定义记为 `n/a`（方差 0）。

## §7 红先证（两跑制；逐字冻结）

| 编号 | RED（断言，须抛 AssertionError） | GREEN（须过） | 备注 |
|---|---|---|---|
| **P0（brief 字面，如实登记）** | `v=const`、rc·high·k1·d1：`q_weighted` 显著优于 `uniform` | — | **已知 W48 结构性 confound ⇒ 预期 RED 不抛（q_weighted 确优于 uniform）**；如实写 RED.log，不得当成 bug |
| **P1（q 隔离，主）** | `v=const`、rc·high·k1·d1：`q_weighted − value_oracle` 显著 > 0 | `q_weighted − value_oracle` 不显著 | v=const 时 value-oracle=距离最优间距，q 无 v 之外信息可用 ⇒ 应不显著 |
| **P2（天花板 sanity）** | `full_oracle` 显著劣于 `uniform` | `full_oracle ≥ uniform`（点估计，各关键格） | full-oracle 同预算最大化覆盖率，数学不可能显著更差 |
| **REPRO（器械自检）** | — | `v=const`、S3·rc·high·k1·d1：`q_weighted(point)` ≈ W48 `qa_global`=**.5302 ± 0.02** | 把价值引擎绑定到已知距离引擎；不达则全案 `UNDECIDABLE` |

## §8 纪律

- 单脚本 **≤120s 代码级 deadline**（watchdog + 可中断 + finally），实测远低于；单次 ≤5min。
- 种子固定且写入结果 JSON；纯离线，无实例/端口/核桥/Cherry。
- 证据落 **run-scoped 唯一目录**：叶 a → `test_reports/f38/f38b_w50_a_<UTC>/`；叶 b → `f38b_w50_b_<UTC>/`；组级 → `f38b_w50_group/`。
- 叶在自身委派范围内可自行发起 GN-004 观察；**不得越级宣称闭合**；最终验收归 group lead / 上级 / 人类。
- 写面：叶 b 新增 `modules/模块14_崔判官系统/bench/f38b/v2/w50/{__init__.py,value_loss.py,run_w50b.py,...}`；叶 a 新增 `.../v2/w50/theory_w50a.py`（如用仿真）。**不得改** `v2/**` 既有文件、`w48/**`、`w49/**`、冻结物（`execution/E2/J_FROZEN.md`、`PREREG_*`、`execution/GROUP_CONTRACT.md`）、`public/**`、`.eureka/**`。
- 回退点：删除 `v2/w50/**` 与 `f38b_w50_*` 即回 W49 状态。

## §9 交接（三段）

- **工程过程**：group lead 已核对上游 W48/W49/W49b + v2 器械 + 数据 bytes + Cov(q,v) 实测；冻结本契约；派 W50-a（理论）+ W50-b（计算）并行；两叶交付后 group lead 独立复算，捕获 W50-b 事件口径值引擎错配并续接同 task_id 修复；W50-a 的 H=0 主张经复算校正为"Δ_resid 主触发"。
- **交接状态**：W50-a = 已交付（理论结论成立，H 口径已校正）；W50-b = 已交付（修复后与独立复算逐位一致）；组级整合 = 已完成（`execution/E7/VALUE_WEIGHTED_W50.md`）；**不宣称闭合，最终验收归上级/人类**。
- **最终结果**：价值加权下 q 干净增量≈0（天花板 +1.34pp；Δ_resid=0.00pp），q_weighted 劣于 value_oracle（bytes −2.0 / graded −7.7pp）；剪枝规则 = 残差路由（Δ_resid<τ）+ H 廉价预筛。见 `execution/E7/VALUE_WEIGHTED_W50.md`。

## §10 组级台账（task_id 逐字，来自 task 工具返回）

| 节点 | subagent_type | task_id | 证据落点 | 状态 |
|---|---|---|---|---|
| W50-a 理论 | general | `ses_de3d72f6bffedLZrrBDOsRd4k9` | `f38b_w50_a_20261127T085437Z/` | 已交付 + 复算（H 口径校正） |
| W50-b 计算 | general | `ses_de3d6edb1ffeZU7yar2uWN0xhF`（续接同 ID 修 event 口径） | `f38b_w50_b_fix_20261127T091158Z/` | 已交付 + 复算一致 |
| 组级独立复算 | 中层内联 | N/A | `f38b_w50_group/verify_w50.py` | 已完成 |
