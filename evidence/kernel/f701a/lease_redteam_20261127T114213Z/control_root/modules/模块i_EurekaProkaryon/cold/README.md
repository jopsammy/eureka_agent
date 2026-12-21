# cold/ · A0-COLD 真相冷面（FULL-BUILD · 组 B）

> **状态**：`IMPLEMENTED`（原 `N/A` 声明已按 append-only 保留历史，见
> [`../reconcile/COLD_NA_DECLARATION.md`](../reconcile/COLD_NA_DECLARATION.md)）。
> **可写面**：本目录。**不写** `event/` 的账本表、`session/`、`aep/`、`readmodel/`、`public/`、
> `_freeze/`、`.eureka/`、`current-note.md`。

## 一、文件

| 文件 | 内容 |
|---|---|
| `store.py` | `ColdStore`（`cold.db` append-only 副本 + `cold_cursor`）、`ColdQuery`（`mode=ro` + `query_only`）、`ColdReadPort`（读模型适配） |
| `consumer.py` | `ColdConsumer`（pull：读 heat `outbox` → cold，按 aggregate 分片、断点游标）、`OutboxReadSource`（只读源）、`ColdIngestSink`（push 模式 transport）、`shard_for()` |
| `replay.py` | `ColdReplayer`（从任意 `seq` 重放，幂等、不动游标）、`rebuild_readmodel_from_cold/hot`（读模型重建） |
| `service.py` | **生产接线** `ColdPlaneService`（核进程内后台线程：publish → consume；有界批 / 断点游标 / 退避 / 结构化日志 / **满阈值自动切库**） |
| `archive.py` | 归档命名 / 列表 / 配额分级（`quota_status`）、归档只读打开 `ColdArchive`（`.gz` 解压到临时文件 + `mode=ro`） |
| `rotate.py` | `rotate_cold_db` / `maybe_rotate_cold_db`（checkpoint → rename → gzip → 删原库与 sidecar → 新库 + `cold_cursor` 迁移）；env 阈值解析 |
| `test_cold.py` | pytest：全类型覆盖 / terminal 恰一次 / 重复投递幂等 / 分片并行 / 重放幂等 / 读模型逐字段一致 / 零执行路径依赖（静态 + 运行期）/ 只读与 append-only / 声明状态与历史保留 / **生产接线正断言** |
| `test_rotation.py` | pytest：切库（`cold-*.db.gz` + 新 `cold.db`）/ 游标迁移 / 归档只读 / 多次切库数据无损 / 配额只告警不删除 / 服务线程自动切库续写 |

## 二、性质（不可让渡）

1. **只读副本 / append-only**：`cold_event` 只 INSERT，无 `delete/update/purge` 入口；
   写守卫按 SQL 词法只放行 `cold_*` 表的 `INSERT`。`cold_cursor` 是投递元数据（允许 upsert）。
2. **只读校验**：`ColdQuery` / `OutboxReadSource` 以 `file:...?mode=ro` 打开并
   `PRAGMA query_only = ON`（`query_only()` 返回 `1` 是运行期证据）。
3. **异步旁路 / 热路径零依赖**：
   - 静态：`cold/**` 不被 `aep/**`（执行分片）与 `event/store.py`（append-only 账本）导入；
   - 运行期：全新解释器导入 `event.store` 后 `cold` 不在 `sys.modules`；
   - 行为：关闭冷面时同一写序列的 `seq / deduped / 事件数 / outbox 数` 完全一致；
   - **唯一接线点**：`session/server.py::_start_cold_plane`（与核同生命周期）。
4. **可并行**：`shard_for(aggregate_id) = crc32(aggregate_id) % shard_count`；每个 consumer
   只写自己分片的 aggregate（无跨分片逻辑写冲突；物理写由 WAL + `busy_timeout` 串行化）。
5. **可重放**：`ColdReplayer.replay_from_seq(k)` 按 `seq >= k` 重新 ingest；重复重放幂等
   （`duplicate`），不改游标、不删行。
6. **terminal 恰一次（终态幂等 / 首条为准）**：部分唯一索引 + 应用层检查。同一 aggregate 首条
   terminal 落库（append-only，不覆盖）；其后任何 terminal **不增行、不抛**：同终态（仅 epoch
   不同）→ 幂等 `duplicate`；不同终态（会话续跑后再次终结，如 completed→failed/interrupted）→
   `skipped_terminal_conflict`（消费者计数 + 服务 `terminal-conflict-skipped` 告警，不静默吞掉）。
   （F702：旧「第二条 terminal 抛 `COLD_TERMINAL_DUPLICATE`」会使消费者游标永久卡死成 error 环。）
