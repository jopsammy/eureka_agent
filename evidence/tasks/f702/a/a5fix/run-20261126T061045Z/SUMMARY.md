# F702 面-B A5 缺陷修复 · 叶闭合报告

> run：`test_reports/f702/a/a5fix/run-20261126T061045Z/`
> 角色：缺陷修复叶（T-router 唯一写权）
> 产品改动：**仅** `modules/模块i_EurekaProkaryon/session/router.py`（sha256 `B5028316…6494F` → `110C2C09…5249B9`）
> 未写：`public/**`、`execution.py`、`http_api.py`、EAS、bridge；未改 A5 判据。

## 1) 改前 RED 复证

`p0_red/`：同一最小复现脚本（零改动拷贝）在改前代码上：A 臂（coalesce=1 + 禁用 poller）**hung 3.006s / rounds=0**；C 臂（coalesce=0）立即返回；B 臂快 fake 5/5 不 hung。`defect_confirmed=true`。
（脚本退出码 1 是红色指示器的预期，不是执行失败。）

## 2) 修复方案与理由 + diff/行号

采用选项 **③**：抽 `_refresh_global_round_locked`（无锁体），冷启动在已持锁下调用它；`_refresh_global_round` 保留为「自持锁 + 调无锁体」的单飞入口（poller 路径不变）。

- 理由：显式锁边界优于 `RLock` 掩盖重入（否 ①）；保留冷启动二次检查带来的**单飞**，避免方案 ② 在首读并发时退化为串行重复刷新、产生冷启动 O(S) 上游突发（否 ②）。
- 位置：L1426 冷启动改调 locked 体；L1521 `_refresh_global_round`（自持锁入口）；L1530 `_refresh_global_round_locked`（不再取锁）。锁仍为 L253 `threading.Lock()`。
- 证据：`fix/IMPLEMENTATION.md`、`fix/diff_router.patch`、`fix/pre_sha256.txt`、`fix/post_sha256.txt`。
  复原文件 `pre_fix_reconstructed.py` 的 SHA256 与写前一致 → diff 精确可证。
- 不变量：合并刷新（A5 O(1)）保留；`fetch_events(session_id=...)` 单会话路径未动；readmodel 未动。

## 3) live S 档 N/N 表 + 上游驱动数（修复后真实核）

| S | accepted | 上游驱动线程 | round/s | 投递 | 断流 |
|---|---|---|---|---|---|
| 10 | 10 | router-global-poller ×1 | 16.0 | **10/10** | 0 |
| 20 | 20 | router-global-poller ×1 | 23.0 | **20/20** | 0 |
| 50 | 50 | router-global-poller ×1 | 20.0 | **50/50** | 0 |
| 100 | 100 | router-global-poller ×1 | 19.5 | **100/100** | 0 |

斜率 0.03889（阈 <=0.1）→ `A5 PASS`。另：**确定性冷启动 live**（装置级延后 poller 首轮）在非 poller 线程观测到冷启动轮 start+end，S=10 投递 **10/10**、0 断流。
详见 `live/LIVE_RESULTS.md`；数据 `live/live/a5.json`、`live/coldstart-forced2/coldstart_live.json`。

## 4) A1 回归

`live/round-a1reg/summary.json`：n=21 → **21/21 terminal 投递**；**m1=0.0/s**；m2 unhandled=0；`/state` 200 21/21、TX4 14/14 21/21。verdict `COMPLETE`。

## 5) A5 / C1 / C2 机制回归

| 项 | 结果 |
|---|---|
| A5 机制（O(1)） | PASS：斜率 **-0.0136**、inflight=1、各档投递 21/21、断流 0 |
| A1 机制 | PASS：m1=0.0/s、10048 unhandled=0、21/21、ledger_but_not_live=0 |
| C1 机制 | PASS：5/5 语义（含 drift→KernelShapeError） |
| C2 机制 green | PASS：catch_up p50 23.498ms / tx=1；热读 0.0168 / 0.4045ms |
| C2 router 读路径 | PASS：messages=50、roles=[user]、ledger 不变 |
| E12 lease reclaim | PASS：8 passed |
| E9 SSE 长连接（附加） | PASS：1 passed |

明细与路径：`regress/REGRESSION.md`。

## 6) 清理证据

- 自身 kernel/bridge 全部按 **PID 树**清理（`taskkill /PID /T /F`；bridge `--stop` 带 guard path，rc=0）；PID 事后复核全 gone。
- 端口：23456/23457/8796/8797 **FREE**；共享 8770/8779/23336 owner 未变（未启未停未曾重启）；4096 free；人类 Cherry 23333 free。
- 未按名清场；无遗留本 run 进程。
- offset 48 / 46 已在 `test_reports/instances/OFFSET_REGISTRY.md` 领用并释放登记。
- 详见 `cleanup/CLEANUP.md` + `cleanup/cleanup_final.json`。

## 7) 残余 / 披露

1. **主 live 的冷启动分支未在测量窗内执行**：首条全局 SSE 到达时 poller 已先完成首轮，修复后的二次检查正常跳过冷启动（观测中所有轮均为 poller 线程）。因此冷启动路径由独立确定性装置 `live/coldstart-forced2/` 覆盖（真实核 + 装置级 poller 首轮延后）；机制级由 `p0_red` / `p0_green` 覆盖。该披露不改变任何判据。
2. `live/live/kernel_obs.jsonl` 679 start / 678 end：唯一未配对项是清场 kill 时的最后一个在飞轮（末条即 start，中间无悬挂 start）。
3. C1 live `drift` 子项仍 UNDECIDABLE（真实核 `/state` 恒为 object，不可自然产生；未伪作），与本次修复无关。
4. 测试装置提示（非产品）：修复后冷启动轮在 `_refresh_global_round_locked` 内，任何仍只 patch `_refresh_global_round` 的旧观测装置会漏计冷启动轮；本 run 的 `kernel_instrumented.py` 已改为观测 locked 体（并兼容未修复形态）。
5. 证据目录内 `live/coldstart/`、`live/coldstart-forced/` 为装置迭代过程件（最终有效件 = `coldstart-forced2/`），已在 `live/LIVE_RESULTS.md` 说明。
