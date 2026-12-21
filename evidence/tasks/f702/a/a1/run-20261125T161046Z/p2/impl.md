# A1 / G01 · P2 分析与修形（实现者视角）

> 依据：`p0/forensics.md` + `p1/red_first.json`（RED 4/4 反事实失败）。
> 写面：`session/http_api.py`、`session/router.py`（未改 `event_port.py` / `execution.py` / bridge / adapter / cherry / public）。

## 一、P1 失败复现（改前）

`p1/red_first.json`：m1=53.85 连接/s（legacy 连接路径）、m2_unhandled=1、m3=0/21、m4=21；`stream_closed_by_server=true`、`stream_garbage=true`。与 P0 F-3 同一机制：读面瞬态错误（含 10048）→ SSE 循环退出 → terminal 帧未写出。

## 二、修形（3 项，最小集）

| # | 文件:行 | 设计 |
|---|---|---|
| 1 | `http_api.py:187-232` | 新增 A1 运行时开关与判据：`_a1_fix_enabled()`（`EUREKA_SSE_A1_FIX`，默认 1）、`_is_transient_read_error()`（OSError 含 10048 / `EUREKA_SHARD_DOWN` / `EUREKA_NOT_READY` / status>=500）、轮询/空闲/活动窗/读错误预算均 env 可调 |
| 2 | `http_api.py:840-871` | `_serve_sse` 读面调用包内层 try：瞬态错误 → **有界重试**（预算 20，超预算仍旧抛出 = fail-closed），不让整个流退出（修「写帧丢失（c）」主因） |
| 3 | `http_api.py:875-906` | 共享 live 游标改为**整批 flush 成功后**推进（写/刷新失败不推进 → at-least-once，不跳过未送达行；修「游标失效（a）」放大器） |
| 4 | `http_api.py:910-936` | 50ms 固定忙轮询 → **自适应等待**：活动期 `fast_poll`(50ms) / 空闲 `idle_poll`(500ms)；控制面活动可即时唤醒（`wait_sse_activity`）。`EUREKA_SSE_A1_FIX=0` 或 `EUREKA_SSE_IDLE_POLL_MS=50` 恢复旧语义 |
| 5 | `http_api.py:256-295` | `ExecutionApp` 增加唤醒条件变量与 `notify/wait/activity_recent`；构造时若 service 提供 `set_activity_listener` 则接线（R15 桩服务无此接口 → 保持原 sleep 语义，旧测试不受影响） |
| 6 | `router.py:209-241` | `RouterService` 增加 `set_activity_listener/notify_event_activity/wait_for_event_activity/event_activity_recent` |
| 7 | `router.py:461,516,537,768,1065,1278` | 控制面活动通知点：`create_session` / `prompt` / `interrupt` / `terminate` / `adopt_session` / 终态封口（`_note_terminal_events`）→ 叫醒空闲 SSE 等待 |

## 三、不改的边界（避免误修）

- **不改 E9 的 `full/tail/after-seq/Last-Event-ID` 语义**：`full`(首连)/`tail`(live 游标续读) 是 R15 W1-E9 已闭合契约；跨消费者 tail 跳过属 E10-a 已登记边界（P0 F-6 复核一致），不在本叶改。
- **不把读错误永久吞掉**：读取错误超预算（默认 20 连续）仍抛出，保持 fail-closed；不新增「无限重试」。
- **不重启共享核/桥、不按名清场**：全程只用 127.0.0.1 临时端口。

## 四、回归自检（实现者侧）

- `pytest test_r15_e9_sse_longconn.py` → 1 passed（E9 契约不回归：full/tail/after-seq/Last-Event-ID/heartbeat/write-timeout 全绿）。
- `pytest test_http_backlog / test_healthz_counters / test_terminal_route` → 12 passed。
- `pytest test_cancel / test_run_revival / test_r15_run_contract / test_r15_authority_layers` → 19 passed / 1 failed；失败项 `test_truth_hot_contract_is_run_level` 断言 `truth_hot_contract@0.json version == 0.2.0`，实测 0.3.0；该文件 mtime=2026-11-26 00:06:06，**早于本叶首次改码（http_api.py 00:18:32）**，属他支线 E1 同步预置漂移，与本叶写面无关（本叶未写 contracts/**）。
