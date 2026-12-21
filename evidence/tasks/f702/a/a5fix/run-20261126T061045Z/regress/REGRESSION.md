# 回归结果（修复后）

> 全部针对修复后的 `modules/模块i_EurekaProkaryon/session/router.py`（sha256 `110C2C...5249B9`）。
> 每项均为代码级时限内执行；机制探针输出在各自目录。

| # | 回归项 | 装置/命令 | 实测 | 判定 | 证据 |
|---|---|---|---|---|---|
| 1 | A5 机制级（上游 O(1)） | `a5_probe.py --mode green` | 速率斜 **-0.0136**（阈 <=0.1）；max in-flight=1；各档投递 21/21；断流 0 | PASS | `regress/a5/out/green.json` |
| 2 | A1 机制级（churn/唤醒/投递） | `a1_probe.py --mode green` | m1=0.0/s；10048 unhandled=0；投递 21/21；ledger_but_not_live=0 | PASS | `regress/a1/out/green.json` |
| 3 | C1 机制级（定向 busy/adapter 语义） | `c1_probe.py green` | 5/5 语义（含 drift→KernelShapeError）；judge_errors=[] | PASS | `regress/c1/green.json` + `case_result.json` |
| 4 | C2 机制级（readmodel catch_up/热读/回压） | `c2_probe.py green` | catch_up p50 23.498ms、tx=1；热读 state 0.0168ms / messages 0.4045ms；judged=true | PASS | `regress/c2/green.json` |
| 5 | C2 router 读路径 | `c2_probe.py router` | 50 条 messages、roles=[user]、ledger_unchanged=true、judged=true | PASS | `regress/c2/router.json` |
| 6 | E12（lease reclaim） | `pytest test_r15_e12_lease_reclaim.py -q` | **8 passed** in 0.24s | PASS | `regress/e12/pytest_e12.txt` |
| 7 | E9（SSE 长连接，附加） | `pytest test_r15_e9_sse_longconn.py -q` | **1 passed** in 3.13s | PASS | `regress/e12/pytest_e9.txt` |
| 8 | A1 live（真核+真模型） | `live/a1reg_live.py --n 21 --idle-s 15` | 21/21 terminal；m1=**0.0/s**；m2 unhandled=0；state 200 21/21；TX4 14/14 21/21 | PASS | `live/round-a1reg/summary.json` |
| 9 | A5 live + 确定性冷启动 live | `live/a5fix_live.py` / `live/coldstart_live.py` | 见 `live/LIVE_RESULTS.md` | PASS | `live/live/**`、`live/coldstart-forced2/**` |

## 说明

- 机制探针的 drift 子项在 live 真实核不可自然产生（真实 `/state` 恒返回 object），live 侧标 UNDECIDABLE，不伪作；机制级 C1 已通过 mock 反事实验证 `KernelShapeError`。
- A5 机制探针使用快 fake shard，历史上会因 poller 抢先而侥幸避开冷启动死锁；本次修复的冷启动路径由 `p0_red`（RED）+ `p0_green`（GREEN/单飞）+ `live/coldstart-forced2`（真实核确定性冷启动）三处共同覆盖。
