# f38-b W2-C · 四维真假一致性门 器械自检（非产品结论）

> **器械自检，非产品结论**
> 器械自检，非产品结论。This runs NO outcome ablation. It proves the four-dimension consistency gate machinery can emit PASS/FAIL/BLOCKED/UNDECIDABLE on synthetic summaries and that each statistical helper can go red. It computes NO coverage@loss / C_d / Wilson bound and makes NO strategy/effect/product claim. rc != product conclusion. Dimension-4 real data depends on W2-B (injection engine) -> BLOCKED when absent; never forged green.

## 结论（仅器械）

- selfcheck_status: **SELFCHECK_OK**
- product_conclusion: **NOT_RUN**（器械自检不产生产品红绿）
- claim_level: **instrument-only**
- tolerance tag: **R0-PLACEHOLDER-2**（四维阈值未冻结）

## 统计助手 红先证

| helper | green | red(反事实) | ok |
|---|---|---|---|
| ks_2samp_statistic | 0.0 | 1.0 | True |
| total_variation_distance | 0.0 | 1.0 | True |
| kendall_tau_b | 1.0 | -1.0 | True |

## 四值判别（不压扁）

| case | expect | actual | ok |
|---|---|---|---|
| PASS_when_sides_agree | PASS | PASS | True |
| FAIL_when_distribution_differs | FAIL | FAIL | True |
| FAIL_when_ranking_reversed | FAIL | FAIL | True |
| UNDECIDABLE_when_sample_too_small | UNDECIDABLE | UNDECIDABLE | True |
| BLOCKED_when_real_failure_modes_absent(W2-B) | BLOCKED | BLOCKED | True |
| BLOCKED_when_real_side_absent | BLOCKED | BLOCKED | True |

- four_values_seen: BLOCKED, FAIL, PASS, UNDECIDABLE（distinct=True）
- PASS 样例四维状态: {"distribution": "PASS", "ranking": "PASS", "effect": "PASS", "failure_mode": "PASS"}
- BLOCKED 样例 blocked_components: ["failure_mode:W2-B injection engine"]

## 明确未跑

- any outcome ablation (coverage@loss / C_d / Wilson lower bound)
- real fake-vs-real dataset comparison (only synthetic summaries here)
- dimension-4 real failure modes (needs W2-B injection engine)
- any strategy-effectiveness / causal / product verdict

## 残差

- Dimension-4 (failure_mode) REAL data feed is BLOCKED(partial) until W2-B's injection engine and 6-class fault outcomes land.
- The KS p-value is an asymptotic approximation, documented as such.
- Tolerances are R0-PLACEHOLDER-2 (J_FROZEN §J.10: not frozen).
- Formal execution must go through test_reports/_harness/test_entry_adapter.py.

---
**器械自检，非产品结论**
