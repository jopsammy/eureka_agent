# f28 WP5 · 跨层幂等贯通（机制 ↔ 桥）

- 时间：2026-11-01
- 范围：机制层 `capability_keys.py` ↔ 桥层 `u0_session_capability_bridge.py`
- 渲染层（WP3/WP4）**无授权写面**（f28 渲染层文件不在本车道写面清单）→ 三处同源仅覆盖两处。

## 通道 A
- 命令：`python -m pytest modules/模块0_核适配层/test_f28_cross_layer_idempotency.py -q`
- 退出码：0；汇总行：`8 passed, 1 skipped in 0.49s`

## 红先证（两跑）
- 命令：`F28_WP5_RED_FIRST=1 python -m pytest ... -k red_first -q`
- 退出码：1（期望非 0）；证据 `red_first.txt`
- 反事实：compact 桥路径期望 `/compact`（真实为 `/summarize`）→ AssertionError。

## 判据
1. 机制/桥能力清单集合相等（无漏无余）。
2. 桥层源码不含 `cap.` 字面量（不自拼键）。
3. 桥层键 == 机制层派生键（同函数结果）。
4. 重复请求收敛（同键同路径）。
5. 创造型 request_id 收敛/分叉。
6. compact 对外 id 与核路由名显式映射。
7. 缺派生器 / 键不一致 → 抛错（不静默兜底）。

## 未闭合
- 渲染层 → 桥端点的幂等键透传未实现（WP3/WP4 阻塞于写面授权）。
- 桥层**持久化幂等账本**未实现（W0 §五 建议分工，需架构确认）。
- 桥端点未接入 `u0_http_bridge.py` 实际 handler（需 f28 WP2 收口授权）。


---

## 2026-11-04 ??????

- ??????????????????????? fork ????**???**?
  - ???? `u0_capability_ledger.py`???? = `??3.capability_keys`?append-only JSONL??
  - ??? fork ? `X-Eureka-Request-Id` / `X-Eureka-Idempotency-Key`?
- ???? key ?? fork ? ?? child?????? child???????? = `test_reports/f28/w1/clean_20261103/channel_b_live.json` + `private_bridge_red_first.json`?
- **C6 ??????**??????????????????? UI ???? dev-26 `kernel/bridge fetch failed` ????
