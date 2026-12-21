# 四时间语义与顺序不变量（TX-1 草案 · V2 待批）

| 时间 | 定义 | 何时设置 | 不等于 | 字段位置 |
|---|---|---|---|---|
| `accepted_at` | 核 durable 受理停止意图 | 事务 `accepted` 落账 | ≠ 终止；≠ 执行已停 | `TerminalTransaction` / `TerminalEvent` / `TerminalView` |
| `terminal_at` | 终止结果**逻辑决定**时间（静止证据成立） | 生成 terminal 前 | ≠ DB 已提交 | `TerminalTransaction` / `TerminalEvent` |
| `committed_at` | terminal 事实 **DB 提交**时间 | 提交事务内 | ≠ 外部已可见 | `TerminalTransaction` / `TerminalEvent` |
| `confirmed_at` | terminal **可见性/完整性校验通过**时间 | commit + verify 屏障 | ≠ `accepted_at` / ≠ idle / ≠ abort 回执 | `TerminalTransaction` / `TerminalEvent` / `TerminalView` |

## 一、顺序不变量

```
accepted_at <= terminal_at <= committed_at <= confirmed_at
```

- 任一违反 ⇒ `integrity=corrupt` + `TX_VERIFY_FAILED` + session 视图 `unavailable`。
- **fast path** 允许 `accepted_at == terminal_at`（同毫秒），但**字段语义与记录仍分离**；schema 强制 `fast_path=true ⇒ pending_at 非空`。
- 校验口径：ISO-8601 UTC 字符串按字典序即时间序（统一 `Z`、固定位数毫秒）。
- 离线判据：`tests/tx1_contract_redgreen.py` G9（合法侧单调）+ R5（反事实倒序必须红）。

## 二、语义纪律（防"把受理当终止"）

1. `accepted_at` 只证明"核接下了停止请求"；`/state` 在 accepted 后必须 `terminal.status ∈ {pending, none}` 且 `terminal_confirmed=false`（schema 强制）。
2. `confirmed_at` 只能从 `/state.terminal.confirmed_at` 或 `TerminalEvent` 读取；**不得**由客户端计时、SSE 静默、`busy=false` 推导。
3. `confirmed` 布尔 = `status=confirmed ∧ integrity=verified`；**不得只看 `confirmed_at` 非空**（schema 强制 confirmed 态下两者同时成立）。
4. 消费方判定终止的唯一判据链：`TerminalView.confirmed === true`（其蕴含 `status`/`integrity`）；`SessionStateView.state === "terminal"` 为其等价投影。

## 三、时钟纪律

- 超时判定用**单调时钟**；时间戳用**真相热面提交时钟**。
- 跨进程/跨 session 不用 wall clock 比因果：顺序一律 `seq` / `fencing_token` / `causation_id`。
- 恢复路径重放时不得重新生成时间戳（adopt 既有 terminal 的时间）。

## 四、可观测性（与 BP/IS 的接口约定）

- BP 必须原样透传四时间（缺失显式 `null` + reason），不得改义/改名。
- IS 只在 `confirmed=true` 时显示"已终止"；`pending`/`stopping` 显示"停止中"；`failed`/`unavailable` 显示"未确认/不可用"。
