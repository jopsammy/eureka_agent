eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T18:25:41.664Z
主进程 uptime: 00:14:47
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=510ms，T_path_ok=1500ms，判定时刻 2026-10-06T18:25:41.664Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T18:25:41.091Z（reportAge=573ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 510ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 91 次，最长 966ms，p50=198ms p99=966ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T18:13:13.758Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=5 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:25:41.352Z
链位 2 核 KRL: ACTIVE，末次应答 157ms，asOf 2026-10-06T18:25:41.352Z
链位 3 桥 BRG: FAILED，末次应答 127ms，asOf 2026-10-06T18:25:41.352Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:25:41.352Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T18:25:41.352Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:25:41.352Z
核 KRL: ACTIVE，末次应答 157ms，asOf 2026-10-06T18:25:41.352Z
桥 BRG: FAILED，末次应答 127ms，asOf 2026-10-06T18:25:41.352Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:25:41.352Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T18:25:41.352Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 2ms，asOf 2026-10-06T18:13:06.665Z

模块活跃矩阵
------------
U0: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U1: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U2: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U3: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U6: UNKNOWN，末次活动 null，原因: tcp_refused（拒绝连接）
U4: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U5: UNKNOWN，末次活动 null，原因: no_truth_surface_yet（无真相面）
U7: ABSENT，末次活动 null，启用条件: S5 首次启用
U5p: ABSENT，末次活动 null，启用条件: S5 首次启用
M9: UNKNOWN，末次活动 null，原因: no_heartbeat_surface_yet（无心跳面）
M8: IDLE，末次活动 2026-10-06T18:25:41.091Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 12 条，采样口径=recent_main_fallback
  - 核=ses_eef02a44dffehEjQOsZzSFGUha 行=session_1791310390672_fnohokr3n f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef02aa88ffeRgcX4QtOElWr0k 行=session_1791310390683_oym31pz0c f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef02afb8ffe14XE81d3j90QqZ 行=session_1791310390693_dghcekcjx f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791310390620_z2y0usymh f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791310390629_ndrmqr960 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791310390637_qq6pkrmgl f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791310390562_lyii2b2fb f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791310390572_cvpjoj7k4 f20w6-bg-a (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 5 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eed932538ffe6Evl7GDxq1qfYW#1 ses=ses_eed932538ffe6Evl7GDxq1qfYW admitted=1791310489648 送模型=1791310489666 差=18ms step=null 首工具=null end=进行中
  - ses_eed932538ffe6Evl7GDxq1qfYW#2 ses=ses_eed932538ffe6Evl7GDxq1qfYW admitted=1791310505052 送模型=1791310505097 差=45ms step=1 首工具=null end=1791310507658(stop)
  - ses_eed932538ffe6Evl7GDxq1qfYW#3 ses=ses_eed932538ffe6Evl7GDxq1qfYW admitted=1791310523630 送模型=1791310523915 差=285ms step=1 首工具=null end=1791310533448(stop)
  - ses_eed932538ffe6Evl7GDxq1qfYW#4 ses=ses_eed932538ffe6Evl7GDxq1qfYW admitted=1791310553744 送模型=null 差=— step=null 首工具=null end=进行中
  - ses_eed932538ffe6Evl7GDxq1qfYW#5 ses=ses_eed932538ffe6Evl7GDxq1qfYW admitted=1791311134046 送模型=1791311134056 差=10ms step=null 首工具=null end=进行中

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/756（截断 692），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1791310403947_d90jekkpg 核=ses_eed932538ffe6Evl7GDxq1qfYW origin=user status=idle name=未命名
  - # session_1791310390693_dghcekcjx 核=ses_eef02afb8ffe14XE81d3j90QqZ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791310390683_oym31pz0c 核=ses_eef02aa88ffeRgcX4QtOElWr0k origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791310390672_fnohokr3n 核=ses_eef02a44dffehEjQOsZzSFGUha origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791310390663_056eerxvw 核=ses_eef02ca6bffe1W63I6Bk7fZ3L2 origin=user status=idle name=三步顺序输出 1-29000 整数并回报
  -  session_1791310390654_6p8fpnalq 核=ses_eeefd8e48ffeaKHy6ALd17D9LE origin=user status=idle name=Title request with no content
  -  session_1791310390646_gcxboen2j 核=ses_eeef14776ffeihQr6P0L3bdyvs origin=user status=idle name=l7pong
  - # session_1791310390637_qq6pkrmgl 核=ses_eeeeef777ffebz5UNQJFOwRc8U origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791310390629_ndrmqr960 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791310390620_z2y0usymh 核=ses_eeeeef16cffepWf8SNC2syBzPg origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791310390613_sqbbrqa47 核=ses_eeeef1058ffelKCLYkkQnQgMqb origin=user status=idle name=三步子代理输出 1-29000 整数
  -  session_1791310390602_6gmc20wbr 核=ses_eeeeaa5d2ffereEWlmRsE8Jn5b origin=user status=idle name=分布式一致性模型与共识算法讨论
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 8 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eed932538ffe6Evl7GDxq1qfYW [kernel] null→busy @1791310489666（session.status）
  - ses_eed932538ffe6Evl7GDxq1qfYW [kernel] busy→idle @1791310489669（session.status）
  - ses_eed932538ffe6Evl7GDxq1qfYW [kernel] idle→busy @1791310505097（session.status）
  - ses_eed932538ffe6Evl7GDxq1qfYW [kernel] busy→idle @1791310507671（session.status）
  - ses_eed932538ffe6Evl7GDxq1qfYW [kernel] idle→busy @1791310523915（session.status）
  - ses_eed932538ffe6Evl7GDxq1qfYW [kernel] busy→idle @1791310533813（session.status）
  - ses_eed932538ffe6Evl7GDxq1qfYW [kernel] idle→busy @1791311134056（session.status）
  - ses_eed932538ffe6Evl7GDxq1qfYW [kernel] busy→idle @1791311134059（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=6 min=80 p50=80 p99=80 max=80 B
  - session.created: n=1 min=615 p50=615 p99=615 max=615 B
  - message.updated: n=15 min=365 p50=391 p99=642 max=642 B
  - session.next.text.started: n=7 min=225 p50=225 p99=225 max=225 B
  - session.updated: n=8 min=615 p50=681 p99=682 max=682 B
  - session.status: n=16 min=141 p50=141 p99=141 max=141 B
  - session.error: n=4 min=263 p50=1151 p99=1151 max=1151 B
  - session.diff: n=4 min=133 p50=133 p99=133 max=133 B
事件总数 373
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791310390095_6gdjne5ie 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791310390095_6gdjne5ie 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791310390095_6gdjne5ie 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 163 条，seq 游标 266，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 117 / 聚合 210（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 508ms
核 KRL: FAILED，就绪耗时 508ms
桥 BRG: FAILED，就绪耗时 508ms
渲 RND: ACTIVE，就绪耗时 508ms
监 WCH: UNKNOWN，就绪耗时 —（全程未获就绪判定）

阈值配置快照（probes.schema.json @1.1.0）
------------------------------------
T_min=1200ms T_idle=10000ms T_path_ok=1500ms pulse=500ms chain=500ms panel=500ms

隐私口径（#9 裁决）
----------------
路径只保留末段文件名: 是
提示词片段进入导出包: 否

帧预算口径（1.8.0 E57）
--------------------
v2 四节（tree/stateTimeline/envelopeMetrics/anomalies）计入: getSnapshot（IPC 按需）/ ring 崩溃前落盘 / 导出包
渲染帧（runPanelTier 500ms 周期帧）: 剥离四节不计入——48KB 渲染帧哨兵对 v2 节零增量（契约四节 optional，帧内缺席合法）

能力边界（本导出不覆盖的面，结构性——非缺陷）
--------------------------------------------
内容层（消息文本 / 提示词正文 / 工具入参）: 不覆盖——隐私口径 #9 结构性排除（设计档 §2.4）
仓外工具层 / 非版本控制依赖（如 ~/.config/opencode/tool/*.ts 工具文件与其入参/内容）: 不覆盖——属仓库外依赖 + 隐私口径 #9 内容层排除，非本导出职能（OB-33/E22 面）
测试基建（vitest / CI 运行态）: 不覆盖——非运行态，不属黑盒观测域
