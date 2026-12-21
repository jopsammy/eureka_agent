eureka 黑盒诊断导出包
====================
导出时刻: 2026-10-06T21:27:05.343Z
主进程 uptime: 00:16:26
schema 版本: snapshot 1.8.0 / ipc 1.2.1
dist md5: blackbox=cabbb4af0537b9d9cb20796e5b4b906a idePanel=9f55b22a509b260d8f8e449f8780747f

链与链线
--------
链线形态: continuous（PULSE AGE=503ms，T_path_ok=1500ms，判定时刻 2026-10-06T21:27:05.343Z）

渲染层观测（rendererProbe，1Hz 上报）
--------------------------------
上报时刻: 2026-10-06T21:27:05.221Z（reportAge=122ms）
页面可见性: visible，白屏嫌疑: 否
渲染层 PULSE AGE: 503ms，链线形态（渲染层判定）: continuous
事件循环阻塞: longTask 累计 244 次，最长 484ms，p50=119ms p99=450ms（长任务时长分位口径）
hydration 时刻: 2026-10-06T21:12:53.970Z
prompt 提交（promptSubmit）: 最近一次 intent=true accepted=true；累计 submit=6 fail=0
链位 1 主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:27:05.221Z
链位 2 核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-06T21:27:05.221Z
链位 3 桥 BRG: FAILED，末次应答 2ms，asOf 2026-10-06T21:27:05.221Z
链位 4 渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:27:05.221Z
链位 5 监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T21:27:05.221Z

进程总线（6 行，空间序 = 链序 + DEV 第 6 位）
----------------------------------------
主 APP: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:27:05.221Z
核 KRL: ACTIVE，末次应答 6ms，asOf 2026-10-06T21:27:05.221Z
桥 BRG: FAILED，末次应答 2ms，asOf 2026-10-06T21:27:05.221Z
渲 RND: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:27:05.221Z
监 WCH: ABSENT，末次应答 —，asOf 2026-10-06T21:27:05.221Z，启用条件: watcher_host_enabled===true
启 DEV: ACTIVE，末次应答 0ms，asOf 2026-10-06T21:12:49.957Z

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
M8: IDLE，末次活动 2026-10-06T21:27:05.221Z

治理口（GATE / HUMAN）
--------------------
待人类裁决: null（tcp_refused（拒绝连接））
锁定根: 无
最近治理事件摘要: null
待裁决明细: null（与待裁决计数同因不可达）
委派子会话: 共 12 条，采样口径=recent_main_fallback
  - 核=ses_eeede193effe1p81Qb2tkoCUgL 行=session_1791321171681_nqt0t9zjm f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeede2095ffezOmrqoS4Tt6Hv9 行=session_1791321171689_j8t3i1p57 f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeede282cffeN0CPD1Y9G7J2OJ 行=session_1791321171696_l9jrnxglj f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eeeb70188ffeaNskoooS4arU5G 行=session_1791321171649_nrtga2094 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eeeb70639ffe1RnEZOTnGNpgGh 行=session_1791321171656_c6ldzqohk f20w6-bg-b (@eureka subagent)/delegation/idle
  - 核=ses_eeeb707b3ffe21ABgUtQCOuHOQ 行=session_1791321171666_3adwbxa8d f20w6-bg-a (@eureka subagent)/delegation/idle
  - 核=ses_eee63b102ffewEtEmZEKaL9ZVk 行=session_1791321171612_54itquj24 f20w6-fg-c (@eureka subagent)/delegation/idle
  - 核=ses_eee63b7f1ffePB6MJP4krfFNfZ 行=session_1791321171620_62342x2ks f20w6-bg-b (@eureka subagent)/delegation/idle

回合作用域（turnTrace，最近 N=32）
-------------------------------
共 6 回合（列最近 8；admitted=内核收到，送模型=prompted，差=内核收到→送模型时延）
  - ses_eecedc66fffeCEEzTRbEZw0um7#1 ses=ses_eecedc66fffeCEEzTRbEZw0um7 admitted=1791321326848 送模型=1791321326862 差=14ms step=null 首工具=null end=进行中
  - ses_eecedc66fffeCEEzTRbEZw0um7#2 ses=ses_eecedc66fffeCEEzTRbEZw0um7 admitted=1791321341840 送模型=1791321341881 差=41ms step=1 首工具=null end=1791321344351(stop)
  - ses_eecedc66fffeCEEzTRbEZw0um7#3 ses=ses_eecedc66fffeCEEzTRbEZw0um7 admitted=1791321366395 送模型=1791321366604 差=209ms step=1 首工具=null end=1791321379342(stop)
  - ses_eecedc66fffeCEEzTRbEZw0um7#4 ses=ses_eecedc66fffeCEEzTRbEZw0um7 admitted=1791321401303 送模型=1791321401590 差=287ms step=null 首工具=null end=进行中
  - ses_eecedc66fffeCEEzTRbEZw0um7#5 ses=ses_eecedc66fffeCEEzTRbEZw0um7 admitted=1791321986000 送模型=1791321986012 差=12ms step=null 首工具=null end=进行中
  - ses_eecedc66fffeCEEzTRbEZw0um7#6 ses=ses_eecedc66fffeCEEzTRbEZw0um7 admitted=1791322002460 送模型=1791322002506 差=46ms step=1 首工具=null end=1791322005883(stop)

