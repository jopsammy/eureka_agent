# AR0-4 变更记录 · `/healthz.counters` 6 项真实来源计数器（additive）

> 落点说明：任务写面禁止 `.trae/**`，故变更留痕落证据目录（本文件）。

## 一、问题

`GET /healthz.counters` 只输出旧 5 项（`events_appended_total` / `queue_depth` /
`queue_depth_max` / `rejected_total` / `terminal_total`）+ `scale_events_total`；
`execution_contract@0 §2.8` 已声明但实现缺失 6 项：`events_appended_since_start` /
`interrupts_total` / `lease_acquired_total` / `lease_conflicts_total` /
`migrations_total` / `event_append_lag_ms`。`probe_aep` 读 `lease_conflicts_total` /
`migrations_total` 时为 `null`。

## 二、方案（全部真实来源，additive）

| 字段 | 来源实现 |
|---|---|
| `events_appended_since_start` | gateway `_Counters.note_append`（append + terminal 新行；dedupe 不计） |
| `interrupts_total` | exec 前端 `RouterService.interrupt`（200 noop / 202 accepted）；分片 `ExecutionService.interrupt` 同步计数 |
| `lease_acquired_total` | gateway `_op_lease_acquire` 成功路径 |
| `lease_conflicts_total` | gateway lease 路径 `EUREKA_LEASE_HELD` + `EUREKA_FENCING_STALE` |
| `migrations_total` | controller `handoff`（`/aep/drain` 成功）+ pool `record_migration` |
| `event_append_lag_ms` | gateway `last_append_at_ms` 与墙钟差；从未落账 → `null` |

旧 5 字段逐字保留、语义不变；不触碰事件 / 裁决 / 终态语义、M1–M4 判定。

## 三、变更文件

| 文件 | 字节 |
|---|---|
| `modules/模块i_EurekaProkaryon/event/gateway.py` | 23280 |
| `modules/模块i_EurekaProkaryon/session/router.py` | 26817 |
| `modules/模块i_EurekaProkaryon/session/execution.py` | 47695 |
| `modules/模块i_EurekaProkaryon/event/test_gateway.py` | 26177 |
| `modules/模块i_EurekaProkaryon/session/test_healthz_counters.py` | 11573 |
| `modules/模块i_EurekaProkaryon/contracts/metrics_contract@0.md` | 10877 |
| `modules/模块i_EurekaProkaryon/contracts/execution_contract@0.md` | 14822 |
| `modules/模块i_EurekaProkaryon/compat/proposed_schemas/prokaryon/http_api.schema.json` | 26388 |
| `test_reports/.../ar04/capture_ar04.py` | 8507 |
| `test_reports/.../ar04/ar04_evidence.json` | 1630 |

## 四、契约 / schema

- `contracts/metrics_contract@0.md`：新增 §九（6 字段来源与语义、null 规则、旧 5 不变、probe 兼容）。
- `contracts/execution_contract@0.md`：§2.8 追加「实现注记（AR0-4 additive）」。
- `compat/proposed_schemas/prokaryon/http_api.schema.json`：`counters.required` 5→11（追加 6 键）；
  `event_append_lag_ms` 改 `anyOf [integer, null]`；`x-implementation-notes` 同步。

## 五、验证

- 新增 `session/test_healthz_counters.py`（2 案，真实 gateway + exec + 真进程 shard，legacy 零费用）：
  6 键/类型、append≥3、interrupt≥1、并发 acquire 冲突≥1、`/aep/drain` 迁移≥1、
  lag 为 int 且空闲 1s 增长、无 append 新实例 lag=null、旧 5 与 gateway 读数逐字一致。
- 回归：`pytest session aep event readmodel compat -q` → **138 passed in 21.79s**。
- 证据：`ar04_evidence.json`（脱敏）。
