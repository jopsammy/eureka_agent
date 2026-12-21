# G3 全量读数 W16（fake v6.1 × real pooled；②真 coverage）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；阈值 R0-PLACEHOLDER-2（未冻结）
> 证据：test_reports/f38/f38b_w16_g3_20261125T103145Z/w16_g3_reading.json

## 四维四值

| 维 | 四值 | 依据/缺什么 |
|---|---|---|
| distribution | **FAIL** | G3 §2.5(D<=0.10 & TVD<=0.10): costD=0.1356 toolsD=0.1356 tvd_nw=0.2521 | v6.1 prereg P4(p-only)=True |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **UNDECIDABLE** | n_limited: S0 paired disasters 0/5 (S0 idle => window_close only); no real S2/S3-vs-S0 pairing |
| failure_mode | **FAIL** | mismatch: crash(real=fail_closed,fake=recover);storage_window(real=fail_closed,fake=degrade);write_interrupt(real=fail_closed,fake=degrade) |

## ②排序是否升级为真 coverage

- **是**：real_cov(B3 真 coverage@loss)={"S0": 0.0, "S2": 0.8298, "S3": 0.5714}，real_n={'S0': 0, 'S2': 94, 'S3': 14}；fake_cov(v6.1)={"S0": 0.666667, "S2": 0.9166665, "S3": 0.888889}；S0 n=0 标 n_limited；Kendall→PASS
- metric = **REAL coverage@loss（B3），非 density 代理**。

## 有效性

- **UNDECIDABLE**：oracle>random strict=True (Δ=0.0957 CI=[0.042553, 0.159574]); oracle>S0=UNDECIDABLE(n=0)
- oracle>random：Δ=0.0957 CI=[0.042553, 0.159574] strict=True
- oracle>S0：UNDECIDABLE（S0 n=0）

## 卡点排序（最接近→最远）
- ranking=PASS → effect=UNDECIDABLE → distribution=FAIL → failure_mode=FAIL

## 红先证

- redgreen_ok=True：[["distribution", true], ["ranking", true], ["effect", true], ["failure_mode", true]]

## 缺口

- ① distribution: G3 §2.5 tools/cost KS D=0.1356>0.10, TVD n_writes 0.2521>0.10 (v6.1 P4 p-only would pass)
- ③ effect: S0 n=0 (idle window_close) -> vs-S0 paired UNDECIDABLE(n_limited)
- ④ failure_mode: crash real=fail_closed fake=recover;storage_window real=fail_closed fake=degrade;write_interrupt real=fail_closed fake=degrade
- validity: oracle>S0 UNDECIDABLE(n=0); oracle>random strict=True

## 残差

- ① threshold ambiguity: v6.1 prereg P4 gates on p>=0.05 (PASS) while G3 §2.5 requires D<=0.10 & TVD<=0.10 (FAIL, D=0.1356/TVD=0.2521); both reported.
- ③ S0 idle => 0 intra-window disasters => vs-S0 paired effect UNDECIDABLE(n_limited S0 n=0).
- ④ real fault handling is fail-closed across crash/write_interrupt/storage_window, while fake inject model assumes recover/degrade -> mismatch.
- ② uses B3 REAL coverage@loss (S2 0.8298/S3 0.5714/S0 0(n=0 limited)); ordering agrees with fake -> PASS (S0 n=0 flagged).
- Tolerances R0-PLACEHOLDER-2.

