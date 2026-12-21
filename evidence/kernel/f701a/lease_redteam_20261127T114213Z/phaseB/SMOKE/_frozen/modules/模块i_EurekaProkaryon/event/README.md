# event/ · A0-HOT 真相热面（append-only 事件账本）

> **唯一依据**：`contracts/truth_hot_contract@0.md` / `@0.json`（§二 信封 / §三 DDL / §四 append /
> §五 去重 / §六 写入通道 / §七 终态 / §八 无硬删 / §十 测试）。
> **可写面**：本目录。**不写** `session/`、`aep/`、`readmodel/`、`reconcile/`、`compat/`、
> `contracts/`、`public/`、`opencode/`、`.eureka/`。

## 一、文件

| 文件 | 内容 |
|---|---|
| `store.py` | `EventStore`（append / list / replay / terminal / 启动守卫）+ 契约错误码 |
| `ddl.sql` | `event` / `event_sequence` + 索引（含终态部分唯一索引）；附 `aep_lease` 只读镜像 |
| `lease.py` | `LeaseStore`：`aep_lease` 权威（同库同连接；`fencing_token` 单调；drain 语义） |
| `gateway.py` | `WriteGateway`：`/internal/*` 写通道网关（`127.0.0.1` 临时端口 + token 鉴权） |
| `port.py` | 下游稳定写通道：`EventWritePort` 协议 + `LocalEventStorePort` / `HttpEventWritePort` + `open_write_channel_port()` |
| `outbox.py` | **事务性 outbox**（FULL-BUILD 组 B）：DDL / 同事务插行 / `OutboxPublisher`（至少一次、幂等标记、按 seq 顺序、断点续发、有界重试） |
| `test_event.py` | pytest：账本正例 + 五个反例 + 重放确定性 + 启动守卫 + 静态扫描 |
| `test_gateway.py` | pytest：网关冻结点（append / terminal / lease / query / counters / healthz / 401） |
| `test_outbox.py` | pytest：同事务（含回滚反证）/ 顺序 / 崩溃续发 / 重复投递幂等 / 有界重试 / 失败不阻塞写路径 |
| `__init__.py` | 导出面 |

## 二、表 DDL（关键约束）

```sql
CREATE TABLE IF NOT EXISTS event_sequence (
  aggregate_id   TEXT PRIMARY KEY,
  seq            INTEGER NOT NULL CHECK (seq >= 0),
  fencing_token  INTEGER NOT NULL DEFAULT 1 CHECK (fencing_token >= 1),
  schema_version INTEGER NOT NULL DEFAULT 1 CHECK (schema_version >= 1),
  updated_at_ms  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS event (
  event_id       TEXT PRIMARY KEY,          -- 主键 = event_id（§二）
  aggregate_id   TEXT NOT NULL,
  seq            INTEGER NOT NULL CHECK (seq >= 0),
  type           TEXT NOT NULL,
  data           TEXT NOT NULL,             -- JSON object（规范化为字符串，键序固定）
  durable        INTEGER NOT NULL CHECK (durable IN (0,1)),
  causation_id   TEXT,
  correlation_id TEXT,
  fencing_token  INTEGER NOT NULL CHECK (fencing_token >= 1),
  schema_version INTEGER NOT NULL CHECK (schema_version >= 1),
  appended_at_ms INTEGER NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS event_aggregate_seq_uidx ON event(aggregate_id, seq);
CREATE INDEX IF NOT EXISTS event_aggregate_type_seq_idx ON event(aggregate_id, type, seq);
CREATE INDEX IF NOT EXISTS event_correlation_idx ON event(correlation_id);
CREATE INDEX IF NOT EXISTS event_appended_idx ON event(appended_at_ms);

-- 终态恰好一次（数据库强制，不靠应用层）
CREATE UNIQUE INDEX IF NOT EXISTS event_session_terminal_once
  ON event(aggregate_id) WHERE type = 'session.terminal';
```

- **主键** = `event.event_id`；**唯一索引** = `(aggregate_id, seq)` + `event(aggregate_id) WHERE type='session.terminal'`。
- **启动守卫**：缺 `event` 表或任一必需唯一索引 → `EUREKA_NOT_READY`（拒绝启动，T-HOT-10）。
- **`aep_lease`**：DDL 权威 = `execution_contract@0 §4.1`；本轮起**写者 = 本包 `lease.py`**
  （A0-EXEC 经 `/internal/lease/*` 或 `LeaseStore` 调用）。`ddl.sql` 末尾是同文幂等镜像
  （防 gateway 初始化顺序硬失败）；**aep 侧 DDL 若变更，本镜像与 `lease.py` 须同步**（未决项）。

