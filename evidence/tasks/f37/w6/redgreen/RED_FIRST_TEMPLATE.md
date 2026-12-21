# W6-07 红先证汇总模板（RED / GREEN 两跑制）

> 用途：每批/每轮把**各案随案红先证**汇总成一张可复核的表。**本表不替代各案证据**
> （`test_reports/f37/w6/**/evidence/*.json` 里的 `red_first` 字段才是原始凭据）。
> 口径来源：checklist §3.2；AGENTS §4.13「红先证全案强制纪律」。

## 1. 判据

| 侧 | 含义 | 期望 |
|---|---|---|
| **RED** | 反事实断言（故意断言错的期望，或对 degraded 实现断言同一判据） | **必须 `AssertionError`** |
| **GREEN** | 正向断言（对 correct 实现/合规输入） | **必须通过** |

两者同时成立 ⇒ 判据非恒真。任一不成立：
- RED 未抛错 ⇒ 判据无区分力 ⇒ 该案 **当前不可判定**（不得报绿）；
- GREEN 未通过 ⇒ 该案 **红**（判据有效且实现/输入不符）。

## 2. 汇总表（每批填一次，append 不覆盖）

| 用例 ID | 证据文件（相对 `test_reports/f37/w6/`） | RED 形态 | RED 结果 | GREEN 结果 | 复算命令 | 判定 |
|---|---|---|---|---|---|---|
| A-L1-01 | `diff/evidence/diff_self_test.json` | fold 丢 1 个 support bit | AssertionError | 通过 | `python test_reports/f37/w6/diff/run_diff.py --self-test` | 装置绿（产品未执行） |
| A-L4-01 | `crash/evidence/*.json` | 去重/重算被关闭（degraded） | AssertionError | 通过 | `python test_reports/f37/w6/crash/run_crash.py --self-test` | 装置绿（产品未执行） |
| A-L5-0x | `fault/evidence/*.json` | 降级实现（跳校验/吞半行/默认填充…） | AssertionError | 通过 | `python test_reports/f37/w6/fault/run_fault.py --self-test` | 装置绿（产品未执行） |
| A-L6-0x | `concurrency/evidence/*.json` | 无锁 / 吞半行 / 丢溢出键 | AssertionError | 通过 | `python test_reports/f37/w6/concurrency/run_concurrency.py --self-test` | 装置绿（产品未执行） |
| A-L8-0x | `perf/evidence/perf_self_test.json` | 注入 100 ms 延迟 | AssertionError | 通过 | `python test_reports/f37/w6/perf/run_perf.py --self-test` | 装置绿（产品未执行） |
| A-L10-0x | `regression/evidence/regression_self_test.json` | 非 0 退出被判通过 | AssertionError | 通过 | `python test_reports/f37/w6/regression/run_regression.py --self-test` | 装置绿（产品未执行） |

## 3. 缺口纪律

- 某案 **缺 `red_first`** ⇒ 在汇总里登记为「缺口：无红先证」，该案状态 **当前不可判定**。
- 某案 `red_ok=false` ⇒ 登记「判据恒真嫌疑」，**禁止**在 W7 live 门里引用该案为绿。
- 汇总器：`python test_reports/f37/w6/redgreen/check_redgreen.py`（输出机器可读矩阵）。

## 4. 复算要求

每条红先证必须给出**可复算命令**（`red_first.commands`），且命令本身有 deadline、
无可见窗、不启 dev、不写产品文件。
