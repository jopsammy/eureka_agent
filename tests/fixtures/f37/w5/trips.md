# f37 W5-04 · trips / telemetry 有界轮转与保留契约

> 归属：f37 B7 重构 · W5（观测面契约）。**W5-04 只出契约 + 需求，不写 `b7_worker.py`**
> （该文件 owner = W3A，`topology.md §三`）。上游：`test_reports/f37/CONTRACT.md §2/§3`、
> `spec.md §六.3`。下游：W3A-04 按本契约实现，W5/W6 以同一语料做投影测试。
> **本文件不是 `public/` 契约**，不升 schema。

## 1. 边界

- `trips.jsonl` 是**观测**数据：每趟一行，**不进治理账本**、不触发治理事件、不参与对账求值。
- `telemetry` 是 W2 读模型内的观测表：**只用于性能/健康观察**，任何裁剪不得影响
  `ref_fold / reconcile / integrity / anchor / annotation_span / meta`。
- W5 定义**可机判契约**；W3A 负责写入方实现；W3B 负责桥侧只读观测（健康块）。

## 2. `b7/trips.jsonl` 行契约

每行一个 JSON object（UTF-8，单行、`\n` 结束；不使用多行美化）：

| 字段 | 类型 | 单位 / 取值 | 说明 |
|---|---|---|---|
| `ts` | string | ISO-8601（含 `T`，可 `Z`/偏移） | 该趟开始时刻 |
| `durMs` | int | 毫秒，`>= 0` | 单趟耗时 |
| `deltaBytes` | int | 字节，`>= 0` | 本趟消费的账本增量 |
| `dirtyRefs` | int | `>= 0` | 本趟脏 ref 数 |
| `emitted` | int | `>= 0` | 本趟发射注记数 |
| `coalesced` | int | `>= 0` | 本趟合并数 |
| `queueDepth` | int | `0` 或 `1` | tick 容量 1 的观测值 |
| `pid` | int | `> 0` | 写入方 worker PID（`0` 非法） |

- 写入方：**worker 单写**；每趟**至多 1 行**；单行 append 语义（追加后 fsync 由 W3A 决策，
  但不得半行可见：`tmp+replace` 或单次 `write` 整行）。
- 消费者：只读；不得把 trips 当作对账真相源；缺失/损坏行按坏行跳过（不阻塞 worker）。

## 3. `trips.jsonl` 有界轮转（与 `u0_log_rotation` 同实现）

| 参数 | 值 | 语义 |
|---|---|---|
| `maxBytes` | 4 MiB（`4194304`） | 活动文件达到上限即轮转（写前判定） |
| `backupCount` | 5 | 活动 + 5 代备份（`.1`–`.5`） |
| 归档 | `archive/`（同目录） | 让位出的最旧一代移入归档，**唯一名**（原名 + UTC 时间戳 + 纳秒 + 序号） |
| 删除 | **禁止** | 归档区**永不自动删除**；只由人类/运维显式清理 |
| 失败 | 降级 | 轮转/写入失败不得阻断对账；记日志 + 跳过该行（`trips_error` 计数可观测） |

- 实现必须复用/等价 `modules/模块0_核适配层/u0_log_rotation.py`（`RotationPolicy` /
  `append_line` / `open_rotated_append`）；**不得**用「删除最旧」的 `RotatingFileHandler` 语义。
- 有界性断言：任一时刻活动 + 备份文件数 `<= 1 + backupCount`；归档只增不删。

## 4. `telemetry` 表保留策略（W2 SQLite）

| 参数 | 值 | 语义 |
|---|---|---|
| `maxRows` | 20000 | 行数上限 |
| `maxBytes` | 64 MiB | 表/页近似上限（超出先裁行） |
| `maxAgeDays` | 30 | 龄期上限 |
| `pruneOrder` | `oldest_first` | 只从最旧行开始裁 |
| `pruneTables` | `["telemetry"]` | **只裁 telemetry**；业务表一律禁裁 |
| `onFailure` | `disable_telemetry_keep_reconcile` | telemetry 写/裁失败 ⇒ 关闭 telemetry，**不阻断** reconcile |
| `tripsMaxBytes` / `tripsBackupCount` | 4 MiB / 5 | 与 §3 同源（单点定义） |
| `tripsArchive` | `archive` | 归档目录名 |
| `tripsNeverDelete` | `true` | 归档不删 |

- 裁剪必须在**独立事务**中完成；不得与 reconcile 写入同一事务；不得阻塞桥热路径。
- 裁剪失败只影响 telemetry（关表 + 告警）；**不得**删业务表、不得回写账本。
- 可机判校验：`test_u0_b7_guard_telemetry.py::validate_telemetry_policy` 与本文件 §4 表同源。

## 5. 验收（可机判）

| # | 判据 | 机判载体 |
|---|---|---|
| T1 | trips 行形状/单位/枚举（双通过、双拒绝） | `test_u0_b7_guard_telemetry.py` + `fixtures/trips_*.json` |
| T2 | 轮转有界 + 归档不删 + 行数守恒 | 同上 `TestT2BoundedRotation`（真实文件写读） |
| T3 | 保留策略只裁 telemetry、`oldest_first`、失败降级 | 同上 `TestT3TelemetryPolicy` |
| T4 | W3A 实现后投影：worker 写出的 trips 行通过 T1；轮转后行数守恒 | W3A-04 交付后以同语料复跑（W5-05/W6） |

## 6. 非目标

- W5 不实现 worker、不写 `b7_worker.py`、不改 `u0_http_bridge.py`。
- 不定义 `reason_code` / 计数语义（W4 所有）。
- 不把 trips/telemetry 升为 `public/` schema（无跨角色消费者）。
