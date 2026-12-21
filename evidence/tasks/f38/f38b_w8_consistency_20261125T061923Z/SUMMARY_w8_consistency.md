# f38-b W8-D · G3 真假一致性门（fake v5 × real W8 holdout）门结论（非产品结论）

> **G3 真假一致性门（fake v5 × real W8 holdout）· 门结论，非产品结论**
> product_conclusion=**NOT_RUN**；阈值=R0-PLACEHOLDER-2（未冻结）

## G3 总四值

- **G3_status = FAIL**（inconsistent:distribution.ks.bytes_per_window(D=0.239,p=0.722)）
- deterministic_two_run=True；redgreen_ok=True

## 四维（四值不压扁）

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| distribution | **FAIL** | distribution.ks.bytes_per_window(D=0.239,p=0.722) |
| ranking | **UNDECIDABLE** | coverage@loss_unavailable(W8-A has no fault outcomes); real S2/S3 arms exist but no outcome metric to rank |
| effect | **UNDECIDABLE** | coverage@loss/paired_unavailable(W8-A no fault outcomes) |
| failure_mode | **UNDECIDABLE** | aligned_holdout_real_injection_BLOCKED(no_registered_injection_recipe) |

## oracle/random/S0 有效性

- **UNDECIDABLE**：real coverage@loss unavailable (W8-A has no fault outcomes; aligned injection BLOCKED); synthetic oracle/random must NOT be used as real validity

## 缺口

- ranking: real S2/S3 存在(W8-A) 但无 coverage@loss(W8-A 无故障结果) ⇒ 跨臂排序不可判
- effect: 无 real coverage@loss 配对 ⇒ 效应不可判
- failure_mode: 对齐 holdout 真注入 BLOCKED(no_registered_injection_recipe) ⇒ 不可判
- validity: 无 real coverage@loss ⇒ oracle/random/S0 有效性不可判

## 红先证两跑（GREEN=PASS / RED=FAIL）

| 维 | 控制 | green | red | ok |
|---|---|---|---|---|
| distribution | dist_self_vs_shattered | PASS | FAIL | True |
| ranking | rank_self_vs_reversed | PASS | FAIL | True |
| effect | effect_self_vs_flipped | PASS | FAIL | True |
| failure_mode | failure_self_vs_wrongmode | PASS | FAIL | True |

## 分布维实测（trace-basis，两侧同口径）

- pool=40 calib=29 holdout=11
- raw: {'bytes_per_window': {'n_fake': 24, 'n_real': 11, 'ks_D': 0.238636, 'ks_p': 0.721876, 'note': 'indicative; four-value governed by n_min'}, 'tools_per_window': {'n_fake': 24, 'n_real': 11, 'ks_D': 0.083333, 'ks_p': 1.0, 'note': 'indicative; four-value governed by n_min'}, 'cat_coverage': {'tvd': 0.0, 'n_fake': 24, 'n_real': 11}}
- byte-unit mix: {'W6_median': 16048, 'W8A_median': 7909, 'ratio_W8A_over_W6': 0.493, 'note': 'W6 uses write.bytes_logical; W8-A uses on-disk disk_sizes -> byte-unit mixture (not a clean single-unit comparison)'}

## 明确未跑

- real file-tearing aligned holdout injection (BLOCKED: no injection recipe; MDLT-hard not claimed)
- real coverage@loss for S0/S2/S3/oracle/random (W8-A has no fault outcomes)
- any product-usable / 九成 / causal claim

## 残差

- Distribution FAIL/UNDECIDABLE is on trace-basis bytes; holdout mixes W6 write.bytes_logical and W8-A on-disk disk_sizes (byte-unit mixture, ~2x) -> a caliber/representativeness finding, not a strategy result.
- ranking/effect/failure/validity UNDECIDABLE: W8-A produced no coverage@loss (no fault outcomes) and aligned real injection is BLOCKED; each check shown RED/GREEN (red-first) so this is missing real data, not a dead check.
- Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).
- Formal execution must go through test_reports/_harness/test_entry_adapter.py.

---
**G3 真假一致性门（fake v5 × real W8 holdout）· 门结论，非产品结论**
