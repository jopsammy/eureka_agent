# E2-LIVE 口径更正（append-only，不改原 verdict）

- 时间：2026-11-26
- 来源：face-B leader 复核 + GN-004 独立观察（`ses_de9bbcf20ffepmGhcln3GyIf1o`）观察项 F-3。
- 原表述（保留原文，不删）：`run-20261126T045041Z/verdict.md §7-1` 将 `/api/event?session_id=` 的跨会话原始 durable 帧称为「跨会话帧泄漏」，并建议桥面 owner 立项核查。
- **现行口径（取代该措辞）**：该行为是**既有全局透传设计**，非缺陷。
  - 证据：`modules/模块0_核适配层/u0_http_bridge.py` `_handle_sse` docstring（约 7961-7967）：「`session_id` 参数可选……缺省 = 全局透传订阅（主进程单条订阅 + 内存 Map 分发，连接 O(1)）；携带时仅保留治理定向投递注册……**核事件一律全局透传，不再按 session 过滤**」（2026-08-25 方案C 传输层）。
  - 因此 `session_id` **不作核事件过滤**；消费侧应按帧内 `data.sessionID` 过滤。
  - 测量侧影响：E2-LIVE 已按 `data.sessionID` 过滤后再计时，**C′ 与写放大数值不受影响**（GN-004 盲复算差全 0）。
- 处置：不立新点、不修代码；本文件为该证据目录的口径指针。
