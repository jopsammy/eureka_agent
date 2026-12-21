# A5 / G04 · P2 实现（`session/router.py`）

> 写面仅 `modules/模块i_EurekaProkaryon/session/router.py`（T-router）。未改 `http_api.py` 的游标语义（C4b 仅加入口护栏）、`config.py`、`execution.py`、`u0_http_bridge.py`、`public/**`。

## 机制

「共享单一定时刷新器（O(1) 上游）+ 有界共享缓冲 + 下游按会话独立游标分流」。

- **上游 O(1)**：唯一后台线程 `router-global-poller` 按节拍对**全部会话**增量拉取（`_refresh_global_round`），写入有界共享缓冲（`_global_buffer`，每会话 ≤`EUREKA_ROUTER_GLOBAL_BUFFER_MAX`(2048) 行）；上游拉取速率 ∝ M/节拍，**不随连接数 S 增长**。
- **下游分流**：各 SSE 连接调用 `fetch_events_multi` 时按**自身 `cursors`** 从共享缓冲过滤（不改 P11 每会话独立游标语义），按 `(appended_at_ms, aggregate_id, seq)` 排序、只推进**确实投递**的游标。
- **laggard 回填**：连接游标落后于缓冲下界（历史被有界回收 / 显式重放）→ 对该会话**单次**直接回填（非稳态）。
- **冷启动**：`_global_refresh_rounds==0` 时首个跨聚合读在单飞锁内同步刷一轮，避免首批空等节拍。
- **唤醒纪律（关键修复）**：`_global_touch` **仅在刷新器处于空闲长眠时唤醒一次**；活跃节拍运行时不逐读唤醒——否则刷新频率被读者轮询频率（∝S）带高，重新引入 O(S)（实证见本轮 P2 迭代：初版每读唤醒导致速率 slope 12.66，修正后 −0.004）。
- **自停**：无活跃读者超 `EUREKA_ROUTER_GLOBAL_IDLE_EXIT_MS`(5s) → 线程自停（下次 `_global_touch` 惰性重启）；`shutdown()` 先停刷新器再关 port/池。

## 改动清单（行号为改后文件）

| 行 | 内容 |
|---|---|
| 94-111 | `_router_env_int/_float/_bool`（A5 参数 env 解析） |
| 234-262 | `__init__` 追加 A5 状态（coalesce 开关/节拍/缓冲/锁/cursor/floor/唤醒事件） |
| 1225-1243 | `fetch_events_multi` 改为分发器：`coalesce` 关 → `_fetch_events_multi_direct`（旧语义逐字节），开 → `_fetch_events_multi_coalesced` |
| 1245-1274 | `_fetch_events_multi_direct`（旧实现原样保留，回退/反事实） |
| 1276-1329 | `_fetch_events_multi_coalesced`（共享缓冲分流 + laggard 回填 + 去重排序 + 游标推进 + `_note_terminal_events`） |
| 1331-1342 | `_global_touch`（保活 + 仅空闲长眠唤醒一次） |
| 1344-1354 | `_ensure_global_poller` |
| 1356-1381 | `_global_poll_loop`（单刷新驱动，活动/空闲节拍，自停） |
| 1383-1394 | `_refresh_global_round`（增量拉取全部会话 → `_append_global`） |
| 1396-1415 | `_append_global`（去重/排序/有界/fllor/cursor） |
| 1417-1429 | `global_subscription_stats`（观测面） |
| 1671-1681 | `shutdown` 先停刷新器（join ≤2s） |

## 行为不变子集

- 单会话路径 `fetch_events(session_id=...)` **完全未改**。
- `EUREKA_ROUTER_GLOBAL_COALESCE=0` → 旧 `_fetch_events_multi_direct`（逐字节旧语义，回退/反事实）。
- `_note_terminal_events` 仍在投递行上调用（终结记账不变）。
