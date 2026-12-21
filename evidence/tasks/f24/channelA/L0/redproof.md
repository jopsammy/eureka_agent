# f24 · channelA · L0 · 红先证（两跑制）

> 判据对象 = L0 结果核对器（读 `results.json`；计数基线见 `redproof.py` BASELINE_NUM，来源：f13 B0 契约 114P / f13_t9n_e27 名字一致性 6P / B0 m9 depDag 4T / f13_t9n6b m10 depDag 5T / B0 m9 asserts 2+2 / f13_guard_verify cherry 2T）。
> 依据：AGENTS.md §4.13「红先证全案强制纪律（两跑制）」——RED = 反事实期望（期望 AssertionError）+ GREEN = 正向断言（期望通过）；两者同时成立方判判据非恒真。

## 运行记录

### RED（反事实期望 → 期望 AssertionError）

- cmd: `python -X utf8 redproof.py red`
- ts: 2026-10-17T22:48:05.013182+08:00
- exit code: 0（脚本判定；真实 shell 退出码一致）
- 结论: ok — 全部如期 AssertionError

| # | check | actual | expected | verdict |
|---|---|---|---|---|
| 1 | count:l0a_collected==114 | 114 | 1113 | raised |
| 2 | count:l0a_passed==105 | 105 | 1104 | raised |
| 3 | count:l0a_failed==9 | 9 | 1008 | raised |
| 4 | count:l0b_collected==6 | 6 | 1005 | raised |
| 5 | count:l0c_m9_tests==4 | 4 | 1003 | raised |
| 6 | count:l0c_m10_tests==5 | 5 | 1004 | raised |
| 7 | count:l0d_m9_files==2 | 2 | 1001 | raised |
| 8 | count:l0d_cherry_files==1 | 1 | 1000 | raised |
| 9 | count:l0d_cherry_tests==2 | 2 | 1001 | raised |
| 10 | guard:L0-d py_guards collected>0 | true | false | raised |
| 11 | state:无 undecidable 片 | true | false | raised |
| 12 | selfcheck:全 ok | true | false | raised |
| 13 | files:片文件存在 | true | false | raised |

证据（AssertionError 原文，全集）：
```
count:l0a_collected==114: actual=114 expected=1113（反事实）
count:l0a_passed==105: actual=105 expected=1104（反事实）
count:l0a_failed==9: actual=9 expected=1008（反事实）
count:l0b_collected==6: actual=6 expected=1005（反事实）
count:l0c_m9_tests==4: actual=4 expected=1003（反事实）
count:l0c_m10_tests==5: actual=5 expected=1004（反事实）
count:l0d_m9_files==2: actual=2 expected=1001（反事实）
count:l0d_cherry_files==1: actual=1 expected=1000（反事实）
count:l0d_cherry_tests==2: actual=2 expected=1001（反事实）
guard:L0-d py_guards collected>0: actual=True expected=False（反事实）
state:无 undecidable 片: actual=True expected=False（反事实）
selfcheck:全 ok: actual=True expected=False（反事实）
files:片文件存在: actual=True expected=False（反事实）
```

### GREEN（真实断言 → 期望通过）

- cmd: `python -X utf8 redproof.py green`
- ts: 2026-10-17T22:48:49.587836+08:00
- exit code: 0（脚本判定；真实 shell 退出码一致）
- 结论: ok — 全部通过

| # | check | actual | expected | verdict |
|---|---|---|---|---|
| 1 | count:l0a_collected==114 | 114 | 114 | pass |
| 2 | count:l0a_passed==105 | 105 | 105 | pass |
| 3 | count:l0a_failed==9 | 9 | 9 | pass |
| 4 | count:l0b_collected==6 | 6 | 6 | pass |
| 5 | count:l0c_m9_tests==4 | 4 | 4 | pass |
| 6 | count:l0c_m10_tests==5 | 5 | 5 | pass |
| 7 | count:l0d_m9_files==2 | 2 | 2 | pass |
| 8 | count:l0d_cherry_files==1 | 1 | 1 | pass |
| 9 | count:l0d_cherry_tests==2 | 2 | 2 | pass |
| 10 | guard:L0-d py_guards collected>0 | true | true | pass |
| 11 | state:无 undecidable 片 | true | true | pass |
| 12 | selfcheck:全 ok | true | true | pass |
| 13 | files:片文件存在 | true | true | pass |

证据：全部断言通过（无 AssertionError；逐条 verdict=pass 见上表；shell 实测 exit code=0，日志 `redproof_out_green.log`）。

## 结论

成立：RED 全部如期 AssertionError（13/13）；GREEN 全部通过（13/13）⇒ 判据非恒真。

*文件：`test_reports/f24/channelA/L0/redproof.md`｜产出：f24 A-01（叶执行者）*
