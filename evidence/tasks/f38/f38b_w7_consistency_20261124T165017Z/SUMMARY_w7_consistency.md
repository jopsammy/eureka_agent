# f38-b W7-D · G3 真假一致性门（fake v4 × real W6-holdout）门结论（非产品结论）

> **G3 真假一致性门（fake v4 × real W6-holdout）· 门结论，非产品结论**
> product_conclusion=**NOT_RUN**；claim_level=gate-only；阈值=R0-PLACEHOLDER-2（未冻结）

## G3 总四值

- **G3_status = UNDECIDABLE**（reason: undecidable:insufficient_n;real_arm_not_wired(W7-A BLOCKED): real 仅 S0, S2/S3 real 未接线; insufficient_arms;real_arm_not_wired(W7-A BLOCKED): real 仅 S0, 无 real S2/S3 配对; no_shared_arms;not_holdout_aligned(W7-B real injections not aligned to holdout records)）
- deterministic_two_run = True；redgreen_ok = True

## 四维（真实 real 判定，四值不压扁）

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| distribution | **UNDECIDABLE** | insufficient_n |
| ranking | **UNDECIDABLE** | real_arm_not_wired(W7-A BLOCKED): real 仅 S0, S2/S3 real 未接线; insufficient_arms |
| effect | **UNDECIDABLE** | real_arm_not_wired(W7-A BLOCKED): real 仅 S0, 无 real S2/S3 配对; no_shared_arms |
| failure_mode | **UNDECIDABLE** | not_holdout_aligned(W7-B real injections not aligned to holdout records) |

## oracle/random/S0 有效性

- **UNDECIDABLE**：real_only_S0: real has no oracle/random arms (oracle/random are synthetic); synthetic oracle/random must NOT be treated as real validity

### 缺口

- ranking: real 仅 S0（W7-A: S2/S3 real 未接线）⇒ 跨臂排序不可判
- effect: real 仅 S0 ⇒ 缺 real S2/S3 配对效应
- failure_mode: W7-B real 注入未对齐 holdout 记录 ⇒ UNDECIDABLE(not_holdout_aligned)
- validity: real 仅 S0（无 real oracle/random）⇒ oracle/random/S0 有效性 UNDECIDABLE

## 红先证两跑（每维 GREEN=PASS / RED=FAIL）

| 维 | 控制 | green | red | ok |
|---|---|---|---|---|
| distribution | dist_self_vs_shattered(fake-side n>=n_min; real holdout n=4<n_min -> dim UNDECIDABLE) | PASS | FAIL | True |
| ranking | rank_self_vs_reversed | PASS | FAIL | True |
| effect | effect_self_vs_flipped | PASS | FAIL | True |
| failure_mode | failure_self_vs_wrongmode | PASS | FAIL | True |

## 分布维实测输入（trace-basis，两侧同口径）

- real bytes/窗(trace) = [15856, 15898, 16196, 20880]
- real tools/窗 = [7, 7, 7, 9]
- real coverage = {'complete': 4}
- fake bytes/窗(trace) = [15120, 15120, 15120, 15390, 15390, 15588, 15588, 15588, 15588, 15720, 15720, 15720, 15882, 15882, 15882, 15882, 15882, 15912, 15912, 15912, 16050, 16050, 20768, 20768]
- fake tools/窗 = [7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 9, 9]
- fake coverage = {'complete': 24}
- §4 口径交叉：real s4-bytes=[10440, 8098, 7928, 7949] / fake s4-bytes=[15882, 15720, 15912, 15120, 15882, 15390]；KS(D,p)={'note': 'fixture_v4 loader uses trace-basis totals; §4 record bytes are ~half (round1 e.g. 7941*2=15882). Distribution uses trace-basis for BOTH sides.', 'ks_D_s4_fake_vs_real': 1.0, 'ks_p_s4_fake_vs_real': 0.000522}
- 原始分布统计(indicative；四值由 n_min 决定)：{'bytes_per_window': {'n_fake': 24, 'n_real': 4, 'ks_D': 0.5, 'ks_p': 0.25373, 'note': 'indicative only; four-value governed by n_min'}, 'tools_per_window': {'n_fake': 24, 'n_real': 4, 'ks_D': 0.166667, 'ks_p': 0.999844, 'note': 'indicative only; four-value governed by n_min'}, 'cat_coverage': {'tvd': 0.0, 'n_fake': 24, 'n_real': 4}}

> **分布维四值说明**：real holdout 仅 4 窗 < n_min=5 ⇒ 依样本纪律判 `UNDECIDABLE`（原始 KS 仅供参考，不据此判 PASS/FAIL）。红先证以 fake 侧(n>=5)证检查能红/能绿。

## 明确未跑

- any outcome ablation (coverage@loss / C_d / Wilson lower bound)
- real S2/S3 arms (W7-A BLOCKED) -> ranking/effect
- real fault injection aligned to holdout -> failure-mode dimension (W7-B not aligned)
- real oracle/random validity -> UNDECIDABLE (real only S0)
- any product-usable / 九成 / causal claim

## 残差

- Distribution is compared on trace-basis per-window totals for BOTH sides; fixture_v4's loader uses trace totals which are ~2x the §4 record bytes (round1: 7941*2=15882) -> §4-basis cross-check also fails. This is a fixture-vs-real *scale/representativeness* gap, not a strategy result.
- ranking/effect/failure are UNDECIDABLE (real S0-only + W7-B not holdout-aligned); each check was shown able to go RED and GREEN (red-first proofs), so this is missing real data, not a dead check.
- oracle/random are synthetic; synthetic oracle/random is NOT real validity.
- Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).
- Formal execution must go through test_reports/_harness/test_entry_adapter.py.

---
**G3 真假一致性门（fake v4 × real W6-holdout）· 门结论，非产品结论**
