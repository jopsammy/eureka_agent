# G3 终读 W19（§4.4.2 CB-1 δ_abs=0.10；fake v6.4 机制校准 × real；②真coverage；③CB-1；④v6.4 fail-closed）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；**G3 候选通过=False**；口径=§4.4/§4.4.1/§4.4.2 CB-1(δ_abs=0.10)
> 证据：test_reports/f38/f38b_w19_g3_20261125T162458Z/w19_g3_reading.json

## G3 四维四值

| 维 | 四值 | 依据/缺什么 |
|---|---|---|
| distribution | **PASS** | §4.4.1 零噪声(N=10000, 沿用 v6.3 [M7]): cost KS D=0.0959, tools KS D=0.0959, 3-bin TVD=0.0959 ≤0.10; exact12=0.2211 诊断(n_insufficient=True) |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **FAIL** | CB-1 |Δ_fake−Δ_real|≤0.10: S2 |Δ|=0.0292(PASS), S3 |Δ|=0.1544(FAIL) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.4 fake_failure_modes) |

## ③ CB-1（|Δ_fake−Δ_real|≤0.10；Δ=coverage−S0）

| 臂 | fake Δ(vs S0) | real Δ(vs S0) | |Δ| | pass |
|---|---|---|---|---|
| S2 | 0.7573 | 0.7865 | **0.0292** | True |
| S3 | 0.7377 | 0.5833 | **0.1544** | False |

## ① 分布 / ② 排序 / ④ 失败模式 / 有效性

- ① cost KS D=0.0959、tools KS D=0.0959、3-bin TVD=0.0959（exact12 0.2211 诊断）；v6.4 [M7] 沿用 v6.3
- ② real={S0:0.1064,S2:0.8929,S3:0.6897} vs fake={S0:0.1054,S2:0.8627,S3:0.8431} ⇒ PASS
- ④ 6/6 fail-closed aligned (v6.4 fake_failure_modes)
- 有效性 **PASS**：oracle strict>random=True; oracle strict>S0=True (paired, same canvas n=94)

## ③ 残余诊断（canvas 结构 vs 机制不可对齐）

- **机制参数已校准**：S2 dense / S3 sparse（cp/window real_S3={"1": 3, "2": 6, "3": 3, "4": 3, "5": 1} vs fake_S3={"1": 21, "2": 18, "3": 3, "4": 6, "5": 3}）；S2 dense 稳健（|Δ|=0.0292 PASS）
- **根因 = canvas 结构（可对齐）；非机制不可对齐**：canvas_structure(alignable via v6.5: use W18 real per-window canvas [tools 9-17 / empty windows / short sessions]); NOT mechanism-un-alignable - mechanism params correctly calibrated (S2 dense Δ0.0292 robust), S3 sparse gap is canvas-driven (fake canvas 51 windows WPS3 all-non-empty n_writes~6 vs real tools 9-17/empty/short; emergent S3 0.8431 vs real 0.6897)
- **v6.5 建议**：canvas = W18 real per-window structure (read-only), same mechanism params, coverage emergent, no fit.

## G3 候选通过判定

- all_four_pass=False；validity=PASS ⇒ **candidate_pass=False**

### 未达成候选通过：卡点

- ③ CB-1 S3 |Δ|=0.1544 >0.10（fake S3 0.843 vs real 0.690，canvas 结构差异）

## 卡点排序

- distribution=PASS → ranking=PASS → failure_mode=PASS → effect=FAIL

## 残差

- ③ FAIL (S3): v6.4 mechanism calibrated (S3 sparse cp/window), but emergent S3 0.843 ≫ real 0.690; root = canvas structure (fake calib-bootstrap WPS3 all-non-empty n_writes~6 vs real tools 9-17/empty/short) -> alignable via v6.5 (real per-window canvas), NOT mechanism-un-alignable.
- ② real S2/S3 from W18-D/D2 85 (+W19 s3_k); real S0 from W17-B fix; ordering τ robust.
- ① uses v6.3 zero-noise 0.0959 (v6.4 [M7] unchanged); exact12 diagnostic n_insufficient.
- Tolerances/CB-1 R0-PLACEHOLDER-2 / δ_abs=0.10 frozen.

