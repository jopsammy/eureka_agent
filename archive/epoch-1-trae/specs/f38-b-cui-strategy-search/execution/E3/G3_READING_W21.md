# G3 终判 W21（SPLIT_V7 calib62/holdout45；fake v6.6）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；**G3 候选通过=False**
> 证据：test_reports/f38/f38b_w21_g3_20261125T163646Z/w21_g3_judgement.json

## 四维四值

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **FAIL** | §4.4.1(新 holdout45): n_writes KS D=0.1870, 3-bin TVD=0.1834, exact12 TVD=0.2365(诊断,n_insufficient) |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **FAIL** | CB-1 |Δ|≤0.10: S2 |Δ|=0.2359(FAIL), S3 |Δ|=0.0817(PASS) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.6 沿用 v6.4) |

## ③ CB-1（|Δ_fake−Δ_real|≤0.10）

| 臂 | fake Δ | real Δ | |Δ| | pass |
|---|---|---|---|---|
| S2 | 0.5506 | 0.7865 | **0.2359** | False |
| S3 | 0.5016 | 0.5833 | **0.0817** | True |

## ③ FAIL 判定：生成器能力 vs 数据不足

- 双向 fidelity：**fit(gen≈calib) PASS**（空窗 |Δ|=0.0034）、**gen≈holdout FAIL**（空窗 |Δ|=0.1830）
- calib 空窗率 **0.565** vs holdout **0.378**（(wave,arm) 分层内空窗率不均 + n 小）
- **判定：数据不足(data-insufficiency): fit(gen≈calib) PASS(0.0034) 但 gen≈holdout FAIL(0.1830)；calib 空窗率 0.565 ≠ holdout 0.378（(wave,arm) 分层内空窗率不均 + n 小）⇒ 生成器能拟合 calib、但 calib≠holdout ⇒ 问题在数据划分/同质性，非生成器能力不足**
- 逐维残差：S2 |Δ|=0.2359、S3 |Δ|=0.0817；n_writes KS=0.1870、3-bin TVD=0.1834；**未调参/回填**
- 下一跳：需 (wave,arm,empty-class) 分层或更多窗使 calib/holdout 空窗率对齐 (数据不足→补数据/改分层)；S2 仍需 canvas 步数/空窗贴近 real

## ① 分布 / ② 排序 / ④ / 有效性

- ① n_writes KS D=0.1870、3-bin TVD=0.1834、exact12=0.2365(诊断) ⇒ FAIL
- ② real={S0:0.1064,S2:0.8929,S3:0.6897} vs fake={S0:0.1054,S2:0.6560,S3:0.6070} ⇒ PASS
- ④ 6/6 fail-closed aligned (v6.6 沿用 v6.4)
- 有效性 **PASS**：oracle>random Δ=0.095745 CI=[0.042553, 0.159574]；oracle>S0 Δ=0.723404 CI=[0.638298, 0.808511]

## 卡点排序

- ranking=PASS → failure_mode=PASS → distribution=FAIL → effect=FAIL

## 残差

- ③ FAIL(S2 |Δ|=0.2359; S3 PASS 0.0817): 判 数据不足 (fit gen≈calib PASS 0.0034, gen≈holdout FAIL 0.183; calib空窗0.565≠holdout0.378) — 补数据/(wave,arm,empty-class)分层, 非生成器能力。
- ① nw KS 0.187 / 3-bin 0.1834 FAIL (calib/holdout n_writes 不均).
- ② real holdout coverage basis 0.8929/0.6897 (v6.6 leaf); τ 序稳健.
- ④ 6/6 fail-closed 沿用 v6.4; validity W17-B PASS.

