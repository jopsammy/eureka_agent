eureka 黑盒诊断导出包
====================
导出时刻: 2026-09-29T05:36:45.020Z
主进程 uptime: 00:22:54
schema 版本: snapshot 1.2.0 / ipc 1.1.0
dist md5: blackbox=4caf64c732ca50bb5c59676af5a9dd7f idePanel=ed71ce76cf9e028af006de7ca626dbd2

链与链线
--------
链线形态: broken（PULSE AGE=null，T_path_ok=1500ms，判定时刻 2026-09-29T05:36:45.020Z）
注: PULSE AGE 为渲染层本地计时（I5）；主进程不持有该时钟，null = 链线最终判定以渲染层为准（fail-closed，不伪造）。
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T05:36:44.489Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-09-29T05:36:44.489Z
链位 3 桥 BRG: IDLE，末次应答 49ms，asOf 2026-09-29T05:36:44.489Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T05:36:44.489Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-29T05:36:44.489Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T05:36:44.489Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-09-29T05:36:44.489Z
桥 BRG: IDLE，末次应答 49ms，asOf 2026-09-29T05:36:44.489Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T05:36:44.489Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-29T05:36:44.489Z
启 DEV: ACTIVE，末次应答 2ms，asOf 2026-09-29T05:36:44.613Z

模块活跃矩阵
------------
U0: ACTIVE，末次活动 2026-09-29T05:36:38.800Z
U1: IDLE，末次活动 2026-09-29T05:32:48.965Z
U2: IDLE，末次活动 2026-09-29T05:33:18.466Z
U3: IDLE，末次活动 2026-09-29T05:25:05.802Z
U6: IDLE，末次活动 2026-09-29T05:29:53.995Z
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: ACTIVE，末次活动 2026-09-29T05:36:44.721Z
M8: UNKNOWN，末次活动 null，原因: no_activity_truth_surface_yet（无活动面）

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效

事件尾（EVENT FLOW）
------------------
本包事件 200 条，seq 游标 585，通道存活 true

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 512ms
核 KRL: FAILED，就绪耗时 512ms
桥 BRG: IDLE，就绪耗时 512ms
渲 RND: ACTIVE，就绪耗时 512ms
监 WCH: ACTIVE，就绪耗时 634577ms

阈值配置快照（probes.schema.json @1.0.1）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否
