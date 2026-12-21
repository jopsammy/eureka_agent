-- event/ddl.sql · A0-HOT 真相热面 DDL
-- 权威依据：contracts/truth_hot_contract@0.json §ddl（逐行同文）
-- append-only：本文件不含任何 DELETE / UPDATE / DROP；只允许 CREATE ... IF NOT EXISTS。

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

-- 终态恰好一次：**按 run** 恰好一次（R15 W1-E7；U-1 = 核侧 run 级复活）。
-- run 边界 = 上一条 session.terminal 的 seq（run 1 = 0）；run 键 = (aggregate_id, run_start_seq)。
-- 旧库的 session 级唯一索引 event_session_terminal_once 由 store.py 启动迁移一次性替换
-- （event 数据行零改动；append-only 约束不变）。
CREATE TABLE IF NOT EXISTS event_run_terminal (
  aggregate_id      TEXT NOT NULL,
  run_start_seq     INTEGER NOT NULL CHECK (run_start_seq >= 0),
  terminal_seq      INTEGER NOT NULL CHECK (terminal_seq >= 0),
  terminal_event_id TEXT NOT NULL,
  PRIMARY KEY (aggregate_id, run_start_seq)
);

CREATE UNIQUE INDEX IF NOT EXISTS event_run_terminal_once
  ON event_run_terminal(aggregate_id, run_start_seq);

-- ---------------------------------------------------------------------------
-- SHARED-DB MIRROR（非本包所有权）：
-- aep_lease 的权威定义在 contracts/execution_contract@0.md §4.1，写者 = aep/（A0-EXEC）。
-- 本表由 event/** 只读消费（append 协议的 fencing 门）。为避免 gateway 初始化顺序
-- 造成的「表不存在」硬失败，这里提供同文幂等镜像；**若 aep/ 侧 DDL 变更，本镜像必须
-- 同步**（已登记为交付返回「未决问题」）。
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS aep_lease (
  session_id     TEXT PRIMARY KEY,
  executor_id    TEXT NOT NULL,
  shard_id       TEXT NOT NULL,
  fencing_token  INTEGER NOT NULL CHECK (fencing_token >= 1),
  state          TEXT NOT NULL CHECK (state IN ('active','draining','released')),
  acquired_at_ms INTEGER NOT NULL,
  expires_at_ms  INTEGER NOT NULL,
  updated_at_ms  INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS aep_lease_shard_idx ON aep_lease(shard_id, state);
