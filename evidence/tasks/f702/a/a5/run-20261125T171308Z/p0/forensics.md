# A5 / G04 · P0 现状取证（改前 = `EUREKA_ROUTER_GLOBAL_COALESCE=0`）

> run：`test_reports/f702/a/a5/run-20261125T171308Z/`
> 证据：`p0/forensics.json`（经唯一入口 `test_entry_adapter.py`，case `a5-forensics` PASS，wall 16.34s）。
> 装置：真实 `http_api._serve_sse` + 真实 `RouterService.fetch_events_multi` + 真实 `GatewayEventPort`（keep-alive）→ 进程内 fake shard（127.0.0.1:0）。M=21 会话固定；C4b 入口护栏关闭以隔离 A5 变量。

## 扇出证据（coalesce=0，旧逐连接拉取）

| S（全局 SSE 连接数） | 上游速率 calls/s | 最大并发上游调用（≈独立订阅驱动数） | 投递 |
|---|---|---|---|
| 10 | 2100.67 | **10** | 21/21 |
| 50 | 2219.84 | **49** | 21/21 |

**关键扇出信号 = 最大并发上游调用**：S=10→10、S=50→49，**随 S 线性增长**（每个 SSE 连接各自订阅上游 → O(S)）。
注：上游**请求速率**受 `HttpKeepAlivePool` 串行/排队影响被压制（10 档≈2200/s 已近池吞吐上限），故速率增长不显；扇出的真实承重指标是**并发驱动数**（=RED-A5-01 的 `upstream_subscription_count`）。
断流：本 idle 窗口 `stream_breaks=0`（1.49s 断连现象在纯机制探针未复现；诚实登记，live 大腿另测）。

结论：改前全局订阅随连接数 S 线性扇出（上游驱动数 O(S)），符合 RED-A5-01「upstream_subscription_count=50（未去扇出）」。
