# 终止事务状态机（TX-1 契约草案 · V2 待批，未冻结）

> **对象**：`TerminalTransaction`（durable 控制记录，aggregate `terminal_txn:<id>`）。
> **机器可读正本**：`state_machine.json`（转移/守卫/冲突）。
> **独立对照物**：`oracle/transitions_expected.json`（人工按 TX spec §4.2 转移表逐行转写，5×5 = 25 对；测试断言与 `state_machine.json` 完全一致）。
> **边界**：本状态机只管**事务**；终止真相是 `session.terminal`（`TerminalEvent`）。控制记录不属于 session 执行流，**不计入 post-terminal**。

## 一、五态

| 状态 | 含义 | 终态 | 允许下一步 |
|---|---|---|---|
| `accepted` | 已 durable 受理；目标集已解析；fencing 已记录 | 否 | `terminal_pending` / `confirmed`（仅 fast path）/ `aborted` / `failed` |
| `terminal_pending` | 执行静止证据成立；terminal 提交中/待校验 | 否 | `confirmed` / `failed` |
| `confirmed` | terminal fact 已提交且校验通过（**这才是终止**） | 是 | 无（只读/幂等回放） |
| `aborted` | 未产生 terminal 即结束（无效/被取代/取消） | 是 | 无（新请求须新事务） |
| `failed` | 无法产生/确认 terminal（超时/失栅/提交或校验失败） | 是（本事务） | 无；session 真相由恢复/其他事务读回 |

## 二、合法转移与守卫

| # | 从 | 到 | 守卫（全部满足才允许） | 必须落证据 | 违反 → |
|---|---|---|---|---|---|
| T1 | `accepted` | `terminal_pending` | `G_QUIESCE`：lease 有效 ∧ token==current ∧ 无 in-flight tool/model ∧ `quiet_ms >= W_quiet` ∧ `stop_ack` 与 `last_event_seq` 一致 | `pending_at`、`quiesce_evidence` | 证据不足 → 保持 accepted 至截止，或 `failed(stop_timeout)` |
| T2 | `accepted` | `confirmed` | `G_FAST_PATH`：同一原子事务内完成 pending 证据 + commit + verify，且 `pending_at` 已记录 | `fast_path=true`、完整四时间戳 | 未记录 pending → `TX_INVALID_TRANSITION` |
| T3 | `accepted` | `aborted` | `G_ABORT_CAUSE`：无效 scope / 未授权 / 目标不存在且 fail_closed / 被已确认 terminal 取代 / pending 前取消 | `cause`、`finished_at` | 已进入 pending → `TX_INVALID_TRANSITION` |
| T4 | `accepted` | `failed` | `G_FAIL_PRE_COMMIT`：停止截止超时 / lease 丢失 / 提交前不可恢复错误 | `cause`、`last_error`、`finished_at` | 不得转 `confirmed`（同事务） |
| T5 | `terminal_pending` | `confirmed` | `G_COMMIT_VERIFY`：commit 成功 ∧ 可见性/完整性校验通过 ∧ token==current ∧ 无既有 terminal | `terminal_id`、`terminal_event_id`、`committed_at`、`confirmed_at` | 校验失败 → `failed(verify_error)` |
| T6 | `terminal_pending` | `failed` | `G_COMMIT_OR_VERIFY_FAIL`：commit 失败 / verify 失败 / 提交窗口 lease 丢失且无法恢复 | `cause`、`last_error` | 若 commit 实际成功 → 恢复必须 **adopt**，不得二次写 |

> 合法转移数 = **6**（唯一真值见 `state_machine.json`；与 oracle 25 对矩阵逐对比对）。

## 三、非法转移（必须显式失败，不得静默）

