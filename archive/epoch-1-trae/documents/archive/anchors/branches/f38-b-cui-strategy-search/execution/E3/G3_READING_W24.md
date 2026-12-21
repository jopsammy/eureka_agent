# G3 同口径重判 W24（SPLIT_V8 holdout38；③ 决策依赖臂 S3/S2@k3；防退化）· 非产品结论

> product_conclusion=**NOT_RUN**；G3_status=**UNDECIDABLE**；**候选通过=False**（W23 PASS 已撤回）
> 证据：test_reports/f38/f38b_w24_g3_20261125T165706Z/w24_g3_rejudge.json

## B · n 一致性表

| 维度 | real_n | fake_n | 一致 | 备注 |
|---|---|---|---|---|
| ① distribution | 38 | 130 | False | 分布 KS 允许不同 n；real holdout38 vs fake gen |
| ② ranking | 14 | 14 | True | 决策依赖臂 real n_limited(需补采集 10/17) |
| ③ effect(S3) | 14 | 14 | True | 同 holdout S3 窗；但 real 10/17 缺 → 需补采集 |
| ③ effect(S2@k3) | 0 | n/a | False | 需补采集（无 real S2@k3） |
| ④ failure | 30 | 30 | True | B2 6类×5 |
| validity | 0 | n/a | False | 需补采集（holdout real oracle/random 未采） |

## C · ③ 决策依赖臂（CB-2；dense NOT_APPLICABLE）

- **S3**：决策依赖=True；real_n=14/目标30；real 匹配 7/17 窗（缺 10 需补采集）；real d1=0.5714 / fake d1=0.5714 / S0=0.0714；|Δ|=0.0000；status=**UNDECIDABLE**（n_limited(14/30) + 需补采集：holdout S3 仅 7/17 窗有 real trace（缺 10）；|Δ|=0.0000 仅 n=14 样本不可判）
- **S2@k=3**：status=**BLOCKED**（需补采集（当前协议无 real S2@k=3 臂；仅 k=1 dense））
- dense S2/oracle = **NOT_APPLICABLE(canvas_determined)**（CB-2）。
- 防退化：real/fake independent checkpoints (real counted∧verified vs v6.7 sampling); NOT set(canvas); decision_dependent=True

## D · 四维四值 + 有效性

| 维 | 四值 | 依据 |
|---|---|---|
| distribution | **PASS** | §4.4.1 holdout38(SPLIT_V8): n_writes KS D=0.0964, 3-bin TVD=0.0741 ⇒ PASS |
| ranking | **UNDECIDABLE** | n_limited: 决策依赖臂 real 覆盖 n 不足（S3 10/17 窗缺；S2@k3 无 real）⇒ 跨臂排序不可判（dense 臂 NOT_APPLICABLE） |
| effect | **UNDECIDABLE** | CB-2 适用域仅决策依赖臂 S3/S2@k3：S3=n_limited+需补采集(10/17窗缺 real) UNDECIDABLE；S2@k3=需补采集(无 real 臂) BLOCKED；dense S2/oracle=NOT_APPLICABLE(canvas_determined) |
| failure_mode | **PASS** | 6/6 fail-closed aligned (v6.7, B2) |

- 有效性 **UNDECIDABLE**：需补采集：holdout38 上 oracle/random/S0 需完整 real S2 holdout 画布（当前 S3 缺 10/17、real oracle/random 未在 holdout 采集）⇒ 不沿用 W17/W22 旧划分读数

## 退化修复登记

- 已修复：real/fake 独立 checkpoint 集合（real counted∧verified vs v6.7 sampling；不再 set(canvas)/同对象）；③ 限决策依赖臂（S3/S2@k3）；dense S2/oracle=NOT_APPLICABLE(canvas_determined)；eval set 统一 SPLIT_V8 holdout38；n 逐维列明（不再 66/84/94 混用）
- 仍存：S3 holdout real 缺 10/17 窗（需补采集）；S2@k3 无 real 臂（需补采集）；validity holdout real oracle/random 未采（需补采集）

## 残差

- W23 PASS 已撤回（real/fake 同对象/set(canvas)/S≡oracle/n 混用退化）；W24 修复退化后 ③ 决策依赖臂 = UNDECIDABLE(需补采集)。
- S3 holdout real 缺 10/17 窗；S2@k3 无 real 臂；validity holdout real oracle/random 需补采集。
- dense S2/oracle = NOT_APPLICABLE(canvas_determined) per CB-2，不计 ③。

## 卡点

- distribution=PASS → failure_mode=PASS → ranking=UNDECIDABLE → effect=UNDECIDABLE

