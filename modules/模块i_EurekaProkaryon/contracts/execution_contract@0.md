# execution_contract@0 · 执行面契约（A0-EXEC 唯一依据）

> **身份**：F701 · A0-ARCH 产出；机器可读正本 = `execution_contract@0.json`。**A0-EXEC 必须按本文件逐条实现**。
> **版本**：`0.3.0`（终态作用域 = run 级；`/healthz.lease` 只读聚合 additive；变更记录见 §七）。
> **范围**：单一执行契约（V1/V2 收敛）、interrupt 语义、AEP lease/fencing、drain/handoff、HTTP 最小面。
> **不做**：冷面对账、治理裁决、终态/闭合决策、设置页 UI（`tasks.md §三.2`）。
> **标注**：[推断] 项已显式标注；本包无实测。

## 一、单一执行契约

1. **一个 session 一个 active executor**：任一时刻，同一 `session_id` 至多一个持有有效 lease 的执行分片。分片可承载多个 session；session 不绑定进程。
2. **执行入口只有一套**：opencode 的 V1（`prompt.ts` 路径）与 V2（`session.ts` 路径）在 A0 **收敛为同一实现**；不得保留两条可独立写入的执行路径。
3. **状态机**：`idle → busy → terminal`（详见 §二.9）。`terminal` 关闭**当前 run**，不是 session 的永久墓碑：
   终态后的新 prompt 开启新 run（`run_start_seq` 前进），旧 run 的 `session.terminal` 行只读不改写。
4. **run 是 session 内的执行单元**：`run 键 = (aggregate_id, run_start_seq)`，`run_id = rs<run_start_seq>`，
   新 run 由 `message.user` opener 打开。同一 session 可依次承载多个 run（run 之间空闲态 = `idle`）；
   `session.terminal` per run 恰好一次（`event_run_terminal` 主键强制）。多轮编排细节仍由上层（FULL 阶段）以 run 序列组织。
5. **真相单写**：执行面可扩缩、可迁移；写入需携带 `fencing_token`；写权由 lease 决定，不由哈希放置决定。
6. **分片不持有 DB 写句柄**：SQLite 写连接归 gateway；分片经 gateway 内部写入通道（`truth_hot_contract@0 §六`）追加事件与申请 lease。分片内出现 `sqlite3.connect(db)` 写句柄即拒绝启动。禁的是**真相账本写句柄**；独立辅助索引库（如 `search_manifest`，位于仓库外、不写仓库内文件）允许；测试文件不属执行面。

## 二、HTTP 最小面

公共约定：`Content-Type: application/json; charset=utf-8`；错误体
`{"code","message","session_id","details"}`；错误码闭集 =
`EUREKA_BAD_REQUEST / EUREKA_SESSION_NOT_FOUND / EUREKA_SESSION_CONFLICT / EUREKA_SESSION_TERMINAL / EUREKA_PROMPT_CONFLICT / EUREKA_LEASE_HELD / EUREKA_FENCING_STALE / EUREKA_EVENT_ID_CONFLICT / EUREKA_SEQ_GAP / EUREKA_SHARD_DOWN / EUREKA_NOT_READY`。

### 2.1 `POST /session`

请求：

```json
{"session_id": "ses_xxx|null", "agent": "eureka", "model": {"provider": "p", "model_id": "m"}, "metadata": {}}
```

- `201 Created`：`{"session_id","created_at_ms","state":"idle","version":0,"seq":-1,"fencing_token":1,"executor_shard_id":null,"executor_pid":null}`
- `200 OK`（幂等重放）：同 `session_id` 且 `agent`/`model` 相同 → 返回当前帧。
- `409 EUREKA_SESSION_CONFLICT`：同 `session_id` 但 `agent`/`model` 不同。
- `400 EUREKA_BAD_REQUEST`：缺 `agent` / `model` 字段类型错。

> 创建即分配 lease（token 初值 1），并绑定放置分片；`executor_shard_id` 在 `prompt` 受理前可为 `null`。

### 2.2 `POST /session/{id}/prompt`

请求（`text` 与 `parts` **恰好一个**非空）：

```json
{"message_id": "msg_xxx|null", "text": "hi", "parts": null, "delivery": "steer", "agent": "eureka|null", "model": null}
```

