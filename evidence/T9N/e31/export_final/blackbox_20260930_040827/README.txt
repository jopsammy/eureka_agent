eureka 黑盒诊断导出包
====================
导出时刻: 2026-09-29T20:08:27.037Z
主进程 uptime: 00:34:34
schema 版本: snapshot 1.5.0 / ipc 1.2.1
dist md5: blackbox=6ba734544a29cd65586682f594b2c100 idePanel=af9122b72c3307dd851ef5e666a3a36a

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-09-29T20:08:27.037Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-09-29T20:08:26.881Z（reportAge=156ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 7 次，最长 338ms，p50=114ms p99=338ms（长任务时长分位口径）
hydration 时刻: 2026-09-29T20:07:39.823Z
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T20:08:26.881Z
链位 2 核 KRL: ACTIVE，末次应答 7ms，asOf 2026-09-29T20:08:26.881Z
链位 3 桥 BRG: IDLE，末次应答 57ms，asOf 2026-09-29T20:08:26.881Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T20:08:26.881Z
链位 5 监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-29T20:08:26.881Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-09-29T20:08:26.881Z
核 KRL: ACTIVE，末次应答 7ms，asOf 2026-09-29T20:08:26.881Z
桥 BRG: IDLE，末次应答 57ms，asOf 2026-09-29T20:08:26.881Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-09-29T20:08:26.881Z
监 WCH: ACTIVE，末次应答 0ms，asOf 2026-09-29T20:08:26.881Z
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-09-29T19:35:58.870Z

模块活跃矩阵
------------
U0: IDLE，末次活动 2026-09-29T19:35:56.744Z
U1: IDLE，末次活动 2026-09-29T19:33:44.773Z
U2: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U3: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U6: UNKNOWN，末次活动 null，原因: not_instrumented（未自报）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: ACTIVE，末次活动 2026-09-29T20:08:26.586Z
M8: ACTIVE，末次活动 2026-09-29T20:08:25.202Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: 0 项
锁定根: eurekasubaddtest（source_unavailable）
最近治理事件摘要: 状态_标注 进程重启：治理内存态四态已显式失效
待裁决明细: 0 条（新鲜窗内无待裁决项）
委派子会话: 共 0 条（no_active_parent）

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 1 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_f11d26441ffepg42XZmvN8ntJG#1 ses=ses_f11d26441ffepg42XZmvN8ntJG admitted=1790712412175 送模型=1790712412203 差=28ms step=1 首工具=null end=1790712413983(stop)

事件尾（EVENT FLOW）
------------------
本包事件 54 条，seq 游标 101，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 56 / 聚合 4230（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 514ms
核 KRL: FAILED，就绪耗时 514ms
桥 BRG: IDLE，就绪耗时 514ms
渲 RND: ACTIVE，就绪耗时 514ms
监 WCH: ACTIVE，就绪耗时 243150ms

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
