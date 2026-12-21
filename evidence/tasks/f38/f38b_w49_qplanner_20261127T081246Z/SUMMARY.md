# W49 leaf1b — q̂ → 最优规划器 捕获率（captured_frac of Δceiling）— summary
status=**completed** elapsed_s=0.291 wall_ok=True | cap: model-conditional (declared crash model); no real-world / product / causal claim; not closed

## 判决（写死）
- call=**Q_VALUABLE_WITH_OPTIMAL_PLANNER**
- key-band captured_frac median 0.818 >= 0.50: q-hat fed into the optimal DP recovers at least half of the oracle ceiling
- 结构解耦注记：Δceiling is dominated by free-placement structure (structural_frac 0.692); q-hat ordering adds only 0.124 of the ceiling => the gain is mostly the PLANNER, not Q
- key-band (Δceiling≥15pp) captured_frac median=0.8177 mean=0.7994 | structural_frac median=0.6916 | qhat-order increment median=0.1240
- full-grid (Δceiling≥0.02) median=1.0000 mean=0.8993 range=[0.6481, 1.0000]

## 器械自检（W48 qa MC, S3 rc|high k1 d1, 60 seeds; tol ±0.03）
- qa_floor1 p_le_mc=0.600671 ref=0.6007 delta=-2.9e-05 within=True
- qa_global p_le_mc=0.530201 ref=0.5302 delta=1e-06 within=True
- leaf1 cross-check: n=96 max|ΔP_A|=0.00e+00 max|ΔP_C|=0.00e+00 all<1e-5=**True**

## Δceiling≥15pp 关键格：captured_abs / captured_frac + CI + 结构解耦
- **S3|high|k1|d1** Δ=0.1790 captured_abs=0.1160 frac=**0.6481** frac95CI=[-0.174, 1.872] abs95CI=[-0.029, 0.271] | structural_frac=0.5096 qhat_order_frac=0.1385
- **S2k3|low|k1|d1** Δ=0.2124 captured_abs=0.1942 frac=**0.9141** frac95CI=[-0.154, 3.846] abs95CI=[-0.041, 0.414] | structural_frac=0.8046 qhat_order_frac=0.1095
- **S2k3|medium|k1|d1** Δ=0.2413 captured_abs=0.2008 frac=**0.8323** frac95CI=[-0.174, 3.774] abs95CI=[-0.034, 0.427] | structural_frac=0.6777 qhat_order_frac=0.1547
- **S2k3|high|k1|d1** Δ=0.2398 captured_abs=0.1926 frac=**0.8031** frac95CI=[-0.274, 3.787] abs95CI=[-0.055, 0.427] | structural_frac=0.7055 qhat_order_frac=0.0976

## q̂ 规划器 vs qa_floor1 / qa_global（关键格，同 harness）
- S3|high|k1|d1: q̂planner frac=0.6481 | qa_floor1 frac=1.0000 (MC p_le=0.600671) | qa_global frac=0.6481 (MC p_le=0.530201)
- S2k3|low|k1|d1: q̂planner frac=0.9141 | qa_floor1 frac=-0.0206 (MC p_le=0.624204) | qa_global frac=-0.0206 (MC p_le=0.624204)
- S2k3|medium|k1|d1: q̂planner frac=0.8323 | qa_floor1 frac=-0.0201 (MC p_le=0.640351) | qa_global frac=-0.0201 (MC p_le=0.640351)
- S2k3|high|k1|d1: q̂planner frac=0.8031 | qa_floor1 frac=0.0041 (MC p_le=0.613281) | qa_global frac=0.0041 (MC p_le=0.613281)

## 红先证（两跑制）
- RED(captured≥100% at S3|medium|k1|d1) raised=**True**
- GREEN(q̂planner≥uniform) passed=**True**; GREEN(oracle≥q̂planner) passed=**True**; pairs_ok=**True**

## 诚实边界
- model-conditional：受声明崩溃模型（risk_conditioned hazard）约束；不推真实世界/不宣称因果/不宣称产品可用/不宣称闭合。
- P_A/P_B/P_C 均为声明模型下的**期望事件级保证** P(L≤d)=Σh·1[dist≤d]/Σh；P_C 用 uniform 放置的**精确**期望（非 MC）。
- 真实画布极小（S3≈2 会话/19 点；S2k3≈2 会话/11 点），key-band CI 用步/事件级 bootstrap 为主，会话级 bootstrap 太粗仅列参考。
- q̂ 为 tier-blind 排序器/代理（W15 pooled S2 校准，W40bS3/W40bS2k3 标签）；oracle 是上界，q̂ 规划器 ≤ P_A 恒成立。
- **结构混淆解耦**：`structural_frac` = 同 DP 用常数权重（无 q 信号、只靠自由放置最大化覆盖数）占 Δceiling 的比例；`qhat_order_frac` = q̂ 权重在结构基线之上额外贡献的比例。两者相加 ≈ captured_frac。正是任务背景所指的'自由放置 vs 每窗 uniform'结构基线。
- captured_frac 的 bootstrap CI 为比值型统计量，分母(Δceiling)在重采样中可趋近 0，故主 CI 按与点估计同稳定域(Δ≥0.02)条件化；另给 captured_abs 的 CI（稳定）与无条件 CI。