## 三、信封字段（§二，字段即列名）

`event_id`（`^evt_[a-z0-9]{20,32}$`，主键）· `aggregate_id`（`^ses_[a-z0-9]{20,32}$`）· `seq` ·
`type`（点分小写）· `data`（JSON object）· `durable`（落库恒 `true`）· `causation_id` ·
`correlation_id` · `fencing_token`（`>=1`）· `schema_version`（`>=1`）· `appended_at_ms`。

`append()` 接受**省略** `seq` / `appended_at_ms`（由写者补，§六）；`durable`/`schema_version`/
`causation_id`/`correlation_id` 省略时取 `True`/`1`/`None`/`None`，显式给出则逐项校验。
`seq` 省略 = 自动取 `latest+1`；显式给出且 `!= latest+1` → `EUREKA_SEQ_GAP`。

## 四、错误码（与契约 `rejection_codes` 一致）

| 码 | 触发 | 落账 |
|---|---|---|
| `EUREKA_BAD_REQUEST` | 信封非法 / 未知字段 / `causation_id` 指向不存在事件 | 否 |
| `EUREKA_FENCING_STALE` | 无 lease 行 / `state != active` / token 不匹配 | 否（**显式失败，不静默**） |
| `EUREKA_EVENT_ID_CONFLICT` | 同 `event_id` 异载荷（`details.conflict_fields`） | 否 |
| `EUREKA_SESSION_TERMINAL` | 已终态后的任何 append / 第二条 `session.terminal` | 否 |
| `EUREKA_SEQ_GAP` | 显式 `seq` 与 per-aggregate 下一序号不符 | 否 |
| `EUREKA_LEASE_HELD` | lease 被他人持有（`active` 未过期 / `draining`） | 否 |
| `EUREKA_NOT_READY` | 启动守卫：缺表 / 缺唯一索引；写通道不可达 | — |
| `EUREKA_WRITE_TOKEN_INVALID` | 写通道鉴权失败（网关层 401） | 否 |

异载荷去重比较字段：`aggregate_id, type, data, durable, fencing_token, schema_version`（+ 显式 `seq`）。
同 id 同载荷 → `deduped=True`，不增行、不改 `seq`、不重复推送（SSE 通知不在本包，见「下游」）。

## 五、append-only

- 对 `event` 只有 `INSERT` / `SELECT`；**无** `remove()/delete()/purge()/update()/drop()` 入口
  （`FORBIDDEN_API_NAMES`，测试断言访问即 `AttributeError`）。
- 源码静态扫描（`test_static_scan_no_delete_or_update_on_event`）保证无
  `DELETE FROM event` / `UPDATE event` / `DROP TABLE event`。
- 允许的维护：整库文件级冷备份、`VACUUM`；治理授权删除**未实现**（本包不提供）。

## 六、写通道（`port.py` + `gateway.py`）

### 6.1 端点（本轮冻结，逐字）

| 方法 | 路径 | 成功 | 成功体 | 错误 |
|---|---|---|---|---|
| POST | `/internal/event/append` | 200 | `{event_id,aggregate_id,seq,appended_at_ms,deduped}` | 400 / 401 / 409（`EUREKA_EVENT_ID_CONFLICT` / `EUREKA_FENCING_STALE` / `EUREKA_SEQ_GAP` / `EUREKA_SESSION_TERMINAL`） |
| POST | `/internal/event/terminal` | 200 | 同上 | 400 / 401 / 409（`EUREKA_SESSION_TERMINAL` / `EUREKA_FENCING_STALE`） |
| POST | `/internal/lease/acquire` | 200 | `{fencing_token,state,expires_at_ms}` | 400 / 401 / 409 `EUREKA_LEASE_HELD` |
| POST | `/internal/lease/renew` | 200 | 同上（token 已 +1） | 400 / 401 / 409 `EUREKA_FENCING_STALE` |
| POST | `/internal/lease/release` | 200 | `{fencing_token,state:"released",expires_at_ms}` | 400 / 401 / 409 `EUREKA_FENCING_STALE` |
| GET | `/internal/lease/get?session_id=` | 200 | `{lease:{...}\|null}` | 400 / 401 |
| GET | `/internal/lease/list` | 200 | `{leases:[...]}` | 401 |
| GET | `/internal/event/query?aggregate_id=&after_seq=&limit=` | 200 | `{events:[...],next_seq}` | 400 / 401 |
| GET | `/internal/counters` | 200 | `{events_appended_total,queue_depth,queue_depth_max,rejected_total,terminal_total}` | 401 |
| GET | `/internal/healthz` | 200 | `{ok:true,db:"ok",counters:{...}}` | 401 / 503 `EUREKA_NOT_READY` |