- `202 Accepted`：`{"session_id","message_id","admitted_seq","delivery","admitted_at_ms","state":"busy","version"}`
- `200 OK`（幂等重放）：同 `message_id` + 同载荷 → 返回首次 `admitted_seq`，不入队第二次。
- `409`：`EUREKA_PROMPT_CONFLICT`（同 id 异载荷）/ `EUREKA_LEASE_HELD`（本分片不是该 session 的 holder）/ `EUREKA_SHARD_DOWN`。
  **同 session 新 prompt = 新 run，本端点不再返回 `EUREKA_SESSION_TERMINAL`**（见 §二.9 run 级状态机）。
- `404`：`EUREKA_SESSION_NOT_FOUND`。
- `400`：`text` 与 `parts` 同时给或同时缺。

顺序：同一 session 的受理顺序 = `admitted_seq` 顺序；`steer` 立即生效，`queue` 在当前 turn 末尾提升。

### 2.3 `POST /session/{id}/interrupt`

请求：`{"interrupt_id": "int_xxx|null", "reason": "user|null"}`

- `202 Accepted`（`state_at_accept = busy`）：

```json
{"session_id":"ses_x","interrupt_id":"int_x","accepted_at_ms":1762740000123,"state_at_accept":"busy","fencing_token":7,"terminal_pending":true}
```

- `200 OK`（no-op）：`state` 已 `idle` 或 `terminal` → `{"session_id","interrupt_id","accepted_at_ms","state_at_accept":"idle|terminal","noop":true}`。
- `404` / `409 EUREKA_SHARD_DOWN`（持有 lease 的分片不可达；**不得静默成功**）。

语义（M1 核心）：

1. **`accepted_at_ms` 即 M1 的 t0**，在受理时记录，不得延后补记。
2. 受理后执行分片**立即停止发事实**（不再追加 message/part/tool 等执行事件）。
3. 生命周期写入器（真相处 `event/terminal.py`，**不是执行分片**）追加**本 run 唯一**的 `session.terminal{"reason":"interrupted","interrupt_id":...}`。
4. `session.terminal` 落账后，**当前 run** 的任何后续追加 → `409 EUREKA_SESSION_TERMINAL`；
   新 run 由 `message.user` opener 开启（`event_run_terminal` 按 run 恰好一次；旧 run 行不改写）。

### 2.4 `GET /session/{id}/state`

`200`：

```json
{"session_id":"ses_x","state":"busy","version":3,"seq":42,"fencing_token":7,
 "executor_shard_id":"shard-2","executor_pid":12345,"active_message_id":"msg_y",
 "terminal_reason":null,"terminal_event_id":null,"updated_at_ms":1762740000000}
```

- `state ∈ {idle,busy,terminal}`；`version` 初始 0，每次状态变迁 +1，**单调不减**。
- `seq` = 已见最大 `seq`（无事件为 -1）。
- 读侧可滞后，但**滞后 > 1000ms 视为契约违规**（A0-METER 会检）。

### 2.5 `GET /api/event`（SSE）

- Query：`session_id?`、`after_seq?`；Header `Last-Event-ID` 优先于 `after_seq`。
- 帧格式：

```
id: evt_xxxxxxxxxxxxxxxxxxxxxxxx
event: session.terminal
data: {"event_id":...,"aggregate_id":...,"seq":...,"type":...,"data":{...},"durable":true,"causation_id":null,"correlation_id":null,"fencing_token":7,"schema_version":1,"appended_at_ms":1762740000123}

```

- 心跳：每 `15000ms` 发 `: hb\n\n`。
- 只承载 **durable** 事件；envelope 与 `truth_hot_contract@0 §二` **逐字段一致**。
- 断线续传：`Last-Event-ID` 之后开始，不重不漏。
- 慢订阅者**不得**阻塞执行路径：有界缓冲；丢弃时 `counters.sse_dropped_total` +1 并断开该连接。

### 2.6 `GET /session`

Query：`cursor?`、`limit`（1..200，默认 50）、`state?`。
`200`：`{"sessions":[{session_id,state,version,seq,created_at_ms,updated_at_ms,agent,executor_shard_id,terminal_reason}],"next_cursor":...}`，按 `created_at_ms` 降序、`session_id` 次序稳定。

### 2.7 `GET /session/{id}/message`

