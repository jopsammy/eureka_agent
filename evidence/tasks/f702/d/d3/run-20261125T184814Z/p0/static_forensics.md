# D3 P0 现状（改前）· 看门狗证据源 + 失败关闭基线

> run = `20261125T184814Z`。改前 EAS sha256 = `C882ED87E23D757818C6F0CB9419BE53125F61B8FBC44DE77CEA1668761C5C37`。
> 本 P0 取证 = 只读静态定位（对照 D-pre `test_reports/f702/d/pre/run-20261125T163050Z/d3.md`）。

## 1. 改前证据源 = 重放 `/message`

| 位置（改前行号） | 内容 |
|---|---|
| `EAS:1682-1688` | 看门狗注释：无事件窗口到期 → 主动对账（注释明示端点 `GET /api/session/:sid/message`） |
| `EAS:1873-1913` | `private async reconcileTurnState(...)` |
| `EAS:1878-1882` | `this.requestJson('/api/session/${kernelSessionId}/message', ...)` —— **整段消息重放** |
| `EAS:1885-1905` | 取末条 assistant 消息 → `readMessageFinishValue`（tool-calls⇒busy / 其余⇒completed） |
| `EAS:1899` | 无本回合 assistant ⇒ `stalled` |

## 2. 失败关闭基线（已具备，D3 保留）

| 位置 | 分支 |
|---|---|
| `EAS:1738-1744` | `stalled` → `settleReject`（核侧无本回合活动，失败关闭） |
| `EAS:1746-1755` | `busy` 且 `busyWindows≥TURN_WATCHDOG_MAX_BUSY_WINDOWS(20)` → `settleReject` |
| `EAS:1759-1767` | `unreachable` 且 `unreachableRetries≥TURN_WATCHDOG_MAX_RETRIES(3)` → `settleReject` |
| `EAS:1906-1912` | 对账读取异常 → `return 'unreachable'` |

## 3. 常量语义（承接 D4）

`EAS:115-125`：`TURN_WATCHDOG_IDLE_MS(90s)` / `TURN_WATCHDOG_MAX_RETRIES(3)` / `TURN_WATCHDOG_RETRY_BASE_MS(1s)` /
`TURN_WATCHDOG_MAX_BUSY_WINDOWS(20)` / `TURN_RECONCILE_TIMEOUT_MS(10s)`。D3 不改这些常量。

## 4. P0 → 改动映射

- 证据源：`/api/session/:id/message`（:1879）→ `/api/session/:id/state`（canonical，`parseKernelSessionStateData` 校验）。
- 四态映射改按 canonical `state`/`terminal`/`terminal_confirmed`；**全部失败关闭分支与常量原样保留**。
- 删除仅服务于旧映射的 `readMessageFinishValue`（`EAS:3158-3169`，改前）。
