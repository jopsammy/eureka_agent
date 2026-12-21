# C4b / G05 · P0 现状取证（改前等价：guard off）

> run：`test_reports/f702/c/c4b/run-20261125T170533Z/`
> 证据：`p0/forensics.json`（经唯一入口 `test_entry_adapter.py`，case `c4b-forensics` PASS，wall 0.596s）。

## 改前行为（`EUREKA_SSE_ENTRY_GUARD=0` 逐字节等价旧代码）

| 项 | 观测 |
|---|---|
| 预算设置 | `EUREKA_SSE_ENTRY_MAX=1`（故意压到 1 以强制触发） |
| 占 1 连接 | status=**200** |
| 再开第 2 连接（超预算） | status=**200**（**无拒绝**） |
| `Retry-After` 头 | **缺失**（`null`） |

结论：改前 `_serve_sse` 无入口预算护栏——超预算不拒、503 无 `Retry-After`；饱和时只能被动等 OS/线程耗尽（10048/churn）。

## 缺省预算复算（静态）

`_sse_entry_budget()` 缺省不读 env 时 = `2 × EUREKA_BRIDGE_MAX_WORKERS(24)` = **48**，与 C4a `u0_capacity_params.SSE_MAX_CONNECTIONS`（缺省 2×worker）同口径；不跨模块 import（守模块边界），运行期以同一 env 名（`EUREKA_BRIDGE_SSE_MAX_CONNECTIONS`/`U0_SSE_MAX_CONNECTIONS`）对齐。