会话树（tree，1.8.0 E57-a）
------------------------
节点 64/763（截断 699），根 32 个，深度不可判（孤儿/环）0 个
  -  session_1791321311121_lnomybgub 核=ses_eecedc66fffeCEEzTRbEZw0um7 origin=user status=idle name=未命名
  -  session_1791321302017_q2zpugxsp 核= origin=user status=idle name=未命名
  -  session_1791321292923_ahs3cg8hb 核= origin=user status=idle name=未命名
  -  session_1791321287859_z4w9lpvzx 核= origin=user status=idle name=未命名
  -  session_1791321200413_15shsau0t 核= origin=user status=idle name=未命名
  -  session_1791321191339_wdpf767xm 核= origin=user status=idle name=未命名
  -  session_1791321182272_cw19xq903 核= origin=user status=idle name=未命名
  -  session_1791321176532_pz1zopjmb 核= origin=user status=idle name=未命名
  - # session_1791321171696_l9jrnxglj 核=ses_eeede282cffeN0CPD1Y9G7J2OJ origin=delegation status=idle name=f20w6-bg-a (@eureka subagent)
  - # session_1791321171689_j8t3i1p57 核=ses_eeede2095ffezOmrqoS4Tt6Hv9 origin=delegation status=idle name=f20w6-bg-b (@eureka subagent)
  - # session_1791321171681_nqt0t9zjm 核=ses_eeede193effe1p81Qb2tkoCUgL origin=delegation status=idle name=f20w6-fg-c (@eureka subagent)
  -  session_1791321171672_eo1jdjy8i 核=ses_eeede40e3ffeATTzLBFSypj09n origin=user status=idle name=三步顺序子代理任务执行与结果报告
  …（共 64 节点，全量见 tree.json）

状态时间线（stateTimeline，1.8.0 E57-b）
--------------------------------------
迁移 10 条（淘汰/截断 0；scope = kernel 核态 / coordinator 七态 / lifecycle 生命周期）
  - ses_eecedc66fffeCEEzTRbEZw0um7 [kernel] idle→busy @1791321341881（session.status）
  - ses_eecedc66fffeCEEzTRbEZw0um7 [kernel] busy→idle @1791321344363（session.status）
  - ses_eecedc66fffeCEEzTRbEZw0um7 [kernel] idle→busy @1791321366604（session.status）
  - ses_eecedc66fffeCEEzTRbEZw0um7 [kernel] busy→idle @1791321379648（session.status）
  - ses_eecedc66fffeCEEzTRbEZw0um7 [kernel] idle→busy @1791321401590（session.status）
  - ses_eecedc66fffeCEEzTRbEZw0um7 [kernel] busy→idle @1791321986018（session.status）
  - ses_eecedc66fffeCEEzTRbEZw0um7 [kernel] idle→busy @1791322002506（session.status）
  - ses_eecedc66fffeCEEzTRbEZw0um7 [kernel] busy→idle @1791322005895（session.status）

信封度量（envelopeMetrics，1.8.0 E57-c——与 SB0 M1 基线同口径）
------------------------------------------------------------
口径 = python_json_dumps_utf8_bytes（Python json.dumps 默认分隔符 UTF-8 字节——与 evidence/SB0/baseline/m1_envelope_bytes.md 复算脚本逐字一致，对照基线表 JSON B 列）
  - server.connected: n=7 min=80 p50=80 p99=80 max=80 B
  - plugin.added: n=180 min=87 p50=93 p99=108 max=108 B
  - catalog.updated: n=8 min=79 p50=79 p99=79 max=79 B
  - reference.updated: n=4 min=81 p50=81 p99=81 max=81 B
  - integration.updated: n=4 min=83 p50=83 p99=83 max=83 B
  - session.created: n=1 min=612 p50=612 p99=612 max=612 B
  - message.updated: n=22 min=365 p50=391 p99=643 max=643 B
  - session.next.text.started: n=9 min=225 p50=225 p99=225 max=225 B
事件总数 978
拉起间隔: null（观测窗内无 task→subagent-start 配对样本，诚实缺席）

异常检出（anomalies，1.8.0 E57-d）
--------------------------------
检出器状态: 结构族=evaluated 越权=evaluated 请示被吞=absent(pending_list_unreachable,route_trace_absent)
异常条目: 2
  - [orphan] parent_not_in_nodes: parentId=session_1791321171149_9lck6bzy6 指向不存在节点（孤儿——不静默挂根，depth=null）
  - [orphan] parent_not_in_nodes: parentId=session_1791321171149_9lck6bzy6 指向不存在节点（孤儿——不静默挂根，depth=null）

事件尾（EVENT FLOW）
------------------
本包事件 196 条，seq 游标 393，首行 seq 0，通道存活 true
事件丢弃语义（1.4.0 P1-B）：驱逐 0 / 抑制 220 / 聚合 689（使 seq 洞可解释）

启动演出（bringup）
----------------
主 APP: ACTIVE，就绪耗时 514ms
核 KRL: FAILED，就绪耗时 514ms
桥 BRG: FAILED，就绪耗时 514ms
渲 RND: ACTIVE，就绪耗时 514ms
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