Query：`after_seq`（默认 -1）、`limit`（1..200，默认 50）。
`200`：`{"session_id","messages":[{message_id,role,seq,created_at_ms,parts:[{part_id,type,data}]}],"next_cursor"}`，按 `seq` 升序，不返回 `seq <= after_seq` 的项；`404` 未知 session。

### 2.8 `GET /healthz`

```json
{"ok":true,"role":"executor","instance_id":"inst-1","pid":1234,"uptime_ms":9000,"ready":true,"now_ms":1762740000123,
 "pool":{"mode":"adaptive","n_current":3,"n_target":3,"min_shards":1,"max_shards":8,"target_sessions_per_shard":16,
   "shards":[{"shard_id":"shard-1","pid":1234,"sessions_active":5,"sessions_total":9,"rss_bytes":104857600,"draining":false,"started_at_ms":1762739000000}]},
 "counters":{"events_appended_total":1000,"events_appended_since_start":1000,"queue_depth":3,"queue_depth_max":17,
   "rejected_total":0,"interrupts_total":2,"lease_acquired_total":11,"lease_conflicts_total":1,"migrations_total":1,
   "scale_events_total":2,"sse_dropped_total":0,"event_append_lag_ms":4},
 "instance":{"offset":3,"ports":{"http":23336,"cdp":9336,"kernel":null}}}
```

- `503`：`{"ok":false,"code":"EUREKA_NOT_READY","reason":"..."}`。
- **字段不得删减**：M2 吞吐/队列、M3 pid/RSS、M4 shard 枚举全部依赖本端点。
- `events_appended_total` 单调递增；`queue_depth` 与 `queue_depth_max` **必须同时存在**（M2 双面纪律）。

> **实现注记（AR0-4 additive · 2026-11-11）**：本节示例中的 6 项计数器
> `events_appended_since_start` / `interrupts_total` / `lease_acquired_total` /
> `lease_conflicts_total` / `migrations_total` / `event_append_lag_ms` 已由实现真实输出
> （来源与口径见 `metrics_contract@0.md §九`）。旧 5 项字段**逐字保留、语义不变**；
> `event_append_lag_ms` 在进程内**从未落账**时为 `null`（不是 0）。此为 additive 扩展，
> 不改变任何事件 / 裁决 / 终态语义。

> **实现注记（G2=B additive · 2026-11-27）**：`GET /healthz` 顶层新增只读 `lease` 块，
> 聚合各 shard `counters` 的租约容错计数（**既有键逐字不变**）。字段：
> `aggregated`（bool）/ `status`（`ok|partial|unavailable|unknown`）/
> `shards:{ok,total,truncated}` / `renew_failures_total` / `heartbeat_lock_timeouts_total` /
> `lease_lost_total` / `stale` / `updated_at_ms` / `per_shard[]`。
>
> - **失败语义（不得假 0）**：`ok_count==0` → `status=unavailable`，三个求和为 `null`；
>   `0<ok_count<total` → `status=partial`（求和仅覆盖可达 shard，缺口由 `shards` 与
>   `per_shard` 显式标注）；首次刷新未完成 → `status=unknown` 且求和 `null`；
>   混版缺键 → 该键 `null` 并降级 `partial`。
> - **刷新**：router 内后台有界定时器（TTL 默认 2s），`/healthz` 请求路径**只读缓存**，
>   不做串行阻塞抓取。
> - **超时 / 资源**：单 shard ≤500ms；并发上限默认 8；shard 数上限默认 32（超出
>   `truncated=true`）。**只读**探测，不 `mark_dead`、不产生 lease 副作用。
> - 来源与口径见 `metrics_contract@0.md §十`。

### 2.9 状态机（机判表）

| from | 事件 | to | version | 说明 |
|---|---|---|---|---|
| (none) | session_created | idle | 0 | 创建 |
| idle | prompt_admitted | busy | +1 | 开始 turn |
| busy | turn_completed ∧ inbox_empty | terminal | +1 | `terminal_reason=completed` |
| busy | interrupt_accepted | terminal | +1 | `terminal_reason=interrupted` |
| busy | fatal_error | terminal | +1 | `terminal_reason=failed` |
| busy/idle | shard_death | terminal | +1 | `terminal_reason=failed`（由恢复路径写） |
| terminal | prompt_admitted(new_run) | busy | +1 | 新 run：`run_start_seq` = 上一条 terminal 的 seq |
| terminal | 任意写 | terminal | — | 仅允许 GET / interrupt(noop) / prompt(new_run)，其余 409 |

