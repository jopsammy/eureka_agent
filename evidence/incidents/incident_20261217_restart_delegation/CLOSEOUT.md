# Incident 20261217 重启后委派/运行态异常 — 收口摘要

- 现场与三线调查：A_renderer_findings.md / B_main_findings.md / C_bridge_kernel_findings.md
- 独立复核：verify/independent_verify_report.md（结论 PASS；运行时端到端闭合需重启后活测）
- 变更档：`.trae/documents/20261217_模块0_重启后委派运行态异常精准修复.md`
- 构建：`build_out.log`（electron-vite build rc=0，16.86s；out/main/index.js mtime 22:43:10 含 skippedRoot/EUREKA_CHILD_SESSION_BUSY；out/renderer 含 preserveReplayMark）

## 复核后回修（lead）
- 采纳复核问题 1：`u0_http_bridge.py` 将 `_is_old_replayed_raw` 判定移到 `_accept_raw` 之前——被丢弃历史帧不再推进 `last_seen_event_id`/`raw_cursors`/`_seen_raw_ids`；重跑 `test_bridge_tail_replay_filter_20261217.py` + `test_bridge_global_sse_tail.py` = 19 passed。
- 采纳复核问题 3 部分：`router.py` 增加首次 catch_up 失败（rounds=0 空页且 meta 空）fail-closed；重跑 tail 测试通过。

## 残余（未闭合，登记主线程/人类）
1. 设计分叉未改：内核 W2 stale-busy heal 写 interrupted(resumable=true) 不入 resume 队列（分叉2=A） vs Cherry C1 映射 interrupted(resumable=true)→running/等待自动续跑（2026-12-15 冻结）→ G-B4 类子会话永久 running / 停止后核真相仍判 running。需人类裁决。
2. 生效条件：内核与桥改动需重启内核/桥生效；Cherry 已重建 out/ 需下次重启 Cherry 生效；本次未重启任何进程，运行时效果待活测。
3. 证据缺口：主会话首条指令异常（缺 GetHistory 首帧原文/触发源）；停止按钮常驻（缺 renderer runIntent/hasActiveAssistant 运行时快照）。
4. 复核问题 2/4/5 边界（>24h 年龄豁免/时钟偏差、tail_fresh+prelude 组合、restored running 无 fact 重开）已记录待后续加固。
