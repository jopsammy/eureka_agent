# f38-b W17-B · S0 coverage 估计器修复（离线 §4.1，非放宽）

> S0 coverage 估计器修复（离线 §4.1，非放宽）· 度量，非产品结论；product_conclusion=**NOT_RUN**；阈值 R0-PLACEHOLDER-2（§4.1 不变）
> canvas：pooled real S2 写步 n=94（20 窗 / 10 会话 / 8 多窗会话）；S0/S2/S3/oracle/random **同灾点同规则**。

## S0 修复前/后（coverage@loss；点/Wilson；k/n）

| | d=0 | d=1 | d=2 | d=5 | d=10 |
|---|---|---|---|---|---|
| **BEFORE（B3：S0 自身 trace）** | n=0（无法估） | — | — | — | — |
| **AFTER（S0 window_close on canvas）** | 0.0 / 0.0 (k0/n94) | 0.1064 / 0.0588 (k10/n94) | 0.234 / 0.1599 (k22/n94) | 0.4894 / 0.3907 (k46/n94) | 0.4894 / 0.3907 (k46/n94) |

## S2 dense / S3 random2（同 canvas，对照）

| 臂 | d=0 | d=1 | d=2 | d=5 | d=10 |
|---|---|---|---|---|---|
| S2(dense) | 0.7872 / 0.6941 (k74/n94) | 0.8298 / 0.7413 (k78/n94) | 0.8511 / 0.7654 (k80/n94) | 0.8936 / 0.8151 (k84/n94) | 0.8936 / 0.8151 (k84/n94) |
| S3(random2) | 0.6809 / 0.5811 (k64/n94) | 0.734 / 0.6368 (k69/n94) | 0.7872 / 0.6941 (k74/n94) | 0.8511 / 0.7654 (k80/n94) | 0.8511 / 0.7654 (k80/n94) |

## S0 非 0 逐例可复算（d≥1 真实前窗保护；d=0 为 0）

- d=0 例：{"disaster": {"sid": "ses_bkdktop7vs5v76xgj66i77ss", "window": 1, "seq": 7}, "same_window_close_seq": 12, "note": "same-window close >= disaster seq => not strictly earlier => d_w=0 not counted"}
- d=1 例：{"disaster": {"sid": "ses_bkdktop7vs5v76xgj66i77ss", "window": 2, "seq": 13}, "covered_by_close": {"sid": "ses_bkdktop7vs5v76xgj66i77ss", "window": 1, "close_seq": 12, "d_w": 1, "counted_verified": true}}

## ③ 效应（S2/S3 vs S0 真配对，同 canvas）

- S2−S0 d=1：Δ=0.7234 CI=[0.638298, 0.808511] strict=True（n=94）
- S3−S0 d=1：Δ=0.6277 CI=[0.521277, 0.723404] strict=True
- S2−S0 d=2：Δ=0.6170 CI=[0.521277, 0.712766] strict=True

## 有效性-vs-S0 / vs-random（修复后）

- oracle(=S2 dense) vs random(=S3) d=1：Δ=0.0957 CI=[0.042553, 0.159574] strict=True
- oracle vs S0 d=1：Δ=0.7234 CI=[0.638298, 0.808511] strict=True
- **有效性总 = PASS**（oracle strict>random=True; oracle strict>S0=True (paired, same canvas n=94)）

## 公平性

- S0/S2/S3/oracle/random all evaluated on the SAME S2 canvas disasters with the SAME §4.1 rule (same session + counted∧verified + strictly earlier + d_w<=d); no special-casing.

## 红先证

- {"no_prior_window_or_same_only_zero": true, "prior_window_counted": true, "scatter_changes": true} ⇒ ok=True

## 残差

- S0 non-zero at d>=1 is REAL cross-window protection: a prior window's window_close is a legal d_w>=1 safe point; d=0 is 0 (same-window close is after the intra-window disaster).
- S2 modelled dense (per_k=1 ~ every write step); S3 modelled sparse random (2/window) on the same canvas.
- paired CI is percentile bootstrap over the n=94 disasters (same canvas).
- Tolerances R0-PLACEHOLDER-2.

> 证据：test_reports/f38/f38b_w17_s0cov_20261125T103508Z/s0_coverage_fix.json
