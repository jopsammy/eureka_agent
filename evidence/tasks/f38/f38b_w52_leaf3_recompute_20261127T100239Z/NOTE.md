# W52 Leaf3 — independent recompute + certificate/PRUNE

status=**completed** elapsed_s=1.936 wall_ok=True | role=W52 Leaf3 (independent recompute)
cap: model-conditional (v3 declared latent-risk crash model); not closed

Recall: ①M4-ringofamphoreus(执行叶,独立复算) ②TSL=cross-branch-coordination(只读共享面) ③G0-lelouch(leaf self-closed)

## 1-2. Delta_clean + null (S3, tier=high, rho=0, k=1) — mine vs group JSON

| cell | Δclean mine (pp) | Δclean group (pp) | |diff| | null mean mine/group | null p95 mine/group | null mean indep | null p95 indep |
|---|---:|---:|---:|---:|---:|---:|---:|
| S3|rho0.00|bytes|k1|d1 | +5.319 | 5.319 | 0.0001 | +4.202 / 4.202 | 7.447 / 7.447 | +3.688 | +7.092 |
| S3|rho0.00|graded|k1|d1 | +7.092 | 7.092 | 0.0002 | +4.176 / 4.176 | 7.447 / 7.447 | +4.211 | +7.447 |
| S3|rho0.00|graded|k1|d3 | +4.610 | 4.61 | -0.0001 | +2.739 / 2.739 | 4.610 / 4.61 | +2.695 | +4.610 |

## 3. Structural risk estimator (value-blind; fit calib S2 @rho0 seeds 0..47)

| est | AUC vs Bernoulli(rho0) | Pearson vs true hazard(rho0) |
|---|---:|---:|
| struct_logit@rho0 | 0.465 | -0.170 |
| struct_gbm@rho0 | 0.443 | -0.367 |

## 3b. Struct-estimator Delta_q_dp per key cell

| cell | Δq_dp struct(gbm) mine | group struct_est |
|---|---:|---:|
| S3|rho0.00|bytes|k1|d1 | +6.028 | 6.028 |
| S3|rho0.00|graded|k1|d1 | +6.028 | 6.028 |
| S3|rho0.00|graded|k1|d3 | +1.773 | 1.773 |

## 4. Budget reconciliation (value / full / struct-est each == C)
- cells=3 placements_checked=36 **mismatch=0**
  - S3|rho0.00|bytes|k1|d1 C_per_session={'ses_3h635tnjb7zsgusxf5pfrsl4': 2, 'ses_nk5wpfkn3xgxwcq7hln5x72g': 3, 'ses_vyfrg6jqsbzscu4jyisobtr2': 3} mismatch=0
  - S3|rho0.00|graded|k1|d1 C_per_session={'ses_3h635tnjb7zsgusxf5pfrsl4': 2, 'ses_nk5wpfkn3xgxwcq7hln5x72g': 3, 'ses_vyfrg6jqsbzscu4jyisobtr2': 3} mismatch=0
  - S3|rho0.00|graded|k1|d3 C_per_session={'ses_3h635tnjb7zsgusxf5pfrsl4': 2, 'ses_nk5wpfkn3xgxwcq7hln5x72g': 3, 'ses_vyfrg6jqsbzscu4jyisobtr2': 3} mismatch=0

## 5. Certificate / PRUNE
- eat bar=2.7pp | info gate AUC>=0.55 | best struct AUC=0.465 -> gate=False
- real-feature Δq_dp max = +6.028pp @ S3|rho0.00|graded|k1|d1 ; null p95 there = 7.447pp ; above_null=False
- **attributable eat >= bar = False**
- **PRUNE decision: PRUNE risk-estimator sub-search at rho0/d1**
- reason: struct AUC@rho0 ~= chance (0.443 / 0.465 < 0.55) and real-feature dq_dp (6.03pp) does not exceed the random-weight null p95 (7.45pp); the structural opportunity 5-7pp itself lies inside the random-weight null band, so this canvas cannot attribute any gain to risk structure.
- opportunity vs null band:
  - S3|rho0.00|bytes|k1|d1: Δclean=+5.319pp in null band [+1.064, +7.447] -> inside=True (below p95=True)
  - S3|rho0.00|graded|k1|d1: Δclean=+7.092pp in null band [+0.000, +7.447] -> inside=True (below p95=True)
  - S3|rho0.00|graded|k1|d3: Δclean=+4.610pp in null band [+0.000, +4.610] -> inside=True (below p95=True)
- canvas can falsify/confirm attributable eating: NO -> UNDECIDABLE on this canvas: opportunity inside null band (structural confound dominates)

## Tri-state
- [已证实]=脚本直算（本画布/本崩溃模型内）：Δclean、null、AUC、budget。
- [推断]：null 带重叠 → 该画布上无法归因（推断基于 null 分布覆盖机会幅度）。
- [当前不可判定]：真实世界/产品/因果层面——不宣称。

## Honest boundary
- model-conditional (v3 declared latent-risk model); claim=model-conditional; NOT closed.
- S3 canvas is tiny (n_points seen in datasets) -> coarse pp granularity; the null band is wide.
