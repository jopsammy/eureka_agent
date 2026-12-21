# R-5 · A5 观测脚本适配（cold-start `_refresh_global_round_locked` 不再漏计）

> 问题：A5 修复后刷新体抽出为 `_refresh_global_round_locked`（无锁体），冷启动在已持锁下**直接**
> 调它；旧观测装置只 patch `_refresh_global_round`（自持锁入口）→ **冷启动轮漏计**。

## 适配（两处观测脚本，内容一致）

更新文件（sha256 before → after）：
- `test_reports/f702/a/a5fix/run-20261126T061045Z/live/kernel_instrumented.py`
  - before `B08C0C39…F65C3` → after `11ED0E82…6419`
- `test_reports/f702/livebackfill/l2/run-20261126T054829Z/kernel_instrumented.py`
  - before `30566D53…433D` → after `11ED0E82…6419`

新增 `install(router_mod)`：
- **同时**观测 `_refresh_global_round`（入口，`refresh_entry_*`，additive）与
  `_refresh_global_round_locked`（无锁体）。
- **规范事件** `refresh_round_start/end` 打在**最深可用刷新体**（有 locked 打 locked，否则打 entry）
  → 每次真实刷新（poller 入口轮 + 冷启动 direct 轮）**恰计一次**；既有消费者（只认
  `refresh_round_start/end`）语义不变且现包含冷启动轮。
- 事件带 `fn` / `body` / `cold_start`（`cold_start = 线程名 != router-global-poller`）标记，可区分。
- 只读：仅记录 + 调用原实现，零行为改动；`EUREKA_L2_OBS` 未设则完全静默。

## 新旧脚本计数差异（同一合成场景：K=7 poller 入口轮 + M=3 冷启动 direct 轮）

直接 import **被更新的脚本** 的 `install()` 施加到同一 fake `RouterService`，对照旧装置（只 patch entry）：
见 `r5_obs_diff.json`：

| 装置 | `refresh_round_start` | 冷启动计数 | 结论 |
|---|---|---|---|
| 旧（entry-only，pre-R5） | **7** | — | **漏计 3 个冷启动轮** |
| 新（install: entry+locked） | **10** | **3**（`cold_start=true`） | 无漏计（7 poller + 3 cold） |
| 新 `refresh_entry_start` | **7** | — | 入口轮可区分 |

`r5_obs_diff.json.verdict = PASS`（old==7 且漏计；new==10==7+3；cold==3；entry==7）。

## 复算命令
```
python test_reports/f702/residual/laneD/run-20261126T094441Z/r5/r5_obs_diff.py
```
（脚本 `A5FIX_SCRIPT` 指向已更新脚本；`install_shape.canonical_body="locked"`。）
