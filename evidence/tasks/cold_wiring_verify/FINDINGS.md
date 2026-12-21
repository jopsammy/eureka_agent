# 冷面生产接线 · 证据（2026-11-23）

> 叶任务：把 `cold/` 从「仅在测试里被调用」变成生产链路真的在跑，产品级鲁棒。
> 证据脚本：`verify_cold_wiring.py`；原始输出：`evidence_run.txt`。全部临时 DB，不碰真实实例。

## 1. 接线点与设计

- **接线点**：`session/server.py::_start_cold_plane`（`main()` 在 `serve_forever` 前拉起，
  `finally` 内先于 gateway 关闭）→ `cold/service.py::ColdPlaneService`。
- **运行模型**：单后台 daemon 线程；每轮 `publisher.publish_once()`（pending→published，
  有界 ≤500）+ `consumer.consume_once()`（published→cold.db，有界 ≤500，断点游标）。
- **不阻塞热路径的关键取舍**：publisher 用**独立 outbox 写连接**，不借用 `EventStore`
  的写连接 + RLock。实测对比（200 次 append，tight-loop）：
  - shared writer（借用 store 锁）：**+86.4%**（RLock 串行化每次 outbox UPDATE）；
  - dedicated writer（独立连接）：**+2.3%**（WAL + busy_timeout 原生并发）。
  最终采用 dedicated。
- **关闭闸门**：`EUREKA_COLD_CONSUMER=0` → 不构造任何冷面对象（outbox 全 pending、无 cold.db）。

## 2. 验证结果（`--phase all`，OVERALL PASS）

| 场景 | 判据 | 结果 |
|---|---|---|
| RED（未接线现状） | 不启动冷面，wait 1s，断言 outbox 全 published | **复现失败**：`published=0 pending=112`（缺陷复现） |
| GREEN-A ON | 112 events → pending=0、published=112、cold_event=112、cold_cursor=112==rowid | PASS |
| GREEN-B 重启幂等 | 停→加 16→重启：cold=56（不重复）；游标回 0 重放：`duplicates=56 ingested=0`，行数不变 | PASS |
| GREEN-C OFF | `EUREKA_COLD_CONSUMER=0`：pending=24、published=0、`cold_db_exists=False` | PASS |
| GREEN-D 经生产入口 | `session.server._start_cold_plane(...)`：32 events 排空、cursor=32 | PASS |
| BENCH 热路径（3 轮取中位） | OFF 1.731ms/append；ON 1.927ms/append；中位 **+11.3%**、绝对 **+0.196ms/append** | PASS |

## 3. 回归

```
python -m pytest modules/模块i_EurekaProkaryon/cold modules/模块i_EurekaProkaryon/event -q
90 passed in 8.06s
```

既有测试「追加后立即全 pending」的断言（`event/test_outbox.py`）**未改**——它验证的是
append 同事务语义（此刻无 consumer），与接线不冲突。仅改 `cold/test_cold.py` 的
「零依赖静态扫描」：旧断言禁止 `session/**` 全树 import cold，与新裁决（server.py 必须接线）
矛盾；改为 **aep/ 与 event/store.py 仍禁止**、session 仅 `server.py` 允许，并新增正断言
`test_cold_wired_into_server_entry`。已在报告中显式说明，非静默改契约。

## 4. 未闭合 / 风险

- 共享 `server.py` 在本任务期间被另一支线（F6 核日志框架）并发改动；本叶改动为追加式，
  两者共存（已复核全文）。跨支线共写面需主线程备案。
- tight-loop 极端负载下偶发 +38% 抖动（WAL checkpoint / 磁盘 fsync），中位 +11.3%、
  绝对 <0.2ms/append；真实 HTTP/模型路径下可忽略。
- 若外部 gateway（`EUREKA_GATEWAY_WRITE_URL` 且无本地 db 路径）→ 冷面 skip 并打日志
  （truth DB 未知，诚实边界）。
