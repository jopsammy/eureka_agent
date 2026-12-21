eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T20:51:57.087Z
主进程 uptime: 00:03:36
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=512ms，T_path_ok=1500ms，判定时刻 2026-10-06T20:51:57.087Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T20:51:56.453Z（reportAge=634ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 512ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 11 次，最长 406ms，p50=74ms p99=406ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T20:50:35.594Z
prompt 提交（promptSubmit）: 本包无读数（未提交或未接线，null 诚实——判读见 snapshot.rendererProbe）
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:51:57.008Z
链位 2 核 KRL: ACTIVE，末次应答 5ms，asOf 2026-10-06T20:51:57.008Z
链位 3 桥 BRG: FAILED，末次应答 27ms，asOf 2026-10-06T20:51:57.008Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:51:57.008Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T20:51:57.008Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:51:57.008Z
核 KRL: ACTIVE，末次应答 5ms，asOf 2026-10-06T20:51:57.008Z
桥 BRG: FAILED，末次应答 27ms，asOf 2026-10-06T20:51:57.008Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T20:51:57.008Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T20:51:57.008Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 1ms，asOf 2026-10-06T20:50:31.371Z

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
M8: IDLE，末次活动 2026-10-06T20:51:56.453Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 12 条，采样口径=recent_main_fallback
  - 核=ses_eeee64baeffem2mR3aRy4ymzNd 行=session_1791319833187_j6yguc0ek f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeee65397ffe6dH5357au0VhTu 行=session_1791319833195_rnbjdz0s3 f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeee6452dffeuczdxqxF7vAORz 行=session_1791319833207_9i5ohvxfc f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede193effe1p81Qb2tkoCUgL 行=session_1791319833158_ebvfyxbba f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede2095ffezOmrqoS4Tt6Hv9 行=session_1791319833165_cttlqgeuj f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeede282cffeN0CPD1Y9G7J2OJ 行=session_1791319833172_egr0vso8w f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeb70188ffeaNskoooS4arU5G 行=session_1791319833123_74vzz3z3j f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeb70639ffe1RnEZOTnGNpgGh 行=session_1791319833132_pl695fl4w f20w6-bg-b (@eureka subagent)/delegation/idle

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/755（截断 691），根 27 个，深度不可判（孤儿/环）0 个
  - # session_1791319833207_9i5ohvxfc 核=ses_eeee6452dffeuczdxqxF7vAORz origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  - # session_1791319833195_rnbjdz0s3 核=ses_eeee65397ffe6dH5357au0VhTu origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791319833187_j6yguc0ek 核=ses_eeee64baeffem2mR3aRy4ymzNd origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  -  session_1791319833179_oqt6fu8mk 核=ses_eeee66918ffelqIh8TrLMi0dDw origin=user status=idle name=三步 eureka 任务输出数字序列 1-29000
  - # session_1791319833172_egr0vso8w 核=ses_eeede282cffeN0CPD1Y9G7J2OJ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791319833165_cttlqgeuj 核=ses_eeede2095ffezOmrqoS4Tt6Hv9 origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791319833158_ebvfyxbba 核=ses_eeede193effe1p81Qb2tkoCUgL origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791319833150_fc4nzde33 核=ses_eeede40e3ffeATTzLBFSypj09n origin=user status=idle name=三步顺序子代理任务执行与结果报告
  - # session_1791319833140_jgt5nrd3h 核=ses_eeeb707b3ffe21ABgUtQCOuHOQ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791319833132_pl695fl4w 核=ses_eeeb70639ffe1RnEZOTnGNpgGh origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791319833123_74vzz3z3j 核=ses_eeeb70188ffeaNskoooS4arU5G origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791319833116_nf3lar41i 核=ses_eeeb71b46ffeTzlyNPyc2hc4Hu origin=user status=idle name=F20W6 三步顺序子代理执行验证
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 0 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=1 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=45 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=2 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=1 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=1 min=83 p50=83 p99=83 max=83 B
事件总数 50
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 1
  - [orphan] parent_not_in_nodes: parentId=session_1791319832585_djkm1fgdz 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 106 条，seq 游标 148，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 45 / 聚合 0（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 517ms
核 KRL: FAILED，就绪耗时 517ms
桥 BRG: FAILED，就绪耗时 517ms
渲 RND: ACTIVE，就绪耗时 517ms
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
