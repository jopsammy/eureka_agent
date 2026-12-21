# B9 / G10 实现摘要 — `_sessions` 有界淘汰 + 读面回落账本

- 写面：`session/execution.py`（T-exec 单写者）+ `session/config.py`（同车道配置）
- 改前 `execution.py` sha256：`37429ed209c8f7a83b943f8893022e541f6a5747a80337f2f103c7abd0a48303`
- 改后 `execution.py` sha256：`a085aaf0cfbae64f2a0bd2e7d3bcef2058a14431f2dda9306f8f2033368684d6`
- **未改**（`p2/snapshot_diff.json`）：`router.py` / `http_api.py` / `test_run_revival.py` /
  `u0_kernel_adapter.py` / `u0_http_bridge.py` / `public/**`（90 files）逐字不变。

## config.py
- `max_sessions: int = 2048`（L117）+ `session_evict_ignore_active: bool = False`（L120，红先证消融）。
- `from_env`：`EUREKA_MAX_SESSIONS`（`0`=关闭=回退开关）、`EUREKA_SESSION_EVICT_IGNORE_ACTIVE`（L205–213）。

## execution.py
| 区域 | 行 | 变更 |
|---|---|---|
| 常量 | L44 | `DEFAULT_MAX_SESSIONS = 2048` |
| 消融读 env | L47 | `_session_eviction_ignore_active()`（仅 RED 臂） |
| `SessionState` | L267 | 新增 `last_access_mono`（LRU 时间戳） |
| `__init__` 计数 | L397–399 | `sessions_evicted_total` / `sessions_evict_rejected_total` / `sessions_rebuilt_total` |
| `_get` | L408 | 命中即刷 `last_access_mono` |
| `_session_is_active_locked` | L418 | 活跃判定：busy / worker 存活 / pending / 未完成 append / 非终态持 active lease |
| `_enforce_session_bound_locked` | L447 | 超上限 → 批量 LRU 淘汰到低水位；`keep` 必留；全活跃 → 拒绝计数 |
| `_rebuild_readonly` | L493 | 账本只读重建（不取 lease / 不落缓存） |
| `_get_or_rebuild_readonly` | L553 | 读面命中内存或回落账本 |
| `_get_for_write` | L566 | 写面缺失 → `adopt`（run 复活不破） |
| `create_session` | L714–716 | 置 `last_access_mono` + `_enforce(keep=session_id)` |
| `prompt` | L771 | `_get_for_write`（淘汰后仍可续 prompt） |
| `_terminate_locked` | L1543 | 终态刷新 `last_access_mono`（最近终止者 LRU 最新） |
| `state` | L1802 | `_get_or_rebuild_readonly`（淘汰后读面回落） |
| `messages` | L1841 | `_get_or_rebuild_readonly` |
| `healthz.counters` | L1901–1905 | `sessions_resident` / `sessions_max` / evicted / rejected / rebuilt |
| `adopt_session` | L2005–2008 | 置 `last_access_mono` + `_enforce(keep=session_id)` |

## 语义约束核对
- **活跃 run 绝不淘汰**：busy / worker 存活 / pending / `expected_next_seq` / 非终态 active lease 任一成立即保护
  （m2_green 断言 worker/lease/state 不变）。
- **读面回落**：`state`/`messages` 命中内存失败 → 账本重建（m3 可持久化字段 + 消息语义相等）。
- **不改终态/lease 语义**：淘汰只删内存驻留；终态已 durable、lease 已由 B3 释放；不调用 release/不触碰 E12。
- **默认不伤正常并发**：默认 `max_sessions=2048` ≫ `N=103`。
- **回退开关**：`EUREKA_MAX_SESSIONS=0` → 关闭淘汰（m1_red 即此形态，且作为 RED 证据）。

## 残余
- `aep/pool.py` 的 `shard.sessions` 仍保留每个已绑定 session 的终态条目（池侧登记无删除接口）——
  B9 只解 `_sessions`；pool 侧回收需 aep 写面协调（登记为 follow-up，不在本叶写面强改）。
- 读面重建的 `executor_shard_id`/`executor_pid` 为运行时驻留字段（非 durable），重建后为 `None`（m3 已显式排除并留证）。