- 鉴权头 `x-prokaryon-write-token`；缺失/不匹配 → `401 {"code":"EUREKA_WRITE_TOKEN_INVALID"}`。
  **token 无值 = 拒绝启动**（fail-closed）；token 不落日志。
- `append` 请求体为 `{"envelope":{...}}`；`event_id` / `seq` 可省略（`event_id` 由网关生成）。
- `terminal` 请求体为 `{aggregate_id, fencing_token, data}`，`data.reason ∈ {interrupted,completed,failed}`；
  `session_id` / `terminal_seq` / `fencing_token` 由写入器补齐。
- 错误体统一 `{code, message, details}`；`rejected_total` 统计所有 4xx/5xx 响应。

### 6.2 启动方式（gateway 进程内）

```python
from 模块i_EurekaProkaryon.event.gateway import WriteGateway

gw = WriteGateway("D:/tmp/prokaryon.db", token=os.environ["EUREKA_PROKARYON_WRITE_TOKEN"]).start()
print(gw.write_url)          # http://127.0.0.1:<临时端口>
...
gw.stop()                    # shutdown + server_close + 关闭唯一写连接
```

- 绑定 `127.0.0.1`（默认 `port=0` = 临时端口）；`token` 缺省读 env `EUREKA_PROKARYON_WRITE_TOKEN`。
- 下游分片侧：`open_write_channel_port()` 读 env `EUREKA_GATEWAY_WRITE_URL` + `EUREKA_PROKARYON_WRITE_TOKEN`；
  缺任一 → `RuntimeError`（不静默降级）。
- `WriteGateway(store=EventStore(...))` 可注入既有 store（不接管其生命周期）。

### 6.3 协议与适配器

```python
class EventWritePort(Protocol):
    def append(self, envelope: Mapping[str, Any]) -> AppendResult: ...
    def acquire_lease(self, session_id: str, executor_id: str, shard_id: str,
                      fencing_token: Optional[int] = None) -> LeaseResult: ...
    def renew_lease(self, session_id: str, executor_id: str, shard_id: str,
                    fencing_token: int) -> LeaseResult: ...
    def release_lease(self, session_id: str, executor_id: str, shard_id: str,
                      fencing_token: int) -> LeaseResult: ...

AppendResult = {event_id, aggregate_id, seq, appended_at_ms, deduped}
LeaseResult  = {fencing_token, state, expires_at_ms}
```

- `LocalEventStorePort`：append/terminal 直连 `EventStore`；lease 三方法真实现于 `LeaseStore`（同库同连接）。
- `HttpEventWritePort`：`urllib` 调 gateway；远端 `{code,message,details}` 转 `EventStoreError`；网络失败 →
  `EUREKA_NOT_READY`（**不本地缓存后补写**）。
- 两者的 `acquire_lease(fencing_token=...)` 传非 None 一律 `EUREKA_BAD_REQUEST`（token 由 lease owner 分配）。

## 七、单写者与连接归属（§一）

- **唯一写连接 = gateway 进程内的 `EventStore`**（`sqlite3` 单连接 + `threading.RLock` + `BEGIN IMMEDIATE`）。
- `LeaseStore` **不另开连接**：经 `EventStore._same_writer()` 借用同一连接与同一把锁 ⇒
  `event` / `event_sequence` / `aep_lease` 三表的所有写都排在同一条串行化路径上。
- `ThreadingHTTPServer` 只提供并发**接入**；每个写请求在锁内串行执行。
- WAL + `busy_timeout=5000`、`foreign_keys=ON`；**不声称**支持多进程并发写（分片不持有 DB 写句柄）。
- AEP 分片若自行打开 DB 写句柄即违反 §一（启动自检属 `aep/` / `session/` 职责，本包不代做）。

