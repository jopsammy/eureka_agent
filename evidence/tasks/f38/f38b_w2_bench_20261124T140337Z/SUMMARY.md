# f38-b W2-B 实验台器械自检（非产品结论）

> **器械自检，非产品结论**
> 器械自检，非产品结论。This run proves the Wave-2 bench instrument (6-class fault-injection engine, oracle/random/S3 arms, paired runner) can drive a synthetic fixture and record paired structure. It runs NO outcome ablation: no coverage@loss, no Wilson bound, no density/cost/recovery verdict, no oracle>random/S0 effect. J is frozen but outcome is NOT_RUN. rc != product conclusion.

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
| 注入 seq | 13 |
| 6 类注入命中数 | {"crash": 12, "write_interrupt": 1, "storage_window": 4, "silent_corruption": 1, "event_loss": 1, "total_loss": 24} |
| 注入全命中 | True |
| taxonomy 正确 | True |
| 配对单元数 | 12 |
| 配对键唯一 | True |
| 配对非空 | True |

### 对照臂结构（counts only）

| arm | decisions | records | emitted | counted | propensity(non-null) |
|---|---:|---:|---:|---:|---:|
| S0 | 6 | 6 | 6 | 6 | 0 |
| S2 | 6 | 6 | 0 | 0 | 0 |
| oracle | 25 | 25 | 25 | 25 | 0 |
| random | 6 | 6 | 3 | 3 | 0 |
| S3 | 6 | 6 | 3 | 3 | 6 |

### 注入分类（§6 taxonomy）

| class | hits | in_numerator | fail_closed | honest_partial |
|---|---:|---|---|---|
| crash | 12 | True | False | False |
| write_interrupt | 1 | True | False | False |
| storage_window | 4 | True | False | False |
| silent_corruption | 1 | True | False | False |
| event_loss | 1 | True | False | True |
| total_loss | 24 | False | True | False |

### 红先证（判据能红）

| 判据 | green | red(反事实) | ok |
|---|---|---|---|
| trace_rows_loaded>0 | True | True | True |
| injection_hits>0 (all 6 classes) | True | True | True |
| total_loss excluded from coverage numerator | True | True | True |
| event_loss honest partial | True | True | True |
| oracle positive produces records | True | True | True |
| random negative produces records | True | True | True |
| S3 propensity present & in coverage axis | True | True | True |
| S3 missing propensity excluded from axis | True | True | True |
| non-S3 propensity forging rejected | True | True | True |
| paired units non-empty | True | True | True |
| INV-P3 oracle two-run equal | True | True | True |

## 明确未跑（不得当产品结论）

- any outcome ablation (S0/S1/S2/S3/oracle/random coverage comparison)
- coverage@loss / C_d / Wilson lower bound
- oracle > random/S0 effect (hard criterion is a Wave-3 execution item)
- density / cost / recovery thresholds (J frozen but outcome NOT_RUN)
- product-path wiring (cui/** untouched)

## 残差

- Fault injection is a deterministic *model* on records; it does not tear real journal/blob/ROOT/checkpoint files (that is Wave-3 via the unique entry adapter).
- Paired diffs are structural counts (records/emitted/counted) per window; no statistical aggregation is computed here.
- S1 remains bench-simulated (producer not_wired).
- random is the bench negative control (propensity null); S3 is the randomised arm (propensity present). causal is NOT claimable.

---
**器械自检，非产品结论**
