# f38-b W16-B3 · pooled-real offline coverage@loss（纯 real，非合成）

> Pooled-real offline coverage@loss（fake-free）· 度量，非产品结论；product_conclusion=**NOT_RUN**；目标 n/臂=30（R0-PLACEHOLDER-2）
> 度量=GROUP_CONTRACT §4.1（同会话+counted∧verified+严格早于+d_w≤d）；字节 §4.2 logical。

## coverage@loss 表

| 臂 | d=0 点/Wilson(n) | d=1 点/Wilson(n) | d=2 点/Wilson(n) | d=5 点/Wilson(n) | d=10 点/Wilson(n) |
|---|---|---|---|---|---|
| oracle | 0.7872 / 0.6941 (k=74,n=94) | 0.8298 / 0.7413 (k=78,n=94) | 0.8511 / 0.7654 (k=80,n=94) | 0.8936 / 0.8151 (k=84,n=94) | 0.8936 / 0.8151 (k=84,n=94) |
| random | 0.7553 / 0.6595 (k=71,n=94) | 0.7979 / 0.7057 (k=75,n=94) | 0.8191 / 0.7293 (k=77,n=94) | 0.8723 / 0.79 (k=82,n=94) | 0.8723 / 0.79 (k=82,n=94) |
| S0 | 0.0 / 0.0 (k=0,n=0) | 0.0 / 0.0 (k=0,n=0) | 0.0 / 0.0 (k=0,n=0) | 0.0 / 0.0 (k=0,n=0) | 0.0 / 0.0 (k=0,n=0) |
| S2 | 0.7872 / 0.6941 (k=74,n=94) | 0.8298 / 0.7413 (k=78,n=94) | 0.8511 / 0.7654 (k=80,n=94) | 0.8936 / 0.8151 (k=84,n=94) | 0.8936 / 0.8151 (k=84,n=94) |
| S3 | 0.5 / 0.268 (k=7,n=14) | 0.5714 / 0.3259 (k=8,n=14) | 0.6429 / 0.3876 (k=9,n=14) | 0.6429 / 0.3876 (k=9,n=14) | 0.6429 / 0.3876 (k=9,n=14) |

## 各臂 n（actual/target）

| 臂 | disasters n | status |
|---|---|---|
| oracle | 94 | PASS |
| random | 94 | PASS |
| S0 | 0 | UNDECIDABLE |
| S2 | 94 | PASS |
| S3 | 14 | UNDECIDABLE |

## oracle 严格优于 random / S0

- d=1 oracle **0.8298** vs random **0.7979**：Δ=0.0319，95%CI=[0.0, 0.074468]，**严格=False**
- d=2 oracle **0.8511** vs random **0.8191**：Δ=0.0319，95%CI=[0.0, 0.074468]，严格=False
- oracle vs S0：S0 n=0 ⇒ **UNDECIDABLE**（n_limited: S0 disaster trials 0/30 (S0 idle => window_close only, no intra-window write-step disasters on its own real trace)）
- 有效性总：**UNDECIDABLE**（oracle strict>random=False; oracle strict>S0=UNDECIDABLE）

## 构造说明（real 可比、非合成）

- oracle = pooled S2 real 写步每步都作 checkpoint（理想上界）+ 灾前已知安全点；
- random = 与 S2 同密度（5/窗）、在**同一 real canvas**（pooled S2 write steps）上 seed=7 均匀随机采样；
- S0/S2/S3 = 各自 real step_trace 的 counted∧verified 点；灾点=窗内 tool_event（同会话）；
- oracle/random 建于同一 real canvas ⇒ 配对；S0 为不同 real trace ⇒ 非配对（n=0 见残差）。

## 红先证

- {"empty_safe_yields_zero": true, "later_safe_not_counted": true, "earlier_safe_counted": true, "shift_scatter_changes": true} ⇒ ok=True

## 残差

- S0 idle => window_close only => 0 intra-window write-step disasters on its own trace -> oracle>S0 UNDECIDABLE(n_limited).
- S3 pooled has n=14 (<target 30) -> n_limited.
- oracle/random are constructed over the pooled S2 real canvas (same sessions) -> paired; S0 is a different real trace (non-paired).
- d>0 cross-window exercisable here (pooled multi-window sessions); Wilson p asymptotic.
- Tolerances R0-PLACEHOLDER-2.

> 证据：test_reports/f38/f38b_w16_pooled_cov_20261125T102249Z/pooled_coverage.json
