# C4b / G05 · P2 实现（`session/http_api.py`）

> 写面仅 `modules/模块i_EurekaProkaryon/session/http_api.py`（T-http）。未改 `config.py`（B1 并行写面）、`execution.py`、`u0_http_bridge.py`、`public/**`。

## 改动清单（行号为改后文件）

| 行 | 内容 |
|---|---|
| 9 | `import math`（Retry-After 向上取整） |
| 234-236 | `_sse_entry_guard_enabled()`：`EUREKA_SSE_ENTRY_GUARD`（缺省 1；`0/false/off/no`=关闭护栏，回退口） |
| 239-257 | `_sse_entry_budget()`：预算单点。优先 `EUREKA_SSE_ENTRY_MAX` / `EUREKA_BRIDGE_SSE_MAX_CONNECTIONS` / `U0_SSE_MAX_CONNECTIONS`，缺省 `2×EUREKA_BRIDGE_MAX_WORKERS`(24)=48；`<=0`=不设墙 |
| 259-262 | `_sse_retry_after_s()`：可计算非 0（以空闲回收节拍为下界 1s、上界 30s） |
| 370-372 | `ExecutionApp.sse_entry_budget()` |
| 374-381 | `ExecutionApp.try_sse_active_enter(budget)`：在 `_sse_active_lock` 下**原子检查+占槽**（达预算返回 False） |
| 493-519 | `_Handler._send_sse_saturated(retry_after_s)`：`503` + `Retry-After` + `EUREKA_NOT_READY` body |
| 894-920 | `_serve_sse`：写 200 响应头**之前**占槽；失败 → 503+Retry-After 并 return；200 头/超时写入失败时释放槽位（`sse_active_leave`） |
| 1022（原 921） | 删除旧 `app.sse_active_enter()`（计数改由 `try_sse_active_enter` 承载，避免双计） |

## 语义保持

- A1 连接复用（keep-alive 池）与共享 live 游标（`sse_live_cursors_*`）、flush 后推进、活动/空闲轮询、控制面唤醒——**均未改动**。
- 计数器生命周期：进入即 `+1`（原子占槽），`finally: sse_active_leave` 唯一释放；写 200 前异常有独立释放，无泄漏/双计。
- 未饱和（`_sse_active < budget`）不拒；`budget<=0`（护栏关闭）不拒。
