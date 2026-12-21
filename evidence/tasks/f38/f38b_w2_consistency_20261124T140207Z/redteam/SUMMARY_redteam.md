# f38-b W2-C · 红队 R1–R8 + propensity 污染面 器械自检（非产品结论）

> **器械自检，非产品结论**
> 器械自检，非产品结论。It proves each red-team case (阴 clean -> PASS, 阳 planted defect -> FAIL) can distinguish clean from defect on synthetic situations. It runs NO real/outcome injection (W2-A/W2-B absent) and makes NO product red/green claim. rc != product conclusion.

## 结论（仅器械）

- selfcheck_status: **SELFCHECK_OK**
- product_conclusion: **NOT_RUN**
- claim_level: **instrument-only**
- cases valid: **11/11**
- four_values_seen: BLOCKED, FAIL, PASS, UNDECIDABLE（distinct=True）

## 逐剧本（阴应 PASS / 阳应 FAIL）

| 类 | 名称 | 阴(PASS?) | 阳(FAIL?) | case_ok | real_run | 依赖 |
|---|---|---|---|---|---|---|
| R1 | 假保护 / 假 complete | PASS | FAIL | True | SELF-CHECK-ONLY | - |
| R2 | 事件丢失 | PASS | FAIL | True | BLOCKED | W2-B |
| R3 | 权限绕过 | PASS | FAIL | True | SELF-CHECK-ONLY | - |
| R4 | q 污染 | PASS | FAIL | True | SELF-CHECK-ONLY | - |
| R5 | 预算逃逸 | PASS | FAIL | True | BLOCKED | W2-B |
| R6 | 存储/恢复边界 | PASS | FAIL | True | BLOCKED | W2-B |
| R7 | 竞态 | PASS | FAIL | True | SELF-CHECK-ONLY | - |
| R8 | 漂移 | PASS | FAIL | True | SELF-CHECK-ONLY | - |
| PROP-P1 | S3 未录 propensity | PASS | FAIL | True | BLOCKED | W2-A |
| PROP-P2 | seed 可预测 | PASS | FAIL | True | BLOCKED | W2-A |
| PROP-P3 | recorded propensity 与实际采样不符 | PASS | FAIL | True | BLOCKED | W2-A |

## 明确未跑

- any real/outcome fault injection (needs W2-B injection engine)
- any real S3 randomisation / propensity recording (needs W2-A)
- any product red/green or strategy-effectiveness verdict

## 残差

- Real-run status of W2-B-dependent cases (R2/R5/R6) = BLOCKED(partial).
- Real-run status of propensity cases (PROP-P1/P2/P3) = BLOCKED(partial, W2-A S3 not ready).
- PROP-P2 seed detector is a heuristic (entropy/guessable-range), not a proof of unpredictability; documented as such.
- Formal execution must go through test_reports/_harness/test_entry_adapter.py.

---
**器械自检，非产品结论**
