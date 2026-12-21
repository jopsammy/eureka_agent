# W48 策略对照组 · 组级契约（冻结 v1，2026-11-27）

> **角色**：中层 / group lead（W48 策略对照组）。**不自行宣称闭合**；最终验收归上级 / 人类。
> **召回记录**：
> - `G0-zero-mask-meta-discipline-ritual`（lelouch）：已显式调用并读 `references/middle-layer.md`；组级契约先行、叶不自闭合、收口前外置独立核验。
> - `M4-ringofamphoreus`（翁法罗斯之环）：本支线执行面可写；无跨支线修复，不建权威代表；涉共享面 → 返回闸门包。
> - `cross-branch-coordination`（TSL / 石心十人）：共享面只读；不起实例 / 端口，不碰核 / 桥 / Cherry。
> **写面**：`modules/模块14_崔判官系统/bench/f38b/v2/w48/**`（新增）、`test_reports/f38/f38b_w48_*/**`（新增）、`execution/E6/EQUAL_BUDGET_W48.md`（新增）。其余一律只读。
> **冻结物**：`execution/E2/J_FROZEN.md` / `PREREG_ENGINEERING.md` / `PREREG_THEORY.md` / `execution/GROUP_CONTRACT.md` 不写、不改、不复算改写。

---

## §1 组级交付物与消费者

| # | 交付物 | 消费者 | 验收 |
|---|---|---|---|
| G-a | `w48/qhat.py`：混合估计器 `qhat(features) → p̂` + 校准表 + 红先证日志 | W48-b（叶 b）、W48 主报告 | slope ≥ 0.80；Pearson ≥ 0.65（原门 0.70 仅参考）；无真值泄漏；≥10 seed 区间 |
| G-b | `w48/equal_budget.py` + 证据目录：等预算矩阵、保证曲线、Pareto、判决、阴性对照 | W48 主报告（产物 1） | 每格 `P(L≤d)` + Wilson 95% LB；MC ≥500；阴性对照可红；预算误差 ≤5% |
| G-r | `execution/E6/EQUAL_BUDGET_W48.md`（§1–§6） | 上级 W48 / E6 汇总 | 两叶产物可复算；三值标注；不把生成器结论外推 |

## §2 冻结基线（已确证，不重验）

- **估计器基线（生成器 7 档，calib seed 20261119 → heldout 20261118）**：v3 slope **0.4980212583873556**、bias@0.70 **−0.16853358383885308**、Pearson **0.7017**；ALT-B slope **0.8345**、bias@0.70 **+0.0175**、ECE10 **0.0457**、Pearson **0.5847**、MAE **0.2501**、AUC **0.9957**；C_y slope **0.9090**、ECE10 **0.0133**、Pearson **0.5930**。
- **观测极限**：`n_obs=4` 时 p=0.70 与 0.80 并档（0.7175 vs 0.6972）→ 顶档只能记「危险规模量」，不得当分辨率已解决。
- **v2 器械（7/7 红先证）**：`L = crash.seq − nearest_earlier_safe.seq`（同会话、写步单位、无安全点回退会话起点）；有工作量窗重索引；`crash_model` 三档 `low/medium/high`，`uniform_crash` 为阴性对照；`Y_phys` ≠ `Y_proxy`；放置不见 `Y_phys`（`LeakGuard`）。
- **核心效应参考（W40b S3，instrument-only）**：`P(L≤1)` danger-front − uniform：low **+0.0437** / medium **+0.1307** / high **+0.1784**；uniform_crash high **−0.0476**（反转）。

## §3 W48-a 估计器契约（组级口径）

1. **形式**：率反演为主项 + 上下文项 + isotonic。率反演 = `inv_rate = clip((r_hat − π0)/(π1_cap − π0))`，π0/π1 用 `probe_round3.fit_v3_params(calib)` 的**率参数**（不是 tier 系数），`π1_cap` 按 `capability_bits ≥ 4` 取 full / 否则 partial。上下文项至少含 `log(density)`、`log(d_hours)`；允许再加 `capability_bits` / `n_obs` 分层或残差校正。
2. **禁止真值泄漏**：拟合只可用 calib 的 `y`（及观测特征）；**推理期不得读 `p_true`**。`p_true` 只用于打分（slope/bias/Pearson/MAE）。
3. **接受门**：`slope ≥ 0.80` **且** `Pearson ≥ 0.65`（主判据）；同时报告 bias@0.70 / ECE10 / MAE / AUC。若二者冲突不可兼得 → **如实报冲突**，给 λ 前沿（斜率–Pearson 权衡），不得只报单点、不得牺牲 slope < 0.80 硬凑 Pearson。
4. **跨 seed**：≥10 个 heldout seed（可用 W47 ALT 的 `HELDOUT_SEEDS`），报均值 / 2.5–97.5 区间 / min~max。
5. **器械自检**：必须逐位复现 v3 参考（slope/bias Δ=0）；并复现 ALT-B slope/bias/ECE/Pearson/MAE/AUC（容差 1e-6）；不自检不得出结论。
6. **红先证**：≥1 对 RED（必抛 AssertionError）/ GREEN（必过）。至少一对针对「Pearson ≥ 0.65」或「slope ≥ 0.80」；另建议一对证明「纯率反演 Pearson < 0.65」以证明新判据非恒真。
7. **失败回退**：若 slope 与 Pearson 冲突 → 输出 `PARETO` 表 + `CONFLICT` 判定；不得篡改判据、不得挑 seed。

