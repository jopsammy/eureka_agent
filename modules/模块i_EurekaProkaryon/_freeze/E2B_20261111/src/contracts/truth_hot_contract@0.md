# truth_hot_contract@0 · 真相热面契约（A0-HOT 唯一依据）

> **身份**：F701 · A0-ARCH 产出；机器可读正本 = `truth_hot_contract@0.json`（DDL / 信封 / 拒绝码 / 契约测试全部可机读）。
> **范围**：事件信封、append-only 协议、去重、fencing、终态事实、SQLite DDL、写入通道。
> **不做**：对账/闭合/审计（冷面）、治理裁决、读模型（`readmodel/`）。
> **蓝本**：opencode `event.ts` / `event/sql.ts`（**只读**，零改动）。

## 一、单写者模型（先定这个，否则 AEP 与 append-only 冲突）

- **单一逻辑写者 = gateway 进程**持有的唯一 SQLite 写连接（WAL，`busy_timeout=5000`）。
- **AEP 执行分片不打开 DB 文件**：分片的所有追加与 lease 操作经 gateway 的内部写入通道（§六）。
- 物理层因此始终一个写者；多读并发不受影响。
- 分片启动自检：进程内不存在 `sqlite3.connect(..db)` 写句柄；存在即拒绝启动。

> 这条是「真相单写 + 执行面可扩缩」能同时成立的前提（spec I-5 / J12）。

## 二、事件信封（字段即列名，禁止改名）

| 字段 | 类型 | 约束 | 相对 opencode |
|---|---|---|---|
| `event_id` | string | `^evt_[a-z0-9]{20,32}$`；**PRIMARY KEY** | canonical（opencode 叫 `id`） |
| `aggregate_id` | string | 非空；A0 = `session_id`，`^ses_[a-z0-9]{20,32}$` | 已有 |
| `seq` | integer | per-aggregate 从 0 起 +1；`UNIQUE(aggregate_id, seq)` | 已有 |
| `type` | string | 非空；点分小写；版本后缀 `<type>.<v>` | 已有 |
| `data` | object | JSON object（DB 存 TEXT） | 已有 |
| `durable` | boolean | 落库行恒 `true`；SSE 可携带 `false` 的易失帧（不落库） | **新增** |
| `causation_id` | string\|null | 必须是已存在 `event_id` 或 `null`；不得指向未来/自身 | **新增** |
| `correlation_id` | string\|null | 同一因果链共享；可跨 aggregate；禁止空串 | **新增** |
| `fencing_token` | integer | `>= 1`；必须等于 `aep_lease.fencing_token` 且 lease 为 `active` | **新增**（替代 `owner_id` 隐式 fencing） |
| `schema_version` | integer | `>= 1`；当前 `1` | **新增** |
| `appended_at_ms` | integer | 落账 epoch ms；同 aggregate 严格递增 | **新增** |

**顺序**：同 aggregate 的权威顺序 = `seq`；跨 aggregate 无全局顺序（只按 `appended_at_ms` 近似）。
**SSE 帧**必须携带以上全部字段（`execution_contract@0 §2.5`）。

## 三、DDL（与 `aep_lease` 同库）

```sql
CREATE TABLE IF NOT EXISTS event_sequence (
  aggregate_id   TEXT PRIMARY KEY,
  seq            INTEGER NOT NULL CHECK (seq >= 0),
  fencing_token  INTEGER NOT NULL DEFAULT 1 CHECK (fencing_token >= 1),
  schema_version INTEGER NOT NULL DEFAULT 1 CHECK (schema_version >= 1),
  updated_at_ms  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS event (
  event_id       TEXT PRIMARY KEY,
  aggregate_id   TEXT NOT NULL,
  seq            INTEGER NOT NULL CHECK (seq >= 0),
  type           TEXT NOT NULL,
  data           TEXT NOT NULL,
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

-- 终态恰好一次：同一 aggregate 只允许一条 session.terminal
CREATE UNIQUE INDEX IF NOT EXISTS event_session_terminal_once
  ON event(aggregate_id) WHERE type = 'session.terminal';
```

> **「恰好一次」由数据库强制**，不靠应用层判断；第二条同 aggregate terminal 触发 `IntegrityError` → `409 EUREKA_SESSION_TERMINAL`。

## 四、append 协议（逐步可机判）

```
1. 校验信封全部约束；失败 → 400 EUREKA_BAD_REQUEST
2. BEGIN IMMEDIATE
3. 读 aep_lease(session_id)：
   无行 / state != 'active' / fencing_token != 入参
     → ROLLBACK, 409 EUREKA_FENCING_STALE        # 显式失败，禁止静默 return
4. latest = event_sequence.seq（无行 = -1）
5. event_id 已存在？
   完全相同 → ROLLBACK, 200 幂等（返回既有 seq，不重复推送）
   任一不同 → ROLLBACK, 409 EUREKA_EVENT_ID_CONFLICT
6. aggregate 已有 session.terminal？
   是（且本次不是首次 terminal）→ ROLLBACK, 409 EUREKA_SESSION_TERMINAL
7. new_seq = latest + 1；若入参携带期望 seq 且不等 → ROLLBACK, 409 EUREKA_SEQ_GAP
8. INSERT event(...); UPSERT event_sequence(seq = new_seq, ...)
9. COMMIT
10. 事务提交后通知 SSE 订阅者（禁止事务内通知）
```

