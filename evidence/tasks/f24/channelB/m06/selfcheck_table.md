| 案 | 组 | 自检类 | 结论 | 证据 |
|---|---|---|---|---|
| B-01/G1 | B-01 | 注入类+DOM类+一致性 | pass | golden/cases/g1.json selfcheck.inject.hit=1 / dom.hit=2 |
| B-01/G2 | B-01 | 注入类+DOM类+一致性 | pass | golden/cases/g2.json selfcheck.inject.hit=1 / dom.hit=2（UI 环待核另计） |
| B-01/G3 | B-01 | 注入类+DOM类+一致性 | pass | golden/cases/g3.json selfcheck.inject.hit=1 / dom.hit=2 |
| B-02/r1 | B-02 | 注入类+DOM类+deny对齐 | pass | governance/case_results.json rounds[0].selfcheck |
| B-02/r2 | B-02 | 注入类+DOM类+deny对齐 | pass | governance/case_results.json rounds[1].selfcheck |
| B-03/run1 | B-03 | 注入类+DOM类+运行时父源 | pass | delegation/evidence/run1.json selfcheck_* |
| B-03/run2 | B-03 | 注入类+DOM类+运行时父源 | pass | delegation/evidence/run2.json selfcheck_* |
| B-04/F1 | B-04 | 注入类+DOM类+进程类+重连类 | pass | fault/evidence/F1.json selfcheck |
| B-04/F2 | B-04 | reload类+DOM类+进程类 | pass | fault/evidence/F2.json selfcheck（timeOrigin 变 + nav_type=reload） |
| B-04/F3 | B-04 | 进程类+环可读类 | pass | fault/evidence/F3.json selfcheck（进程 owner 前后一致） |
| B-05/E1 | B-05 | 注入类+DOM类 | pass | edge/case_results.json E1 selfcheck_inject.hit=1 / dom=2 |
| B-05/E2 | B-05 | 注入类(部分)+DOM类 | partial | E2 M2 hit=1；M3 hit=0（该腿观测未发生→当前不可判定） |
| B-05/E3 | B-05 | 注入类+DOM类 | pass | edge/case_results.json E3 selfcheck_inject.hit=2 / dom=2 |
