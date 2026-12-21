# readmodel_contract@0 · 读模型契约（A0-READ 唯一依据）

> **身份**：F701 · A0-ARCH 产出。**A0-READ 只写 `readmodel/**`**，不碰 `event/**`、`session/**`。
> **一句话**：读模型是**从事件账本派生的只读投影**，可整表删除后全量重建，**不是权威、不接受写、不参与判决**（I-5 / J1 / spec §九）。
> **机器可读字段口径**：以本文件 §二 / §三 表为准；与 `truth_hot_contract@0` 信封字段一一对应。

## 一、定位与不变量

| 约束 | 判据 |
|---|---|
| **派生** | 任何 `rm_*` 行的唯一来源 = `event` 表；不得由客户端/执行面直接写 |
| **只读** | 服务连接 `PRAGMA query_only = ON`；HTTP 面无任何写 `rm_*` 的路由 |
| **可重建** | 删除全部 `rm_*` 行后按 `(aggregate_id, seq)` 全量重放，`rebuild_hash` 与重建前一致 |
| **非权威** | 技术事实的权威 = `event` 账本；读模型与账本冲突时以账本为准并重建；读模型**不得写回**真相面（`event` / `event_sequence` / `aep_lease`） |
| **不阻塞** | 投影不得反压执行路径；同步投影须在同一事务内，异步投影滞后 ≤ 1000ms |

> **与冷面的区别**：读模型是「查询用投影」；冷面是「对账/闭合/审计」。A0 冷面 `N/A`（见 `architecture_contract@0`），读模型仍必须存在（M1 的外部可观测面之一）。

## 二、表结构（`rm_` 前缀，SQLite 同库）

```sql
CREATE TABLE IF NOT EXISTS rm_session (
  session_id       TEXT PRIMARY KEY,
  state            TEXT NOT NULL CHECK (state IN ('idle','busy','terminal')),
  version          INTEGER NOT NULL DEFAULT 0 CHECK (version >= 0),
  seq              INTEGER NOT NULL DEFAULT -1 CHECK (seq >= -1),
  agent            TEXT,
  created_at_ms    INTEGER NOT NULL,
  updated_at_ms    INTEGER NOT NULL,
  terminal_reason  TEXT CHECK (terminal_reason IN ('interrupted','completed','failed')),
  terminal_event_id TEXT
);

CREATE TABLE IF NOT EXISTS rm_message (
  message_id    TEXT PRIMARY KEY,
  session_id    TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('user','assistant','tool')),
  seq           INTEGER NOT NULL,
  created_at_ms INTEGER NOT NULL,
  UNIQUE(session_id, seq)
);
CREATE INDEX IF NOT EXISTS rm_message_session_seq_idx ON rm_message(session_id, seq);

CREATE TABLE IF NOT EXISTS rm_part (
  part_id    TEXT PRIMARY KEY,
  message_id TEXT NOT NULL,
  session_id TEXT NOT NULL,
  seq        INTEGER NOT NULL,
  type       TEXT NOT NULL,
  data       TEXT NOT NULL,
  UNIQUE(message_id, part_id)
);
CREATE INDEX IF NOT EXISTS rm_part_message_idx ON rm_part(message_id);

CREATE TABLE IF NOT EXISTS rm_terminal (
  session_id       TEXT PRIMARY KEY,
  reason           TEXT NOT NULL CHECK (reason IN ('interrupted','completed','failed')),
  terminal_seq     INTEGER NOT NULL,
  terminal_event_id TEXT NOT NULL,
  interrupt_id     TEXT,
  final_message_id TEXT
);

CREATE TABLE IF NOT EXISTS rm_watermark (
  aggregate_id  TEXT PRIMARY KEY,
  projected_seq INTEGER NOT NULL DEFAULT -1
);
```

**写权**：仅 `readmodel/projector.py` 在收到账本事件后写；其它模块一律只读。

## 三、投影规则（事件 → 读模型）

| 事件 type | 投影动作 |
|---|---|
| `session.created` | upsert `rm_session`（state=idle, version=0, seq=入参 seq, created_at_ms） |
| `session.state_changed` | update `rm_session(state, version, seq, updated_at_ms)`；version 单调，回退即投影错误 |
| `message.created` | insert `rm_message` |
| `part.created` / `part.updated` | upsert `rm_part`（`data` 原样存 JSON 文本） |
| `session.terminal` | upsert `rm_terminal`；update `rm_session(state='terminal', terminal_reason, terminal_event_id, seq)` |
| 其它 | 只推进 `rm_watermark(aggregate_id, seq)`，不建表 |