**禁止**：跨事务批量插入破坏 `seq` 连续性；事务内做网络/文件 IO；写入冲突自动重试到"成功"（必须把冲突上抛）。

## 五、去重与拒绝语义

| 情形 | 结果 |
|---|---|
| 同 `event_id` + 同载荷 | `200` 幂等：不增行、不改 seq、不重复推送 |
| 同 `event_id` + 异载荷 | `409 EUREKA_EVENT_ID_CONFLICT`（details 列出冲突字段） |
| 同 aggregate 同 seq 不同 id | `409 EUREKA_SEQ_GAP`（唯一索引兜底，**不得覆盖**） |
| 过期 `fencing_token` | `409 EUREKA_FENCING_STALE`，不落账 |
| 终态后任何写入 | `409 EUREKA_SESSION_TERMINAL`，不落账 |
| 终态事实第二条 | `409 EUREKA_SESSION_TERMINAL`，总行数保持 1 |

**重放**：按 `(aggregate_id, seq)` 升序；同一事件集重放两次结果逐字节一致（AEP-5 依赖）。

## 六、写入通道（gateway 内部，非产品面）

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/internal/event/append` | 信封追加；`x-prokaryon-write-token` 鉴权；返回 `{event_id, aggregate_id, seq, appended_at_ms, deduped}` |
| POST | `/internal/lease/acquire` | 取 lease，返回 `{fencing_token, state, expires_at_ms}`；冲突 409 |
| POST | `/internal/lease/renew` | 续租；token 不匹配 → 409 |
| POST | `/internal/lease/release` | 释放；token 不匹配 → 409 |

- 仅监听 `127.0.0.1` 临时端口；token 不落日志。
- 写通道失败 → 分片必须返回 5xx/409，**不得本地缓存后静默补写**（否则 seq 分叉）。

## 七、终态事实 `session.terminal`

```json
{"session_id":"ses_x","reason":"interrupted|completed|failed","terminal_seq":42,
 "fencing_token":7,"interrupt_id":"int_y|null","final_message_id":"msg_z|null","failed_shard_id":null}
```

- **producer = 生命周期写入器 `event/terminal.py`（唯一）**；执行分片无权写此 type（I-5 / 红线 9）。
- 由触发路径调用：interrupt 受理 / turn 完成且 inbox 空 / 致命错误 / shard 死亡恢复。
- 落账后：该 aggregate 的任何 append → `409 EUREKA_SESSION_TERMINAL`。

## 八、append-only 与「无硬删」

- **禁止**对 `event` / `event_sequence` 执行 `DELETE` / `UPDATE` / `DROP` / 删列。
- **不提供** `remove()/delete()/purge()` 等任何删除入口（对照 opencode `remove()` 公开且被调用，`event.ts:514-523`）。
- 允许的维护：整库文件级冷备份、`VACUUM`、删重建 `rm_*`（读模型，不在本表）。
- **启动守卫**：缺 `event_aggregate_seq_uidx` 或 `event_session_terminal_once` → 拒绝启动（`EUREKA_NOT_READY`）。
- **测试守卫**：契约测试静态扫描源码无对 `event` 表的 `DELETE/UPDATE`，并断言公开 API 无删除入口。

## 九、ack / outbox（显式登记，避免默认继承）

| 项 | A0 采用 | 理由 | 何时重开 |
|---|---|---|---|
| `ack` | **否** | 单写者 + 拉取式 SSE；消费确认以 `Last-Event-ID` 游标表达 | 跨进程多写者（FULL / F28） |
| `outbox` | **否** | 无跨进程发布需求；出站投递失败不影响落账 | FULL-WIRE 引入外部消费者时 |
| `causation_id` / `correlation_id` | **是（落库）** | 跨原核追踪载；A0 不强制填写，但填了必须自洽 | — |

## 十、契约测试（A0-HOT 必须全绿，红先证两跑）

| ID | 断言 |
|---|---|
| T-HOT-1 | 连续 append N 条，`seq` = 0..N-1 无空洞 |
| T-HOT-2 | 同 id 同载荷重复提交 → 200，行数不变 |
| T-HOT-3 | 同 id 异载荷 → 409 `EUREKA_EVENT_ID_CONFLICT`，行数不变 |
| T-HOT-4 | 过期 token 写入 → 409 `EUREKA_FENCING_STALE`，行数不变（**不得静默成功**） |
| T-HOT-5 | 重复 `session.terminal` → 第二条 409，总行数 = 1 |
| T-HOT-6 | terminal 后任意写入 → 409 `EUREKA_SESSION_TERMINAL` |
| T-HOT-7 | 静态扫描：无 `DELETE/UPDATE event`；公开 API 无删除入口 |
| T-HOT-8 | `causation_id` 指向不存在事件 → 400；指向已存在 → 通过 |
| T-HOT-9 | 同事件集重放两次，内容与 seq 完全一致 |
| T-HOT-10 | 删除唯一索引后启动 → 拒绝启动（`EUREKA_NOT_READY`） |

> 每条测试必须先做 **RED 反事实**（期望 `AssertionError`）再 GREEN；器械自检证据随测试落盘（`checklist.md §五`）。