### 7.1 fencing 单调（实现点）

- `acquire`：无行 → token=1；有行（released / 过期）→ `fencing_token + 1`；同 holder 重复 acquire = 续租 → `+1`
  （`lease.py:97`、`lease.py:111`）。
- `renew`：校验 `token == 库内值` 且 `state=='active'` 且未过期后写 `fencing_token + 1`（`lease.py:137`）；
  旧 token → `EUREKA_FENCING_STALE`（`lease.py:260`）。
- `release`：token 不匹配 → `EUREKA_FENCING_STALE`；重复 release（同 token）幂等；`draining` 可 release。
- `drain`：`active → draining`，token 不变；`draining` 期间 append 被 `store._assert_lease_active`
  （`store.py:689`，要求 `state == 'active'`）以 `EUREKA_FENCING_STALE` 拒绝。

### 7.2 counters 真实来源

| 字段 | 来源 |
|---|---|
| `events_appended_total` | `SELECT COUNT(*) FROM event`（DB 真相，随 append 增长） |
| `terminal_total` | `SELECT COUNT(*) FROM event WHERE type='session.terminal'` |
| `queue_depth` | 网关内部在途请求计数（进入处理 +1 / `finally` -1） |
| `queue_depth_max` | 上述计数的高水位 |
| `rejected_total` | 网关内部：每个 status ≥ 400 的响应 +1 |

## 七点五、事务性 outbox（FULL-BUILD · 组 B）

- **DDL 单一来源** = `outbox.py::OUTBOX_DDL`（`EventStore(init_schema=True)` 在 `ddl.sql` 之后
  以 `CREATE ... IF NOT EXISTS` 幂等执行；`ddl.sql` 本身不含 outbox DDL，避免双份漂移）。
- **表**：`outbox(outbox_id PK, event_id, aggregate_id, seq, type, payload, created_at_ms,
  status ∈ {pending,published,failed}, attempts, published_at_ms)` + `UNIQUE(event_id)` +
  `UNIQUE(aggregate_id, seq)` + `status` 索引。`payload` = 完整 durable 信封的规范化 JSON。
- **同事务**：`append` / `terminal` 的 `BEGIN IMMEDIATE` 事务内插入 outbox；outbox 写失败 →
  整笔回滚（`test_outbox.py::test_outbox_insert_failure_rolls_back_event` 反证）。
  `event_id` 幂等去重路径不重复写 outbox。
- **发布器** `OutboxPublisher`：`rowid` 升序 = 提交序 = per-aggregate `seq` 升序；
  投递（锁外）与 `status='published'` 标记（CAS UPDATE，锁内）分两步 → 至少一次；
  崩溃在两步之间 → 行仍 `pending` → 重启续发；`attempts >= max_attempts` → `failed`（死信），
  指数退避；失败不进入 append 事务，不阻塞写路径。
- **读取面**：`EventStore.list_outbox / outbox_count / outbox_latest_rowid / get_outbox`（只读）。
- **契约状态**：`contracts/truth_hot_contract@0.md §九` 仍写 `outbox = 否`（A0 原文，未改）；
  FULL 实现已落地，契约同步属 s0601 流程（见交付报告「未闭合」）。

## 八、如何跑测试

```powershell
python -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\event" -q
```

- 每个用例独立 `tempfile.mkdtemp` DB，`finally` 关闭 + 删目录。
- 网关用例：`127.0.0.1` + `port=0` 随机端口；`finally` `gateway.stop()`（`shutdown` + `server_close` + 关库）。
- 代码级时间墙：单用例 ≤30s（watchdog 向测试线程注入 `WallTimeout`）、整轮 ≤120s、
  30s 无进展 = 失败退出。
- `test_event.py` 的 lease 夹具直接写 `aep_lease`；`test_gateway.py` 一律走真实端点（含 acquire）。

## 九、下游（不在本包，避免越界）

- SSE 推送（事务提交后通知，§四 step 10）→ `session/`（`GET /api/event`，`execution_contract@0 §2.5`）。
- AEP 控制器 / 放置 / drain-handoff 编排 → `aep/`（lease **存储**已在本包；调用方经端口或网关）。
- 读模型投影 → `readmodel/`（只读派生、可重建、非权威）。
