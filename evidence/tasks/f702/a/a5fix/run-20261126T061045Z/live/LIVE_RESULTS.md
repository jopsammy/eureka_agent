# A5 live 重跑结果（修复后）

> 装置：`live/a5fix_live.py` + `live/kernel_instrumented.py`（运行时只读观测，零产品改动）。
> 隔离栈：专用核 23456（instrumented launcher）+ 专用桥 8796；独立 truth DB；
> 真 provider `deepseek-flash`；offset 48（已领用/释放，见 `test_reports/instances/OFFSET_REGISTRY.md`）。
> 代码级时间墙：整轮 `WALL_S=285s`（threading.Timer → cleanup + `os._exit(97)`）。
> 结果文件：`live/live/a5.json` / `live/live/c1.json` / `live/live/summary.json`。

## 一、A5 S 档（全局 SSE 去扇出）

测量窗：每档 `MEASURE_WINDOW_S=2.0s`；M=21 会话；每档触发一次真实短 run 并等该 run terminal durable 后判定投递。

| S | accepted | 上游驱动线程 | 上游刷新 round/s | 投递 | 断流 |
|---|---|---|---|---|---|
| 10 | 10 | `router-global-poller`（仅 1 个） | 16.0 | **10/10** | 0 |
| 20 | 20 | `router-global-poller`（仅 1 个） | 23.0 | **20/20** | 0 |
| 50 | 50 | `router-global-poller`（仅 1 个） | 20.0 | **50/50** | 0 |
| 100 | 100 | `router-global-poller`（仅 1 个） | 19.5 | **100/100** | 0 |

判据：`driver_thread_count==1`（全档）、`delivery_rate==1.0`（全档）、`stream_breaks==0`（全档）、速率斜率 `<=0.1`。
实测斜率 **0.03889**（10→100），judge = `A5 PASS`。

## 二、确定性冷启动 live（专装置）

主 live 中首条全局 SSE 到达时后台 poller 常已先完成首轮（修复后的二次检查会正常跳过冷启动），因此另设 `live/coldstart_live.py`：
起真实核（不启桥）→ 经核建 21 会话 → 首次打开全局 `/api/event`（S=10）；并用装置级 `EUREKA_L2_POLLER_DELAY_MS=3000` 把 poller **首轮**延后，确定性制造「冷启动先赢」。

`live/coldstart-forced2/coldstart_live.json`：

| 判据 | 实测 |
|---|---|
| 冷启动轮 start/end（非 poller 线程） | **1 / 1**，线程 `Thread-41 (process_request_thread)` |
| pre-SSE 已有刷新轮（前置污染） | 0 |
| S=10 accepted / 投递 / 断流 | 10 / **10/10** / 0 |
| prompt 状态 / terminal durable | 202 / 是（`evt_07dfa2d0d05145a4b8f79543`） |

verdict = `PASS`。对照：缺陷存在时该路径只会出现 start 无 end 且投递 0/N（原 l2 run `test_reports/f702/livebackfill/l2/run-20261126T054829Z/` 已实证 0/10..0/100）。

> 说明：`live/coldstart/` 与 `live/coldstart-forced/` 为装置迭代过程产物（前者 OBS 跨 run 复用致前置污染 → BLOCKED；后者 poller 延后窗口未等足 → 投递 0 属装置等待不足）。最终有效件 = `live/coldstart-forced2/`。

## 三、C1 live（顺带回归，同一装置）

`live/live/c1.json`：query_count=1（单次定向读仅物化 1 帧）、响应 373B、HTTP keep-alive p50 **1.6136ms**（p95 2.7177ms）、语义 busy/idle/terminal/404 全通过（4/5；drift 真实核不可自然产生，标记 UNDECIDABLE 不伪作）。

## 四、观测完整性

`live/live/kernel_obs.jsonl`：`refresh_round_start=679 / end=678`，全部 start 均来自 `router-global-poller`；**唯一未配对项是清理 kill 时的最后一个在飞 round**（最后一条记录即 start，且所有中间 start 均有紧邻 end，无悬挂）。
