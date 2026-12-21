# f38-b W1-B 实验台器械自检（非产品结论）

> **器械自检，非产品结论**
> 器械自检，非产品结论。This run only proves the bench instrument can load a trace, dispatch arms, and emit §4-complete records on a synthetic fixture. It runs NO outcome ablation and produces NO product red/green, no coverage@loss, no density/effect verdict. rc != product conclusion. J is not frozen (pending H2).

## 结论（仅器械）

- selfcheck_status: **SELFCHECK_OK**
- product_conclusion: **NOT_RUN**（器械自检不产生产品红绿）
- claim_level: **instrument-only**

## 实际观测到的数字

| 项 | 值 |
|---|---|
| fixture 写入行数 | 24 |
| 加载行数 (rows_loaded) | 24 |
| windows | 6 |
| steps | 24 |
| sessions | sid_fixtureA, sid_fixtureB |
| arms 实际分派 | S0, S1, S2, oracle, random |
| 记录总数 | 49 |
| §4 必备字段齐备 | True |
| counted<=>persisted^verified | True |
| 观测到的 coverage 值 | complete, undecidable |

### 每臂记录数

| arm | records | INV-P3 两跑相等 |
|---|---:|---|
| S0 | 6 | True |
| S1 | 6 | True |
| S2 | 6 | True |
| oracle | 25 | True |
| random | 6 | True |

### 红先证（判据能红）

| 判据 | green | red(反事实) | ok |
|---|---|---|---|
| rows_loaded>0 | True | True | True |
| §4_fields_complete | True | True | True |
| INV-P3_two_run_equal | True | True | True |
| counted<=>persisted^verified | True | True | True |

## 明确未跑（不得当产品结论）

- any outcome ablation (S0/S1/S2/oracle/random coverage comparison)
- coverage@loss / C_d / Wilson lower bound
- oracle > random/S0 effect (hard criterion is a phase-3 execution item)
- 6-class fault injection outcomes (crash/write_interrupt/storage_window/silent_corruption/event_loss/total_loss)
- density / cost thresholds (J not frozen, H2 pending)
- product-path wiring (cui/core untouched)

## 残差

- Fault injection is DESIGN-ONLY here; the injection engine and the 6-class must-protect outcomes are phase-3 execution items.
- S1 is bench-simulated (producer not_wired); the real five-timepoint mapping is a Wave-2 wiring item.
- persisted/verified are wired structurally to emitted in this skeleton; crash/corruption divergence is not exercised.
- S3 randomised arm is not built (R0 randomisation off; propensity must stay null).
- Any formal execution must go through test_reports/_harness/test_entry_adapter.py.

---
**器械自检，非产品结论**
