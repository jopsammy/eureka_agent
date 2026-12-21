# RUNTIME_DIAG — R17 dev-70 kernel 10048 / SHARD_DOWN / 孤儿 shard（只读取证）

> 生成：`_runtime/runtime_diag.json`（同目录）。本文件为证据摘要 + 候选根因。**探测/候选**，非结论；
> 结论以代码 file:line + 日志行 + 修复后复测为准。

## 1. WinError 10048 的实际 traceback 路径（file:line）

证据：`test_reports/r17/arms/clean/kernel-data-70/logs/kernel_r155f_70.log`
（10048 ×18 / `EUREKA_SHARD_DOWN` ×6 / `WinError` ×28；首个 10048 在 L58 区块）。

完整链（自下而上）：

```
socket.py:56   create_connection → sock.connect(sa)
               OSError [WinError 10048] 每个套接字地址只允许使用一次（建连时本地临时端口分配失败）
urllib/request.py:1322 do_open → URLError 10048
session/event_port.py:355  _get  → urllib.request.urlopen(request, timeout=...)   # 每调用新建 TCP
session/event_port.py:360  _get  → raise ExecutionError("EUREKA_SHARD_DOWN", ...)
session/event_port.py:331  fetch_events → self._get("/internal/event/query", ...)
session/router.py:1115     fetch_events → self.port.fetch_events(...)
session/http_api.py:758    _serve_sse  → service.fetch_events(...)
session/http_api.py:790    _serve_sse  while 循环 → time.sleep(0.05)          # 50ms/连接 高频轮询
```

**定性**：这不是端口绑定冲突，而是**客户端临时端口耗尽**——SSE 每 50ms 轮询一次事件面，
每次都经 `event_port._get` 用 `urllib.request.urlopen` **新建一条到内核进程内 WriteGateway 的 TCP 连接**；
短连接在 TIME_WAIT 中累积，临时端口池耗尽后 `connect()` 返回 10048，被 `event_port.py:360` 归类为
`EUREKA_SHARD_DOWN`。**该路径未复用**专为此写的 `HttpKeepAlivePool`
（`session/http_keepalive.py`，其 docstring 明写动机即 WinError 10048）；该池只接在 `router._http`（`router.py:188/371`）。

## 2. 孤儿 shard / TIME_WAIT 证据

- `aep.shard_worker` 进程：**246 个**，**全部父进程已死**（parent_alive=False），总 RSS ≈ 447MB。
  这些是历次 `kerneldied`（例：`_ABORTED_N21V15_kerneldied_20261123T1301`）后泄漏的 shard 子进程：
  段间重启只按记录 dev/kernel PID 清理，未清 kernel 派生、随后被孤立的 shard。
- 连接状态快照：`TIME_WAIT` ≈ 55–78（随轮询波动），`LISTEN` 282（含 246 个孤儿 shard 的监听口），
  `ESTABLISHED` 68。完整计数与孤儿 PID 列表见 `runtime_diag.json`。
- 影响：孤儿 shard 占端口/内存但**无任何 ESTABLISHED 客户端**（父死即不可达）；真正的稳态杀伤来自
  第 1 节的高频短连接 churn。

## 3. shard 池参数现状

- `PoolConfig` 默认（`aep/pool.py:132-152`）：`mode=adaptive` / `min_shards=1` / `max_shards=8` /
  `target_sessions_per_shard=16`。
- `initial_n()`（`pool.py:273-288`，adaptive）：`max(min_shards, min(declared_target, max_shards-1))`；
  `declared` 为 None 时 `declared_target=max_shards=8` → **initial_n = max_shards-1 = 7**。
- 证据：内核启动首行 `[exec] listening http://127.0.0.1:23342 shards=7 state=ready`。
- `start_dev.build_prokaryon_kernel_env` 会 `pop` 所有 `EUREKA_AEP_*` 覆盖键（`start_dev.py:1866-1867`），
  故走默认。13 会话 / target 16 → 本需 1 shard，但 adaptive headroom 公式在启动即铺 **7 个 shard 进程**，
  放大了进程/连接面。
- `kernel_config_70.json` 仅 host/port/db/offset/lease_ttl；shard 池参数确实来自 env/config（此处默认）。

## 4. 候选根因（candidate，非结论）

1. **[主] event_port 读面不复用连接** → SSE 50ms 轮询把临时端口打满 → 10048 → `EUREKA_SHARD_DOWN`。
2. **[辅] 孤儿 shard 泄漏**：kerneldied 后不清理 shard 子进程，累积 246 个，占端口/内存。
3. **[辅] shard 池过度预热**：adaptive 对 13 会话铺 7 shard，连接面放大。
4. **[观测] V15 失败主类** `preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent`（17 例）
   对应「执行中核进程消失」：与 1/2 的压力叠加一致；`_ABORTED_N21V15_kerneldied` 日志未见 Python 致命栈
   （内核日志尾部为正常 `[cold]` 轮），归因为「进程消失、确因未断言」——不写死。

## 5. 处置（见 rules-6 变更档 `20261123_模块0_kernel_10048_稳定化.md`）

- 产品最小修：`event_port._get` 改用 `HttpKeepAlivePool` 复用（消除 10048 churn）。
- 器械：建树 `R17_TREE_CHILDREN=3`（10 节点）；段间/批量启动 reap 孤儿 shard（父死+无 ESTABLISHED）；
  readiness 增加「shard owner/端口一致性」第三面。
- 复测：smoke ≥6/8 → n21 V16 valid_n≥21；观测本 run 窗口 10048/SHARD_DOWN 计数应降为 0。
