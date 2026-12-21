# f38-b W6-C · G3 真假一致性门（fake v3 × real W6）器械/门结论（非产品结论）

> **G3 真假一致性门（fake v3 × real W6）· 门结论，非产品结论**
> product_conclusion=**NOT_RUN**；claim_level=gate-only；阈值=R0-PLACEHOLDER-2（未冻结）

## G3 总四值

- **G3_status = FAIL**（reason: inconsistent:distribution.ks.bytes_per_window(D=0.929,p=0.000);distribution.ks.tools_per_window(D=0.929,p=0.000);distribution.tvd.coverage(0.329)）
- deterministic_two_run = True

## 四维（真实 real 判定，四值不压扁）

| 维 | 四值 | 依据 / 缺什么 |
|---|---|---|
| distribution | **FAIL** | distribution.ks.bytes_per_window(D=0.929,p=0.000);distribution.ks.tools_per_window(D=0.929,p=0.000);distribution.tvd.coverage(0.329) |
| ranking | **UNDECIDABLE** | insufficient_arms |
| effect | **UNDECIDABLE** | no_shared_arms |
| failure_mode | **UNDECIDABLE** | real_no_fault_injection(W3/7 data): real 仅 S0、无 real 灾类观测 |

### 缺口

- ranking: real 仅 S0（S2/S3 产品态 not_wired）⇒ 跨臂排序不可判
- effect: real 无 S2/S3 ⇒ 缺 real 配对效应
- failure_mode: real 无故障注入 ⇒ 缺 real 灾类观测（W3/7）

## 红先证两跑（每维 GREEN=PASS / RED=FAIL）

| 维 | 控制 | green | red | ok |
|---|---|---|---|---|
| distribution | dist_real_self_vs_shattered | PASS | FAIL | True |
| ranking | rank_self_vs_reversed | PASS | FAIL | True |
| effect | effect_self_vs_flipped | PASS | FAIL | True |
| failure_mode | failure_self_vs_wrongmode | PASS | FAIL | True |

## 分布维实测输入

- real bytes/window = [7941, 10385, 8024, 7560, 7794, 7860, 7696, 7955, 10440, 8098, 7928, 7949, 8038, 0]
- real tools/window = [3, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 9, 9]
- real coverage = {'complete': 13, 'undecidable': 1}
- fake bytes/window = [32, 0, 32, 0, 32, 32, 0, 32, 32, 0]
- fake tools/window = [4, 4, 4, 4, 4, 4, 4, 4, 4, 4]
- fake coverage = {'complete': 6, 'undecidable': 4}

## 明确未跑

- any outcome ablation (coverage@loss / C_d / Wilson lower bound)
- real S2/S3 arms (product not_wired) -> ranking/effect cross-arm
- real fault injection -> failure-mode dimension
- any product-usable / 九成 / causal claim

## 残差

- v3 is a 32B-probe synthetic fixture; real W6 writes are ~7560-10440B/window and 6-7 tools/window -> the distribution mismatch is a fixture-vs-real *representativeness* gap, not a measurement-pipeline bug.
- Distribution FAIL therefore means: fake screening is NOT a substitutable proxy for real on bytes/window, tools/window, coverage (fix/calibrate fixture or use scale-invariant metrics); do NOT use fake conclusions.
- ranking/effect/failure are UNDECIDABLE because real is S0-only + no injection (missing real data), NOT because the checks are dead (each was shown to go RED and GREEN in the red-first proofs).
- Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).
- Formal execution must go through test_reports/_harness/test_entry_adapter.py.

---
**G3 真假一致性门（fake v3 × real W6）· 门结论，非产品结论**