| 情形 | 结果 |
|---|---|
| `terminal_pending` → `aborted` | `TX_INVALID_TRANSITION`（pending 后只能 confirmed/failed） |
| `confirmed` / `aborted` / `failed` → 任意 | `TX_INVALID_TRANSITION` |
| 任意 → `accepted` | `TX_INVALID_TRANSITION`（accepted 只能由新建事务产生） |
| `confirmed` 后再写 terminal | `TX_CONFLICT_TERMINAL_CONFIRMED`（返回既有 ref；不覆盖） |
| terminal 后追加执行事件 | `TX_POST_TERMINAL_REJECTED`（事件计数不变，记 `late_append_rejected`） |
| 无有效 lease/fencing 写 terminal | `TX_FENCED` / `TX_LEASE_EXPIRED` |
| 同 key 不同 payload | `TX_IDEMPOTENCY_MISMATCH` |
| scope 含未知/未授权/跨树 id 且 fail_closed | `TX_NOT_FOUND` / `TX_PERMISSION_DENIED` / `TX_INVALID_SCOPE` |
| terminal 内容 hash 与既有不一致 | `TX_CONFLICT_TERMINAL_CONTENT`（完整性事故；升级） |
| 超时后自动判成功 | 禁止：`TX_STOP_TIMEOUT` + 视图 `unavailable` |

## 四、幂等回放（不是状态转移）

- **命令幂等键**：优先客户端 `request_id`；缺省 `sha256(canonical_json(request \ {requested_at}))`；唯一约束 `(session_id, idempotency_key)`。
- 同 key + 同 payload → `TX_IDEMPOTENT_REPLAY`：返回既有事务当前状态，**不新增事件、不推进状态**。
- 同 key + 不同 payload → `TX_IDEMPOTENCY_MISMATCH`：拒绝，不覆盖。
- **terminal 幂等**：`terminal_id` 唯一；每 session 至多一条 `session.terminal`；`event_id` 唯一；`(session_id, seq)` 唯一。

## 五、并发裁决（单写者 + fence）

1. 以 `fencing_token` + 真相热面单写为准；一个事务赢得提交。
2. 同 key → `TX_IDEMPOTENT_REPLAY`；不同 key 且 terminal 已存在 → `TX_CONFLICT_TERMINAL_CONFIRMED`（返回既有 ref）。
3. 旧 token → `TX_FENCED`；失去 lease → `TX_LEASE_EXPIRED`。
4. 被更强/更早事务覆盖 → `aborted(cause=superseded)`，**不写第二个 terminal**。
5. 重叠 scope：先提交者胜；terminal 仍恰好一次。

## 六、崩溃恢复（幂等；不新增第二条 terminal）

1. 先查 terminal：`(session_id, type=session.terminal)`。
   - 存在且内容一致 → **adopt**（记 confirmed）或 `aborted(superseded)` + 返回既有 ref；**绝不二次写**。
   - 存在但 hash 不一致 → 完整性事故：`failed` + 升级，不得覆盖。
2. 无 terminal：lease 有效且 executor 仍 active → 继续等待/推进（不重复发 stop）；lease 过期 → 更高 token 接管，先验证静止，可则提交，不可则 `failed(stop_timeout)`。
3. pending 无 commit 结果：重读 DB；存在 → adopt；不存在 → 有效 lease 下重试提交（旧 token 写入必须被拒）。
4. cascade 中断：逐子读 durable 子 terminal；confirmed 子不重终止；pending 子继续；缺失子按 `on_missing`；父 final 结果写 `cascade_report`。
5. 恢复幂等证明：同一崩溃点重复恢复 N 次，`terminal_count` 始终 1；事务状态单调不回退；`seq` 不空洞。

## 七、时间不变量

- `accepted_at <= terminal_at <= committed_at <= confirmed_at`；任一违反 ⇒ `integrity=corrupt` + `TX_VERIFY_FAILED` + `state=unavailable`。
- fast path 允许 `accepted_at == terminal_at`（同毫秒），但**字段语义与记录仍分离**（schema 强制 `fast_path=true ⇒ pending_at 非空`）。
- 超时用单调时钟；时间戳用真相热面提交时钟；跨进程因果用 `seq`/`fencing_token`，不用 wall clock 排序。

## 八、终态不可变

`session.terminal` 一旦写入，任何字段不得覆盖；修正只能新增审计记录（**非** session 执行流），不得改写 terminal。
