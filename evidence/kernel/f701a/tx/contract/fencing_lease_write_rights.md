# fencing / lease 提交前置与写权（TX-1 草案 · V2 待批）

> 对齐 F701 核 spec §7.1（执行面/真相热面/读模型）、§九 权威层级、I-5、J3、J12。

## 一、概念

| 概念 | 语义 | 与 terminal 的关系 |
|---|---|---|
| `fencing_token` | 每 session 单调推进的栅栏版本；接管/续约至少 +1 | terminal 记录提交时 token；`terminal_fencing_token <= /state.fencing_token`；历史单调 |
| `lease_id` | 当前 active executor 的租约标识 | terminal 只能由**持有有效 lease** 的提交者写；terminal 后 lease 失效/不再允许执行 |
| `lease_expires_at` | 租约到期 | 到期前未提交 → 允许新 holder 接管；旧 holder 写入 → `TX_LEASE_EXPIRED` / `TX_FENCED` |
| `active_executor` | `{shard_id,pid,lease_id,fencing_token,lease_expires_at}` | terminal confirmed 后必须为空；若仍 active ⇒ `unavailable` + 事故 |

## 二、提交前置条件（**全部**满足才允许写 `session.terminal`）

1. 调用者持有有效 lease（未过期，且 `lease_id` 匹配当前 holder）。
2. `fencing_token == current`（真相热面当前值，不是缓存值）。
3. quiescence 证据成立：无 in-flight tool/model、`quiet_ms >= W_quiet`、`stop_ack` 与 `last_event_seq` 一致。
4. 无既有 terminal（`(session_id, type=session.terminal)` 不存在）。
5. 当前 session 流 `seq` 与 quiescence 证据中的 `last_event_seq` 一致。

任一不满足 ⇒ **显式错误，不写**（`TX_FENCED` / `TX_LEASE_EXPIRED` / `TX_STOP_TIMEOUT` / `TX_CONFLICT_TERMINAL_CONFIRMED`）。禁止"尽力写一次"或静默跳过 fence（F701 现状 `fencing` 默认静默跳过 = 必须修复项）。

## 三、接管 / 迁移

新 holder 以更高 token 接管后，**先读 terminal**：

- 已 confirmed → 拒绝执行，返回既有 terminal（`TX_CONFLICT_TERMINAL_CONFIRMED`）。
- pending → 继续本事务或 adopt，不重复写。
- 无 → 可提交，但**必须重新证明静止**。

**terminal 不因 lease 过期而失效**——它才是"已终止"的权威。

## 四、写权表（对齐 I-5）

| 角色 | 写 `session.terminal` | 写执行事件 | 写控制记录 `terminal_txn` | 读 |
|---|---|---|---|---|
| 执行面 executor | **否** | 是（message/part/tool/stop_ack） | 否 | 是（只读自身） |
| TX 编排器 | 否（只能请求提交） | 否 | 是（经真相热面） | 是 |
| 真相热面 | **是（唯一）** | 是（append-only） | 是 | 是 |
| 读模型 | 否 | 否 | 否 | 是 |
| 桥 / U0 | 否 | 否 | 否 | 是（投影） |
| UI | 否 | 否 | 否 | 是（视图） |

> 执行面发 `stop_ack` ≠ terminal；TX 不得把 executor 自述当 terminal；桥/UI 自定义终止 = 红线（E1 升级）。

## 五、并发裁决

以 `fencing_token` + 真相热面单写为准；一个事务赢得提交；其余：同 key → `TX_IDEMPOTENT_REPLAY`；terminal 已存在 → `TX_CONFLICT_TERMINAL_CONFIRMED`；旧 token → `TX_FENCED`；失 lease → `TX_LEASE_EXPIRED`；被覆盖 → `aborted(superseded)`（不写第二条 terminal）。

重叠 scope：先提交者胜，terminal 仍恰好一次。

## 六、GAP（上游依赖，V2 需知）

F701 核现状：`fencing` 默认静默跳过、`claim()` 无条件覆盖、`remove()` 硬删。TX-2/TX-6 实现前必须由 F701 主体或 TX 侧提交守卫修复；本契约按**已修复语义**定义（不得以现状缺陷为由放宽契约）。
