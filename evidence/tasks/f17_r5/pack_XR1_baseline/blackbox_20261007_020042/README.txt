eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T18:00:42.766Z
主进程 uptime: 00:03:38
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=2b4bf598c8862dfe5c1bbef3ed6779e3

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-06T18:00:42.766Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T18:00:41.915Z（reportAge=851ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 11 次，最长 520ms，p50=79ms p99=520ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T17:59:21.445Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:00:42.426Z
链位 2 核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-06T18:00:42.426Z
链位 3 桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T18:00:42.426Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:00:42.426Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T18:00:42.426Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:00:42.426Z
核 KRL: ACTIVE，末次应答 8ms，asOf 2026-10-06T18:00:42.426Z
桥 BRG: FAILED，末次应答 1ms，asOf 2026-10-06T18:00:42.426Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T18:00:42.426Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T18:00:42.426Z，启用条件: watcher_host_enabled===true
启 DEV: FAILED，末次应答 0ms，asOf 2026-10-06T17:59:17.529Z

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
M8: IDLE，末次活动 2026-10-06T18:00:41.915Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 12 条，采样口径=recent_main_fallback
  - 核=ses_eef02a44dffehEjQOsZzSFGUha 行=session_1791309559074_pdl3v2caj f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eef02aa88ffeRgcX4QtOElWr0k 行=session_1791309559081_2hec0r591 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eef02afb8ffe14XE81d3j90QqZ 行=session_1791309559090_k0bb95g98 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef16cffepWf8SNC2syBzPg 行=session_1791309559033_x9wmdilk5 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK 行=session_1791309559040_g5kpy6bz2 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeeef777ffebz5UNQJFOwRc8U 行=session_1791309559046_lj4amqsvq f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791309558988_jceus15nd f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791309558995_ty4964re1 f20w6-bg-a (@eureka subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 28 个，深度不可判（孤儿/环）0 个
  -  session_1791309559096_jhknlu6ol 核=ses_eef03f741ffe6FfdyB7GgVG6cG origin=user status=idle name=嵌套 eureka 子代理返回 NEEDLE-E8NEST-L2
  - # session_1791309559090_k0bb95g98 核=ses_eef02afb8ffe14XE81d3j90QqZ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791309559081_2hec0r591 核=ses_eef02aa88ffeRgcX4QtOElWr0k origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791309559074_pdl3v2caj 核=ses_eef02a44dffehEjQOsZzSFGUha origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791309559067_cislwa3r4 核=ses_eef02ca6bffe1W63I6Bk7fZ3L2 origin=user status=idle name=三步顺序输出 1-29000 整数并回报
  -  session_1791309559060_chsf0vs1p 核=ses_eeefd8e48ffeaKHy6ALd17D9LE origin=user status=idle name=Title request with no content
  -  session_1791309559052_5n5kk3vue 核=ses_eeef14776ffeihQr6P0L3bdyvs origin=user status=idle name=l7pong
  - # session_1791309559046_lj4amqsvq 核=ses_eeeeef777ffebz5UNQJFOwRc8U origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791309559040_g5kpy6bz2 核=ses_eeeeef8c1ffeCDF3i84fR2DfDK origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791309559033_x9wmdilk5 核=ses_eeeeef16cffepWf8SNC2syBzPg origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791309559024_ozhfpq4fs 核=ses_eeeef1058ffelKCLYkkQnQgMqb origin=user status=idle name=三步子代理输出 1-29000 整数
  -  session_1791309559016_ku2udy2c4 核=ses_eeeeaa5d2ffereEWlmRsE8Jn5b origin=user status=idle name=分布式一致性模型与共识算法讨论
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
事件总数 1
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 3
  - [orphan] parent_not_in_nodes: parentId=session_1791309558628_8xpifs4no 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791309558628_8xpifs4no 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791309558628_8xpifs4no 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 100 条，seq 游标 99，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 0 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 513ms
核 KRL: FAILED，就绪耗时 513ms
桥 BRG: FAILED，就绪耗时 513ms
渲 RND: ACTIVE，就绪耗时 513ms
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
