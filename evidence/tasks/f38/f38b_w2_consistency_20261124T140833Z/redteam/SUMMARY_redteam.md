# f38-b W2-C · 红队 R1–R8 + propensity 污染面 器械自检（非产品结论）

> **器械自检，非产品结论**
> 器械自检，非产品结论。It proves each red-team case (阴 clean -> PASS, 阳 planted defect -> FAIL) can distinguish clean from defect. Inputs are now driven by the REAL W2-A/B engines (inject.py / arms.arm_s3 / oracle_arms) on the synthetic fixture. It runs NO product/outcome red-team on a real system (that is Wave-3/7) and makes NO product red/green claim. rc != product conclusion.

## 结论（仅器械）

- selfcheck_status: **SELFCHECK_OK**
- product_conclusion: **NOT_RUN**
- claim_level: **instrument-only**
- cases valid: **11/11**
- engine_hits_ok(W2-B注入真实命中): **True**
- four_values_seen: BLOCKED, FAIL, PASS, UNDECIDABLE（distinct=True）

## 逐剧本（阴应 PASS / 阳应 FAIL）

| 类 | 名称 | 阴(PASS?) | 阳(FAIL?) | case_ok | 器械态 | 真实输入 |
|---|---|---|---|---|---|---|
| R1 | 假保护 / 假 complete | PASS | FAIL | True | PASS | oracle_arms oracle records (fixture) |
| R2 | 事件丢失 | PASS | FAIL | True | PASS | inject.inject(event_loss) on oracle records (fixture) |
| R3 | 权限绕过 | PASS | FAIL | True | PASS | device-level denied-write situation |
| R4 | q 污染 | PASS | FAIL | True | PASS | oracle_arms oracle features (fixture) |
| R5 | 预算逃逸 | PASS | FAIL | True | PASS | oracle_arms S0/S2 density & cost (fixture) |
| R6 | 存储/恢复边界 | PASS | FAIL | True | PASS | inject.inject(total_loss) on oracle records (fixture) |
| R7 | 竞态 | PASS | FAIL | True | PASS | oracle_arms oracle seq keys (fixture) |
| R8 | 漂移 | PASS | FAIL | True | PASS | oracle_arms oracle arm_id/decision_rule (fixture) |
| PROP-P1 | S3 未录 propensity | PASS | FAIL | True | PASS | arms.arm_s3 S3 records propensity (fixture) |
| PROP-P2 | seed 可预测 | PASS | FAIL | True | PASS | arms.arm_s3 multi-seed vs seed-0 (fixture) |
| PROP-P3 | recorded propensity 与实际采样不符 | PASS | FAIL | True | PASS | arms.arm_s3 S3 propensity vs n_candidates (fixture) |

## 明确未跑

- any outcome ablation (coverage@loss / C_d / Wilson lower bound)
- the real product/replay red-team run (real kernel/bridge/Cherry) -- Wave-3/7; this is instrument on the synthetic fixture via real engines
- any product red/green or strategy-effectiveness verdict

## 残差

- W2-A/B engines are now wired: R2/R5/R6 use inject.py on fixture records; PROP-P1/P2/P3 use the real arms.arm_s3 S3 arm -- all self-check PASS on the fixture. The true product/replay run remains Wave-3/7 (NOT_RUN).
- PROP-P2 seed detector is a heuristic (entropy/guessable-range), not a proof of unpredictability; documented as such.
- R3 is a device-level denied-write situation (not a live governance write).
- Formal execution must go through test_reports/_harness/test_entry_adapter.py.

---
**器械自检，非产品结论**
