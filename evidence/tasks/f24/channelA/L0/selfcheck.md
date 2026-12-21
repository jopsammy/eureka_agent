# f24 · channelA · L0 · 器械自检（观测动作发生性）

> 判据（A-01 brief §5）：pytest 必须出现 `collected N` 且 N>0；vitest 必须出现 `Test Files` 行且 N>0；
> 否则判「器械异常/当前不可判定」，不得报绿。

| 子命令 | 要求行 | 观测 | selfcheck | status |
|---|---|---|---|---|
| L0-a/py_contract | collected N items | collected=114 | ok | red |
| L0-b/py_name_consistency | collected N items | collected=6 | ok | green |
| L0-c/m9_depDag | Test Files ... (N) | Test Files total=1 | ok | green |
| L0-c/m10_depDag | Test Files ... (N) | Test Files total=1 | ok | green |
| L0-d/py_guards | collected N items | collected=42 | ok | green |
| L0-d/m9_asserts | Test Files ... (N) | Test Files total=2 | ok | green |
| L0-d/cherry_mock_guard | Test Files ... (N) | Test Files total=1 | ok | green |

结论：selfcheck ok = 7 / 7 子命令；未达 ok 者一律不报绿（见上表 status）。
