# 时间锚（A1 / A2 live 腿）

> 时钟域：本驱动进程 `time.monotonic()`（单进程单时钟）。核/桥为子进程。

## A1（terminal 投递 / 连接速率）

- `t_submit` = `POST /session/{id}/prompt` **前瞬间**（逐会话）。
- `t_terminal` = 该会话 `session.terminal` 帧被客户端 SSE 流收到的时刻（frame `_rx`）。
- `latency_ms` = `t_terminal - t_submit`（prompt 受理 → terminal 帧客户端可见）。
- **m1 空闲采样窗**：桥启动前、仅核 + 本探针 SSE 客户端在场；对**核进程自身 → inline
  gateway 端口**的 loopback 连接采样 `psutil.net_connections`（每 0.2s），
  `new_client_ports = 窗内新出现客户端端口集合 (minus baseline)`，
  `m1 = new_client_ports / window_s`。r1 主窗 30s；r2 辅窗 5s。

## A2（/state）

- `state_latency_ms` = 客户端 `GET bridge:8793/api/session/{id}/state` 端到端耗时
  （含适配层 `_tx_state_from_compat` 每次的 SSE 回放；**披露项，非 prereg m2 口径**）。
- `projection_ms` = 在 **真实 live 富化 `session.terminal` 事件**上，进程内计时
  `_tx_state_from_compat`（`_tx_find_terminal_event` 直喂真实事件，**不含 SSE 回放往返**）——
  = a2 prereg `m2_state_p95_ms`「compat->V2 /state 投影计算 p95」口径。
- `p95` = nearest-rank：`sorted[ceil(0.95*n)-1]`，n=21（r1 11 + r2 10 合并）。

## 对照

- 机制级 p95（a2 green，进程内投影） = 1.726ms（n=21）。
- 本次 live 投影 p95（21 真实完成终态） = **2.0062ms**（≤5ms）。
- live 端到端 HTTP p95（含回放） = **2007.952ms**（冷起首调 ~2.0–2.4s；稳态 ~0.51s；
  `_TERMINAL_REPLAY_IDLE_S=0.5` 主导）——**非 prereg m2 口径，单列披露**。
