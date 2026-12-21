# f38-b W15-B · G3 全量读数（fake v6 × real pooled）门结论（非产品结论）

> **G3 全量读数（fake v6 × real W15-A pooled）· 门结论，非产品结论**
> product_conclusion=**NOT_RUN**；阈值=R0-PLACEHOLDER-2（未冻结）

## G3 总四值

- **G3_status = FAIL**（inconsistent:distribution.ks.tools_per_window(D=0.472,p=0.000);distribution.ks.window_cost(D=0.194,p=0.460);effect.S2(dir=True,mag=False);effect.S3(dir=False,mag=False)）
- redgreen_ok=True

## 四维

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **FAIL** | distribution.ks.tools_per_window(D=0.472,p=0.000);distribution.ks.window_cost(D=0.194,p=0.460) |
| ranking | **PASS** | coverage_ordering_ok |
| effect | **FAIL** | effect.S2(dir=True,mag=False);effect.S3(dir=False,mag=False) |
| failure_mode | **UNDECIDABLE** | alignment_scope: W9-C/W10-Dp aligned to W9-B 12-window holdout, NOT the v6 pooled holdout (72 windows / 31 holdout); no op-pool-aligned real injection |

| 维 | actual n / 目标 n |
|---|---|
| distribution | {"actual_n_real": 72, "target_n": 5, "judged": true} |
| ranking | {"actual_arms": 3, "target": 2, "metric": "checkpoint_density(proxy); coverage@loss unavailable on pooled"} |
| effect | {"actual_arms": 3, "target": 2, "metric": "checkpoint_density(proxy)"} |
| failure_mode | {"actual_pool_aligned_injections": 0, "target": 1, "scope": "W9-B holdout≠v6 pooled holdout"} |
| validity | {"actual_real_oracle_random_on_pool": 0, "target": 1} |

## 有效性

- **UNDECIDABLE**：n_limited: real oracle/random on pooled ABSENT (0; oracle/random only exist for W9-B 12-window holdout, not v6 pooled 72 windows) -> cannot evaluate oracle strictly > random & S0 on pooled

## 红先证两跑

| 维 | green | red | ok |
|---|---|---|---|
| distribution | PASS | FAIL | True |
| ranking | PASS | FAIL | True |
| effect | PASS | FAIL | True |
| failure_mode | PASS | FAIL | True |

## hard 证据

- acq: {"path": "D:\\eureka_agent\\test_reports/f38/f38b_w14_arms_20261125T090304Z\\adapter\\s2k1_a\\01_w14_driver.py\\manifest_validation.json", "gate_mode": "hard", "ok": true, "recipe_id": "f38b_trace_acq", "recipe_version": "0.2.0", "manifest_exists": true, "recipe_hit": true, "problems": []}
- inj: {"path": "D:\\eureka_agent\\test_reports/f38/f38b_w9_faults_20261125T064111Z\\adapter\\crash\\w9c_crash\\manifest_validation.json", "gate_mode": "hard", "ok": true, "recipe_id": "f38b_fault_inject", "recipe_version": "0.1.0", "manifest_exists": true, "recipe_hit": true, "problems": []}

## 缺口

- distribution: window_cost KS>0.10 + tools fake空窗=1 vs real空窗=0 ⇒ FAIL
- effect(density proxy): fake vs real 配对幅度/方向不一致
- failure_mode: UNDECIDABLE(alignment_scope: 注入对齐 W9-B 12窗 holdout, 非 v6 pooled holdout)
- validity: UNDECIDABLE(n_limited: pooled 无 real oracle/random, 0/≥1)

## 明确未跑

- pooled coverage@loss/oracle/random (not produced); any product/九成/causal claim

## 残差

- ②③ use checkpoint-density proxy (real observable on pooled); coverage@loss is NOT available on pooled -> this is NOT a coverage@loss ranking/effect.
- fake v6 empty-window tools=1 (close step) vs real empty-window tools=0 -> distribution tools mismatch (a fixture modeling detail, not a strategy result).
- ④ aligned injection is on the W9-B 12-window holdout, not v6 pooled holdout -> UNDECIDABLE(alignment_scope).
- Tolerances R0-PLACEHOLDER-2 (not frozen).

---
**G3 全量读数（fake v6 × real W15-A pooled）· 门结论，非产品结论**
