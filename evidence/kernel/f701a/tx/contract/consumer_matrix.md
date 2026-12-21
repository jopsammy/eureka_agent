# 消费者矩阵（TX-1 草案 · V2 待批）

> 目的：把"谁能读什么、谁不得写什么"钉成表，供 BP/IS/INT 对齐，并作为 **IA-5 单一真相 / AD-3 对账** 的检查式。
> 记法：**✓** 允许；**✗** 禁止；**△** 仅经 `TerminalView`/`SessionStateView` 投影（不得直读控制记录）。

## 一、对象粒度

| 对象 | 是否 durable | 是否真相 | 允许读 | 允许写 |
|---|---|---|---|---|
| `session.terminal`（`TerminalEvent`） | 是 | **终止真相** | BP（投影）、IS（经 BP）、INT（对账）、F34/TAIL（只读） | **真相热面（唯一）**；TX 编排器只能请求 |
| `terminal_txn`（`TerminalTransaction`） | 是 | 控制面事实 | TX、真相热面、恢复器、INT（只读对账） | TX 编排器（经真相热面） |
| `/state`（`SessionStateView` / `TerminalView`） | 否 | 派生 | BP、IS、INT、TX-3 自测 | 读模型（重建），不得反写 |
| `TerminationRequest` | 否 | 命令 | TX | 客户端/上游（请求方） |

## 二、逐消费者

| 消费者 | 可消费字段 | 不得消费 / 不得做 | 冻结门 |
|---|---|---|---|
| **TX-2** 真相写入 | `TerminationRequest`（scope/cascade/expected_*）、quiescence 证据、fence/lease | 不得自造 scope（须用快照）；不得写第二 terminal | TX-1（本契约） |
| **TX-3** 状态投影 | `TerminalTransaction` 五态 + 四时间、terminal 事实 | 不得接受 accepted=confirmed；不得由 idle 推导 | TX-1 + TX-2 |
| **TX-4** scope/cascade | `TerminationRequest.scope/cascade`、树注册表（只读） | 不得隐式扩树；不得为 missing 伪造 terminal | TX-1 + TX-2/3 |
| **TX-5** replay | `TerminalEvent`、`seq`、`after_seq`（排他） | 不得重放造 terminal；读模型不得当真相 | TX-1 + TX-2/3 |
| **TX-6** fence | `expected_fencing_token`、`/state.fencing_token`、lease | 不得静默 claim；AEP 并行不是终止解法 | TX-1 + TX-2 |
| **TX-7** 接口 | 全部公开字段 + 错误码 + 兼容面 | 不得让消费者定义核字段；不得双写 | TX-1..6 |
| **BP** | `TerminalEvent` 的 `reason/cause/error_code/forced/accepted_at/terminal_at/confirmed_at/seq/event_id/terminal_id/scope_kind/cascade_*`；`/state` 的 `state/terminal/terminal_confirmed/fencing_token/last_event_seq`；`replay.after_seq`；active set | ✗ `terminal_txn` 内部字段（除 `/state` 暴露的 pending 视图）；✗ 内存状态；✗ DB 表直读；✗ 客户端计时；**不得**自造 `confirmed_at`、不得把 accepted 当 terminal、不得用 idle 推断、不得写 terminal、不得丢字段、不得双写/双库、不得把未知状态吞成成功 | TX-CP1（V2）→ BP-CP1 |
| **IS** | **BP 投影的**最小 `TerminalView`：`status/confirmed/confirmed_at/reason/terminal_event_id/scope/cascade`；`SessionStateView.state`（经 BP `/state`） | ✗ `terminal_txn`、✗ fencing 内部历史、✗ 兼容合成字段作为确认依据；**不得**乐观终止、不得本地写 confirmed、不得 `stale=true` 时用本地超时补 terminal | BP-CP1 |
| **INT** | 全部只读 + 对账三方（事件/DB/`/state`） | 不得改契约；不得把对账差异写成产品绿 | 各支线 CP |
| **F34 / TAIL（R14）** | 只读证据 + 终态语义结果 | 不得写 TX 契约；R14 外置，不属 TX 闭合条件 | FC6 |
| **既有 f39 集群终止记录路径**（`subagent_cluster_actions` 2.0.0 / `root_terminal_record` 2.0.0） | 见 `alignment_existing_termination_contracts.md` | **不得**把产品侧 `TerminalRecord` 当核真相；native 路径下 `evidence.kind=idle_confirm` 不得作为 confirmed 依据 | V2/V3（BP 侧裁） |

## 三、单向流（禁止第二产品路径）

```
TerminationRequest → TX(核) → session.terminal → BP 投影(TerminalView+/state) → IS(展示)
```

- TX → IS 直连**仅限契约测试**，不得成为产品路径。
- 任何"UI 先显示已终止、核稍后确认"= 乐观终止（L-2，违规）。
- 任何"桥把 pending 压成 idle"以兼容旧消费者 = L-3（违规）。

## 四、机器可判的消费纪律（供 TX-7 契约测试）

0. **下游必须先调 `validate_contract.validate_payload(kind, doc)`**（规范性语义校验器：schema + 四时间顺序 + 计数/集合不变量），空错误列表才可消费。只调 JSON Schema = 放过计数不齐/时间倒序（review/B 已实证）。
0.1 **C-1 锁定（Q3=B）**：f39 `TerminalRecord` 形态的记录，native（`source=kernel`）确认**必须**有核 terminal 证据（`evidence.kind ∈ {kernel_terminal, kernel_terminal_event}` 且带 `terminal_event_id`/`terminal_id`）；**`idle_confirm` / `idle` / `busy=false` / 本地计时永不构成 confirmed**（`validate_contract.native_confirm_evidence_errors`，见 `c1_idle_confirm_lock.md`）。compat 路径必须 `confirmed=false`、`confirmedAt=null`。
1. BP/IS 代码中不得出现对 `terminal_txn` 的读写路径。
2. BP/IS 不得从 `busy=false` / SSE 静默 / 本地计时推导 `confirmed`。
3. `TerminalView.source=bridge_compat ⇒ confirmed=false`（schema 已强制；运行期须同样）。
4. 兼容视图缺字段必须显式 `null` + reason，不得省略键。
5. `scope.targets[]` 为逐目标状态源；计数四字段是派生投影，**不得**由消费方各自重算后覆盖。
