# session/ · A0 执行面（A0-EXEC：exec router + gateway 接线 + 真进程分片）

> 依据：`contracts/execution_contract@0.md|json`（唯一依据）、`contracts/truth_hot_contract@0.md §六`、
> `contracts/architecture_contract@0.md §二/§四`。真相面实现与网关 = `event/`（A0-HOT，**只读**）。

## 拓扑（gateway + exec + shards）

```
                 HTTP 127.0.0.1:<随机端口> x-prokaryon-write-token
  shard_worker 子进程 × N  ───────────────────────────────►  gateway（event/）
   (python -m aep.shard_worker)                                单写者 SQLite + aep_lease 权威
            ▲ 127.0.0.1:<shard 随机端口>
            │ HTTP（/session, /prompt, /interrupt, /state, /message, /session/adopt）
  exec router（本目录 `router.py`，主进程）
            ▲ 127.0.0.1:<exec 随机端口>
        客户端 / 探针（/session, /api/event, /healthz, /aep/*）
```

- **exec router**：放置（session-affine）、转发、聚合 `/session`、`/healthz`；不做账本写入。
- **shard_worker**：独立 OS 子进程，持有分配给它的 session，运行 turn，经 gateway 追加事实
  （携带 fencing token）。分片**不打开 DB**（启动静态守卫）。
- **gateway**：`event/` 包的 `WriteGateway`；单写者 + lease 权威（acquire/renew 均轮换 token）。

## 启动

```powershell
# 最简（本进程内起 gateway + exec，按 pool 配置拉起 N 个分片）
python "modules\模块i_EurekaProkaryon\session\server.py" --host 127.0.0.1 --port 23336

# 接外部 gateway（A0-HOT 已起）
$env:EUREKA_GATEWAY_WRITE_URL="http://127.0.0.1:xxxx"
$env:EUREKA_PROKARYON_WRITE_TOKEN="<token>"
python "modules\模块i_EurekaProkaryon\session\server.py" --port 23336
```

事件面不可用（包缺席 / 无 `open_write_channel_port` / URL·token 缺失 / 网关不可达）→ 入口仍起，
但除 `/healthz`（503 `EUREKA_NOT_READY`）外一律 503。这是「执行面不自行实现事件账本」的可观测证明。

## 端点表（exec 面向客户端；shard 暴露同一套 session 端点）

| # | 方法 | 路径 | 成功 | 失败 | 契约 |
|---|---|---|---|---|---|
| E1 | POST | `/session` | 201 / 200 幂等 | 400 / 409 `SESSION_CONFLICT`（或 `LEASE_HELD`） | §2.1 |
| E2 | POST | `/session/{id}/prompt` | 202 / 200 幂等 | 400 / 404 / 409 `SESSION_TERMINAL`·`PROMPT_CONFLICT`·`LEASE_HELD`·`SHARD_DOWN` | §2.2 |
| E3 | POST | `/session/{id}/interrupt` | 202 / 200 no-op | 404 / 409 `SHARD_DOWN` | §2.3 |
| E4 | GET | `/session/{id}/state` | 200 状态帧（分片死亡恢复后 = terminal/failed） | 404 / 409 `SHARD_DOWN` | §2.4 |
| E5 | GET | `/api/event` | 200 SSE（durable 事件 + 心跳） | 404 | §2.5 |
| E6 | GET | `/session` | 200（聚合 router 登记） | 400 | §2.6 |
| E7 | GET | `/session/{id}/message` | 200（分片不可达时按账本重放） | 400 / 404 | §2.7 |
| E8 | GET | `/healthz` | 200 | 503 `EUREKA_NOT_READY` | §2.8 |
| A1 | GET | `/aep/leases` | 200（gateway lease 列表） | — | §2.10 |
| A2 | POST | `/aep/drain/{id}` | 202（停路由 + 交接/中断） | 409 | §2.10 |
| A3 | POST | `/aep/shards/scale` | 202 `{n_previous,n_target,n_current,mode}` | 400 | §2.10 |
| A4 | GET | `/aep/scale-events` | 200 | — | §2.10 |
| — | POST | `/session/adopt` | 200（A0 内部：迁移/重放置接手） | 400 | A0 内部 |

### `/healthz`（字段名冻结）

```json
{"ok":true,"role":"executor","instance_id":"inst-1","pid":1234,"uptime_ms":55,"ready":true,
 "now_ms":1762740000123,
 "pool":{"mode":"fixed","n_current":2,"n_target":2,"min_shards":2,"max_shards":2,
   "target_sessions_per_shard":16,
   "shards":[{"shard_id":"shard-1","pid":26924,"port":6143,
              "sessions_active":0,"rss_bytes":30621696,
              "sessions_total":0,"draining":false,"dead":false,"started_at_ms":1762739000000}]},
 "counters":{"events_appended_total":0,"queue_depth":1,"queue_depth_max":1,
             "rejected_total":0,"terminal_total":0},
 "instance":{"offset":null,"http_port":6145,"pid":34732}}
```

