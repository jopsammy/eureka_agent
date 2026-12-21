# 事故调查共享基线（2026-12-17 重启后委派/运行态异常）

## 现场证据（只读冻结，位于 test_reports/incident_20261217_restart_delegation/raw/）
- session_main_state.json / session_main.json：主会话 ses_k2wqv4ykh6vmzbqhfwrs57py（Cherry session_1797491930006_22ecwt7mt）state=terminal seq=2627 terminal_reason=interrupted lifecycle=interrupted liveness=active resumable=true terminal_resumable=true run_id=rs0 terminal_event_id=evt_5693566c63ba4e2f902a9c3e updated_at_ms=1797516974136
- session_status.json：401 会话快照；子会话 ses_vuvcq2khqkvmc4hmoiunxbnb = idle/lifecycle=interrupted/terminal_resumable=true；ses_66yued26pu4c52gh6oj5dev5、ses_4y6lhdjyzlfwzy4mqbktex6m 等 = idle/lifecycle=completed
- sessions_list.json：内核会话列表
- app_log_filtered.txt：app.2026-12-17.1.log 关键行（F19 R4a restore emitted / backfill done / stream chunk dropped / 闸门跳过 / watchdog 等）
- bridge_log_filtered.txt：bridge.log 关键行（after_seq=2626 不前进、/state 轮询、governance child status 轮询）
- ring_snapshot.json：blackbox ring_1797517443134.json（22:24 快照；含 delegation.children/sampledFrom=recent_main_fallback、tree、eventTail、stateTimeline、rendererProbe）
- agents_db_readonly.json：agents.db 只读查询（首轮 SQL 因列 title 不存在失败，需按真实列重查：id, agent_session_id, parent_session_id, name, workspace_key, source 等）
- bridge_healthz.json：桥 healthz

## 已知约束
- 严禁重启/终止任何现有进程（Cherry electron / 核 23336 PID 20648 / 桥 8770 PID 16856 等）；不得改写运行中 DB 与 D:\视频剪辑模块；只读调查。
- 写面：cherry-studio-v1.9/src/**（须先登记 cherry-write-surface.md 逐文件行）、modules/**、.trae/documents/**、test_reports/**。禁写 public/**、.eureka/**、.trae/rules/**、根 AGENTS.md、current-note.md。
- 测试：Cherry `python run_pnpm.py ...` cwd=cherry-studio-v1.9（先确认 run_pnpm.py 位置/用法）；Python 用 D:\miniconda3\python.exe。
- 证据结论必须带 file:line 与原始证据路径；按 已证实 / 推断 / 当前不可判定 三值标注。

## 三线分工
- A（renderer 呈现面）：未知子会话/正在委派/停止按钮/运行条/主会话消息与首条指令异常、restored 幂等、unknown 兜底、canonical 四轴在 renderer 消费。
- B（Cherry main 恢复/写回/状态映射面）：F19 R4a restoreDelegationBlocksForView、backfill、canonicalAxes interrupted(resumable) 映射、relay/coordinator、registerChildSession、message hydration/DB 写入、当日 BA 会话侧栏工作区过滤改动。
- C（桥/内核/blackbox SSE 与重放面）：游标卡 2626 原因、重放帧是否当 live、事件顺序/时间戳、子会话终态与 terminal_resumable 语义、blackbox ring 事件。
