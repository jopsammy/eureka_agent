eureka 黑盒诊断导出包
====================
导出时刻: 2026-09-29T17:02:47.728Z
主进程 uptime: 00:01:38
schema 版本: snapshot 1.5.0 / ipc 1.2.1
dist md5: blackbox=87c639101b28fbe89b43b4a3f272835d idePanel=0637cae3bc9c73e91e8306ae8584e825

链与链线
--------
链线形态: continuous（PULSE AGE=514ms，T_path_ok=1500ms，判定时刻 2026-09-29T17:02:47.728Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-09-29T17:02:46.978Z（reportAge=750ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 514ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 21 次，最长 557ms，p50=122ms p99=557ms（长任务时长分位口径）
hydration 时刻: 2026-09-29T17:02:29.727Z
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T17:02:47.491Z
链位 2 核 KRL: FAILED，末次应答 1ms，asOf 2026-09-29T17:02:47.491Z
链位 3 桥 BRG: IDLE，末次应答 4ms，asOf 2026-09-29T17:02:47.491Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T17:02:47.491Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-09-29T17:02:47.491Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T17:02:47.491Z
核 KRL: FAILED，末次应答 1ms，asOf 2026-09-29T17:02:47.491Z
桥 BRG: IDLE，末次应答 4ms，asOf 2026-09-29T17:02:47.491Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T17:02:47.491Z
监 WCH: ABSENT，末次应答 —，asOf 2026-09-29T17:02:47.491Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-09-29T17:02:47.271Z

模块活跃矩阵
------------
U0: ACTIVE，末次活动 2026-09-29T17:02:45.628Z
U1: IDLE，末次活动 2026-09-29T13:55:36.404Z
U2: IDLE，末次活动 2026-09-29T17:00:22.023Z
U3: IDLE，末次活动 2026-09-29T11:57:52.895Z
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-09-29T17:02:46.978Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: 无
最近治理事件摘要: permission_裁决 allow
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 0 条（no_active_parent）

事件尾（EVENT FLOW）
------------------
本包事件 20 条，seq 游标 19，首行 seq 0，通道存活 false
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 514ms
核 KRL: FAILED，就绪耗时 514ms
桥 BRG: IDLE，就绪耗时 514ms
渲 RND: ACTIVE，就绪耗时 514ms
监 WCH: UNKNOWN，就绪耗时 —（全程未获就绪判定）

阈值配置快照（probes.schema.json @1.0.2）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否

能力边界（本导出不覆盖的面，结构性——非缺陷）
--------------------------------------------
内容层（消息文本 / 提示词正文 / 工具入参）: 不覆盖——隐私口径 #9 结构性排除（设计档 §2.4）
仓外工具层 / 非版本控制依赖（如 ~/.config/opencode/tool/*.ts 工具文件与其入参/内容）: 不覆盖——属仓库外依赖 + 隐私口径 #9 内容层排除，非本导出职能（OB-33/E22 面）
测试基建（vitest / CI 运行态）: 不覆盖——非运行态，不属黑盒观测域
