# W49 leaf1 — 等密度 oracle 放置上限 Δceiling — summary
status=**completed** elapsed_s=1.979 wall_ok=True | cap: model-conditional (declared crash model); no real-world / product / causal claim; not closed

## 器械自检（W48 口径 S3·rc·high·k1·d1）
- measured=0.39597 ref=0.3960 delta=-3e-05 tol=±0.02 ok=**True** (n=298)

## DP = 暴力（最优性自证）
- cases=408 max|ΔP|=1.332e-15 max|ΔE[L]|=3.553e-15 all_match=**True** (tol=1e-12)
- 全网格（all real views x k in {1,2,3,4} x d in {1,3,6,12}; C up to 8）：cases=160 max|ΔP|=4.441e-16 max|ΔE[L]|=8.882e-16 all_match=**True**

## 最大 Δceiling（点估计 = P_oracle_dp − P_uniform_mc）
- **+0.2354** @ S2k3|high|k1|d1  (P_oracle=0.8441, P_uniform_mc=0.6087, P_uniform_exact=0.6043)
- (exact uniform 版) **+0.2413** @ S2k3|medium|k1|d1 (P_oracle=0.8585, P_uniform_exact=0.6173)
- 全档全格均 <5pp：**False**
- ≥5pp 格数：20 / 96
- ≥15pp 格：
  - S3|medium|k1|d1 Δpoint=+0.1533 Δexact=+0.1441 CI=[+0.1328,+0.1578]
  - S3|high|k1|d1 Δpoint=+0.1847 Δexact=+0.1790 CI=[+0.1708,+0.1987]
  - S2k3|low|k1|d1 Δpoint=+0.1903 Δexact=+0.2124 CI=[+0.1611,+0.2005]
  - S2k3|medium|k1|d1 Δpoint=+0.2255 Δexact=+0.2413 CI=[+0.1794,+0.2134]
  - S2k3|high|k1|d1 Δpoint=+0.2354 Δexact=+0.2398 CI=[+0.2040,+0.2359]

## E[L] oracle 下界 vs uniform（差距最大格）
- S3|high|k1|d1 : E[L]_uniform − E[L]_oracle = 0.5369 (uniform=2.2891, oracle=1.7522)

## 红先证（RED 必抛 / GREEN 必过）
- flat 实例：n=18 windows=[6, 6, 6] h=0.3 C=3 d=1 → P_oracle=0.2222 P_uniform=0.2130 Δ=0.0093
- RED(Δ≥0.10) raised=**True**；GREEN(Δ<0.02) passed=**True**；GREEN(全格 oracle≥uniform_exact) passed=**True**；pairs_ok=**True**

## 诚实边界
- model-conditional：受声明崩溃模型（risk_conditioned hazard）约束；不推真实世界/不宣称因果/不宣称产品可用/不宣称闭合。
- 真实画布极小（S3：3 会话/10 工作窗/19 点；S2k3：2 会话/7 工作窗/11 点），统计分辨率有限；S2k3 为辅助画布。
- P_uniform 点估计用 MC（1000 placement × 崩溃种子 p%60）；另给 exact 放置期望作对照；Δ 的 bootstrap CI 为事件级配对重采样。
- oracle 是上界：任何 observable-only 放置（含 q-hat）的 P(L≤d) 不会系统性超过 P_oracle。