### 2.10 A0 内部 AEP 管理面（非产品面、非兼容面）

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/aep/leases` | AEP-1/AEP-3 断言：列出全部 lease |
| POST | `/aep/drain/{session_id}` | AEP-2/AEP-5：触发 drain/handoff |
| POST | `/aep/shards/scale` | AEP-4：显式设 `n_target` |
| GET | `/aep/scale-events` | M2/`aep_scale_events`：扩缩事件流 |

> 这些端点**不得**进入产品/兼容面；FULL 阶段默认关闭（env 开关）。

## 三、interrupt → 停止发事实（可机判）

```
受理时刻 t0 = response.accepted_at_ms
断言 1（停止发事实）：event 表中 appended_at_ms > t0 且 type != 'session.terminal' 的行数 == 0
断言 2（终态按 run 恰好一次）：当前 run 内 (aggregate_id=session_id, type='session.terminal', seq > run_start_seq) 行数 == 1
断言 3（无 post-terminal）：当前 run 内 appended_at_ms > terminal.row.appended_at_ms 的行数 == 0
断言 4（外部静止）：存在 t ∈ [t0, t0 + W_ms] 使 GET /session/{id}/state 报 state ∈ {idle, terminal}，且 [t, t+W_ms] 内 event 表行数不变
```

`W_ms = prereg.load.W_ms`（预注册声明，默认 200，两臂同值）。`M1 = t − t0`（p50/p95）。

## 四、AEP lease / fencing

### 4.1 表 DDL（与 `truth_hot_contract@0` 同一 SQLite 库）

```sql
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
CREATE TABLE IF NOT EXISTS aep_fencing_counter (
  session_id TEXT PRIMARY KEY,
  last_token INTEGER NOT NULL CHECK (last_token >= 1)
);
CREATE INDEX IF NOT EXISTS aep_lease_shard_idx ON aep_lease(shard_id, state);
```

### 4.2 令牌分配（单调）

```
BEGIN IMMEDIATE;
last   = counter.last_token (无行 = 0)
new    = last + 1
upsert counter(session_id, last_token = new)
upsert lease(session_id, executor_id, shard_id, fencing_token = new, state='active',
             acquired_at_ms = now, expires_at_ms = now + lease_ttl_ms, updated_at_ms = now)