## §4 W48-b 等预算实验契约（组级口径）

1. **数据**：真实 trace 画布（`trace_source`），主 = W40b S3，辅 = W40b S2k3 与 W15 pooled S2；崩溃 = `crash_model`（`Y_phys`）。
2. **策略**：
   - `uniform-k`，k ∈ {1,2,3,4}：每工作窗均匀随机 k 点（沿用 `place_uniform`，放置随机种子与崩溃种子独立，如 `seed*1000+17`）；
   - `q-adaptive`：按 `q̂` 排序 / 阈值打点，**全局平均密度与对应 k 的均匀预算匹配**（`|N_q − N_uni| / N_uni ≤ 5%`）。至少两变体：`qa_global`（纯全局 top-C）与 `qa_floor1`（每工作窗至少 1 点、余量按 q̂ 全局分配）。
   - **保护语义**：q̂ 高的步本身不能保护「该步崩溃」；打点须落在危险步的**前一步**（`max(0, idx−1)`），去重后按 q̂ 次第补充，直到预算耗尽。
3. **q̂ 协议（tier-blind，禁止用评估档真值）**：审计通道只用可观测特征；固定中性危险先验（`risk_score(feat, "medium")`）与冻结测量参数（π0=0.10、π1_partial=0.55、`n_obs=4`，与 W48-a 同测量模型）生成每步审计计数 `r_hat`；q̂ 用 W48-a 同形式的混合估计器拟合，**训练画布与评估画布分离**（在 W15 S2 上拟合，S3/S2k3 上评估；W15 S2 自分时用不同 seed 折叠或说明）。不得使用评估档的 `tier`、不得使用 `Y_phys` 真值。
4. **矩阵**：`k ∈ {1,2,3,4}` × `qa_global/qa_floor1` × `d ∈ {1,3,6,12}` × `hazard ∈ {low,medium,high}` × `mode ∈ {risk_conditioned, uniform_crash}`；每格 `P(L≤d)` 点估计 + Wilson 95% LB（单侧下界）+ 双侧区间；**MC ≥ 500 次重采样**（对崩溃事件 bootstrap，固定种子，报告 percentile LB 作稳健性对照）。
5. **保证曲线**：`P(L≤d | hazard)` vs d（d=1..12），uniform 与 q-adaptive 并列。
6. **Pareto**：成本 = `(#checkpoints, Σ logical_bytes of checkpoint steps)`；保证 = `P(L≤d)` 的 Wilson LB（主 d=6，辅 d=1）；标出被支配点。
7. **判决**：等密度下 q-adaptive 是否显著优于 uniform = `Wilson LB 差 ≥ 5pp` **且** `95% CI 分离`。逐格给 `PASS / FAIL / UNDECIDABLE`（预算不匹配或样本不足 → `UNDECIDABLE`）。
8. **红先证（两对）**：
   - P1（判决能红）：risk_conditioned|high 上，断言「反向 q̂（取最低 q̂ 打点）显著优于 uniform」→ **必须抛**；GREEN 断言正向 q̂ 在该格优于 uniform。
   - P2（阴性对照反转）：uniform_crash|high 上，断言「q-adaptive 显著优于 uniform」→ **必须抛**；GREEN 断言无显著优势（|Δ| < 5pp 或 CI 重叠）。
9. **资源**：纯离线；脚本内代码级 deadline ≤110s；单次运行 ≤5min；种子固定并写入结果 JSON；不起实例 / 端口；不写 `modules/**` 旧文件。

## §5 三值 / 诚实边界

- `[已证实]` = 脚本直接算出且可复算；`[推断]` = 机理/数据推出未独立核验；`[当前不可判定]` = 缺数据 / 越界。
- 结论上限：**model-conditional（受声明崩溃模型约束）**；不得写「真实世界」「产品可用」「causal」「九成」。
- 生成器结论不得外推为真实世界；`n_obs=4` 顶档并档必须在报告中保留。

## §6 依赖 / 拓扑 / 回退

- 拓扑：**叶 a（估计器）→ 叶 b（等预算）串联**；b 依赖 a 的 `qhat` 接口。a 未通过接受门也要交付（如实报冲突），b 使用其最优可用版本并标注。
- 回退：删除 `v2/w48/**` 与 `f38b_w48_*` 即回到 W47 状态；冻结物与旧模块不受影响。
- 设备窗口：无共享装置；无实例；无端口。

## §7 task_id 台账（逐字，来自 task 工具返回）

| 节点 | subagent_type | task_id | 第二落点 | 状态 |
|---|---|---|---|---|
| W48-a 混合估计器 | general | `ses_de4346cdbffeIfJvztAzV1vg5r`（二次续接同 ID） | `test_reports/f38/f38b_w48_a_20261127T065914Z/` | 已交付（组级独立复算通过；不宣称闭合） |
| W48-b 等预算对照 | general | `ses_de421d1e6ffe59h7pVqGjgTFSA` | `test_reports/f38/f38b_w48_b_20261127T073047Z/` | 已交付（组级独立复算通过；不宣称闭合） |
| 组级独立核验 | 主线程内联（非 subagent） | N/A | `test_reports/f38/f38b_w48_group/{verify_a.py,verify_b.py,verify_a.json,verify_b.json}` | 已完成 |