7. **切库不破坏 append-only**：满阈值时是「整库移出 + gzip 压缩」，不是删行；`cold_event`
   仍无 delete/update 入口。

### 2.1 切库与归档（满阈值 → 压缩归档 → 新库续写）

```
<truth_db_dir>/
  cold.db                                # 活动库（切库后空库重建，继续写）
  archive/
    cold-YYYYMMDDTHHMMSS.db.gz           # 历史归档（gzip；同秒撞名追加 -1/-2…）
```

* `EUREKA_COLD_DB_MAX_BYTES`：活动库阈值（`cold.db` + `-wal` + `-shm` 字节和），缺省 **2 GiB**。
* `EUREKA_COLD_ARCHIVE_MAX_BYTES`：归档总配额（`archive/*.db.gz` 压缩后字节和），缺省 **20 GiB**；
  80% / 100% 各记一条 warn（`[cold] warn event=archive-quota ...`），**超限只告警不删除**
  （人类未授权删归档）。
* 切库发生在 `ColdPlaneService` 消费线程内（停批 → `wal_checkpoint(TRUNCATE)` → 关闭连接 →
  rename → gzip → 删未压缩库与 `-wal/-shm` → 新库重建 → `cold_cursor` 全量迁移），
  新库从旧库最后游标继续，续点不丢。
* 空库不切（阈值极小时不产生空归档）；rename 被外部读者占用时记录 `rotate-failed`
  并按 60s 退避重试，原库不改动。
* 历史归档只读打开（重放 / 对账）：

```python
from modules.模块i_EurekaProkaryon.cold.store import ColdStore

with ColdStore.open_archive(".../archive/cold-20261123T010203.db.gz") as arc:
    assert arc.query_only() == 1          # mode=ro + PRAGMA query_only
    n = arc.count_events()                # 行数与切库前一致
    rows = arc.list_events(aggregate_id)  # 逐会话读取
```

> 归档重放/对账与 `ColdReplayer` / `ColdConsumer` 的既有语义、返回值不变；归档库不是活动库，
> 不会被 `cold_cursor` 续点用到。

## 三、用法

### 3.1 生产接线（默认 ON，无需手动调用）

核进程（`session/server.py`）启动时自动拉起 `ColdPlaneService`：

```
EUREKA_COLD_CONSUMER        # 缺省 = ON；=0 关闭（回滚口：outbox 保持 pending、不建 cold.db）
```

落点：`<truth_db_dir>/cold.db`（与 truth DB 同目录，随实例/arm 隔离）。
日志：stdout 单行结构化 `[cold] event=start|round|error|stop key=value ...`。
热路径：后台线程 + 独立 outbox 写连接 + 有界批（500 行/轮）+ `busy_timeout`；
实测 tight-loop append 中位开销 ≈ +0.6%（+0.011ms/append）。

### 3.2 手动 / 嵌入式用法

```python
from modules.模块i_EurekaProkaryon.event.outbox import OutboxPublisher
from modules.模块i_EurekaProkaryon.cold.consumer import ColdConsumer, ColdIngestSink, OutboxReadSource
from modules.模块i_EurekaProkaryon.cold.store import ColdStore

# A. 事务性 outbox → 冷面（pull）
publisher = OutboxPublisher(store)              # 只推进 outbox 状态（或配置外部 transport）
publisher.publish_until_empty()
cold = ColdStore("cold.db")
ColdConsumer(cold, OutboxReadSource(store=store)).consume_all()

# B. 推送模式（publisher 直接投递到冷面）
publisher = OutboxPublisher(store, transport=ColdIngestSink(cold))

# C. 重放 + 读模型重建（逐字段对账用）
from modules.模块i_EurekaProkaryon.cold.replay import ColdReplayer, rebuild_readmodel_from_cold
ColdReplayer(cold, OutboxReadSource(store=store)).replay_from_seq(5)
rebuild_readmodel_from_cold(cold, "rm_cold.db")

# D. 生产旁路（自己管线程；默认 ON 时 server 已代管）
from modules.模块i_EurekaProkaryon.cold.service import ColdPlaneService
service = ColdPlaneService("path/to/truth_eureka.db").start()
...
service.stop()
```

三方对账见 [`../reconcile/reconcile.py`](../reconcile/reconcile.py)。

## 四、测试

```powershell
python -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\cold" -q
```

代码级时间墙：单用例 ≤30s、整轮 ≤180s；每用例独立临时目录，`finally` 关闭连接、停线程、删目录。
正式执行经 `test_reports/_harness/test_entry_adapter.py`（F40 唯一入口）运行。
