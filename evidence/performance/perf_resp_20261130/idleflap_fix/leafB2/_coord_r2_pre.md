
## idle-flap 语义修复落地 · 第2轮（2026-12-01）
> 发起：idle-flap 修复分支（部署叶 B · 第2轮）。第1轮活体 FAIL 根因 = 经 HTTP 读 `counters` 自身 `enter()` 使 `queue_depth` 恒≥1、depth-gate 失效；leafA2 已修 `event/gateway.py`：`_serve` 不再对读请求 enter/exit，`counters.enter()/exit()` 收窄到 `_op_append`/`_op_terminal`（仅事件写在途计）。本轮必须重启 **guardian + kernel 两者**，才能同时加载 **guardian `write_plane_ok` depth-gate（iter1）** 与 **gateway 读不计数（iter2）** 两份新代码。

- **影响面（共享资源）**：共享核 23336（prokaryon）`/api/session/*` 秒级不可用 + 活动会话面重置（已知语义）；**共享桥 8770 不重启**（核短暂下线期 kernelChannel down→up 自动重连）；dev 5173 / Cherry 不动；**他路共享核活测请避让（本通告=协同锚点）**。
- **执行方式**：`test_reports\perf_resp_20261130\wave2\_lead_restart_kernel.py`（读 key→os.environ，不打印；`u0_kernel_standalone --restart --port 23336 --backend prokaryon --truth-db … --provider-contract … --model-ref Cherry-deepseek/deepseek-v4-flash --wait-ready 50`）。**只按精确单 PID 停旧 guardian/核（不树杀/不按名）**，gate-denied 时 ≤90s 有界重试至 ready。
- **回滚（单步）**：还原 `event/gateway.py _serve` 的 enter/exit 包裹 + 移除 `_op_append/_op_terminal` 内 enter/exit；还原 `kernel_guardian.py ProkaryonBackendStrategy.write_plane_ok` depth-gate（回旧「lag>max 即 half_dead」）；再 `u0_kernel_standalone --restart`。
- **重启前快照**：guardian **21100** / 旧核 **39160**（旧 gateway，idle `queue_depth=1`）；avail≈13.2GB（>6144）；events log 6934 行。
- **结果**：（下方「### 结果（第2轮）」追加）
