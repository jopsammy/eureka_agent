# G3 重读 W18（§4.4.1 取严；fake v6.3 零噪声 × real85；②真 coverage；③校准S0；④v6.3 fail-closed）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**FAIL**；**G3 候选通过=False**；口径=§4.4.1 效应量门
> 证据：test_reports/f38/f38b_w18_g3_20261125T161557Z/w18_g3_reading.json

## 四维四值

| 维 | 四值 | 依据/缺什么 |
|---|---|---|
| distribution | **PASS** | §4.4.1 零噪声(N=10000): cost KS D=0.0959, tools KS D=0.0959, 3-bin TVD=0.0959 ≤0.10; exact12 TVD=0.2211 诊断(n_insufficient=True) |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **FAIL** | effect.S3(dir=True,mag=False) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.3 fake_failure_modes) |

## ① 分布（§4.4.1 零噪声）

- cost KS D=0.0959；tools KS D=0.0959；3-bin TVD=0.0959；exact12 TVD=0.2211（n_insufficient=True，诊断）
- 说明：0.1356 = v6.2 旧值 SUPERSEDED；v6.3 零噪声 N=10000 ⇒ 0.0959 ≤0.10 PASS

## ② 排序（真 coverage@loss）

- real={S0:0.1064, S2:0.8929, S3:0.6897}（S0=W17-B fix，S2/S3=W18-D/D2 85）；fake={S0:0.1054, S2:0.9167, S3:0.8889}；τ判定=PASS

## ③ 效应（real 配对 vs fake，校准 S0=0.1054）

- fake diff={"S2": {"diff_vs_s0": 0.811267}, "S3": {"diff_vs_s0": 0.783489}}；real diff={"S2": {"diff_vs_s0": 0.7865}, "S3": {"diff_vs_s0": 0.5833}} ⇒ FAIL
- 原因：fake S3(v6.3 grid 0.8889) ≫ real S3(0.6897)，仅 S0 校准、S3 密度未校准 ⇒ S3 配对幅度超带

## ④ 失败模式

- fake(v6.3)=real=6/6 fail-closed/honest_partial/fail-closed-single，aligned=True ⇒ PASS

## 有效性

- **PASS**：oracle strict>random=True; oracle strict>S0=True (paired, same canvas n=94)
- oracle>random d1：{"d": 1, "delta": 0.095745, "ci95": [0.042553, 0.159574], "strict": true, "n": 94}
- oracle>S0 d1：{"d": 1, "delta": 0.723404, "ci95": [0.638298, 0.808511], "strict": true, "n": 94}

## G3 候选通过判定

- all_four_pass=False；validity=PASS ⇒ **candidate_pass=False**

### 未达成候选通过：卡点

- ③ effect: fake S3 coverage(v6.3 grid 0.8889) vs real S3(0.6897) => paired diff magnitude 超带 (fake S3 密度未校准)

### 阶段 4 就绪前置（未就绪，因③未过）

- 需先修 ③：校准 fake S3 密度到 real sparse（类比 W18-C 对 S0 的校准）→ 新 fixture v6.4（人类批）；
  q 校准所需数据/消费者/horizon 缺口见 residual（待 ①②③④+有效性全绿后再列清单）。

## 卡点排序（最接近→最远）

- distribution=PASS → ranking=PASS → failure_mode=PASS → effect=FAIL

## 红先证

- redgreen_ok=True：[["distribution", true], ["ranking", true], ["effect", true], ["failure_mode", true]]

## 残差

- ③ effect FAIL: fake S3 (v6.3 grid, dense same-density=0.8889) overstates vs real S3 sparse (0.6897); only S0 was calibrated (W18-C), S3 density not calibrated -> paired S3 magnitude exceeds band.
- ① uses v6.3 zero-noise vs its registered real holdout31 (0.0959≤0.10); expanded real85 per-window distribution not consolidated (caliber; task-input 0.1356 = v6.2 superseded).
- ② real S2/S3 from W18-D/D2 85 (n=84/29); real S0 from W17-B fix (n=94) — cross-canvas; ordering τ robust.
- validity from W17-B (n=94). Tolerances R0-PLACEHOLDER-2 (§4.4).