COMMIT;
```

- `lease_ttl_ms` 默认 30000（shard 存活需周期性 renew）。
- **单调不变量**：同一 session 任意两次成功 acquire/handoff，后者的 `fencing_token >` 前者。

### 4.3 冲突 = 显式失败

| 情形 | 响应 |
|---|---|
| 他人持有 `active` 且未过期 | `409 EUREKA_LEASE_HELD`，`details = {holder_executor_id, holder_shard_id, expires_at_ms}`；**不自动抢锁、不静默等待** |
| renew/release 时 token 不匹配或已过期 | `409 EUREKA_FENCING_STALE`，`details = {expected_token, actual_token}` |
| 写入携带过期 token | `409 EUREKA_FENCING_STALE`，**不落账** |
| 他人持有但你已过期 | 允许 acquire，token 单调 +1 |

> **禁止**：`return` 静默跳过（opencode 现状缺陷，`event.ts:291-293`）、无条件覆盖 holder（`claim()`，`:525-532`）。这是 AEP-3 的直接判据。

### 4.4 放置

```
eligible = 未 draining 的活跃 shard 列表（排序后）
shard    = eligible[hash(session_id) mod len(eligible)]     # rendezvous/取模均可，但必须确定性
```

- 同 `(session_id, eligible)` 必得同一 shard。
- **写权不由放置决定**：迁移窗口内新旧 shard 都可能"以为"自己该写，唯一裁决者是 `fencing_token`。

### 4.5 drain / handoff（AEP-2 / AEP-5）

1. `lease.state ← 'draining'`：该 shard 不再接受新 prompt（受理返回 `409 EUREKA_LEASE_HELD` 或路由到新 holder）。
2. 在途 turn 允许完成；超过 `drain_deadline_ms`（默认 30000）走 interrupt 路径（`terminal_reason=interrupted`）。
3. 记录水位 `seq = N`。
4. 新 shard acquire（`token = N_token + 1`）。
5. 新 shard 首次写入必须 `seq = N+1`；不满足 → `409 EUREKA_SEQ_GAP` 并回滚该迁移。
6. 旧 shard release（`state='released'`）；旧 token 之后任何写入 `409 EUREKA_FENCING_STALE`。
7. **旧 shard 不得在 `active_sessions > 0` 时退出进程**（缩容不丢 session）。

**幂等**：同一迁移 `(session_id, from_shard, to_shard, target_token)` 重复执行，若已达成同一终态 → `200` 幂等；否则 `409`。

## 五、AEP 控制器（A0 最小骨架）

| 项 | 要求 |
|---|---|
| 模式 | `adaptive` / `manual` / `fixed`；`fixed ⇔ manual ∧ min=max=target`，或显式 `mode=fixed`（三处等价、可机判） |
| 输入 | `avail_mb` / 总 RSS / 每 shard RSS / `session_total` / `session_active` / `agent_count` / `event_rate_per_s` / `queue_depth` / `cpu_pct` / `p95_latency_ms` |
| 输出 | `n_target` / `sessions_per_shard_cap` / `prewarm` / `drain` / `migration` |
| 防抖 | `deadband` + 滞回 + `cooldown` + 预测性扩容 + 空闲缩容 |
| 护栏 | `max_shards` / `min_shards` / `sessions_per_shard_cap` / `mem_watermark_mb` / `avail ≥ 6144MB` / 失败回退 `fixed` |
| 记录 | 每次扩/缩写 `app_scale_event {ts_ms, from_n, to_n, reason, cooldown_hit, migration_count}`，只增不删 |
| 配置 | env / JSON only（A0 无 UI）：`mode`、`min_shards`、`max_shards`、`target_sessions_per_shard`、`mem_watermark_mb`、`scale_cooldown_ms`、`scale_deadband_pct` |

**A0 的 `fixed` 入口（写死）**：`EUREKA_AEP_MODE=fixed` 或 `mode=fixed` 且 `min=max=target`；两者行为必须一致。

## 六、执行面禁止事项（越界即 FC-26/FC-10 不闭合）

1. 不写治理裁决 / 闭合 / 锚点。
2. **不直接写 `session.terminal`**（由生命周期写入器写；执行分片只能"请求终止"）。
3. 不对**当前 run** 已关闭的 session 追加任何执行事件（新 run 需先由 `message.user` opener 打开）。
4. 不实现硬删 / remove / update 已发生事实。
5. 不在 fencing 冲突时静默成功。
6. 不以进程名/端口猜测归属（M4 注入由 A0-METER 负责，执行面只暴露 pid 与 shard）。
7. 不把 `healthz` 的队列面做成可选（M2 双面纪律）。

## 七、变更记录（changelog）

| 版本 | 日期 | 类型 | 变更 | 原因 | 影响 |
|---|---|---|---|---|---|
| 0.3.0 | 2026-11-27 | MINOR | `GET /healthz` 顶层新增只读 `lease` 聚合块（`status` / 三项 `*_total` / `shards` / `per_shard` / `stale` / `updated_at_ms`） | G2=B：shard 侧已有三项租约容错计数，但 router `/healthz` 未聚合，生产不可观测（Pool stderr 被排空丢弃） | additive；既有键逐字不变；失败显式 `unavailable/partial`，不假 0 |
| 0.2.0 | 2026-11-18 | MINOR | 执行面终态作用域 session 级 → run 级 | 实现（`session/execution.py::_reopen_run_locked`）已让同 session 终态后新 prompt 开启新 run；契约仍声明「终态即 session 永久墓碑」「session 级恰好一条 terminal」「终态后任意写均 409」 | E2（prompt）不再返回 `EUREKA_SESSION_TERMINAL`；状态机新增 `terminal → busy（new_run）`；事件形状 / 错误码闭集 / AEP 语义零改动 |
| 0.1.0 | — | INITIAL | 初始版本 | — | — |

> 版本策略：本契约未冻结（`frozen:false`，文件名 `@0`），语义变更为 **MINOR**
> （`0.1.0 → 0.2.0 → 0.3.0`）；换代形态另立 `@1`。
