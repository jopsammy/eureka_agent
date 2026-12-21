eureka 黑盒诊断导出包
====================
导出时刻: 2026-09-29T10:34:02.054Z
主进程 uptime: 00:02:41
schema 版本: snapshot 1.3.0 / ipc 1.2.0
dist md5: blackbox=8c51b832ccf38cc2e2db3743fb655f0f idePanel=df35e4c16f703e234f2f77004c4a809e

链与链线
--------
链线形态: broken（PULSE AGE=null，T_path_ok=1500ms，判定时刻 2026-09-29T10:34:02.054Z）
注: PULSE AGE 为渲染层本地计时（I5）；null = 渲染层未上报（fail-closed，不伪造——1.3.0 起由 blackbox:renderReport 通道填充）。
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T10:34:01.664Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-09-29T10:34:01.664Z
链位 3 桥 BRG: IDLE，末次应答 3ms，asOf 2026-09-29T10:34:01.664Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T10:34:01.664Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-09-29T10:34:01.664Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T10:34:01.664Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-09-29T10:34:01.664Z
桥 BRG: IDLE，末次应答 3ms，asOf 2026-09-29T10:34:01.664Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T10:34:01.664Z
监 WCH: ABSENT，末次应答 —，asOf 2026-09-29T10:34:01.664Z，启用条件: watcher_host_enabled===true
启 DEV: UNKNOWN，末次应答 —，asOf 2026-09-29T10:34:02.054Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: probe_not_run（探针未跑）
U1: UNKNOWN，末次活动 null，原因: probe_not_run（探针未跑）
U2: UNKNOWN，末次活动 null，原因: probe_not_run（探针未跑）
U3: UNKNOWN，末次活动 null，原因: probe_not_run（探针未跑）
U6: UNKNOWN，末次活动 null，原因: probe_not_run（探针未跑）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: UNKNOWN，末次活动 null，原因: no_activity_truth_surface_yet（无活动面）

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（probe_not_run（探针未跑））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 0 条（no_active_parent）

事件尾（EVENT FLOW）
------------------
本包事件 0 条，seq 游标 null，通道存活 false

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 507ms
核 KRL: FAILED，就绪耗时 507ms
桥 BRG: IDLE，就绪耗时 507ms
渲 RND: ACTIVE，就绪耗时 507ms
监 WCH: UNKNOWN，就绪耗时 —（全程未获就绪判定）

阈值配置快照（probes.schema.json @1.0.1）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否
