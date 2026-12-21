# E0-M2-DIAG · 事件分类报告（taxonomy_report.md）

- generated_at: `2026-11-10T21:47:29`
- 口径：只读原始证据、离线复算、不重跑 live。

## 「有效事件」机判定义

```
effective(e) := (A) class(e)='session.created' AND e 是其 aggregate 的首个 session.created； OR (B) class(e)='session.terminal' AND e 是其 aggregate 的首个 session.terminal； OR (C) class(e)='message.*' AND key=(aggregate_id, message_id) 在更早事件中未出现； OR (D) class(e)='part.*' AND e 是该 key=(aggregate_id, part_id) 的最后一条事件（最终状态）； OR (E) class(e)='tool.*' AND e 是该 key=(aggregate_id, tool_call_id) 的最后一条事件； OR (F) class(e)='permission.*' AND e 是该 key=(aggregate_id, request_id) 的最后一条事件； 否则 invalid(churn)。
```

## 类别表

| 类别 | 语义面 | 默认判定 | 理由 |
|---|---|---|---|
| `session.created` | 会话生命周期（出生） | valid | 新增一个 aggregate 的生命周期起点；去重后每会话恰一次有效。 |
| `session.terminal` | 会话终态（终态事实） | valid | 把会话推进到不可逆终态；去重后每会话恰一次有效（终态恰好一次索引兜底）。 |
| `message.*` | 消息内容（消息实体） | mixed | 新 message_id = 新语义实体（有效）；同一 message_id 的重复更新 = churn。 |
| `part.*` | 消息分片内容（part 实体 / 流式增量） | mixed | 同一 part_id 的流式增量是 churn；每个 part_id 的最终状态计一次有效。 |
| `tool.*` | 工具调用 | mixed | 新 tool call = 语义实体；同一 call 的重复更新 = churn。 |
| `permission.*` | 权限裁决 | mixed | 新 request id = 一次裁决事实；重复映射 = churn。 |
| `session.status|idle` | 状态帧（busy/idle/updated 投影） | invalid | 状态帧是真相面的投影视图，不新增/改写内容、工具、权限或终态事实。 |
| `arm.audit` | 适配器自身审计行（arm.*） | invalid | 适配器动作审计，不冒充核侧语义，不改变真相面语义。 |
| `other` | 未登记类型（兜底） | invalid | 未在分类表登记的类型默认不改变真相面语义；可见即报，不允许静默丢弃。 |

## 计数（两臂 + adaptive）

| 类别 | baseline total | baseline eff | baseline inv | fixed(残库) total | fixed eff | adaptive(残库) total | adaptive eff |
|---|---:|---:|---:|---:|---:|---:|---:|
| `session.created` | 100 | 100 | 0 | 0 | 0 | 0 | 0 |
| `session.terminal` | 0 | 0 | 0 | 1 | 1 | 3 | 3 |
| `message.*` | 231 | 200 | 31 | 0 | 0 | 0 | 0 |
| `part.*` | 193 | 162 | 31 | 0 | 0 | 0 | 0 |
| `tool.*` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `permission.*` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `session.status|idle` | 331 | 0 | 331 | 0 | 0 | 0 | 0 |
| `arm.audit` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| `other` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## 每臂汇总

| 臂 | 快照归属 | sessions | completed | all | effective | invalid | eff/session | per-completed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | `SAME_RUN_POST_PROBE_TAIL` | 100 | 0 | 855 | 462 | 393 | 4.620 | — |
| fixed | `STALE_OVERWRITTEN_BY_LATER_CASE` | 1 | 1 | 1 | 1 | 0 | 1.000 | 1.000 |
| adaptive | `STALE_OVERWRITTEN_BY_LATER_CASE` | 3 | 3 | 3 | 3 | 0 | 1.000 | 1.000 |

## M2 逐类计数（处理臂 BLOCKED / 派生）

| 臂 | M2 per_class | 派生构成（每会话） | M2 派生总量（N=100） |
|---|---|---|---|
| fixed | `BLOCKED` | {"message.user": 1, "part.text.delta": 3, "session.terminal": 1} | {"message.user": 100, "part.text.delta": 300, "session.terminal": 100} |
| adaptive | `BLOCKED` | {"message.user": 1, "part.text.delta": 3, "session.terminal": 1} | {"message.user": 100, "part.text.delta": 300, "session.terminal": 100} |

> 处理臂 M2 的 `treatment.db` 在后续 case 启动时被同名路径重置覆盖（见下表 `STALE_*`），原始逐类计数不可得；上表为代码路径派生（`DERIVED_NOT_MEASURED`），其中 events/session 与探头窗口末读数 500/100=5.0 一致。

## M2 快照状态（关键）

| 臂 | db | rows_now | rows_at_window_end | fingerprint_match | 判定 |
|---|---|---:|---:|---|---|
| baseline | `arm.db` | 855 | 830 | False | `SAME_RUN_POST_PROBE_TAIL` |
| fixed | `treatment.db` | 1 | 500 | False | `STALE_OVERWRITTEN_BY_LATER_CASE` |
| adaptive | `treatment.db` | 3 | 500 | False | `STALE_OVERWRITTEN_BY_LATER_CASE` |

- **fixed**：当前行数 < 该次探头窗口末读数（或指纹不符且不在 case 时间窗内）：该 DB 已被后续 case 以同名路径重置/覆盖，不能代表该次运行
  - 派生构成（DERIVED_NOT_MEASURED）：每会话 {"message.user": 1, "part.text.delta": 3, "session.terminal": 1} = 5；实测窗口末 events/session = 5.000；一致 = True
  - 依据：modules/模块i_EurekaProkaryon/aep/pool.py:301-311 `_worker_environment()` 只注入 gateway/token/AEP 开关，未传递 EUREKA_TURN_STEPS；aep/shard_worker.py:55 `ExecConfig.from_env()` 从 os.environ 读，落回默认 turn_steps=3 / turn_step_ms=20（session/config.py:52-53）。
- **adaptive**：当前行数 < 该次探头窗口末读数（或指纹不符且不在 case 时间窗内）：该 DB 已被后续 case 以同名路径重置/覆盖，不能代表该次运行
  - 派生构成（DERIVED_NOT_MEASURED）：每会话 {"message.user": 1, "part.text.delta": 3, "session.terminal": 1} = 5；实测窗口末 events/session = 5.000；一致 = True
  - 依据：modules/模块i_EurekaProkaryon/aep/pool.py:301-311 `_worker_environment()` 只注入 gateway/token/AEP 开关，未传递 EUREKA_TURN_STEPS；aep/shard_worker.py:55 `ExecConfig.from_env()` 从 os.environ 读，落回默认 turn_steps=3 / turn_step_ms=20（session/config.py:52-53）。

## 计数守恒断言

- baseline: Σclass_total=855 / all_events=855 → `True`；eff+inv=all → `True`
- fixed: Σclass_total=1 / all_events=1 → `True`；eff+inv=all → `True`
- adaptive: Σclass_total=3 / all_events=3 → `True`；eff+inv=all → `True`

## real 证据：`NOT_YET_AVAILABLE_FOR_M2`

real M2 证据补齐后同一命令即可纳入：脚本自动扫描 run_0/real_baseline/**/events_dump.json 与 run_0/real_treatment/**/events_dump.json；dump 支持顶层数组 / {'events': [...]} / {'cases': [{'case_id','events'}]}；仅当 data 完整且 case_id 含 M2 才计入 real M2。

