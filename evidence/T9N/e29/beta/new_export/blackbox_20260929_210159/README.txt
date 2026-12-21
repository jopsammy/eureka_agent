eureka 黑盒诊断导出包
====================
导出时刻: 2026-09-29T13:01:59.469Z
主进程 uptime: 00:17:48
schema 版本: snapshot 1.4.0 / ipc 1.2.1
dist md5: blackbox=9a34cb60f44a963e0026cf415076046d idePanel=df35e4c16f703e234f2f77004c4a809e

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-09-29T13:01:59.469Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-09-29T13:01:58.504Z（reportAge=965ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 20 次，最长 486ms，p50=129ms p99=486ms（长任务时长分位口径）
hydration 时刻: 2026-09-29T12:53:55.330Z
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T13:01:59.014Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-09-29T13:01:59.014Z
链位 3 桥 BRG: IDLE，末次应答 4ms，asOf 2026-09-29T13:01:59.014Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T13:01:59.014Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-29T13:01:59.014Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T13:01:59.014Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-09-29T13:01:59.014Z
桥 BRG: IDLE，末次应答 4ms，asOf 2026-09-29T13:01:59.014Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T13:01:59.014Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-29T13:01:59.014Z
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-09-29T12:56:29.493Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-09-29T12:56:27.862Z
U1: IDLE，末次活动 2026-09-29T11:56:04.822Z
U2: IDLE，末次活动 2026-09-29T12:41:25.078Z
U3: IDLE，末次活动 2026-09-29T11:57:52.895Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: ACTIVE，末次活动 2026-09-29T13:01:58.411Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: permission_裁决 deny
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 0 条（no_active_parent）

事件尾（EVENT FLOW）
------------------
本包事件 42 条，seq 游标 92，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 56 / 聚合 29（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 512ms
核 KRL: FAILED，就绪耗时 512ms
桥 BRG: IDLE，就绪耗时 512ms
渲 RND: ACTIVE，就绪耗时 512ms
监 WCH: ACTIVE，就绪耗时 855035ms

阈值配置快照（probes.schema.json @1.0.1）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否