`counters` 取自 gateway `/internal/counters`（真实 DB 行数 + 网关在途/拒绝）。

## interrupt / 死亡恢复语义（可机判）

- interrupt：`accepted_at_ms` 在受理时、持 session 写锁内记录；受理后停止发事实；
  gateway 追加**唯一** `session.terminal{reason:"interrupted"}`；终态后任何追加 → 409。
- 分片死亡（M4）：只 `kill` **本实例记录的 PID**；受影响 session 首次请求 → `409 EUREKA_SHARD_DOWN`；
  恢复路径按账本写 `session.terminal{reason:"failed"}` **恰好一次**、释放旧 lease、重新放置（adopt），
  此后 `GET /state` 返回 `terminal/failed`（可重建、不静默）；其他分片 session 不受影响。

## 配置（env / JSON only）

| 键 | 默认 | 说明 |
|---|---|---|
| `EUREKA_GATEWAY_WRITE_URL` / `EUREKA_PROKARYON_WRITE_TOKEN` | — | 真相面写通道（缺失则入口内起 gateway） |
| `AEP_MODE` / `EUREKA_AEP_MODE` | `adaptive` | `adaptive|manual|fixed` |
| `AEP_MIN` / `AEP_MAX` / `AEP_TARGET` | 1 / 8 / max | 分片下限/上限/目标（`fixed` 时 min=max=target） |
| `AEP_TARGET_SESSIONS_PER_SHARD` | 16 | 每分片 session 上限 |
| `AEP_WATERMARK` | 8192 | 总 RSS 水位（MB） |
| `AEP_COOLDOWN_MS` | 5000 | 扩缩冷却窗 |
| `EUREKA_TURN_STEPS` / `EUREKA_TURN_STEP_MS` | 3 / 20 | A0 模拟 turn 长度（真实模型调用属 FULL） |
| `EUREKA_AEP_CONTROL` | 1 | `/aep/*` 管理面开关（FULL 默认关闭） |
| `EUREKA_LEASE_TTL_MS` | 30000 | lease TTL（gateway 侧，见 event/） |

## 如何测 / smoke

```powershell
# 单测 + 真进程 e2e（gateway + 分片子进程）
python -m pytest "modules\模块i_EurekaProkaryon\session" "modules\模块i_EurekaProkaryon\aep" -q

# 独立 smoke（整轮 ≤120s，代码级墙；finally 精确清理自身 PID；输出一行 JSON）
python -m modules.模块i_EurekaProkaryon.session.smoke_e2e
```

- 时间墙：`session/conftest.py` / `aep/conftest.py`（单例 ≤30s、整轮 ≤120s，`os._exit`）；smoke 整轮
  ≤120s + step/stall 30s + 清理后 `os._exit(99)`。
- 子进程无窗（`creationflags=0x08000000`）；测试用 `127.0.0.1` + 随机端口，`finally` 关闭
  server + 停止本实例分片 PID；不触碰共享核/桥/人类 Cherry。
- `FakeEventPort` 仅单测用（`EUREKA_ALLOW_FAKE_EVENT_PLANE=1` 才允许显式启用），生产路径不可达。

## 未决 / `[UNMEASURED]`

- **G-EXEC-1 gateway 能力缺口**：`event/gateway.py` 未暴露 `/internal/lease/drain`，lease 无
  `draining` 落账态。本包以 `release(旧 holder) → acquire(新 holder)` 实现跨分片交接（token 仍 +1），
  `/aep/drain` 的 `state=draining` 是 router 侧语义。**需 A0-HOT 补端点或确认口径**。
- **G-EXEC-2 gateway 健壮性**：分片被 kill 时，其未完成的网关连接会触发 gateway 线程
  `ConnectionResetError`（A0-HOT 侧未捕获打印）。不影响落账/隔离，属 A0-HOT 写面，未改。
- **G-EXEC-3 SSE 跨聚合**：gateway `/internal/event/query` 要求 `aggregate_id`；无 `session_id`
  的 SSE 由 exec 侧按会话聚合（不支持跨聚合 `Last-Event-ID`）。
- **G-EXEC-4 契约外扩展**：`/session/adopt`（重放置/迁移入手）为本轮 A0 内部端点，非产品面。
- 真进程分片 `rss_bytes` = Windows working set（实测）；**M3 的多 N 扫描 / 每会话边际内存、
  M2 的吞吐基线** 仍 `[UNMEASURED]`（需 A0-METER 跑 N_sweep）。`adaptive` 无自启后台轮询，
  由 `/aep/shards/scale` 或调用方驱动。
- 状态帧/消息在 router 侧为**登记 + 账本重放**（非 A0-READ 正式读模型）；A0-READ 落地后以其为准。
