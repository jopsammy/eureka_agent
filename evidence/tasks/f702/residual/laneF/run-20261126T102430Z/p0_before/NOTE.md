# P0 分解（before）· laneF R-4-b

> 承 laneE 分解：`test_reports/f702/residual/laneE/run-20261126T101114Z/r4b/DECOMPOSITION.md`
> （98% 可压缩；根因 = `prewarm()` 只预热 default profile，`_tx_replay_raw_events` 用独立
> `_TERMINAL_REPLAY_TIMEOUT` profile 冷构造；预热在后台线程、`/healthz` 不等其完成）。

## 本叶 P0 复算（真 adapter + fake 核，独立进程；`before.json`）
- legacy `prewarm()` 语义复刻（`_ensure_strict_ready()` + `_get_shared_client()`，仅 default）：
  `prewarm_legacy_ms = 953.537`（health 构造 478.8 + default 构造 464.9）。
- **冷 `_tx_find_terminal_event` 首调 = 427.862 ms**，恰等于 `TERMINAL_REPLAY_TIMEOUT` client
  构造 `423.923 ms` + RTT ⇒ **构造主导（≈98% 可压缩）**。
- 复算与 laneE modeB1（`replay_cold 400.7ms = TERMINAL_REPLAY_TIMEOUT 396.5 + RTT`）同结构；
  laneC 端到端 `cold_ms=1915.792`（负载下多构造当量叠加，见 laneE §对账）。

## 不可压缩地板
- fake 核 RTT ≈ 3–4ms；真核 steady（laneC R-4 after）p50 29.7 / p95 32.9ms。
- 冷首调目标 ≤150ms：只需把 replay profile 构造移出请求路径（预热），地板即 steady。

## 修法落点（本叶已实施）
- `prewarm()` 追加预热 `terminal_replay` profile（必需）+ 可选 SSE；就绪闸门有界等待
  （`EUREKA_PREWARM_WAIT_MS`，默认 1800 ≤2000），超时置 `prewarm_incomplete`。
- 见证：`p1_after/after.json`（冷 4.725ms）、`p1_after/healthz.json`（gate 1216ms complete / gate0 0.021ms incomplete）。
