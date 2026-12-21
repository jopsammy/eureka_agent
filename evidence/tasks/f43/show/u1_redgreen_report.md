# f43 · U1 红先证两跑记录（MOCK fixtures）

> 全部为 MOCK 事件流，仅用于验证判据能红/能绿，不是真实启动时间线。

## 判据 RED/GREEN 两跑

| 判据 | RED 场景 | RED 结果 | GREEN 场景 | GREEN 结果 | 判据已证 |
|---|---|---|---|---|---|
| J1 | gap | FAIL | ok | PASS | YES |
| J2 | fake_phase | FAIL | ok | PASS | YES |
| J3 | dead_port | FAIL | ok | PASS | YES |
| J4 | no_renderer | FAIL | ok | PASS | YES |
| J5 | silent_fail | FAIL | ok | PASS | YES |
| J6 | degraded_disguised | FAIL | degraded | PASS | YES |
| J7 | fake_phase | FAIL | ok | PASS | YES |

## 场景总览

| 场景 | 总体 | 失败判据 | 终态 | 进度 |
|---|---|---|---|---|
| ok | PASS | — | READY_CLOSING | 13/13 |
| fail | PASS | — | FAILED_HOLD | 7/13 |
| degraded | PASS | — | DEGRADED_HOLD | 13/13 |
| gap | FAIL | J1, J2 | UNDECIDABLE | 7/13 |
| fake_phase | FAIL | J1, J2, J3, J7 | UNDECIDABLE | 13/13 |
| no_renderer | FAIL | J1, J4 | UNDECIDABLE | 12/13 |
| dead_port | FAIL | J3 | READY_CLOSING | 13/13 |
| degraded_disguised | FAIL | J6 | DEGRADED_HOLD | 13/13 |
| silent_fail | FAIL | J5 | UNDECIDABLE | 13/13 |

**all_criteria_proven = True**
