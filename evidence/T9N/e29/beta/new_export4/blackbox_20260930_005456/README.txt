eureka 黑盒诊断导出包
====================
导出时刻: 2026-09-29T16:54:56.007Z
主进程 uptime: 02:48:52
schema 版本: snapshot 1.4.0 / ipc 1.2.1
dist md5: blackbox=87c639101b28fbe89b43b4a3f272835d idePanel=0637cae3bc9c73e91e8306ae8584e825

链与链线
--------
链线形态: continuous（PULSE AGE=511ms，T_path_ok=1500ms，判定时刻 2026-09-29T16:54:56.007Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-09-29T16:54:55.662Z（reportAge=345ms）
页面可见性: hidden，白屏嫌疑: 否
渲染层 PULSE AGE: 511ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 21 次，最长 574ms，p50=154ms p99=574ms（长任务时长分位口径）
hydration 时刻: 2026-09-29T16:54:40.221Z
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T16:54:55.661Z
链位 2 核 KRL: ACTIVE，末次应答 1ms，asOf 2026-09-29T16:54:55.661Z
链位 3 桥 BRG: IDLE，末次应答 3ms，asOf 2026-09-29T16:54:55.661Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T16:54:55.661Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-29T16:54:55.661Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T16:54:55.661Z
核 KRL: ACTIVE，末次应答 1ms，asOf 2026-09-29T16:54:55.661Z
桥 BRG: IDLE，末次应答 3ms，asOf 2026-09-29T16:54:55.661Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T16:54:55.661Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-29T16:54:55.661Z
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-09-29T14:07:37.187Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-09-29T14:07:35.739Z
U1: IDLE，末次活动 2026-09-29T13:55:36.404Z
U2: IDLE，末次活动 2026-09-29T14:01:00.452Z
U3: IDLE，末次活动 2026-09-29T11:57:52.895Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: ACTIVE，末次活动 2026-09-29T16:54:55.337Z
M8: ACTIVE，末次活动 2026-09-29T16:54:55.739Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: permission_裁决 allow
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 0 条（no_active_parent）

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 4 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f130220dfffer9L4NLl2Qe91zc#1 ses=ses_f130220dfffer9L4NLl2Qe91zc admitted=1790690878836 送模型=1790690878878 差=42ms step=1 首工具=null end=1790690880907(stop)
  - ses_f130220dfffer9L4NLl2Qe91zc#2 ses=ses_f130220dfffer9L4NLl2Qe91zc admitted=1790690929172 送模型=1790690929411 差=239ms step=1 首工具=null end=1790690930581(stop)
  - ses_f130220dfffer9L4NLl2Qe91zc#3 ses=ses_f130220dfffer9L4NLl2Qe91zc admitted=1790693151038 送模型=1790693151063 差=25ms step=3 首工具=1790693152659 end=1790693158362(stop)
  - ses_f130220dfffer9L4NLl2Qe91zc#4 ses=ses_f130220dfffer9L4NLl2Qe91zc admitted=1790693621769 送模型=1790693621788 差=19ms step=3 首工具=1790693623431 end=1790693628358(stop)

事件尾（EVENT FLOW）
------------------
本包事件 196 条，seq 游标 281，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 113 / 聚合 12739（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 519ms
核 KRL: FAILED，就绪耗时 519ms
桥 BRG: IDLE，就绪耗时 519ms
渲 RND: ACTIVE，就绪耗时 519ms
监 WCH: ACTIVE，就绪耗时 152211ms

阈值配置快照（probes.schema.json @1.0.1）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否
