# G3 重读 W17（§4.4 效应量门；fake v6.2 × real pooled；②真 coverage；④v6.2 fail-closed）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；口径=**§4.4 效应量门（取严）**；旧 p≥0.05 PASS = SUPERSEDED-BY-CALIBER
> 证据：test_reports/f38/f38b_w17_g3_20261125T104119Z/w17_g3_reading.json

## 四维四值

| 维 | 四值 | 依据/缺什么 |
|---|---|---|
| distribution | **FAIL** | §4.4 效应量门 D<=0.10 & TVD<=0.10: costD=0.1356 toolsD=0.1356 TVD_exact=0.2521 TVD_3bin=0.1356 |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **FAIL** | effect.S2(dir=True,mag=False);effect.S3(dir=True,mag=False) |
| failure_mode | **PASS** | same_class_same_failure(6/6; fake reads v6.2 fail-closed model) |

## ① 分布 KS/TVD（effect-size gate D≤0.10 & TVD≤0.10）

- cost KS D=0.1356；tools KS D=0.1356；TVD n_writes exact=0.2521；3-bin=0.1356；n_holdout=31
- ⇒ FAIL（均 >0.10；旧 p≥0.05 判 PASS 已 SUPERSEDED）

## ② 排序（真 coverage@loss）

- real_cov={"S0": 0.1064, "S2": 0.8298, "S3": 0.734}（B3+W17-B S0 fix，canvas n=94）；fake_cov={"S0": 0.666667, "S2": 0.9166665, "S3": 0.888889}；τ 判定=PASS

## ③ 效应（real 配对 vs fake）

- fake vs real 幅度：{"fake_diff_vs_s0": {"S2": {"diff_vs_s0": 0.25}, "S3": {"diff_vs_s0": 0.222222}}, "real_diff_vs_s0": {"S2": {"diff_vs_s0": 0.7234}, "S3": {"diff_vs_s0": 0.6276}}, "note": "real B paired strict (S2-S0/S3-S0); magnitude band vs fake"}
- ⇒ FAIL

## ④ 失败模式（real B2 vs fake v6.2 fail-closed）

- real={"crash": "fail_closed", "write_interrupt": "fail_closed", "storage_window": "fail_closed", "silent_corruption": "fail_closed", "event_loss": "honest_partial", "total_loss": "fail_closed"}
- fake(v6.2)={"crash": "fail_closed", "write_interrupt": "fail_closed", "storage_window": "fail_closed", "silent_corruption": "fail_closed", "event_loss": "honest_partial", "total_loss": "fail_closed"}
- fake 投射改动：④ fake side reads fixture_v6_2.fake_failure_modes (fail-closed), replacing inject.py recover/degrade projection; judging semantics/thresholds unchanged.
- ⇒ PASS

## 有效性

- **PASS**：oracle strict>random=True; oracle strict>S0=True (paired, same canvas n=94)
- oracle>random d1：{"d": 1, "delta": 0.095745, "ci95": [0.042553, 0.159574], "strict": true, "n": 94}
- oracle>S0 d1：{"d": 1, "delta": 0.723404, "ci95": [0.638298, 0.808511], "strict": true, "n": 94}

## 卡点排序（最接近→最远）

- ranking=PASS → failure_mode=PASS → distribution=FAIL → effect=FAIL

## 红先证

- redgreen_ok=True：[["distribution", true], ["ranking", true], ["effect", true], ["failure_mode", true]]

## 缺口

- ① distribution: §4.4 效应量门 D/TVD 超（costD/toolsD=0.1356, TVD_exact=0.2521, 3bin=0.1356 > 0.10）
- ③ effect: fake-vs-real 配对幅度超带（real S2−S0=0.7234/S3−S0=0.6276 vs fake S2−S0=0.2500/S3−S0=0.2222）

## 残差

- ① 分布式仍超效应量门（cost/tools D=0.1356, TVD_exact=0.2521, 3bin=0.1356 >0.10）: v6.2 fixed ④/3-bin but n_writes exact + KS D still exceed.
- ③ real S0 (window_close, d1=0.106) << fake S0 (v6.2 grid, 0.667) => fake-vs-real paired magnitude differs => effect FAIL.
- ④ now PASS: fake v6.2 fail-closed model 6/6 aligned with real B2 (projection fix only).
- ②/validity from real coverage (B3 + W17-B S0 fix); tolerances R0-PLACEHOLDER-2 (§4.4).