**幂等**：同一事件重复投影必须产生同一结果（upsert 而非盲目 insert；`rm_part` 以 `(part_id)` 为键）。
**乱序防护**：仅当 `event.seq > rm_watermark.projected_seq` 才应用；否则跳过并记 `skipped_out_of_order` 计数（不得回退历史）。
**批事务（C2 / G14，2026-11-25）**：`ReadModelProjector.catch_up` / `apply_many` 按**单事务批量应用**
（非逐行事务）；先物化 + 校验账本事件（账本只读连接、**写事务之外**），再在单个事务内应用全部事件，
对齐 §一「同步投影须在同一事务内 / 投影不得反压执行路径」。逐行 `apply`（单事件）仍为单事务；
批事务不改变幂等 / 乱序 / 重建语义（`rebuild_all` 本就单事务全量重放）。

## 四、重建协议（FC-12 的唯一判据）

```
1. 记录重建前 rebuild_hash（对每张 rm_* 表按主键排序后规范化 JSON 求 sha256，再合并）
2. BEGIN IMMEDIATE
3. DELETE FROM rm_part; DELETE FROM rm_message; DELETE FROM rm_terminal; DELETE FROM rm_session; DELETE FROM rm_watermark;
4. 按 (aggregate_id, seq) 升序遍历 event 表，逐条应用 §三
5. COMMIT
6. 再求 rebuild_hash，断言 == 步骤 1
7. 写出重建记录：{started_at_ms, duration_ms, events_replayed, rebuild_hash_before, rebuild_hash_after, equal:true}
```

- **重建只删 `rm_*`**，绝不触碰 `event` / `event_sequence` / `aep_lease`。
- 重建期间读接口可返回 `503 EUREKA_NOT_READY`（短暂），**不得**返回半成品。
- 重建是 A0-READ 的验收动作，必须落盘记录（`modules/模块i_EurekaProkaryon/readmodel/**` 或 `test_reports/.../metrics` 指定处）。

## 五、读接口（与 `execution_contract@0` 对齐）

| 端点 | 数据源 | 说明 |
|---|---|---|
| `GET /session` | `rm_session` | 分页 `cursor/limit/state` |
| `GET /session/{id}/state` | `rm_session` + `rm_terminal` + 水位 | 字段见 `execution_contract@0 §2.4` |
| `GET /session/{id}/message` | `rm_message` + `rm_part` | 按 `seq` 升序，`after_seq` 过滤 |

**一致性**：读模型滞后账本 ≤ 1000ms；超过即契约违规（A0-METER 会检）。

## 六、禁止清单（越界即 FC-12 不闭合）

1. 任何客户端/执行面对 `rm_*` 的写路由。
2. 读模型写回 `event` / `event_sequence` / `aep_lease`（静态扫描 + 运行期 `query_only` 双重拦截）。
3. 以读模型作为技术事实权威（对照表冲突时以账本为准）。
4. 重建时删除或修改 `event` 表。
5. 把读模型用于治理裁决 / 闭合 / 锚点写入。
6. 在投影路径上调用冷面/审计逻辑（A0 冷面 N/A）。

## 七、契约测试（A0-READ 必须绿）

| ID | 断言 |
|---|---|
| T-READ-1 | 全量重建两次，`rebuild_hash` 三次一致（前 / 第一次后 / 第二次后） |
| T-READ-2 | 删除全部 `rm_*` 后重建，行数与内容与删除前一致 |
| T-READ-3 | 服务连接 `PRAGMA query_only = 1`；对 `rm_*` 的 INSERT 抛错 |
| T-READ-4 | 静态扫描 `readmodel/**` 无对 `event` / `event_sequence` / `aep_lease` 的 INSERT/UPDATE/DELETE |
| T-READ-5 | 乱序事件被跳过且 `rm_watermark` 不回退 |
| T-READ-6 | 读模型滞后 ≤ 1000ms（注入 1 条事件后轮询，记录首次可见时刻） |

## 八、变更记录（append-only）

| 版本 | 日期 | 变更 | 影响 |
|---|---|---|---|
| 0.1.0 | 2026-11-10 | 首版（A0-READ 产出）。 | — |
| 0.1.1 | 2026-11-25 | §三 增「批事务」条：`catch_up` / `apply_many` 明示为单事务批量应用（先物化+校验于写事务之外再取写锁）；文档澄清，对齐 §一既有「同一事务内 / 不得反压执行路径」。 | **PATCH**：无 schema / 表结构 / 投影规则 / 读接口语义变更；仅消除「逐行事务」实现与 §一 的偏差。`@0` 文件名不变。 |
